"""New 0.9 workflows: real v4 migration, meals, leftovers, inventory, and imports."""
import importlib.util
import sqlite3
import tempfile
import unittest
from datetime import datetime,date,timedelta,timezone
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
storemod=load("meal09_store",ROOT/"custom_components/essensplanung/store.py")
urlmod=load("meal09_url",ROOT/"custom_components/essensplanung/url_import.py")

class Test09(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"test.db"
        self.store=storemod.MealStore(self.path)
        self.store.initialize()
        self.store.today=lambda:date(2027,1,4)
        self.week="2027-01-04"
    def tearDown(self):
        self.temp.cleanup()
    def call(self,action="get",data=None,week=None):
        return self.store.request(action,week or self.week,data or {})
    def recipe(self,name="Suppe",ingredients=None,servings=2,**extra):
        data={"name":name,"categories":["lunch","dinner"],"servings":servings,"ingredients":ingredients or [{"name":"Karotte","amount":200,"unit":"g"}],**extra}
        res=self.call("recipe",data)
        return next(r for r in res["recipes"] if r["name"]==name)
    def meal(self,day,slot,rid=None,week=None,**extra):
        return self.call("meal",{"day":day,"slot":slot,"recipe_id":rid,**extra},week)
    def item(self,res,key):
        return next(x for x in res["shopping_grouped"] if x["key"]==key)
    def test_real_v4_to_v5(self):
        other=Path(self.temp.name)/"old.db"
        with sqlite3.connect(other) as db:
            db.executescript((ROOT/"tests/fixtures/schema4.sql").read_text())
        old=storemod.MealStore(other);old.initialize()
        res=old.request("get",self.week,{})
        r=next(r for r in res["recipes"] if r["name"]=="Migration Test")
        self.assertEqual(len(res["settings"]["people"]),3)
        self.assertEqual(res["days"][0]["attendance"]["lunch"]["b"],False)
        self.assertEqual(res["days"][0]["meals"]["lunch"]["recipe_id"],r["id"])
        self.assertEqual(res["days"][0]["reminder"]["recipients"],["a"])
        self.assertEqual(self.item(res,"mehl")["status"],"done")
        self.assertEqual(r["season_mode"],"only")
        self.assertTrue(r["has_photo"])
        self.assertEqual(old.diagnostics()["schema"],"8")
        old.initialize()
        self.assertFalse(old.request("get",self.week,{})["days"][0]["attendance"]["lunch"]["b"])
    def test_packed_independent_of_presence(self):
        r=self.recipe()
        self.call("attendance",{"day":self.week,"slot":"lunch","person":"b","home":False})
        res=self.meal(self.week,"lunch",r["id"])
        self.assertEqual(res["days"][0]["meals"]["lunch"]["demand"],1)
        res=self.meal(self.week,"lunch",r["id"],participation={"b":True})
        self.assertEqual(res["days"][0]["meals"]["lunch"]["demand"],2)
        self.assertFalse(res["days"][0]["attendance"]["lunch"]["b"])
        self.assertEqual(self.item(res,"karotte")["quantities"],[{"unit":"g","amount":200.0}])
        people=res["settings"]["people"]
        people[1]["packed_slots"]=["lunch"]
        self.call("settings",{"people":people})
        self.call("attendance",{"day":self.week,"slot":"lunch","person":"a","home":False})
        res=self.meal(self.week,"lunch",r["id"],participation={})
        self.assertEqual(res["days"][0]["meals"]["lunch"]["demand"],1)
        self.assertFalse(any(res["days"][0]["attendance"]["lunch"].values()))
    def test_leftovers_and_cross_week_no_double_purchase(self):
        r=self.recipe()
        self.meal("2027-01-10","dinner",r["id"],cook_portions=4)
        self.meal("2027-01-11","lunch",None,week="2027-01-11",source_day="2027-01-10",source_slot="dinner")
        source=self.call()
        self.assertEqual(source["days"][6]["meals"]["dinner"]["cook_total"],4)
        self.assertEqual(self.item(source,"karotte")["quantities"],[{"amount":400.0,"unit":"g"}])
        dest=self.call(week="2027-01-11")
        self.assertEqual(dest["days"][0]["meals"]["lunch"]["recipe_ids"],[r["id"]])
        self.assertEqual(dest["shopping_grouped"],[])
        with self.assertRaises(ValueError):
            self.meal("2027-01-10","dinner",None)
        with self.assertRaises(ValueError):
            self.call("delete_recipe",{"id":r["id"],"force":True})
        self.meal("2027-01-12","lunch",None,week="2027-01-11",source_day="2027-01-10",source_slot="dinner")
        self.assertEqual(self.call()["days"][6]["meals"]["dinner"]["cook_total"],6)
        self.assertEqual(self.call(week="2027-01-11")["shopping_grouped"],[])
        self.meal("2027-01-11","lunch",r["id"],week="2027-01-11")
        self.assertTrue(self.call(week="2027-01-11")["shopping_grouped"])
    def test_manual_alias_provenance_inventory(self):
        r=self.recipe(ingredients=[{"name":"Weizenmehl","amount":1000,"unit":"g"}])
        self.meal(self.week,"lunch",r["id"])
        res=self.call("shopping_product",{"key":"weizenmehl","category":"Mehl, Reis & Nudeln","stock":False,"shop":"Mühle","display_name":"Weizenmehl","aliases":["Weizen-Mehl"]})
        res=self.call("shopping_manual",{"name":"Weizen-Mehl","quantity":0.5,"unit":"kg"})
        item=self.item(res,"weizenmehl")
        self.assertEqual(item["quantities"],[{"amount":1.5,"unit":"kg"}])
        self.assertEqual(item["shop"],"Mühle")
        self.assertEqual(len(item["sources"]),2)
        mid=item["manual_ids"][0]
        self.call("shopping_item",{"key":"weizenmehl","status":"default"})
        res=self.call("pantry",{"name":"Weizenmehl","quantity":0.8,"unit":"kg","minimum":0.2,"status":"unknown"})
        item=self.item(res,"weizenmehl")
        self.assertEqual(item["buy_quantities"],[{"amount":900.0,"unit":"g"}])
        res=self.call("shopping_manual",{"id":mid,"name":"Weizen-Mehl","quantity":0.2,"unit":"kg"})
        self.assertEqual(self.item(res,"weizenmehl")["quantities"],[{"amount":1.2,"unit":"kg"}])
        res=self.call("shopping_manual",{"id":mid,"delete":True})
        self.assertEqual(self.item(res,"weizenmehl")["quantities"],[{"amount":1,"unit":"kg"}])
        res=self.call("pantry",{"name":"Reis","quantity":0,"unit":"kg","minimum":1,"status":"empty"})
        self.assertEqual(self.item(res,"reis")["buy_quantities"],[{"amount":1,"unit":"kg"}])
    def test_recipe_details_rating_duplicate_export(self):
        d={"prep_minutes":12,"cook_minutes":30,"rest_minutes":0,"tags":["schnell"],"tools":["Backofen"],"cookbooks":["Alltag"],"meal_type":"cook","breakfast_rule":"auto"}
        r=self.recipe(details=d)
        res=self.call("recipe_rating",{"id":r["id"],"person":"a","rating":5})
        self.assertEqual(next(x for x in res["recipes"] if x["id"]==r["id"])["ratings"],{"a":5})
        res=self.call("duplicate_recipe",{"id":r["id"],"name":"Variante"})
        variant=next(r for r in res["recipes"] if r["name"]=="Variante")
        self.assertEqual(variant["details"],d)
        self.assertEqual(variant["ratings"],{})
        exported=self.call("export_recipes",{"ids":[r["id"]]})["recipes"][0]
        self.assertEqual(exported["details"],d)
    def test_templates_and_recurring(self):
        r=self.recipe()
        self.meal(self.week,"lunch",r["id"],cook_portions=4)
        self.meal("2027-01-05","lunch",None,source_day=self.week,source_slot="lunch")
        res=self.call("template",{"operation":"save","name":"Arbeitswoche"})
        tid=res["templates"][0]["id"]
        result=self.call("template",{"operation":"apply","id":tid},week="2027-01-11")
        self.assertEqual(result["days"][1]["meals"]["lunch"]["source_day"],"2027-01-11")
        res=self.call("recurring",{"operation":"save","weekday":6,"slot":"dinner","recipe_id":r["id"],"interval_weeks":1,"auto":True,"start_day":self.week})
        self.assertEqual(res["days"][6]["meals"]["dinner"]["recipe_id"],r["id"])
        self.assertTrue(res["days"][6]["meals"]["dinner"]["locked"])
        self.meal("2027-01-10","dinner",None)
        self.assertIsNone(self.call()["days"][6]["meals"]["dinner"]["recipe_id"])
        self.assertEqual(self.call(week="2027-01-18")["days"][6]["meals"]["dinner"]["recipe_id"],r["id"])
    def test_smart_profile_and_season(self):
        fast=self.recipe("Schnell",details={"prep_minutes":10})
        slow=self.recipe("Langsam",details={"prep_minutes":100})
        self.recipe("Butternut-Kürbis",details={"prep_minutes":5})
        weights={}
        def choose(candidates,weights=None,k=1):
            # Capture only the specifically generated slot.
            globals()
            for r,w in zip(candidates,weights): captured[r["name"]]=w
            return [max(zip(candidates,weights),key=lambda x:x[1])[0]]
        captured={}
        with patch.object(storemod.random,"choices",side_effect=choose):
            self.call("generate",{"target":{"day":"2027-07-05","slot":"lunch"},"profile":"quick"},week="2027-07-05")
        self.assertGreater(captured["Schnell"],captured["Langsam"])
        self.assertNotIn("Butternut-Kürbis",captured)
    def test_timer_persist_and_notify(self):
        people=self.call()["settings"]["people"]
        people[0]["notify"]="mobile_app_a"
        self.call("settings",{"people":people})
        res=self.call("kitchen_timer",{"operation":"start","name":"Brot","minutes":1,"recipients":["a"]})
        t=res["timers"][0]
        now=datetime.fromtimestamp(t["due"]+1,timezone.utc)
        self.assertEqual(self.store.collect_due_timers(now-timedelta(seconds=2)),[])
        tasks=self.store.collect_due_timers(now)
        self.assertEqual(len(tasks),1)
        self.assertEqual(tasks[0]["service"],"mobile_app_a")
        self.assertEqual(self.store.collect_due_timers(now+timedelta(seconds=30)),[])
        self.store.mark_timer_sent(t["id"],"a")
        self.store.initialize()
        self.assertEqual(self.store.collect_due_timers(now+timedelta(minutes=2)),[])
        self.assertEqual(self.call()["timers"][0]["state"],"finished")
    def test_url_fixture_and_public_address(self):
        doc="""<html><script type="application/ld+json">{"@graph":[{"@type":"Recipe","name":"Testbrot","recipeYield":"4","prepTime":"PT20M","cookTime":"PT1H","recipeIngredient":["1 1/2 kg Mehl","2 EL Öl","Salz"],"recipeInstructions":[{"@type":"HowToStep","text":"Mischen."},{"text":"Backen."}]}]}</script></html>"""
        r=urlmod.parse_recipe(doc,"https://example.com/recipe")
        self.assertEqual(r["servings"],4)
        self.assertEqual(r["ingredients"][0],{"name":"Mehl","amount":1.5,"unit":"kg"})
        self.assertEqual(r["details"]["cook_minutes"],60)
        self.assertIn("Backen.",r["instructions"])
        with patch.object(urlmod.socket,"getaddrinfo",return_value=[(2,1,6,"",("127.0.0.1",443))]):
            with self.assertRaises(ValueError):urlmod.public_address("localhost")
        for u in ["http://example.com","https://user@example.com","https://example.com:8443"]:
            with self.assertRaises(ValueError):urlmod.fetch_html(u)
        with self.assertRaises(ValueError):urlmod.parse_recipe("<p>Kein Rezept</p>")
