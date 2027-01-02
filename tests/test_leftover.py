"""Actual leftover workflow, cross-week reservations and explicit conversion."""
import importlib.util
import tempfile
import unittest
from unittest.mock import patch
from datetime import date
from pathlib import Path

ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location("store122",ROOT/"custom_components/essensplanung/store.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


class ActualLeftovers(unittest.TestCase):
    week="2026-12-28"
    sunday="2027-01-03"
    monday="2027-01-04"
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.store=mod.MealStore(Path(self.temp.name)/"test.db")
        self.store.today=lambda:date(2027,1,3)
        self.store.initialize(seed_demo=False,initial_people=["Alex","Sam"])
    def tearDown(self):
        self.temp.cleanup()
    def call(self,action="get",data=None,week=None):
        return self.store.request(action,week or self.week,data or {})
    def recipe(self,name,ingredient="gekochter Reis",qty=400,kind="cook",**details):
        x=self.call("recipe",{"name":name,"categories":["lunch","dinner"],"servings":2,"ingredients":[
            {"name":ingredient,"amount":qty,"unit":"g"},{"name":"Paprika","amount":100,"unit":"g"}],
            "details":{"meal_type":kind,**details}})
        return next(r for r in x["recipes"] if r["name"]==name)
    def meal(self,day,slot,recipe,**kw):
        week=self.week if day<=self.sunday else self.monday
        return self.call("meal",{"day":day,"slot":slot,"recipe_id":recipe["id"],**kw},week)
    def register(self,kind="ingredient",**kw):
        payload={"operation":"register","kind":kind,"source_day":self.sunday,"source_slot":"dinner",
                 "location":"fridge","quantity":250,"name":"Reis","unit":"g","state":"prepared","best_before":self.monday,**kw}
        return self.call("leftover",payload)["leftover_focus"]["id"]
    def target(self,lid,kind="ingredient",op="suggest",**kw):
        return self.call("leftover",{"operation":op,"kind":kind,"id":lid,"target_day":self.monday,
                         "target_slot":"dinner","recipe_pool":"all",**kw},self.monday)
    def test_partial_amount_across_week_and_actual_booking(self):
        src=self.recipe("Sonntag",qty=500)
        dst=self.recipe("Reispfanne")
        self.meal(self.sunday,"dinner",src)
        self.meal(self.monday,"dinner",dst)
        lid=self.register()
        s=self.target(lid)
        self.assertEqual(s["current"],"Reispfanne")
        c=next(c for c in s["choices"] if c["recipe_id"]==dst["id"])
        self.assertEqual((c["required"],c["suggested_use"],c["suggested_cover"]),(400,250,250))
        self.assertTrue(c["comparable"])
        payload={"recipe_id":dst["id"],"ingredient_index":c["ingredient_index"],"quantity":250,
                 "covered_amount":250,"confirm_cover":True,"confirmed":True}
        with self.assertRaisesRegex(ValueError,"Bestätigung"):
            self.target(lid,op="plan",**payload)
        self.target(lid,op="plan",replace=True,**payload)
        res=self.call(week=self.monday)
        row=res["days"][0]["meals"]["dinner"]
        self.assertEqual(row["food_leftover"]["remaining_amount"],150)
        self.assertEqual(row["food_leftover"]["recipe_required"],400)
        self.assertEqual(next(i for i in res["shopping"] if i["name"]=="gekochter Reis")["amount"],150)
        self.assertEqual(next(i for i in res["shopping"] if i["name"]=="Paprika")["amount"],100)
        self.assertEqual(next(i for i in self.call()["shopping"] if i["name"]=="gekochter Reis")["amount"],500)
        self.assertEqual(res["food_leftovers"][0]["quantity"],250)
        self.assertEqual(res["food_leftovers"][0]["available"],0)
        self.assertTrue(self.target(lid,target_slot="lunch")["blocked"])
        # General shuffle/mutate must not remove reservations.
        self.call("generate",{"fill_only":False},self.monday)
        self.assertEqual(self.call(week=self.monday)["days"][0]["meals"]["dinner"]["recipe_id"],dst["id"])
        with self.assertRaisesRegex(ValueError,"Zutatenrest"):
            self.call("meal",{"day":self.monday,"slot":"dinner","recipe_id":src["id"]},self.monday)
        with self.assertRaises(ValueError):
            self.call("leftover",{"operation":"consume","day":self.monday,"slot":"dinner"},self.monday)
        self.store.today=lambda:date(2027,1,4)
        x=self.call("leftover",{"operation":"consume","day":self.monday,"slot":"dinner"},self.monday)
        self.assertEqual(x["food_leftovers"][0]["quantity"],0)
        self.assertTrue(x["days"][0]["meals"]["dinner"]["food_leftover"]["used"])
        x=self.call("leftover",{"operation":"undo","day":self.monday,"slot":"dinner"},self.monday)
        self.assertEqual(x["food_leftovers"][0]["quantity"],250)
        x=self.call("leftover",{"operation":"release","day":self.monday,"slot":"dinner"},self.monday)
        self.assertEqual(x["food_leftovers"][0]["available"],250)
        self.assertIsNone(x["days"][0]["meals"]["dinner"]["food_leftover"])

    def test_ambiguous_raw_recipe_no_automatic_deduction(self):
        r=self.recipe("Trockenreis-Gericht",ingredient="trockener Reis",qty=180)
        lid=self.register()
        c=self.target(lid)["choices"][0]
        self.assertEqual(c["recipe_id"],r["id"])
        self.assertFalse(c["comparable"])
        self.assertEqual(c["suggested_cover"],0)
        data={"recipe_id":r["id"],"ingredient_index":0,"quantity":250,"covered_amount":70,"confirmed":True}
        with self.assertRaisesRegex(ValueError,"Rezept-Einheit"):
            self.target(lid,op="plan",**data)
        res=self.target(lid,op="plan",confirm_cover=True,**data)
        self.assertEqual(next(i for i in res["shopping"] if i["name"]=="trockener Reis")["amount"],110)

    def test_favorites_filter_and_protected_slots(self):
        a=self.recipe("Favorit")
        b=self.recipe("Nachschlage-Rezept")
        self.call("recipe_rating",{"id":a["id"],"person":"b","rating":1})
        lid=self.register()
        self.assertEqual([x["recipe_id"] for x in self.target(lid,recipe_pool="rated")["choices"]],[a["id"]])
        self.assertEqual({x["recipe_id"] for x in self.target(lid)["choices"]},{a["id"],b["id"]})
        self.meal(self.monday,"dinner",b,locked=True)
        self.assertTrue(self.target(lid)["blocked"])
        with self.assertRaises(ValueError):
            self.target(lid,op="plan",recipe_id=a["id"],ingredient_index=0,quantity=250,covered_amount=250,confirmed=True,replace=True,confirm_cover=True)
        self.assertEqual(self.call(week=self.monday)["days"][0]["meals"]["dinner"]["recipe_id"],b["id"])

    def test_whole_actual_portion_partial_with_no_source_rewrite(self):
        r=self.recipe("Eintopf",ingredient="Kartoffeln",qty=400)
        self.meal(self.sunday,"dinner",r)
        lid=self.register("portion",quantity=1,recipe_id=r["id"])
        s=self.target(lid,"portion")
        self.assertEqual((s["choices"][0]["use"],s["choices"][0]["additional"]),(1,1))
        res=self.target(lid,"portion","plan",recipe_id=r["id"],confirmed=True)
        row=res["days"][0]["meals"]["dinner"]
        self.assertEqual(row["prepared_id"],lid)
        self.assertEqual(row["prepared_covered"],1)
        self.assertEqual(next(i for i in res["shopping"] if i["name"]=="Kartoffeln")["amount"],200)
        src=self.call()
        self.assertEqual(src["days"][6]["meals"]["dinner"]["cook_total"],2)
        self.assertEqual(next(i for i in src["shopping"] if i["name"]=="Kartoffeln")["amount"],400)
        with self.assertRaisesRegex(ValueError,"bereits"):
            self.register("portion",quantity=1,recipe_id=r["id"])

    def test_incompatible_quantity_and_changed_recipe(self):
        r=self.recipe("Reis",qty=400)
        lid=self.register()
        data={"recipe_id":r["id"],"ingredient_index":0,"quantity":100,"covered_amount":250,"confirmed":True,"confirm_cover":True}
        with self.assertRaisesRegex(ValueError,"vergleichbare"):
            self.target(lid,op="plan",**data)
        data["covered_amount"]=100
        self.target(lid,op="plan",**data)
        self.call("recipe",{**r,"ingredients":[{"name":"gekochter Reis","unit":"g","amount":500}]})
        x=self.call(week=self.monday)
        self.assertTrue(x["days"][0]["meals"]["dinner"]["food_leftover"]["review"])
        self.assertEqual(x["shopping"][0]["amount"],500)

    def test_stale_choice_when_recipe_changes(self):
        r=self.recipe("Reis",qty=400)
        lid=self.register()
        c=self.target(lid)["choices"][0]
        self.call("recipe",{**r,"ingredients":[{"name":"gekochter Reis","amount":500,"unit":"g"}]})
        with self.assertRaisesRegex(ValueError,"seit der Suche geändert"):
            self.target(lid,op="plan",recipe_id=r["id"],ingredient_index=0,quantity=250,covered_amount=250,confirmed=True,confirm_cover=True,expected_choice=c)
        self.assertEqual(self.call()["food_leftovers"][0]["available"],250)

    def test_stale_choice_when_free_portions_change(self):
        r=self.recipe("Pizza",ingredient="Mehl")
        self.meal(self.sunday,"dinner",r)
        lid=self.register("portion",quantity=2,recipe_id=r["id"])
        c=self.target(lid,"portion")["choices"][0]
        self.meal(self.monday,"lunch",r,portions=1,prepared_id=lid,prepared_portions=1)
        with self.assertRaisesRegex(ValueError,"seit der Suche geändert"):
            self.target(lid,"portion","plan",recipe_id=r["id"],confirmed=True,expected_choice=c)
        self.assertIsNone(self.call(week=self.monday)["days"][0]["meals"]["dinner"]["prepared_id"])

    def test_leftover_search_does_not_load_recipe_photos(self):
        r=self.recipe("Reis",qty=400)
        with self.store.connect(True) as db:
            db.execute("UPDATE recipe SET photo=? WHERE id=?",("data:image/png;base64,very-large-fixture",r["id"]))
        lid=self.register()
        with patch.object(self.store,"recipe_dict",wraps=self.store.recipe_dict) as reader:
            c=self.target(lid)["choices"][0]
            self.assertEqual(c["recipe_id"],r["id"])
            self.assertTrue(reader.call_args_list)
            self.assertTrue(all("photo" not in call.args[0].keys() for call in reader.call_args_list))
        self.assertEqual(self.call("photo",{"id":r["id"]})["photo"],"data:image/png;base64,very-large-fixture")

    def test_migration_schema7_retains_meals_and_old_batches(self):
        r=self.recipe("Suppe",ingredient="Kartoffeln")
        self.meal(self.sunday,"dinner",r)
        with self.store.connect(True) as db:
            db.execute("DROP TABLE food_leftover_use")
            db.execute("DROP TABLE food_leftover")
            db.execute("DROP INDEX actual_leftover_source")
            db.execute("ALTER TABLE prepared_batch DROP COLUMN actual_source_day")
            db.execute("ALTER TABLE prepared_batch DROP COLUMN actual_source_slot")
            db.execute("UPDATE meta SET value='7' WHERE key='schema'")
        self.store.initialize()
        self.assertEqual(self.store.diagnostics()["schema"],"8")
        self.assertEqual(self.call()["days"][6]["meals"]["dinner"]["recipe_id"],r["id"])
        self.assertEqual(self.call()["food_leftovers"],[])

if __name__=="__main__":
    unittest.main()
