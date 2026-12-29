"""Regression coverage for one daily cooking session and routine breakfasts."""
import importlib.util
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("meal_types_store", ROOT/"custom_components/essensplanung/store.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class MealTypeTests(unittest.TestCase):
    week = "2027-01-04"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name)/"test.sqlite3"
        self.store = mod.MealStore(self.path)
        self.store.today = lambda:date(2027,1,4)
        self.store.initialize(seed_demo=False,initial_people=["Alex","Sam"])

    def tearDown(self):
        self.temp.cleanup()

    def call(self,action="get",data=None,week=None):
        return self.store.request(action,week or self.week,data or {})

    def recipe(self,name,cats,style="auto",breakfast="auto",**kw):
        r={"name":name,"categories":cats,"servings":2,"ingredients":[{"name":"Zutat "+name,"amount":200,"unit":"g"}],
           "details":{"meal_type":style,"breakfast_rule":breakfast},**kw}
        return next(x for x in self.call("recipe",r)["recipes"] if x["name"]==name)

    def meal(self,day,slot,r,**kw):
        return self.call("meal",{"day":day,"slot":slot,"recipe_id":r["id"],**kw})

    def absent(self,day,slot,person):
        self.call("attendance",{"day":day,"slot":slot,"person":person,"home":False})

    def lookup(self,res,day,slot):
        row=res["days"][day]["meals"][slot]
        return next((r for r in res["recipes"] if r["id"]==row["recipe_id"]),None)

    def test_auto_old_recipe_classification_and_routine_repeat(self):
        bread=self.recipe("Rustikales Kosakenbrot",["breakfast","lunch"])
        rolls=self.recipe("Dinkel-Krossis",["breakfast"])
        regular=self.recipe("Bircher Frühstück",["breakfast"])
        weekend=self.recipe("DIY-Brötchen + Ei",["breakfast"])
        self.assertEqual(bread["effective_meal_type"],"prep")
        self.assertEqual(rolls["effective_meal_type"],"prep")
        self.assertEqual(regular["effective_meal_type"],"to_go")
        self.assertEqual(regular["effective_breakfast_rule"],"everyday")
        self.assertEqual(weekend["effective_breakfast_rule"],"weekend")
        res=self.call("generate",{"gap":60})
        for i in range(5):self.assertEqual(self.lookup(res,i,"breakfast")["id"],regular["id"])
        for i in (5,6):self.assertEqual(self.lookup(res,i,"breakfast")["id"],weekend["id"])
        self.assertNotIn(bread["id"],[m["recipe_id"] for d in res["days"] for m in d["meals"].values()])
        self.assertNotIn(rolls["id"],[m["recipe_id"] for d in res["days"] for m in d["meals"].values()])
        self.call("day_note",{"day":"2027-01-06","note":"Brot backen","recipes":[{"recipe_id":bread["id"],"shopping":True}]})
        res=self.call()
        self.assertEqual(res["days"][2]["note_recipes"][0]["recipe_id"],bread["id"])
        self.assertTrue(any(x["name"]=="Zutat Rustikales Kosakenbrot" for x in res["shopping"]))
        self.store.initialize(seed_demo=False)
        self.assertEqual(self.call()["days"][2]["note_recipes"][0]["recipe_id"],bread["id"])

    def test_main_roles_early_late_all_away_and_packed(self):
        cook=self.recipe("Hauptgericht",["dinner"],"cook")
        quick=self.recipe("Schneller Teller",["lunch"],"quick")
        portable=self.recipe("Schnitten",["lunch"],"to_go")
        people=self.call()["settings"]["people"]
        people[1]["packed_slots"]=["lunch"]
        self.call("settings",{"people":people})
        # Tuesday early shift: Sam takes lunch; both home in the evening.
        self.absent("2027-01-05","lunch","b")
        # Wednesday late shift: both home at lunch, Sam out at dinner.
        self.absent("2027-01-06","dinner","b")
        # Thursday: nobody home at lunch, but Sam has a packed portion.
        for p in ("a","b"):self.absent("2027-01-07","lunch",p)
        # Friday: nobody home at either main meal; packed lunch only.
        for p in ("a","b"):
            for slot in ("lunch","dinner"):self.absent("2027-01-08",slot,p)
        res=self.call("generate",{"fill_only":False})
        self.assertEqual(self.lookup(res,0,"dinner")["id"],cook["id"])
        self.assertIn(self.lookup(res,0,"lunch")["id"],(quick["id"],portable["id"]))
        self.assertEqual(self.lookup(res,1,"lunch")["id"],portable["id"])
        self.assertEqual(self.lookup(res,1,"dinner")["id"],cook["id"])
        self.assertEqual(res["days"][1]["meals"]["lunch"]["demand"],2)
        self.assertEqual(self.lookup(res,2,"lunch")["id"],cook["id"])
        self.assertEqual(self.lookup(res,2,"dinner")["id"],portable["id"])
        self.assertEqual(self.lookup(res,3,"lunch")["id"],portable["id"])
        self.assertEqual(res["days"][3]["meals"]["lunch"]["demand"],1)
        self.assertEqual(self.lookup(res,4,"lunch")["id"],portable["id"])
        self.assertIsNone(self.lookup(res,4,"dinner"))
        for day in res["days"]:
            self.assertLessEqual(sum(day["meals"][s]["recipe_id"]==cook["id"] for s in ("lunch","dinner")),1)
        self.assertIn("Zutat Schnitten",[item["name"] for item in res["shopping"]])

    def test_no_second_cooking_if_no_quick_recipes_and_reroll(self):
        a=self.recipe("Eintopf",["lunch"],"cook")
        b=self.recipe("Auflauf",["dinner"],"cook")
        self.meal(self.week,"lunch",a,note="Notiz bleibt")
        self.meal(self.week,"dinner",b)
        before=self.call("generate",{"fill_only":True})
        self.assertIn("mehrere bereits bestehende",before["notice"])
        after=self.call("generate",{"fill_only":False})
        self.assertIsNone(self.lookup(after,0,"lunch"))
        self.assertEqual(after["days"][0]["meals"]["lunch"]["note"],"Notiz bleibt")
        self.assertIsNotNone(self.lookup(after,0,"dinner"))
        self.assertIn("geleert",after["notice"])

    def test_protected_cooking_budget_and_single_cell(self):
        a=self.recipe("Kochgericht",["dinner"],"cook")
        b=self.recipe("To-go",["lunch"],"to_go")
        self.meal(self.week,"lunch",a,locked=True)
        res=self.call("generate",{"fill_only":False,"target":{"day":self.week,"slot":"dinner"}})
        self.assertEqual(self.lookup(res,0,"lunch")["id"],a["id"])
        self.assertEqual(self.lookup(res,0,"dinner")["id"],b["id"])
        self.meal("2027-01-05","lunch",a,locked=True)
        self.meal("2027-01-05","dinner",a,locked=True)
        res=self.call("generate",{"fill_only":False})
        self.assertEqual(self.lookup(res,1,"lunch")["id"],a["id"])
        self.assertEqual(self.lookup(res,1,"dinner")["id"],a["id"])
        self.assertIn("mehrere bereits bestehende",res["notice"])

    def test_absence_without_portable_and_season_no_fallback(self):
        cook=self.recipe("Kochgericht",["dinner"],"cook")
        self.recipe("Schnell zuhause",["lunch"],"quick")
        self.recipe("Saison-Sandwich",["lunch"],"to_go",season_mode="only",season_months=[7])
        self.absent(self.week,"lunch","b")
        res=self.call("generate",{"fill_only":False})
        self.assertIsNone(self.lookup(res,0,"lunch"))
        self.assertEqual(self.lookup(res,0,"dinner")["id"],cook["id"])
        self.assertIn("ohne passendes Rezept",res["notice"])

    def test_existing_leftover_not_counted_as_new_cooking(self):
        cook=self.recipe("Kochgericht",["dinner"],"cook")
        self.meal(self.week,"dinner",cook,cook_portions=4)
        self.call("meal",{"day":"2027-01-05","slot":"lunch","source_day":self.week,"source_slot":"dinner"})
        res=self.call("generate",{"fill_only":False,"target":{"day":"2027-01-05","slot":"dinner"}})
        self.assertEqual(res["days"][1]["meals"]["lunch"]["source_day"],self.week)
        self.assertEqual(self.lookup(res,1,"dinner")["id"],cook["id"])
        self.assertEqual(next(x for x in res["shopping"] if x["name"]=="Zutat Kochgericht")["amount"],600)

    def test_explicit_types_roundtrip_validation_and_preserve_partial_import(self):
        r=self.recipe("Rustikales Kosakenbrot",["breakfast"],"to_go","weekday")
        self.assertEqual(r["effective_meal_type"],"to_go")
        out=self.call("export_recipes",{"ids":[r["id"]]})["recipes"][0]
        self.assertEqual(out["details"]["meal_type"],"to_go")
        self.assertEqual(out["details"]["breakfast_rule"],"weekday")
        self.assertNotIn("effective_meal_type",out)
        self.call("duplicate_recipe",{"id":r["id"],"name":"Variante"})
        self.assertEqual(next(x for x in self.call()["recipes"] if x["name"]=="Variante")["details"]["meal_type"],"to_go")
        self.call("import_recipes",{"replace":True,"recipes":[{"name":r["name"],"categories":["breakfast"],"details":{"prep_minutes":5}}]})
        self.assertEqual(next(x for x in self.call()["recipes"] if x["id"]==r["id"])["details"]["meal_type"],"to_go")
        for field in ("meal_type","breakfast_rule"):
            with self.assertRaises(ValueError):
                self.call("import_recipes",{"recipes":[{"name":"Invalid "+field,"categories":["dinner"],"details":{field:"bad"}}]})
        self.assertFalse(any(x["name"].startswith("Invalid") for x in self.call()["recipes"]))

if __name__=="__main__":
    unittest.main()
