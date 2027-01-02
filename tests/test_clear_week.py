"""Week reset is transactional and preserves unrelated data and real withdrawals."""
import importlib.util
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

spec=importlib.util.spec_from_file_location("store124",Path(__file__).parents[1]/"custom_components/essensplanung/store.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


class ClearWeek(unittest.TestCase):
    week="2027-01-04"
    next_week="2027-01-11"
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.store=mod.MealStore(Path(self.temp.name)/"test.db")
        self.store.today=lambda:date(2027,1,4)
        self.store.initialize(seed_demo=False,initial_people=["Alex","Sam"])
        x=self.call("recipe",{"name":"Reispfanne","categories":["lunch","dinner"],"servings":2,"ingredients":[{"name":"gekochter Reis","amount":400,"unit":"g"}]})
        self.rid=x["recipes"][0]["id"]
        x=self.call("recipe",{"name":"Brotzeit","categories":["lunch","dinner"],"servings":2,"ingredients":[{"name":"Brot","amount":2,"unit":"Stk"}],"details":{"meal_type":"quick"}})
        self.side=next(r["id"] for r in x["recipes"] if r["name"]=="Brotzeit")
    def tearDown(self):
        self.temp.cleanup()
    def call(self,action="get",data=None,week=None):
        return self.store.request(action,week or self.week,data or {})
    def meal(self,day,slot="dinner",week=None,**kw):
        return self.call("meal",{"day":day,"slot":slot,"recipe_id":self.rid,**kw},week)
    def preview(self,**flags):
        return self.call("clear_week",{"operation":"preview",**flags})
    def execute(self,p,**flags):
        return self.call("clear_week",{"operation":"execute","token":p["token"],"confirmed":True,**flags})
    def test_scope_and_optional_protected_entries(self):
        self.meal(self.week,recipe_ids=[self.rid,self.side],participation={"b":False})
        self.meal("2027-01-05",locked=True)
        self.meal("2027-01-06",kind="event",recipe_id=None,title="Bei Freunden")
        self.meal(self.next_week,week=self.next_week)
        self.call("attendance",{"day":self.week,"person":"a","slot":"lunch","home":False})
        self.call("day_note",{"day":self.week,"note":"Brot vorbereiten","recipes":[{"recipe_id":self.side,"shopping":True,"portions":2}]})
        self.call("shopping_manual",{"name":"Küchenrolle","quantity":1,"unit":"Stk"})
        p=self.preview()
        self.assertEqual(len(p["remove"]),1)
        self.assertEqual(len(p["retained"]),2)
        self.assertEqual(len(self.call()["days"][0]["meals"]["dinner"]["recipe_ids"]),2)
        result=self.execute(p)
        self.assertEqual(result["days"][0]["meals"]["dinner"]["recipe_ids"],[])
        self.assertFalse(result["days"][0]["attendance"]["lunch"]["a"])
        self.assertFalse(result["days"][0]["participation"]["dinner"]["b"])
        self.assertEqual(result["days"][0]["note"],"Brot vorbereiten")
        self.assertEqual(result["days"][0]["note_recipes"][0]["recipe_id"],self.side)
        self.assertEqual(len(result["recipes"]),2)
        self.assertEqual(self.call(week=self.next_week)["days"][0]["meals"]["dinner"]["recipe_id"],self.rid)
        flags={"include_locked":True,"include_events":True}
        result=self.execute(self.preview(**flags),**flags)
        self.assertTrue(all(not mod.MealStore.meal_filled(m) for d in result["days"] for m in d["meals"].values()))
        self.assertTrue(any(x["name"]=="Küchenrolle" for x in result["shopping_grouped"]))
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM meal_extra").fetchone()[0],0)
    def test_same_week_and_cross_week_dependencies(self):
        self.meal(self.week,cook_portions=4)
        self.meal("2027-01-05",source_day=self.week,source_slot="dinner")
        self.meal("2027-01-10",cook_portions=4)
        self.meal(self.next_week,week=self.next_week,source_day="2027-01-10",source_slot="dinner")
        p=self.preview(include_locked=True,include_events=True)
        self.assertEqual(len(p["remove"]),2)
        self.assertEqual(p["retained"][0]["day"],"2027-01-10")
        self.assertIn("außerhalb",p["retained"][0]["reason"])
        res=self.execute(p,include_locked=True,include_events=True)
        self.assertEqual(res["days"][0]["meals"]["dinner"]["recipe_ids"],[])
        self.assertEqual(self.call(week=self.next_week)["days"][0]["meals"]["dinner"]["source_day"],"2027-01-10")
    def test_stale_preview_and_unconfirmed_never_delete(self):
        self.meal(self.week)
        p=self.preview()
        with self.assertRaisesRegex(ValueError,"Bestätigung"):
            self.call("clear_week",{"operation":"execute","token":p["token"]})
        self.meal("2027-01-05",recipe_id=self.side)
        with self.assertRaisesRegex(ValueError,"geändert"):
            self.execute(p)
        self.assertEqual(self.call()["days"][0]["meals"]["dinner"]["recipe_id"],self.rid)
        self.assertEqual(self.call()["days"][1]["meals"]["dinner"]["recipe_id"],self.side)
    def test_free_reservations_release_and_consumed_bookings_stay(self):
        batch=self.call("prepared_batch",{"operation":"save","recipe_id":self.rid,"quantity":4,"location":"freezer","ready_on":"2027-01-03"})["prepared_batches"][0]["id"]
        self.meal(self.week,prepared_id=batch,prepared_portions=2)
        self.call("prepared_batch",{"operation":"consume","id":batch,"day":self.week,"slot":"dinner"})
        self.meal("2027-01-05",prepared_id=batch,prepared_portions=2)
        reg=self.call("leftover",{"operation":"register","kind":"ingredient","source_day":"2027-01-03","name":"Reis","quantity":250,"unit":"g","state":"prepared","location":"fridge"})["leftover_focus"]["id"]
        self.call("leftover",{"operation":"plan","kind":"ingredient","id":reg,"target_day":"2027-01-06","target_slot":"dinner","recipe_id":self.rid,"ingredient_index":0,"quantity":250,"covered_amount":250,"confirmed":True,"confirm_cover":True})
        p=self.preview()
        self.assertEqual(len(p["remove"]),2)
        self.assertEqual(len(p["retained"]),1)
        res=self.execute(p)
        self.assertTrue(res["days"][0]["meals"]["dinner"]["prepared_used"])
        self.assertEqual(res["prepared_batches"][0]["quantity"],2)
        self.assertEqual(res["prepared_batches"][0]["available"],2)
        self.assertEqual(res["food_leftovers"][0]["available"],250)
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM food_leftover_use").fetchone()[0],0)
    def test_recurring_does_not_immediately_refill(self):
        self.call("recurring",{"operation":"save","weekday":1,"slot":"dinner","recipe_id":self.rid,"auto":True})
        p=self.preview(include_locked=True)
        self.assertEqual(len(p["remove"]),1)
        self.execute(p,include_locked=True)
        self.assertEqual(self.call()["days"][1]["meals"]["dinner"]["recipe_ids"],[])
        self.assertEqual(len(self.call()["recurring"]),1)
        res=self.call("recurring",{"operation":"apply"})
        self.assertEqual(res["days"][1]["meals"]["dinner"]["recipe_id"],self.rid)
    def test_snapshot_calculates_presence_once_per_day(self):
        for slot in ("lunch","dinner"):
            self.meal(self.week,slot=slot)
        with patch.object(self.store,"presence",wraps=self.store.presence) as presence:
            self.call()
            days=[x.args[1] for x in presence.call_args_list]
            self.assertEqual(len(days),len(set(days)))
            self.assertEqual(len(days),7)
