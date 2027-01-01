"""Cumulative 1.2 features, bookings and additive migration."""
import importlib.util
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location("store120",ROOT/"custom_components/essensplanung/store.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)

class Upgrade120(unittest.TestCase):
    week="2027-01-04"
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"test.db"
        self.store=mod.MealStore(self.path)
        self.store.today=lambda:date(2027,1,6)
        self.store.initialize(seed_demo=False,initial_people=["Alex","Sam"])
    def tearDown(self):
        self.temp.cleanup()
    def call(self,a="get",d=None,w=None):
        return self.store.request(a,w or self.week,d or {})
    def recipe(self,name,kind="cook",cal=500,ingredients=None,**details):
        x=self.call("recipe",{"name":name,"categories":["lunch","dinner"],"servings":2,"calories":cal,
               "ingredients":ingredients or [{"name":name+"-Zutat","amount":200,"unit":"g"}],
               "details":{"meal_type":kind,**details}})
        return next(r for r in x["recipes"] if r["name"]==name)
    def meal(self,day,slot,r=None,w=None,**kw):
        return self.call("meal",{"day":day,"slot":slot,"recipe_id":r["id"] if r else None,**kw},w)
    def batch(self,r,quantity=4,**kw):
        x=self.call("prepared_batch",{"operation":"save","recipe_id":r["id"],"quantity":quantity,
                    "ready_on":self.week,"location":"freezer",**kw})
        return x["prepared_batches"][-1]
    def test_nutrition_partial_packed_and_override(self):
        r=self.recipe("Eintopf",protein=20,fiber=8)
        people=self.call()["settings"]["people"]
        people[1]["packed_slots"]=["lunch"]
        people[0]["nutrition"]={"target":2400,"margin":150,"show":True,"consider":True,"macros":True}
        self.call("settings",{"people":people,"planning":{"time_budgets":[30,None,None,None,None,None,None],"reuse_fresh":True}})
        self.call("attendance",{"day":self.week,"slot":"lunch","person":"b","home":False})
        x=self.meal(self.week,"lunch",r)
        for pid in ("a","b"):
            n=x["days"][0]["nutrition"][pid]
            self.assertEqual(n["calories"],{"value":500,"known":1,"expected":3})
            self.assertEqual(n["protein"]["value"],20)
            self.assertEqual(n["carbs"]["known"],0)
        x=self.meal(self.week,"lunch",r,portions=3)
        self.assertEqual(x["days"][0]["nutrition"]["a"]["calories"]["known"],0)
        self.store.initialize()
        x=self.call()
        self.assertEqual(x["settings"]["people"][0]["nutrition"]["target"],2400)
        self.assertTrue(x["settings"]["planning"]["reuse_fresh"])
        self.assertEqual(self.call("export_recipes",{"ids":[r["id"]]})["recipes"][0]["details"]["fiber"],8)
    def test_reserved_cross_week_booking_and_undo(self):
        r=self.recipe("Suppe")
        b=self.batch(r)
        self.meal(self.week,"lunch",None,prepared_id=b["id"])
        x=self.meal("2027-01-11","lunch",None,w="2027-01-11",prepared_id=b["id"])
        self.assertEqual(x["prepared_batches"][0]["available"],0)
        self.assertEqual(x["shopping_grouped"],[])
        with self.assertRaises(ValueError):
            self.meal("2027-01-12","lunch",None,w="2027-01-11",prepared_id=b["id"])
        x=self.call("prepared_batch",{"operation":"consume","id":b["id"],"day":self.week,"slot":"lunch"})
        self.assertEqual(x["prepared_batches"][0]["quantity"],2)
        self.assertEqual(x["prepared_batches"][0]["available"],0)
        self.assertTrue(x["days"][0]["meals"]["lunch"]["prepared_used"])
        self.assertEqual(x["shopping_grouped"],[])
        with self.assertRaises(ValueError):
            self.call("prepared_batch",{"operation":"consume","id":b["id"],"day":self.week,"slot":"lunch"})
        with self.assertRaises(ValueError):
            self.meal(self.week,"lunch",None)
        x=self.call("prepared_batch",{"operation":"undo","id":b["id"],"day":self.week,"slot":"lunch"})
        self.assertEqual(x["prepared_batches"][0]["quantity"],4)
        self.meal(self.week,"lunch",None)
        self.assertEqual(self.call()["prepared_batches"][0]["available"],2)
    def test_note_and_companion_auto_no_duplicate_purchase(self):
        bread=self.recipe("Vollkornbrot","prep",120,portable_leftovers=True)
        main=self.recipe("Aufstrich","to_go",180,prepared_side=bread["name"])
        self.call("day_note",{"day":self.week,"recipes":[{"recipe_id":bread["id"],"shopping":True,"portions":4}]})
        b=self.batch(bread,origin_day=self.week,planned=True)
        result=self.call("generate",{"target":{"day":"2027-01-05","slot":"lunch"},"use_prepared":True})
        row=result["days"][1]["meals"]["lunch"]
        self.assertEqual(row["recipe_ids"],[main["id"],bread["id"]])
        self.assertEqual(row["prepared_id"],b["id"])
        self.assertEqual(row["prepared_covered"],2)
        qty={i["name"]:i["amount"] for i in result["shopping"]}
        self.assertEqual(qty["Vollkornbrot-Zutat"],400)
        self.assertEqual(qty["Aufstrich-Zutat"],200)
        with self.assertRaises(ValueError):
            self.call("day_note",{"day":self.week,"recipes":[]})
        with self.assertRaises(ValueError):
            self.call("prepared_batch",{"operation":"consume","id":b["id"],"day":"2027-01-05","slot":"lunch"})
        self.call("prepared_batch",{"operation":"save",**b,"planned":False})
        self.call("prepared_batch",{"operation":"consume","id":b["id"],"day":"2027-01-05","slot":"lunch"})
        self.assertEqual(self.call()["prepared_batches"][0]["quantity"],2)
    def test_reserved_changed_attendance_is_visible(self):
        r=self.recipe("Suppe")
        b=self.batch(r,2)
        self.meal(self.week,"lunch",None,prepared_id=b["id"])
        people=self.call()["settings"]["people"]
        people.append({"name":"Dritte Person","active":True})
        self.call("settings",{"people":people})
        x=self.call()
        row=x["days"][0]["meals"]["lunch"]
        self.assertTrue(row["prepared_shortfall"])
        self.assertEqual(row["prepared_covered"],2)
        self.assertEqual(next(i for i in x["shopping"] if i["name"]=="Suppe-Zutat")["amount"],100)
        booked=self.call("prepared_batch",{"operation":"consume","id":b["id"],"day":self.week,"slot":"lunch"})
        self.assertEqual(booked["prepared_batches"][0]["quantity"],0)
        self.assertEqual(booked["days"][0]["meals"]["lunch"]["prepared_covered"],2)
    def test_auto_batch_links_next_day_no_extra_cooking(self):
        cook=self.recipe("Eintopf",portable_leftovers=True)
        quick=self.recipe("Brotzeit","to_go")
        x=self.call("generate",{"auto_batch":True})
        self.assertEqual(x["days"][0]["meals"]["dinner"]["recipe_id"],cook["id"])
        self.assertEqual(x["days"][1]["meals"]["lunch"]["source_day"],self.week)
        self.assertEqual(x["days"][0]["meals"]["dinner"]["cook_total"],4)
        self.assertEqual(x["days"][1]["meals"]["lunch"]["recipe_id"],cook["id"])
        self.assertEqual(x["days"][0]["meals"]["lunch"]["recipe_id"],quick["id"])
        self.assertIn("Restemahlzeit",x["notice"])
    def test_weight_preferences_participant_time_reuse_and_soft_nutrition(self):
        a=self.recipe("A",cal=650,ingredients=[{"name":"Paprika","unit":"Stk","amount":2}],prep_minutes=10)
        b=self.recipe("B",cal=650,ingredients=[{"name":"Brokkoli","unit":"Stk","amount":2}],prep_minutes=90)
        people=self.call()["settings"]["people"]
        people[0]["nutrition"]={"target":1950,"consider":True}
        self.call("settings",{"people":people,"planning":{"time_budgets":[30]*7,"reuse_fresh":True}})
        self.call("recipe_rating",{"id":a["id"],"person":"a","rating":5})
        self.call("recipe_rating",{"id":b["id"],"person":"a","rating":1})
        self.call("recipe_rating",{"id":b["id"],"person":"b","rating":5})
        self.call("attendance",{"day":self.week,"slot":"dinner","person":"b","home":False})
        self.call("day_note",{"day":self.week,"recipes":[{"recipe_id":a["id"],"shopping":True}]})
        captured={}
        def choose(items,weights,k):
            captured.update({r["id"]:w for r,w in zip(items,weights)})
            return [items[0]]
        with patch.object(mod.random,"choices",side_effect=choose):
            self.call("generate",{"target":{"day":self.week,"slot":"dinner"}})
        self.assertGreater(captured[a["id"]],captured[b["id"]])
        self.assertGreater(captured[b["id"]],0)
    def test_pantry_date_and_manual_consumption(self):
        r=self.recipe("Salat","quick",ingredients=[{"name":"Gurke","unit":"g","amount":200}])
        self.call("pantry",{"name":"Gurke","quantity":1000,"unit":"g","best_before":"2027-01-04"})
        x=self.meal("2027-01-05","lunch",r)
        item=x["shopping_grouped"][0]
        self.assertTrue(item["stock_date_check"])
        self.assertEqual(item["status"],"buy")
        x=self.call("pantry_consume",{"key":"gurke","quantity":250})
        self.assertEqual(x["pantry"][0]["quantity"],750)
    def test_v5_upgrade_keeps_data(self):
        r=self.recipe("Suppe")
        self.meal(self.week,"lunch",r)
        with self.store.connect(True) as db:
            db.execute("DROP INDEX meal_prepared")
            for key in ("prepared_id","prepared_portions","prepared_used"):
                db.execute("ALTER TABLE meal DROP COLUMN "+key)
            db.execute("DROP TABLE prepared_batch")
            db.execute("ALTER TABLE person DROP COLUMN nutrition")
            db.execute("UPDATE meta SET value='5' WHERE key='schema'")
        self.store.initialize()
        x=self.call()
        self.assertEqual(x["days"][0]["meals"]["lunch"]["recipe_id"],r["id"])
        self.assertEqual(self.store.diagnostics()["schema"],"8")
        self.assertFalse(x["settings"]["people"][0]["nutrition"])
        self.assertEqual(x["prepared_batches"],[])

    def test_rated_pool_single_person_any_rating_and_legacy_marks(self):
        rated=self.recipe("Rated warm")
        unrated=self.recipe("Only manual favorite")
        self.call("recipe",{**unrated,"favorite":True})
        quick=self.recipe("Rated quick","to_go")
        self.call("recipe_rating",{"id":rated["id"],"person":"a","rating":1})
        self.call("recipe_rating",{"id":quick["id"],"person":"b","rating":5})
        # Both rated recipes are eligible even when only the other person eats.
        self.call("attendance",{"day":self.week,"slot":"lunch","person":"b","home":False})
        x=self.call("generate",{"recipe_pool":"rated","fill_only":False})
        for d in x["days"]:
            self.assertEqual(d["meals"]["lunch"]["recipe_id"],quick["id"])
            self.assertEqual(d["meals"]["dinner"]["recipe_id"],rated["id"])
        self.assertIn("Nur Favoriten",x["notice"])
        self.call("recipe_rating",{"id":rated["id"],"person":"b","rating":4})
        self.call("recipe_rating",{"id":rated["id"],"person":"a","rating":0})
        x=self.call("generate",{"recipe_pool":"rated","fill_only":False})
        self.assertEqual(x["days"][0]["meals"]["dinner"]["recipe_id"],rated["id"])
        self.call("recipe_rating",{"id":rated["id"],"person":"b","rating":0})
        x=self.call("generate",{"recipe_pool":"rated","fill_only":False})
        self.assertTrue(all(d["meals"]["dinner"]["recipe_id"]!=rated["id"] for d in x["days"]))
        self.call("recipe_rating",{"id":quick["id"],"person":"b","rating":0})
        previous=self.call()
        with self.assertRaisesRegex(ValueError,"Keine bewerteten"):
            self.call("generate",{"recipe_pool":"rated","fill_only":False})
        self.assertEqual(previous,self.call())
        with self.assertRaisesRegex(ValueError,"Unbekannte Rezept-Auswahl"):
            self.call("generate",{"recipe_pool":"bogus"})
        # Default pool still includes the whole book.
        captured=[]
        def choose(items,weights,k):
            captured.extend(r["id"] for r in items)
            return [items[0]]
        with patch.object(mod.random,"choices",side_effect=choose):
            self.call("generate",{"fill_only":False,"target":{"day":self.week,"slot":"dinner"}})
        self.assertIn(unrated["id"],captured)

    def test_favorite_pool_never_falls_back_to_unrated_or_excluded(self):
        rated=self.recipe("Favorite","cook")
        quick=self.recipe("Unrated sandwich","to_go")
        prep=self.recipe("Rated bread","prep")
        archived=self.recipe("Rated archived","to_go")
        seasonal=self.recipe("Rated seasonal","to_go")
        self.call("archive",{"id":archived["id"],"archived":True})
        self.call("recipe",{**seasonal,"season_mode":"only","season_months":[7]})
        for r in (rated,prep,archived,seasonal):
            self.call("recipe_rating",{"id":r["id"],"person":"a","rating":3})
        self.meal(self.week,"lunch",quick,locked=True)
        x=self.call("generate",{"recipe_pool":"rated","fill_only":False})
        self.assertEqual(x["days"][0]["meals"]["lunch"]["recipe_id"],quick["id"])
        self.assertEqual(x["days"][0]["meals"]["dinner"]["recipe_id"],rated["id"])
        self.assertTrue(all(d["meals"]["lunch"]["recipe_id"] is None for d in x["days"][1:]))
        self.assertIn("Favoritenfilter",x["notice"])

    def test_rated_pool_applies_to_stock_and_leftovers(self):
        favorite=self.recipe("Favorite snack","to_go")
        stock=self.recipe("Unrated prepared","to_go")
        leftover=self.recipe("Unrated cooked",portable_leftovers=True)
        self.call("recipe_rating",{"id":favorite["id"],"person":"a","rating":1})
        self.batch(stock)
        self.meal(self.week,"dinner",leftover,cook_portions=4)
        x=self.call("generate",{"recipe_pool":"rated","use_prepared":True,"use_leftovers":True,"target":{"day":"2027-01-05","slot":"lunch"}})
        row=x["days"][1]["meals"]["lunch"]
        self.assertEqual(row["recipe_id"],favorite["id"])
        self.assertIsNone(row["prepared_id"])
        self.assertIsNone(row["source_day"])
        self.call("recipe_rating",{"id":stock["id"],"person":"b","rating":2})
        x=self.call("generate",{"recipe_pool":"rated","use_prepared":True,"target":{"day":"2027-01-06","slot":"lunch"}})
        self.assertEqual(x["days"][2]["meals"]["lunch"]["recipe_id"],stock["id"])

    def test_added_date_all_creation_paths_and_preserved_on_update(self):
        r=self.recipe("New recipe")
        self.assertIsNotNone(r["created_at"])
        self.assertIsNotNone(mod.datetime.fromisoformat(r["created_at"]).tzinfo)
        # Explicit imported fields cannot forge the local creation date.
        self.call("import_recipes",{"recipes":[{"name":"Import","categories":["dinner"],"created_at":"2000-01-01"}]})
        imported=next(r for r in self.call()["recipes"] if r["name"]=="Import")
        self.assertNotEqual(imported["created_at"],"2000-01-01")
        self.call("import_recipes",{"replace":True,"recipes":[{"name":"Import","categories":["lunch"]}]})
        self.assertEqual(next(r for r in self.call()["recipes"] if r["name"]=="Import")["created_at"],imported["created_at"])
        self.call("duplicate_recipe",{"id":r["id"],"name":"Copy"})
        self.call("meal",{"day":self.week,"slot":"lunch","new_name":"From plan"})
        self.assertTrue(all(r["created_at"] for r in self.call()["recipes"]))
        self.assertNotIn("created_at",self.call("export_recipes",{"ids":[r["id"]]})["recipes"][0])

    def test_schema6_migration_keeps_unknown_dates_unknown(self):
        r=self.recipe("Old recipe")
        self.call("recipe_rating",{"id":r["id"],"person":"b","rating":4})
        self.meal(self.week,"dinner",r)
        with self.store.connect(True) as db:
            db.execute("ALTER TABLE recipe DROP COLUMN created_at")
            db.execute("UPDATE meta SET value='6' WHERE key='schema'")
        self.store.initialize()
        self.store.initialize()
        x=self.call()
        self.assertEqual(self.store.diagnostics()["schema"],"8")
        old=x["recipes"][0]
        self.assertIsNone(old["created_at"])
        self.assertEqual(old["ratings"],{"b":4})
        self.assertEqual(x["days"][0]["meals"]["dinner"]["recipe_id"],r["id"])
        self.call("recipe",{**old,"instructions":"Edited"})
        self.assertIsNone(self.call()["recipes"][0]["created_at"])
        self.assertIsNotNone(self.recipe("New")["created_at"])

if __name__=="__main__":unittest.main()
