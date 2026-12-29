"""Contract test with mocked Home Assistant entity classes and real SQLite data."""
import importlib.util
import sys
import types
import tempfile
import unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
from unittest.mock import patch
from enum import IntFlag,Enum
from dataclasses import dataclass

ROOT=Path(__file__).parents[1]/"custom_components/essensplanung"
class FakeEntity:
    async def async_update_ha_state(self,force_refresh=False):
        await self.async_update()
class Feature(IntFlag):
    CREATE_TODO_ITEM=1
    UPDATE_TODO_ITEM=2
class Status(Enum):
    NEEDS_ACTION="needs_action"
    COMPLETED="completed"
@dataclass
class Item:
    uid:str|None=None
    summary:str|None=None
    status:Status|None=None
@dataclass
class Event:
    start:datetime
    end:datetime
    summary:str
    description:str=""
class NativeTests(unittest.IsolatedAsyncioTestCase):
    async def test_native_entities_and_todo_sync(self):
        fixed=datetime(2027,1,4,10,tzinfo=timezone.utc)
        mods={
            "homeassistant":types.ModuleType("homeassistant"),
            "homeassistant.components":types.ModuleType("homeassistant.components"),
            "homeassistant.util":types.SimpleNamespace(dt=types.SimpleNamespace(now=lambda:fixed,as_local=lambda d:d)),
            "homeassistant.components.sensor":types.SimpleNamespace(SensorEntity=FakeEntity),
            "homeassistant.components.binary_sensor":types.SimpleNamespace(BinarySensorEntity=FakeEntity),
            "homeassistant.components.calendar":types.SimpleNamespace(CalendarEntity=FakeEntity,CalendarEvent=Event),
            "homeassistant.components.todo":types.SimpleNamespace(TodoListEntity=FakeEntity,TodoItem=Item,TodoItemStatus=Status,TodoListEntityFeature=Feature),
            "homeassistant.exceptions":types.SimpleNamespace(HomeAssistantError=ValueError),
        }
        pkg=types.ModuleType("native_test")
        pkg.__path__=[str(ROOT)]
        mods["native_test"]=pkg
        def load(name):
            spec=importlib.util.spec_from_file_location("native_test."+name,ROOT/(name+".py"))
            module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module);return module
        with patch.dict(sys.modules,mods):
            store=load("store")
            load("native")
            sensor,bs,calendar,todo=[load(k) for k in ("sensor","binary_sensor","calendar","todo")]
            with tempfile.TemporaryDirectory() as tmp:
                db=store.MealStore(Path(tmp)/"test.db");db.initialize();db.today=lambda:fixed.date()
                week="2027-01-04"
                d=db.request("recipe",week,{"name":"Testgericht","categories":["lunch"],"ingredients":[{"name":"Tomate","amount":500,"unit":"g"}]})
                rid=next(r["id"] for r in d["recipes"] if r["name"]=="Testgericht")
                db.request("meal",week,{"day":week,"slot":"lunch","recipe_id":rid})
                db.request("day_note",week,{"day":week,"note":"Brot"})
                async def run(fn,*args):return fn(*args)
                hass=types.SimpleNamespace(data={"essensplanung":db},async_add_executor_job=run)
                entities=[]
                def add(items,update=False):entities.extend(items)
                await sensor.async_setup_entry(hass,{},add)
                await bs.async_setup_entry(hass,{},add)
                await calendar.async_setup_entry(hass,{},add)
                await todo.async_setup_entry(hass,{},add)
                self.assertEqual(len(entities),9)
                for ent in entities:
                    ent.hass=hass
                    await ent.async_update()
                lunch=next(x for x in entities if x.entity_id=="sensor.essensplanung_heute_mittagessen")
                self.assertEqual(lunch._attr_native_value,"Testgericht")
                prep=next(x for x in entities if x.entity_id.startswith("binary_sensor"))
                self.assertTrue(prep._attr_is_on)
                cal=next(x for x in entities if x.entity_id.startswith("calendar"))
                events=await cal.async_get_events(hass,fixed-timedelta(hours=2),fixed+timedelta(days=1))
                self.assertTrue(any("Testgericht" in ev.summary for ev in events))
                lst=next(x for x in entities if x.entity_id.startswith("todo"))
                self.assertEqual(len(lst._attr_todo_items),1)
                item=lst._attr_todo_items[0]
                await lst.async_update_todo_item(Item(uid=item.uid,summary=item.summary,status=Status.COMPLETED))
                res=db.request("get",week,{})
                self.assertEqual(res["shopping_grouped"][0]["status"],"done")
                await lst.async_create_todo_item(Item(summary="Spülmittel"))
                self.assertTrue(any(x.summary.startswith("Spülmittel") for x in lst._attr_todo_items))
                self.assertEqual(next(x for x in db.request("get",week,{})["shopping_grouped"] if x["name"]=="Spülmittel")["status"],"buy")
