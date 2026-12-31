"""Run without Home Assistant: python -m unittest discover -s tests -v"""
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("meal_store", Path(__file__).parents[1] / "custom_components/essensplanung/store.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
MealStore = mod.MealStore

class TestStore(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = MealStore(Path(self.temp.name) / "test.sqlite3")
        self.store.initialize()
        self.week = "2027-01-04"

    def tearDown(self):
        self.temp.cleanup()

    def call(self, action="get", data=None, week=None):
        return self.store.request(action, week or self.week, data or {})

    def test_export_import_roundtrip_and_selection(self):
        photo = "data:image/jpeg;base64,/9j/AAAA"
        original = {"name":"Testrunde", "categories":["lunch","dinner"], "servings":4,
                    "ingredients":[{"name":"Reis", "amount":300, "unit":"g"}],
                    "instructions":"Rühren.", "calories":123.5, "url":"https://example.com/",
                    "favorite":True, "photo":photo, "archived":True}
        rid = next(r["id"] for r in self.call("recipe", original)["recipes"] if r["name"]==original["name"])
        before = self.call()
        exported = self.call("export_recipes", {"ids":[rid]})["recipes"]
        self.assertEqual(len(exported), 1)
        self.assertNotIn("id", exported[0])
        self.assertNotIn("history", exported[0])
        self.assertNotIn("photo", exported[0])
        self.assertTrue(exported[0]["archived"])
        complete = self.call("export_recipes", {"ids":[rid], "photos":True})["recipes"]
        self.assertEqual(complete, [{**original,"season_mode":"auto","season_months":[],"details":mod.DEFAULT_DETAILS}])
        self.assertEqual(len(self.call("export_recipes")["recipes"]), len(before["recipes"]))
        self.assertEqual(self.call(), before)
        new = MealStore(Path(self.temp.name) / "destination.sqlite3")
        new.initialize()
        result = new.request("import_recipes", self.week, {"recipes":complete})
        self.assertIn("1 Rezept(e)", result["notice"])
        imported = next(r for r in result["recipes"] if r["name"]==original["name"])
        self.assertEqual(new.request("export_recipes", self.week, {"ids":[imported["id"]], "photos":True})["recipes"], complete)

    def test_bulk_import_skip_replace_atomic(self):
        original = {"name":"Bulk", "categories":["dinner"], "servings":2, "ingredients":[]}
        data = self.call("recipe", original)
        rid = next(r["id"] for r in data["recipes"] if r["name"]=="Bulk")
        self.call("meal", {"day":self.week, "slot":"dinner", "recipe_id":rid})
        updated = {**original, "servings":4, "id":999}
        result = self.call("import_recipes", {"recipes":[updated]})
        self.assertIn("1 vorhandene übersprungen", result["notice"])
        self.assertEqual(next(r for r in result["recipes"] if r["id"]==rid)["servings"], 2)
        result = self.call("import_recipes", {"recipes":[updated], "replace":True})
        self.assertEqual(next(r for r in result["recipes"] if r["id"]==rid)["servings"], 4)
        self.assertEqual(result["days"][0]["meals"]["dinner"]["recipe_id"], rid)
        with self.assertRaises(ValueError):
            self.call("import_recipes", {"recipes":[{**original,"name":"Rollback"},{**original,"name":"Broken","categories":[]}]})
        self.assertFalse(any(r["name"]=="Rollback" for r in self.call()["recipes"]))
        with self.assertRaises(ValueError):
            self.call("import_recipes", {"recipes":[{**original,"name":"Double"},{**original,"name":"DOUBLE"}]})
        self.assertFalse(any(r["name"]=="Double" for r in self.call()["recipes"]))

    def test_diagnostics_read_only_and_bounded_log(self):
        path = Path(self.store.path)
        before = path.read_bytes()
        self.call("export_recipes")
        status = self.call("diagnostics", {"check":True})
        self.assertEqual(status["status"], "ok")
        self.assertEqual(status["integrity"], "ok")
        self.assertEqual(status["schema"], "7")
        self.assertEqual(status["sizes"]["database"], path.stat().st_size)
        self.assertEqual(next(x for x in status["tables"] if x["name"]=="recipe")["rows"], len(self.call()["recipes"]))
        self.assertTrue(any("Rezept-Export" in e["message"] for e in status["logs"]))
        self.assertEqual(path.read_bytes(), before)
        for _ in range(160):
            self.store.log("info", "Test")
        self.assertEqual(len(self.call("diagnostics")["logs"]), 150)
        missing = Path(self.temp.name) / "missing.sqlite3"
        offline = MealStore(missing)
        with self.assertLogs("meal_store", level="WARNING"):
            fail = offline.request("diagnostics", self.week, {})
        self.assertEqual(fail["status"], "error")
        self.assertFalse(missing.exists())
        self.assertTrue(any(e["level"]=="error" for e in fail["logs"]))

    def test_migrate_real_v2_layout_preserves_existing_plan(self):
        self.call("attendance", {"day":self.week,"person":"b","slot":"breakfast","home":False})
        self.call("day_note", {"day":self.week,"note":"Brot backen"})
        before = self.call("meal", {"day":self.week,"slot":"dinner","new_name":"Altgericht","locked":True,"note":"alt","portions":3})
        with self.store.connect(True) as db:
            db.execute("DROP TABLE meal_extra")
            db.execute("DROP TABLE day_recipe")
            db.execute("ALTER TABLE meal DROP COLUMN kind")
            db.execute("ALTER TABLE meal DROP COLUMN title")
            db.execute("ALTER TABLE meal DROP COLUMN event_type")
            db.execute("UPDATE meta SET value='2' WHERE key='schema'")
        self.store.initialize()
        self.assertEqual(self.call(), before)
        self.store.initialize()
        self.assertEqual(self.call(), before)

    def test_composed_meals_event_exclusion_and_move(self):
        def recipe(name, amount, unit="g"):
            out = self.call("recipe", {"name":name,"categories":["breakfast","dinner"],"servings":2,"ingredients":[{"name":"Mehl","amount":amount,"unit":unit}]})
            return next(r["id"] for r in out["recipes"] if r["name"]==name)
        a,b = recipe("Brötchen",200),recipe("Pfannkuchen",100)
        out = self.call("meal", {"day":self.week,"slot":"breakfast","title":"DIY-Frühstück","recipe_ids":[a,b],"portions":4,"note":"Selbst gemacht"})
        m=out["days"][0]["meals"]["breakfast"]
        self.assertEqual(m["recipe_ids"],[a,b])
        self.assertEqual(m["recipe_id"],a)
        self.assertEqual(out["shopping"][0]["amount"],600)
        for rid in (a,b):
            self.assertIn({"day":self.week,"slot":"breakfast"},next(r["history"] for r in out["recipes"] if r["id"]==rid))
        out = self.call("meal", {"day":"2027-01-05","slot":"dinner","kind":"event","title":"Raclette bei Freunden","event_type":"celebration"})
        self.assertEqual(out["shopping"][0]["amount"],600)
        self.assertEqual(out["days"][1]["meals"]["dinner"]["recipe_ids"],[])
        out = self.call("generate", {"fill_only":False,"target":{"day":"2027-01-05","slot":"dinner"}})
        self.assertEqual(out["days"][1]["meals"]["dinner"]["title"],"Raclette bei Freunden")
        out = self.call("generate", {"fill_only":False,"target":{"day":self.week,"slot":"breakfast"}})
        self.assertEqual(out["days"][0]["meals"]["breakfast"]["recipe_ids"],[a,b])
        out = self.call("move", {"from_day":self.week,"from_slot":"breakfast","to_day":"2027-01-05","to_slot":"dinner"})
        self.assertEqual(out["days"][0]["meals"]["breakfast"]["kind"],"event")
        self.assertEqual(out["days"][1]["meals"]["dinner"]["recipe_ids"],[a,b])
        self.assertEqual(out["days"][1]["meals"]["dinner"]["title"],"DIY-Frühstück")
        out = self.call("meal", {"day":"2027-01-05","slot":"dinner","recipe_ids":[]})
        self.assertEqual(out["days"][1]["meals"]["dinner"]["recipe_ids"],[])
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM meal_extra").fetchone()[0],0)
        with self.assertRaises(ValueError):
            self.call("meal", {"day":self.week,"slot":"dinner","kind":"event","title":"Feier","recipe_ids":[a]})
        with self.assertRaises(ValueError):
            self.call("meal", {"day":self.week,"slot":"dinner","recipe_ids":[a,a]})

    def test_note_recipes_independent_of_presence_and_shopping_opt_out(self):
        out=self.call("recipe", {"name":"Roggenbrot","categories":["breakfast"],"servings":4,"ingredients":[{"name":"Mehl","amount":500,"unit":"g"}]})
        rid=next(r["id"] for r in out["recipes"] if r["name"]=="Roggenbrot")
        for p in ("a","b"):
            self.call("attendance", {"day":self.week,"person":p,"home":False})
        note={"day":self.week,"note":"Brot backen","recipes":[{"recipe_id":rid,"shopping":True}]}
        out=self.call("day_note",note)
        self.assertEqual(out["shopping"][0]["amount"],500)
        self.assertEqual(out["days"][0]["note_recipes"][0]["recipe_id"],rid)
        self.assertIn({"day":self.week,"slot":"prep"},next(r["history"] for r in out["recipes"] if r["id"]==rid))
        note["recipes"][0]["portions"]=8
        self.assertEqual(self.call("day_note",note)["shopping"][0]["amount"],1000)
        note["recipes"][0]["shopping"]=False
        out=self.call("day_note",note)
        self.assertEqual(out["shopping"],[])
        self.assertEqual(out["days"][0]["note_recipes"][0]["shopping"],False)
        out=self.call("day_note",{"day":self.week,"note":"Neue Notiz"})
        self.assertEqual(out["days"][0]["note_recipes"][0]["recipe_id"],rid)

    def test_attendance_import_multiple_weeks_preserves_other_person_and_plan(self):
        from datetime import date,timedelta
        seed=self.call("recipe", {"name":"Import Test","categories":["dinner"],"servings":2,"ingredients":[]})
        rid=next(r["id"] for r in seed["recipes"] if r["name"]=="Import Test")
        self.call("day_note", {"day":self.week,"note":"Notiz","recipes":[{"recipe_id":rid,"shopping":False}]})
        self.call("meal", {"day":self.week,"slot":"dinner","recipe_id":rid})
        self.call("attendance", {"day":self.week,"person":"a","home":False})
        days=[{"date":(date.fromisoformat(self.week)+timedelta(days=i)).isoformat(),"breakfast":False,"lunch":False,"dinner":True} for i in range(28)]
        days[1]={"date":days[1]["date"],"lunch":False}
        out=self.call("attendance_import",{"person":"b","days":days})
        self.assertIn("28 Tag(e)",out["notice"])
        self.assertEqual(out["days"][0]["attendance"],{"breakfast":{"a":False,"b":False},"lunch":{"a":False,"b":False},"dinner":{"a":False,"b":True}})
        self.assertTrue(out["days"][1]["attendance"]["breakfast"]["b"])
        self.assertEqual(out["days"][0]["note"],"Notiz")
        self.assertEqual(out["days"][0]["note_recipes"][0]["recipe_id"],rid)
        self.assertEqual(out["days"][0]["meals"]["dinner"]["recipe_id"],rid)
        later=self.call(week="2027-01-25")
        self.assertFalse(later["days"][6]["attendance"]["breakfast"]["b"])
        self.assertTrue(later["days"][6]["attendance"]["dinner"]["b"])
        before=self.call()
        with self.assertRaises(ValueError):
            self.call("attendance_import",{"person":"b","days":[{"date":self.week,"breakfast":True},{"date":"2027-02-30","lunch":False}]})
        self.assertEqual(self.call(),before)
        with self.assertRaises(ValueError):
            self.call("attendance_import",{"person":"a","days":[{"date":self.week,"lunch":"away"}]})
        self.assertEqual(self.call(),before)

    def test_schema3_migration_dynamic_people(self):
        day=self.week
        with self.store.connect(True) as db:
            db.execute("INSERT INTO attendance(day,a,b,note) VALUES(?,0,1,'Alt-Notiz')",(day,))
            db.execute("INSERT INTO meal_attendance(day,slot,a,b) VALUES(?,'lunch',1,0)",(day,))
            db.execute("INSERT INTO meta(key,value) VALUES('person_a','Robin'),('person_b','Kim')")
            db.execute("DROP TABLE person_attendance")
            db.execute("DROP TABLE person")
            db.execute("UPDATE meta SET value='3' WHERE key='schema'")
        self.store.initialize()
        out=self.call()
        self.assertEqual(out["days"][0]["attendance"]["breakfast"],{"a":False,"b":True})
        self.assertEqual(out["days"][0]["attendance"]["lunch"],{"a":True,"b":False})
        self.assertEqual(out["days"][0]["note"],"Alt-Notiz")
        people=out["settings"]["people"]
        self.assertEqual([p["name"] for p in people],["Robin","Kim"])
        people += [{"id":None,"name":"Kind 1","active":True,"notify":""},{"id":None,"name":"Kind 2","active":True,"notify":""}]
        out=self.call("settings",{"people":people})
        people=out["settings"]["people"]
        self.assertEqual(len(people),4)
        self.assertEqual(sum(out["days"][0]["attendance"]["lunch"].values()),3)
        pid=people[2]["id"]
        out=self.call("attendance_import",{"person":pid,"days":[{"date":day,"dinner":False}]})
        self.assertFalse(out["days"][0]["attendance"]["dinner"][pid])
        for p in people:
            p["active"]=p["id"]==pid
        out=self.call("settings",{"people":people})
        self.assertEqual(out["days"][0]["attendance"]["dinner"],{pid:False})
        self.assertEqual(out["days"][0]["attendance"]["breakfast"],{pid:True})
        people[0]["active"]=True
        out=self.call("settings",{"people":people})
        self.assertEqual(out["days"][0]["attendance"]["breakfast"],{"a":False,pid:True})
        for p in people:p["active"]=False
        with self.assertRaises(ValueError):self.call("settings",{"people":people})

    def test_grouped_shopping_stock_units_categories_and_week_status(self):
        ingredients=[
            {"name":"Weizenmehl 550","amount":500,"unit":"g"},{"name":"Weizenmehl 550","amount":1,"unit":"kg"},
            {"name":"Roggenmehl","amount":250,"unit":"g"},
            {"name":"Olivenöl","amount":1,"unit":"EL"},{"name":"Olivenöl","amount":100,"unit":"ml"},
            {"name":"Salz","amount":2,"unit":"g"},{"name":"Speisesalz","amount":3,"unit":"Gramm"},
            {"name":"Pfeffer","amount":None,"unit":""},{"name":"Pfeffer","amount":None,"unit":""},
            {"name":"Tomate","amount":1,"unit":"Stk."},{"name":"Tomaten","amount":2,"unit":"Stück"},
        ]
        out=self.call("recipe",{"name":"Einkaufstest","categories":["dinner"],"servings":2,"ingredients":ingredients})
        rid=next(r["id"] for r in out["recipes"] if r["name"]=="Einkaufstest")
        out=self.call("meal",{"day":self.week,"slot":"dinner","recipe_ids":[rid]})
        by={p["key"]:p for p in out["shopping_grouped"]}
        self.assertEqual(by["weizenmehl 550"]["quantities"],[{"amount":1.5,"unit":"kg"}])
        self.assertEqual(by["roggenmehl"]["quantities"],[{"amount":250,"unit":"g"}])
        self.assertEqual(by["olivenöl"]["quantities"],[{"amount":115,"unit":"ml"}])
        self.assertEqual(by["salz"]["quantities"],[{"amount":5,"unit":"g"}])
        self.assertEqual(by["pfeffer"]["unknown_count"],2)
        self.assertEqual(by["tomate"]["quantities"],[{"amount":3,"unit":"Stk."}])
        self.assertEqual(by["tomate"]["category"],"Obst & Gemüse")
        self.assertEqual(by["salz"]["status"],"available")
        self.assertEqual(by["tomate"]["status"],"buy")
        out=self.call("shopping_item",{"key":"tomate","status":"done"})
        self.assertEqual(next(p["status"] for p in out["shopping_grouped"] if p["key"]=="tomate"),"done")
        out=self.call("shopping_product",{"key":"tomate","category":"Sonstiges","stock":True,"week":self.week})
        self.assertEqual(next(p["status"] for p in out["shopping_grouped"] if p["key"]=="tomate"),"done")
        out=self.call("meal",{"day":"2027-01-11","slot":"dinner","recipe_ids":[rid]},week="2027-01-11")
        p=next(p for p in out["shopping_grouped"] if p["key"]=="tomate")
        self.assertEqual((p["category"],p["status"]),("Sonstiges","available"))
        out=self.call("shopping_item",{"key":"salz","status":"buy"})
        self.assertEqual(next(p["status"] for p in out["shopping_grouped"] if p["key"]=="salz"),"buy")

    def test_season_strict_and_manual_override(self):
        for r in self.call()["recipes"]:
            self.call("archive",{"id":r["id"],"archived":True})
        out=self.call("recipe",{"name":"Butternut-Kürbis-Suppe","categories":["dinner"],"ingredients":[{"name":"Kürbis","amount":500,"unit":"g"}]})
        r=next(r for r in out["recipes"] if r["name"]=="Butternut-Kürbis-Suppe")
        self.assertEqual(r["effective_season"],[9,10,11])
        self.assertEqual(mod.season_weight(r,7),0)
        self.assertEqual(mod.season_weight(r,10),3)
        summer="2027-07-05"
        out=self.call("generate",{"fill_only":True,"target":{"day":summer,"slot":"dinner"}},week=summer)
        self.assertIsNone(out["days"][0]["meals"]["dinner"]["recipe_id"])
        autumn="2027-10-04"
        out=self.call("generate",{"fill_only":True,"target":{"day":autumn,"slot":"dinner"}},week=autumn)
        self.assertEqual(out["days"][0]["meals"]["dinner"]["recipe_id"],r["id"])
        self.call("recipe",{**r,"season_mode":"all","season_months":[]})
        out=self.call("generate",{"fill_only":True,"target":{"day":summer,"slot":"dinner"}},week=summer)
        self.assertEqual(out["days"][0]["meals"]["dinner"]["recipe_id"],r["id"])

    def test_reminder_due_one_delivery_per_recipient_and_restart(self):
        from datetime import datetime,timezone,timedelta
        people=self.call()["settings"]["people"]
        for p in people:p["notify"]="mobile_app_"+p["id"]
        self.call("settings",{"people":people})
        out=self.call("recipe",{"name":"Brot Rezept","categories":["breakfast"],"ingredients":[]})
        rid=next(r["id"] for r in out["recipes"] if r["name"]=="Brot Rezept")
        self.call("day_note",{"day":self.week,"note":"Brot backen","recipes":[{"recipe_id":rid,"shopping":False}],"reminder":{"enabled":True,"days_before":1,"time":"18:00","recipients":["a","b"]}})
        before=datetime(2027,1,3,17,59,tzinfo=timezone.utc)
        self.assertEqual(self.store.collect_due_reminders(before),[])
        due=before+timedelta(minutes=1)
        tasks=self.store.collect_due_reminders(due)
        self.assertEqual(len(tasks),2)
        self.assertIn("Brot backen",tasks[0]["message"])
        self.assertIn("Brot Rezept",tasks[0]["message"])
        first=tasks[0]
        self.store.mark_reminder_sent(first["day"],first["revision"],first["person"])
        reopened=MealStore(self.store.path);reopened.initialize()
        self.assertEqual(reopened.collect_due_reminders(due+timedelta(minutes=1)),[])
        retry=reopened.collect_due_reminders(due+timedelta(minutes=11))
        self.assertEqual(len(retry),1)
        self.assertNotEqual(retry[0]["person"],first["person"])
        reopened.mark_reminder_sent(retry[0]["day"],retry[0]["revision"],retry[0]["person"])
        self.assertEqual(reopened.collect_due_reminders(due+timedelta(hours=1)),[])
        self.assertEqual(len(self.call()["days"][0]["reminder"]["sent"]),2)
        self.assertEqual(reopened.collect_due_reminders(due+timedelta(days=3)),[])

    def test_delete_recipe_unlinks_without_deleting_other_components(self):
        out=self.call("recipe",{"name":"Delete Me","categories":["dinner"],"ingredients":[]})
        a=next(r["id"] for r in out["recipes"] if r["name"]=="Delete Me")
        b=out["recipes"][0]["id"]
        if a==b:b=out["recipes"][1]["id"]
        self.call("meal",{"day":self.week,"slot":"dinner","recipe_ids":[a,b],"title":"Titel bleibt"})
        self.call("day_note",{"day":self.week,"note":"Notiz bleibt","recipes":[{"recipe_id":a}]})
        with self.assertRaises(ValueError):self.call("delete_recipe",{"id":a})
        out=self.call("delete_recipe",{"id":a,"force":True})
        self.assertNotIn(a,[r["id"] for r in out["recipes"]])
        self.assertEqual(out["days"][0]["meals"]["dinner"]["recipe_ids"],[b])
        self.assertEqual(out["days"][0]["meals"]["dinner"]["title"],"Titel bleibt")
        self.assertEqual(out["days"][0]["note"],"Notiz bleibt")
        self.assertEqual(out["days"][0]["note_recipes"],[])

    def test_seed_once(self):
        first = self.call(week="2026-12-28")
        self.assertEqual(len(first["days"]), 7)
        self.assertEqual(sum(m["recipe_id"] is not None for d in first["days"] for m in d["meals"].values()), 18)
        self.store.initialize()
        self.assertEqual(len(first["recipes"]), len(self.call(week="2026-12-28")["recipes"]))

    def test_manual_recipe_persistence_and_scaling(self):
        out = self.call("recipe", {"name":"Testgericht","categories":["dinner"],"servings":2,"calories":430,
                                    "ingredients":[{"name":"Reis","amount":200,"unit":"g"},{"name":"Salz","amount":None,"unit":""}]})
        rid = next(r["id"] for r in out["recipes"] if r["name"]=="Testgericht")
        self.call("meal", {"day":self.week,"slot":"dinner","recipe_id":rid})
        self.call("meal", {"day":"2027-01-05","slot":"dinner","recipe_id":rid,"portions":3})
        self.call("attendance", {"day":self.week,"person":"b","home":False})
        out = self.call()
        self.assertEqual(next(x for x in out["shopping"] if x["name"]=="Reis")["amount"],400)
        self.assertIsNone(next(x for x in out["shopping"] if x["name"]=="Salz")["amount"])
        self.assertEqual(next(r for r in out["recipes"] if r["id"]==rid)["calories"],430)
        self.call("attendance",{"day":self.week,"person":"a","home":False})
        self.assertEqual(next(x for x in self.call()["shopping"] if x["name"]=="Reis")["amount"],300)
        reopened = MealStore(self.store.path)
        reopened.initialize()
        self.assertEqual(reopened.request("get", self.week, {})["days"][0]["meals"]["dinner"]["recipe_id"],rid)

    def test_wuerfeln_locks_no_presence_categories(self):
        seed = self.call(week="2026-12-28")
        rid = seed["days"][0]["meals"]["lunch"]["recipe_id"]
        self.call("meal", {"day":self.week,"slot":"lunch","recipe_id":rid,"locked":True})
        for p in ("a","b"):
            self.call("attendance", {"day":"2027-01-05","person":p,"home":False})
        out = self.call("generate", {"fill_only":False,"gap":14})
        self.assertEqual(out["days"][0]["meals"]["lunch"]["recipe_id"],rid)
        self.assertTrue(out["days"][0]["meals"]["lunch"]["locked"])
        self.assertTrue(all(m["recipe_id"] is None for m in out["days"][1]["meals"].values()))
        recipes = {r["id"]:r for r in out["recipes"]}
        for day in out["days"]:
            for slot,m in day["meals"].items():
                if m["recipe_id"]:
                    self.assertTrue(mod.recipe_fits_slot(recipes[m["recipe_id"]],slot))

    def test_per_meal_attendance_shopping_history_and_restart(self):
        out = self.call("recipe", {"name":"Mehrfachgericht","categories":list(mod.MEALS),
            "servings":2,"ingredients":[{"name":"Reis","amount":200,"unit":"g"}]})
        rid = next(r["id"] for r in out["recipes"] if r["name"]=="Mehrfachgericht")
        for slot in mod.MEALS:
            self.call("meal", {"day":self.week,"slot":slot,"recipe_id":rid})
        # A is away all day; B is home at breakfast and lunch only.
        self.call("attendance", {"day":self.week,"person":"a","home":False})
        out = self.call("attendance", {"day":self.week,"person":"b","slot":"dinner","home":False})
        self.assertEqual(out["days"][0]["attendance"], {
            "breakfast":{"a":False,"b":True}, "lunch":{"a":False,"b":True},
            "dinner":{"a":False,"b":False}})
        self.assertEqual(out["shopping"][0]["amount"],200)
        hist = next(r for r in out["recipes"] if r["id"]==rid)["history"]
        self.assertEqual({h["slot"] for h in hist},{ "breakfast", "lunch"})
        self.assertEqual(out["days"][0]["meals"]["dinner"]["recipe_id"],rid)
        # Explicit portions override attendance only when at least one person is home.
        self.call("meal", {"day":self.week,"slot":"dinner","recipe_id":rid,"portions":4})
        out = self.call("meal", {"day":self.week,"slot":"lunch","recipe_id":rid,"portions":3})
        self.assertEqual(out["shopping"][0]["amount"],400)
        reopened = MealStore(self.store.path)
        reopened.initialize()
        self.assertEqual(reopened.request("get", self.week, {}),out)
        # Bulk change for A must not overwrite B's dinner setting.
        out = self.call("attendance", {"day":self.week,"person":"a","home":True})
        self.assertEqual(out["days"][0]["attendance"]["dinner"], {"a":True,"b":False})
        self.assertEqual(out["shopping"][0]["amount"],900)
        self.call("attendance", {"day":self.week,"person":"a","slot":"breakfast","home":False})
        out = self.call("attendance", {"day":self.week,"person":"a","home":True})
        self.assertTrue(all(x["a"] for x in out["days"][0]["attendance"].values()))
        self.assertFalse(out["days"][0]["attendance"]["dinner"]["b"])

    def test_generate_skips_only_absent_meal_and_single_roll(self):
        for p in ("a","b"):
            self.call("attendance", {"day":self.week,"person":p,"slot":"dinner","home":False})
        # Even an existing unfilled/effective-off slot is ignored by the single-meal generator.
        out = self.call("generate", {"fill_only":False,"target":{"day":self.week,"slot":"dinner"}})
        self.assertIsNone(out["days"][0]["meals"]["dinner"]["recipe_id"])
        out = self.call("generate", {"fill_only":False})
        self.assertIsNotNone(out["days"][0]["meals"]["breakfast"]["recipe_id"])
        self.assertIsNotNone(out["days"][0]["meals"]["lunch"]["recipe_id"])
        self.assertIsNone(out["days"][0]["meals"]["dinner"]["recipe_id"])
        self.assertTrue(all(m["recipe_id"] is not None for m in out["days"][1]["meals"].values()))
        # Mark B home for dinner only; single roll can now fill it.
        self.call("attendance", {"day":self.week,"person":"b","slot":"dinner","home":True})
        out = self.call("generate", {"fill_only":False,"target":{"day":self.week,"slot":"dinner"}})
        self.assertIsNotNone(out["days"][0]["meals"]["dinner"]["recipe_id"])

    def test_upgrade_v1_preserves_daily_flags_and_existing_data(self):
        # The schema 1 layout is identical except for the additive meal_attendance table.
        self.call("attendance", {"day":self.week,"person":"a","home":False})
        self.call("day_note", {"day":self.week,"note":"Hamburg"})
        self.call("settings", {"person_a":"Robin","person_b":"Kim"})
        before = self.call("meal", {"day":self.week,"slot":"lunch","new_name":"Suppe","locked":True})
        with self.store.connect(True) as db:
            db.execute("DROP TABLE meal_attendance")
            db.execute("UPDATE meta SET value='1' WHERE key='schema'")
        self.store.initialize()
        out = self.call()
        self.assertEqual(out,before)
        self.assertEqual(out["days"][0]["note"],"Hamburg")
        self.assertEqual([p["name"] for p in out["settings"]["people"]],["Robin","Kim"])
        self.assertTrue(all(x=={"a":False,"b":True} for x in out["days"][0]["attendance"].values()))
        self.assertEqual(out["days"][1]["attendance"]["dinner"],{"a":True,"b":True})
        out = self.call("attendance", {"day":self.week,"person":"a","slot":"dinner","home":True})
        self.store.initialize()
        self.assertEqual(self.call(),out)
        self.assertFalse(out["days"][0]["attendance"]["lunch"]["a"])
        self.assertTrue(out["days"][0]["attendance"]["dinner"]["a"])
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0],"7")

    def test_move_swap_and_lock(self):
        data = self.call("meal",{"day":self.week,"slot":"dinner","new_name":"A"})
        a = data["days"][0]["meals"]["dinner"]["recipe_id"]
        data = self.call("meal",{"day":"2027-01-05","slot":"dinner","new_name":"B"})
        b = data["days"][1]["meals"]["dinner"]["recipe_id"]
        args = {"from_day":self.week,"from_slot":"dinner","to_day":"2027-01-05","to_slot":"dinner"}
        out = self.call("move",args)
        self.assertEqual(out["days"][0]["meals"]["dinner"]["recipe_id"],b)
        self.assertEqual(out["days"][1]["meals"]["dinner"]["recipe_id"],a)
        self.call("meal",{"day":self.week,"slot":"dinner","recipe_id":b,"locked":True})
        with self.assertRaises(ValueError):
            self.call("move",args)

    def test_photo_and_archive(self):
        photo = "data:image/jpeg;base64,/9j/2Q=="
        r = self.call("recipe",{"name":"Foto","categories":["dinner"],"photo":photo})
        item = next(x for x in r["recipes"] if x["name"]=="Foto")
        self.assertTrue(item["has_photo"])
        self.assertNotIn("photo",item)
        self.assertEqual(self.call("photo",{"id":item["id"]})["photo"],photo)
        self.call("archive", {"id":item["id"],"archived":True})
        result = self.call("generate",{"fill_only":True})
        self.assertNotIn(item["id"],[m["recipe_id"] for d in result["days"] for m in d["meals"].values()])

    def test_panel_settings_persist_without_changing_plan(self):
        before = self.call(week="2026-12-28")
        self.assertEqual([p["name"] for p in before["settings"]["people"]],["Person A","Person B"])
        after = self.call("settings",{"person_a":" Test A ","person_b":"Test B"},week="2026-12-28")
        self.assertEqual([p["name"] for p in after["settings"]["people"]],["Test A","Test B"])
        self.assertEqual(after["days"],before["days"])
        self.assertEqual(after["recipes"],before["recipes"])
        reopened = MealStore(self.store.path)
        reopened.initialize()
        self.assertEqual(reopened.request("get", self.week, {})["settings"],after["settings"])
        with self.assertRaises(ValueError):
            self.call("settings",{"person_a":"x"*61,"person_b":"Test B"})
        self.assertEqual(self.call()["settings"],after["settings"])

    def test_input_validation(self):
        with self.assertRaises(ValueError):
            self.call(week="2027-01-05")
        with self.assertRaises(ValueError):
            self.call("attendance",{"day":"2027-01-05","person":"a; DROP TABLE meal","home":True})
        with self.assertRaises(ValueError):
            self.call("attendance",{"day":self.week,"person":"a","slot":"invalid","home":True})
        with self.assertRaises(ValueError):
            self.call("attendance",{"day":self.week,"person":"a","slot":"breakfast","home":1})
        with self.assertRaises(ValueError):
            self.call("recipe",{"name":"X","categories":["breakfast"],"calories":-1})
        with self.assertRaises(ValueError):
            self.call("recipe",{"name":"X","categories":["breakfast"],"photo":"data:text/html;base64,abc"})
        with self.assertRaises(ValueError):
            self.call("meal",{"day":"2027-02-01","slot":"dinner","new_name":"X"})

if __name__=="__main__":
    unittest.main()
