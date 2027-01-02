"""Contract tests with mocked Home Assistant, real SQLite and bundled panel."""
import importlib.util
from pathlib import Path
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
import asyncio
import json
import base64
import sys
import tempfile
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).parents[1]
COMP = ROOT / "custom_components/essensplanung"

class FakeConfigFlow:
    def __init_subclass__(cls, **kw):
        super().__init_subclass__()
    async def async_set_unique_id(self, uid):
        self.unique_id = uid
    def _abort_if_unique_id_configured(self):
        pass
    def _async_current_entries(self):
        return self.hass.config_entries.async_entries("essensplanung")
    def async_show_form(self, **kw):
        return {"type": "form", **kw}
    def async_create_entry(self, **kw):
        return {"type": "create_entry", **kw}
    def async_abort(self, **kw):
        return {"type": "abort", **kw}

@dataclass
class StaticPathConfig:
    url_path: str
    path: str
    cache_headers: bool

class ConfigEntryError(Exception):
    pass

class ConfigEntryNotReady(Exception):
    pass

class TestPanelSetup(unittest.IsolatedAsyncioTestCase):
    def load_integration(self):
        vol = types.ModuleType("voluptuous")
        for name in ("Schema", "Any", "In"):
            setattr(vol, name, lambda *args, **kwargs: args)
        vol.Optional = vol.Required = lambda value, **kw: value
        vol.ALLOW_EXTRA = object()
        panel_custom = types.SimpleNamespace(async_register_panel=AsyncMock())
        frontend = types.SimpleNamespace(async_remove_panel=Mock())
        ws = types.SimpleNamespace(
            websocket_command=lambda schema: lambda fn: fn,
            async_response=lambda fn: fn,
            async_register_command=Mock())
        components = types.ModuleType("homeassistant.components")
        components.panel_custom = panel_custom
        components.websocket_api = ws
        components.frontend = frontend
        helpers = types.ModuleType("homeassistant.helpers")
        helpers.config_validation = types.SimpleNamespace(string=str)
        event = types.SimpleNamespace(async_track_time_interval=Mock(side_effect=lambda *args: Mock()))
        helpers.event = event
        util = types.ModuleType("homeassistant.util")
        util.dt = types.SimpleNamespace(as_local=lambda value:value, now=lambda:datetime(2027,1,4,10,tzinfo=timezone.utc))
        config_entries = types.SimpleNamespace(SOURCE_IMPORT="import", ConfigFlow=FakeConfigFlow)
        exceptions = types.SimpleNamespace(ConfigEntryError=ConfigEntryError, ConfigEntryNotReady=ConfigEntryNotReady)
        ha = types.ModuleType("homeassistant")
        ha.config_entries = config_entries
        spec = importlib.util.spec_from_file_location("test_essensplanung_integration",COMP/"__init__.py",
                                                       submodule_search_locations=[str(COMP)])
        mod = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"voluptuous":vol,"homeassistant":ha,
                                     "homeassistant.components":components,"homeassistant.helpers":helpers,
                                     "homeassistant.helpers.event":event,"homeassistant.util":util,
                                     "homeassistant.components.http":types.SimpleNamespace(StaticPathConfig=StaticPathConfig),
                                     "homeassistant.exceptions":exceptions,"homeassistant.config_entries":config_entries,
                                     spec.name:mod}):
            spec.loader.exec_module(mod)
            flow_spec = importlib.util.spec_from_file_location(spec.name+".config_flow",COMP/"config_flow.py")
            flow = importlib.util.module_from_spec(flow_spec)
            flow_spec.loader.exec_module(flow)
        return mod, flow.EssensplanungConfigFlow, panel_custom, ws

    async def host(self, path, entries=()):
        async def run(fn,*args):
            return fn(*args)
        async def update(entry, **kwargs):
            entry.data = kwargs["data"]
        # Real tasks mimic post-core-setup import scheduling.
        hass = types.SimpleNamespace(
            config=types.SimpleNamespace(path=lambda *parts: str(path.joinpath(*parts))),
            data={},async_add_executor_job=run,created_tasks=[],
            http=types.SimpleNamespace(async_register_static_paths=AsyncMock()),
            config_entries=types.SimpleNamespace(async_entries=Mock(return_value=list(entries)),
                flow=types.SimpleNamespace(async_init=AsyncMock()),
                async_forward_entry_setups=AsyncMock(),async_unload_platforms=AsyncMock(return_value=True),
                async_update_entry=Mock(side_effect=lambda entry, **kw: setattr(entry,"data",kw["data"]))))
        def schedule(coro):
            task=asyncio.create_task(coro)
            hass.created_tasks.append(task)
            return task
        hass.async_create_task=schedule
        return hass

    @staticmethod
    def entry(data):
        return types.SimpleNamespace(data=data,async_on_unload=Mock())

    async def test_ui_setup_registers_bundled_panel_and_native_platforms(self):
        mod, Flow, panel_custom, ws = self.load_integration()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            hass = await self.host(path)
            flow = Flow()
            flow.hass = hass
            self.assertEqual((await flow.async_step_user())["step_id"],"user")
            result = await flow.async_step_user({"people":"Robin, Kim, Alex","seed_demo":False})
            self.assertEqual(result["data"]["initial_people"],["Robin","Kim","Alex"])
            entry = self.entry(result["data"])
            self.assertTrue(await mod.async_setup(hass,{}))
            self.assertFalse((path/mod.DATABASE_FILE).exists())
            hass.http.async_register_static_paths.assert_awaited_once_with([
                StaticPathConfig("/essensplanung_static/essensplanung-panel.js",str(mod.BUNDLED_FRONTEND),False)])
            self.assertTrue(await mod.async_setup_entry(hass,entry))
            panel_custom.async_register_panel.assert_awaited_once_with(
                hass,webcomponent_name="essensplanung-panel",frontend_url_path="essensplanung",
                sidebar_title="Essensplanung",sidebar_icon="mdi:silverware-fork-knife",
                module_url="/essensplanung_static/essensplanung-panel.js?v=1.2.4",
                require_admin=False,embed_iframe=False,config={})
            ws.async_register_command.assert_called_once_with(hass,mod.ws_request)
            hass.config_entries.async_forward_entry_setups.assert_awaited_once_with(entry,mod.PLATFORMS)
            self.assertEqual([x.args[2] for x in mod.async_track_time_interval.call_args_list],[timedelta(minutes=1),timedelta(seconds=10)])
            self.assertEqual(entry.async_on_unload.call_count,2)
            store=hass.data[mod.DOMAIN]
            self.assertTrue(store.gui_initialized())
            with store.connect() as db:
                self.assertEqual([p["name"] for p in store.people(db)],["Robin","Kim","Alex"])
                self.assertEqual(db.execute("SELECT COUNT(*) FROM recipe").fetchone()[0],0)
            self.assertEqual(entry.data,{"reuse_database":True})
            hass.data[mod.DOMAIN+"_native"]=object()
            self.assertTrue(await mod.async_unload_entry(hass,entry))
            mod.frontend.async_remove_panel.assert_called_once_with(hass,"essensplanung")
            self.assertNotIn(mod.DOMAIN,hass.data)
            self.assertNotIn(mod.DOMAIN+"_native",hass.data)
            self.assertTrue(await mod.async_setup_entry(hass,entry))
            self.assertEqual(panel_custom.async_register_panel.await_count,2)
            self.assertEqual(ws.async_register_command.call_count,1)
            self.assertEqual(hass.http.async_register_static_paths.await_count,1)

    async def test_large_recipe_import_via_authenticated_websocket_chunks(self):
        mod, _, _, _ = self.load_integration()
        with tempfile.TemporaryDirectory() as temp:
            hass = await self.host(Path(temp))
            entry = self.entry({"seed_demo":False,"initial_people":["Robin","Kim"]})
            await mod.async_setup_entry(hass,entry)
            store=hass.data[mod.DOMAIN]
            conn=types.SimpleNamespace(user=types.SimpleNamespace(id="owner"),send_result=Mock(),send_error=Mock())
            other=types.SimpleNamespace(user=types.SimpleNamespace(id="other"),send_result=Mock(),send_error=Mock())
            async def call(action,data,connection=conn):
                connection.send_result.reset_mock();connection.send_error.reset_mock()
                await mod.ws_request(hass,connection,{"id":1,"week":"2026-12-28","action":action,"data":data})
                if connection.send_error.called:return {"error":connection.send_error.call_args.args[2]}
                return connection.send_result.call_args.args[1]
            photo="data:image/jpeg;base64,"+base64.b64encode(b"\xff\xd8\xff"+b"x"*24000).decode()
            recipes=[{"name":f"Demo {i}","categories":["dinner"],"ingredients":[],"photo":photo} for i in range(173)]
            body=json.dumps({"recipes":recipes,"replace":False},ensure_ascii=False,separators=(",",":"))
            size=len(body.encode())
            self.assertGreater(size,4*1024*1024)
            self.assertLess(size,8*1024*1024)
            token=(await call("import_begin",{"bytes":size}))["token"]
            fragments=[body[i:i+256*1024] for i in range(0,len(body),256*1024)]
            self.assertIn("error",await call("import_commit",{"token":token}))
            self.assertIn("error",await call("import_chunk",{"token":token,"index":0,"fragment":fragments[0]},other))
            self.assertIn("error",await call("import_chunk",{"token":token,"index":1,"fragment":fragments[0]}))
            self.assertEqual(len(store.request("get","2026-12-28",{})["recipes"]),0)
            for i,fragment in enumerate(fragments):
                ack=await call("import_chunk",{"token":token,"index":i,"fragment":fragment})
                self.assertEqual(ack["next"],i+1)
            self.assertEqual(len(store.request("get","2026-12-28",{})["recipes"]),0)
            result=await call("import_commit",{"token":token})
            self.assertEqual(len(result["recipes"]),173)
            self.assertEqual(sum(r["has_photo"] for r in result["recipes"]),173)
            self.assertIn("173 Rezept(e) importiert",result["notice"])
            self.assertIn("error",await call("import_commit",{"token":token}))
            broken=json.dumps({"recipes":[{"name":"Rollback","categories":["lunch"]},{"name":"Ungültiges Rezept","categories":[]}]})
            token=(await call("import_begin",{"bytes":len(broken.encode())}))["token"]
            await call("import_chunk",{"token":token,"index":0,"fragment":broken})
            result=await call("import_commit",{"token":token})
            self.assertIn("Ungültiges Rezept",result["error"])
            self.assertEqual(len(store.request("get","2026-12-28",{})["recipes"]),173)
            token=(await call("import_begin",{"bytes":100}))["token"]
            await call("import_cancel",{"token":token})
            self.assertIn("error",await call("import_chunk",{"token":token,"index":0,"fragment":"x"}))
            await mod.async_unload_entry(hass,entry)
            self.assertNotIn(mod.DOMAIN+"_import_transfers",hass.data)

    async def test_yaml_migration_preserves_existing_database_and_never_reimports(self):
        mod, Flow, panel, ws = self.load_integration()
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            old=mod.MealStore(path/mod.DATABASE_FILE)
            old.initialize()
            week="2026-12-28"
            old.request("settings",week,{"person_a":"Robin","person_b":"Kim"})
            old.request("recipe",week,{"name":"Roggenbrot","categories":["breakfast"],"ingredients":[{"name":"Mehl","amount":450,"unit":"g"}]})
            before=old.request("get",week,{})
            with old.connect() as db:
                tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name!='meta'")]
                contents={table:[tuple(row) for row in db.execute(f'SELECT * FROM "{table}"')] for table in tables}
            hass=await self.host(path)
            self.assertTrue(await mod.async_setup(hass,{mod.DOMAIN:None}))
            await asyncio.gather(*hass.created_tasks)
            hass.config_entries.flow.async_init.assert_awaited_once_with(mod.DOMAIN,context={"source":"import"},data={})
            flow=Flow(); flow.hass=hass
            result=await flow.async_step_import({})
            self.assertEqual(result["data"],{"reuse_database":True})
            entry=self.entry(result["data"])
            self.assertTrue(await mod.async_setup_entry(hass,entry))
            new=hass.data[mod.DOMAIN]
            new.today=old.today
            with new.connect() as db:
                self.assertEqual(contents,{table:[tuple(row) for row in db.execute(f'SELECT * FROM "{table}"')] for table in tables})
            self.assertEqual(new.request("get",week,{})["recipes"],before["recipes"])
            # New HA starts with the existing config entry, even with YAML still present.
            reboot=await self.host(path,[entry])
            self.assertTrue(await mod.async_setup(reboot,{mod.DOMAIN:{}}))
            self.assertEqual(reboot.created_tasks,[])
            # Removal in the UI is intentional; the stale YAML must not resurrect it.
            await mod.async_unload_entry(hass,entry)
            reboot=await self.host(path)
            self.assertTrue(await mod.async_setup(reboot,{mod.DOMAIN:{}}))
            self.assertEqual(reboot.created_tasks,[])
            flow=Flow(); flow.hass=reboot
            self.assertEqual((await flow.async_step_user())["step_id"],"existing")
            self.assertEqual((await flow.async_step_existing({}))["data"],{"reuse_database":True})

    async def test_config_flow_validation_and_single_household(self):
        mod, Flow, _, _=self.load_integration()
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            flow=Flow()
            flow.hass=await self.host(path)
            for value,error in [("","invalid_people"),("A,","invalid_people"),("A,a","duplicate_people"),
                                (",".join(str(i) for i in range(21)),"invalid_people")]:
                result=await flow.async_step_user({"people":value,"seed_demo":False})
                self.assertEqual(result["errors"]["people"],error)
            result=await flow.async_step_user({"people":"Robin","seed_demo":True})
            hass=flow.hass
            entry=self.entry(result["data"])
            self.assertTrue(await mod.async_setup(hass,{}))
            self.assertTrue(await mod.async_setup_entry(hass,entry))
            store=hass.data[mod.DOMAIN]
            with store.connect() as db:
                self.assertEqual([p["name"] for p in store.people(db)],["Robin"])
                self.assertGreater(db.execute("SELECT COUNT(*) FROM recipe").fetchone()[0],0)
            self.assertEqual(len(store.request("get","2026-12-28",{})["settings"]["people"]),1)
            hass.config_entries.async_entries.return_value=[entry]
            self.assertEqual((await flow.async_step_user())["reason"],"already_configured")
            self.assertEqual((await flow.async_step_import({}))["reason"],"already_configured")
            with self.assertRaises(ConfigEntryError):
                await mod.async_setup_entry(hass,self.entry({}))

    async def test_missing_existing_database_does_not_create_empty_replacement(self):
        mod, _, panel, _=self.load_integration()
        with tempfile.TemporaryDirectory() as temp:
            hass=await self.host(Path(temp))
            with self.assertRaises(ConfigEntryNotReady):
                await mod.async_setup_entry(hass,self.entry({"reuse_database":True}))
            self.assertFalse((Path(temp)/mod.DATABASE_FILE).exists())
            panel.async_register_panel.assert_not_awaited()

    async def test_missing_frontend_is_reported(self):
        mod, _, panel_custom, ws = self.load_integration()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            hass=await self.host(path)
            with patch.object(mod,"BUNDLED_FRONTEND",path/"missing.js"):
                with self.assertLogs(mod._LOGGER,level="ERROR") as log:
                    self.assertFalse(await mod.async_setup(hass,{}))
            self.assertIn("Frontend fehlt",log.output[0])
            panel_custom.async_register_panel.assert_not_awaited()
            ws.async_register_command.assert_not_called()

    async def test_mobile_notification_service_and_interval(self):
        mod, _, _, _ = self.load_integration()
        hass = types.SimpleNamespace(services=types.SimpleNamespace(
            has_service=Mock(return_value=True),async_call=AsyncMock()))
        await mod.send_mobile(hass,"mobile_app_test","Brot backen","Essensplanung")
        hass.services.async_call.assert_awaited_once_with(
            "notify","mobile_app_test",{"title":"Essensplanung","message":"Brot backen",
                "data":{"url":"/essensplanung","clickAction":"/essensplanung"}},blocking=True)
        with self.assertRaises(ValueError):
            await mod.send_mobile(hass,"notify_all","Test","Essensplanung")
        hass.services.has_service.return_value=False
        with self.assertRaises(ValueError):
            await mod.send_mobile(hass,"mobile_app_missing","Test","Essensplanung")
        self.assertEqual(hass.services.async_call.await_count,1)
