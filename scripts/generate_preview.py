"""Render actual dashboard screenshots with synthetic SQLite data and a mock HA host."""
from datetime import date, datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import random
import os
import shutil
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
component = root / "custom_components" / "essensplanung"
output = root / "docs" / "preview"
output.mkdir(parents=True, exist_ok=True)
source = component / "frontend" / "essensplanung-panel.js"
spec = importlib.util.spec_from_file_location("preview_store", component / "store.py")
store_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(store_module)
week = store_module.SEED_WEEK
random.seed(120)

# Reproduce the HA icon element with the same Material Design Icons paths.
icons = sorted(set(re.findall(r"mdi:[a-z0-9-]+", source.read_text())))
js = """
import * as mdi from '@mdi/js';
const names = JSON.parse(process.argv[1]);
const map = {};
for (const name of names) {
  const prop = 'mdi' + name.slice(4).split('-').map(x=>x[0].toUpperCase()+x.slice(1)).join('');
  map[name] = mdi[prop] || mdi.mdiHelpCircleOutline;
}
console.log(JSON.stringify(map));
"""
# CI installs the official @mdi/js assets. Explicit local smoke mode
# exercises the actual UI without using those assets or publishing screenshots.
if os.environ.get("EP_PREVIEW_SMOKE") == "1":
    icon_paths = "{}"
    output = root.parent / "preview-smoke-v1.2.4"
    output.mkdir(exist_ok=True)
else:
    icon_paths = subprocess.check_output(
        ["node", "--input-type=module", "-e", js, json.dumps(icons)], cwd=root, text=True
    ).strip()
icon_js = """
const paths = """ + icon_paths + """;
class PreviewIcon extends HTMLElement {
  connectedCallback(){
    if (this.shadowRoot) return;
    this.attachShadow({mode:'open'});
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 24 24');
    svg.setAttribute('aria-hidden','true');
    const path=document.createElementNS('http://www.w3.org/2000/svg','path');
    path.setAttribute('d', paths[this.getAttribute('icon')] || '');
    path.setAttribute('fill','currentColor');
    svg.append(path);
    const style=document.createElement('style');
    style.textContent=':host{display:inline-flex;width:var(--mdc-icon-size,24px);height:var(--mdc-icon-size,24px);align-items:center;justify-content:center;flex:none}svg{width:100%;height:100%;display:block}';
    this.shadowRoot.append(style,svg);
  }
}
customElements.define('ha-icon',PreviewIcon);
"""

with tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
    store = store_module.MealStore(Path(temp) / "preview.sqlite3")
    store.today = lambda: date.fromisoformat(week)
    store.initialize(seed_demo=True, initial_people=["Alex", "Sam"])
    def request(action, payload):
        return store.request(action, week, payload)
    # Fictional ingredient amounts just for the demonstration. No personal data.
    ingredients = {
        "Pizza": [("Weizenmehl",300,"g"),("Tomaten",200,"g"),("Mozzarella",150,"g"),("Olivenöl",15,"ml")],
        "Porridge":[("Haferflocken",100,"g"),("Milch",300,"ml"),("Apfel",2,"Stk")],
        "Linseneintopf":[("Linsen",200,"g"),("Karotten",200,"g"),("Zwiebel",1,"Stk")],
        "Gemüseomelett":[("Eier",4,"Stk"),("Paprika",1,"Stk"),("Spinat",100,"g")],
        "Vollkornbrot":[("Roggenmehl",450,"g"),("Wasser",300,"ml"),("Salz",8,"g")],
        "Ofenkartoffeln":[("Kartoffeln",500,"g"),("Quark",200,"g"),("Olivenöl",15,"ml")],
        "Rührei":[("Eier",4,"Stk"),("Brot",4,"Scheiben")],
        "Gemüsesuppe":[("Karotten",200,"g"),("Kartoffeln",250,"g"),("Lauch",100,"g")],
        "Pasta mit Pesto":[("Nudeln",250,"g"),("Pesto",80,"g")],
        "Couscous-Salat":[("Couscous",180,"g"),("Gurke",1,"Stk"),("Tomaten",200,"g")],
        "Gemüse-Curry":[("Reis",200,"g"),("Paprika",1,"Stk"),("Kichererbsen",250,"g")],
        "Kartoffel-Lauch-Suppe":[("Kartoffeln",400,"g"),("Lauch",200,"g")],
        "Ofengemüse":[("Karotten",250,"g"),("Zucchini",1,"Stk"),("Olivenöl",20,"ml")]
    }
    for recipe in request("get", {})["recipes"]:
        items = ingredients.get(recipe["name"], [])
        request("recipe", {
            "id": recipe["id"], "name": recipe["name"], "categories": recipe["categories"], "servings": 2,
            "ingredients": [{"name":name,"amount":amount,"unit":unit} for name,amount,unit in items],
            "instructions": "Zutaten vorbereiten. Nach Rezept zubereiten und servieren.",
            "favorite": recipe["name"] in ("Porridge", "Pizza", "Gemüse-Curry"),
            # Invented numbers solely to exercise the nutrition UI.
            "calories": 310 + (recipe["id"] % 5) * 70,
            "details":{"prep_minutes":10+(recipe["id"]%4)*10,"cook_minutes":20,
                       "protein":18,"carbs":42,"fat":12,"fiber":6},
        })
    for day, person, slots in [
        ("2026-12-28","b",["breakfast","lunch"]),
        ("2026-12-29","a",["lunch"]),
        ("2026-12-30","b",["dinner"]),
        ("2026-12-31","a",["dinner"]),
        ("2026-12-31","b",["dinner"]),
        ("2027-01-02","b",["breakfast","lunch"])
    ]:
        for slot in slots:
            request("attendance", {"day":day,"person":person,"slot":slot,"home":False})
    request("meal", {"day":"2026-12-31","slot":"dinner","kind":"event","title":"Bei Freunden","event_type":"friends"})
    for name,categories,meal_type,breakfast_rule,items in [
        ("Brotzeit mit Käse",["lunch","dinner"],"to_go","auto",[("Käse",100,"g"),("Gurke",1,"Stk")]),
        ("Bircher-Müsli",["breakfast"],"to_go","everyday",[("Haferflocken",100,"g"),("Apfel",2,"Stk"),("Joghurt",200,"g")]),
        ("Joghurt-Shake",["lunch","dinner"],"to_go","auto",[("Joghurt",250,"g"),("Banane",2,"Stk")]),
        ("Schnelles Gemüseomelett",["lunch","dinner"],"quick","auto",[("Eier",4,"Stk"),("Paprika",1,"Stk")]),
        ("Frühstück mit Brötchen und Ei",["breakfast"],"quick","weekend",[("Brötchen",4,"Stk"),("Eier",2,"Stk")]),
    ]:
        request("recipe",{"name":name,"categories":categories,"servings":2,"calories":340,"details":{"meal_type":meal_type,"breakfast_rule":breakfast_rule,
                          "prep_minutes":10,"protein":16,"carbs":35,"fat":10,"fiber":4,
                          **({"prepared_side":"Vollkornbrot"} if name=="Brotzeit mit Käse" else {})},
                          "ingredients":[{"name":n,"amount":a,"unit":u} for n,a,u in items]})
    people=request("get",{})["settings"]["people"]
    people[1]["packed_slots"]=["lunch"]
    people[0]["nutrition"]={"target":2400,"margin":200,"show":True,"consider":True,"macros":True}
    people[1]["nutrition"]={"target":2000,"margin":200,"show":True,"consider":False,"macros":False}
    request("settings",{"people":people,"planning":{"time_budgets":[35,35,30,30,40,90,90],"reuse_fresh":True}})
    request("generate",{"fill_only":False,"gap":14})
    data=request("get",{})
    bread=next(r for r in data["recipes"] if r["name"]=="Vollkornbrot")
    # Prepare a planned bread batch and a real frozen batch; no private data.
    bread["details"]["portable_leftovers"]=True
    request("recipe",bread)
    request("day_note", {"day":"2026-12-30","note":"Brot vorbereiten","recipes":[{"recipe_id":bread["id"],"shopping":True,"portions":6}]})
    bread_batch=request("prepared_batch",{"operation":"save","recipe_id":bread["id"],"quantity":6,"location":"pantry",
                   "ready_on":"2026-12-30","origin_day":"2026-12-30","planned":True,"note":"Demo: Brot für spätere Brotzeiten"})
    bread_id=next(x["id"] for x in bread_batch["prepared_batches"] if x["recipe_id"]==bread["id"])
    by_name={r["name"]:r for r in request("get",{})["recipes"]}
    soup=by_name["Gemüsesuppe"]
    request("prepared_batch",{"operation":"save","recipe_id":soup["id"],"quantity":4,"location":"freezer","ready_on":"2026-12-27","note":"Demo: vorbereitet"})
    request("meal",{"day":"2026-12-31","slot":"lunch","recipe_id":by_name["Brotzeit mit Käse"]["id"],"prepared_id":bread_id})
    request("pantry",{"name":"Weizenmehl","quantity":2.5,"unit":"kg","minimum":0.5,"status":"enough"})
    request("pantry",{"name":"Paprika","quantity":2,"unit":"Stk","best_before":"2027-01-02","status":"unknown"})
    request("recipe_rating",{"id":soup["id"],"person":"a","rating":5})
    for name,pid,rating in [("Porridge","a",4),("Brotzeit mit Käse","b",1),("Gemüse-Curry","b",5),("Bircher-Müsli","a",4)]:
        request("recipe_rating",{"id":by_name[name]["id"],"person":pid,"rating":rating})
    # Demonstrate genuine stored dates and the truthful unknown state of migrated recipes.
    with store.connect(True) as db:
        db.execute("UPDATE recipe SET created_at='2026-12-28T10:00:00+00:00' WHERE id%3=0")
        db.execute("UPDATE recipe SET created_at='2026-12-30T15:00:00+00:00' WHERE id%3=1")
        db.execute("UPDATE recipe SET created_at=NULL WHERE id%3=2 OR name='Porridge'")
    request("shopping_manual", {"name":"Küchenrolle","quantity":2,"unit":"Stk"})
    # Use the standard installed Chrome on GitHub runners if available.
    chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chromium")
    browser = p.chromium.launch(headless=True, executable_path=chrome, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1600,"height":1240},device_scale_factor=1,locale="de-DE",timezone_id="Europe/Berlin")
    # Deterministic browser date and an isolated local storage origin.
    page.route("https://essensplanung-preview.invalid/", lambda route: route.fulfill(status=200, content_type="text/html", body="<html></html>"))
    page.goto("https://essensplanung-preview.invalid/")
    page.clock.set_fixed_time(datetime(2027,1,1,12,tzinfo=timezone.utc))
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.expose_function("mealRequest", lambda q: {"services": []} if q["action"] == "notify_services" else store.request(q["action"],q["week"],q.get("data",{})))
    page.set_content("""<!doctype html><html lang="de"><head><meta charset="utf-8"><style>
    html,body{height:100%;margin:0;font:15px Arial,sans-serif;background:#141615;color:#ebefed;
    --primary-background-color:#141615;--primary-text-color:#ebefed;--secondary-text-color:#a1aba5;
    --card-background-color:#202422;--secondary-background-color:#262b28;--divider-color:#3a443e;
    --paper-font-body1_-_font-family:Arial,sans-serif;color-scheme:dark}
    </style></head><body><essensplanung-panel></essensplanung-panel></body></html>""")
    page.add_script_tag(content=icon_js)
    page.add_script_tag(path=str(source))
    page.evaluate("""week=>{const panel=document.querySelector('essensplanung-panel');panel.week=week;
      panel.panel={config:{}};panel.narrow=false;panel.hass={callWS:q=>window.mealRequest(q)};}""",week)
    page.locator(".week-table").wait_for(timeout=15000)
    page.screenshot(path=str(output/"wochenplan.png"), animations="disabled")
    page.locator(".nutrition-panel").screenshot(path=str(output/"ernaehrung.png"),animations="disabled")
    page.get_by_role("button",name="Einstellungen",exact=True).click()
    page.locator('input[data-field="nutrition_target"]').first.wait_for()
    page.locator("dialog").screenshot(path=str(output/"einstellungen.png"),animations="disabled")
    page.locator(".planning-budgets").scroll_into_view_if_needed()
    page.locator("dialog").screenshot(path=str(output/"planungsregeln.png"),animations="disabled")
    # Verify graphical settings persistence including per-day budget and optional nutrients.
    page.locator('input[data-field="nutrition_target"]').first.fill("2450")
    page.locator('input[data-budget="0"]').fill("45")
    page.get_by_role("button",name="Speichern",exact=True).click()
    page.locator("dialog").wait_for(state="hidden")
    settings=request("get",{})["settings"]
    assert settings["people"][0]["nutrition"]["target"]==2450 and settings["planning"]["time_budgets"][0]==45
    page.get_by_role("button",name="Woche würfeln",exact=True).click()
    page.locator('select[name="recipe_pool"]').select_option("rated")
    page.locator("dialog").screenshot(path=str(output/"wuerfeln.png"),animations="disabled")
    page.get_by_role("button",name="Schließen",exact=True).click()
    page.locator('[data-act="edit-meal"][data-day="2026-12-31"][data-slot="lunch"][title="Mahlzeit bearbeiten"]').click()
    page.locator('select[name="prepared_id"]').scroll_into_view_if_needed()
    page.locator("dialog").screenshot(path=str(output/"mealprep.png"),animations="disabled")
    assert page.locator('select[name="prepared_id"]').input_value()==bread_id
    page.get_by_role("button",name="Schließen",exact=True).click()
    page.get_by_role("button",name="Vorräte",exact=True).click()
    page.locator(".prepared-panel").filter(has_text="Vorbereitete Portionen").wait_for()
    page.screenshot(path=str(output/"vorraete.png"),animations="disabled")
    page.locator('[data-act="batch-edit"][data-id="'+bread_id+'"]').click()
    page.locator("dialog").screenshot(path=str(output/"charge.png"),animations="disabled")
    assert page.locator('input[name="planned"]').is_checked()
    page.get_by_role("button",name="Schließen",exact=True).click()
    page.get_by_role("button",name="Charge hinzufügen").click()
    page.locator('select[name="recipe_id"]').select_option(str(soup["id"]))
    page.locator('input[name="quantity"]').fill("3")
    page.locator('input[name="ready_on"]').fill("2026-12-28")
    page.get_by_role("button",name="Speichern",exact=True).click()
    page.locator("dialog").wait_for(state="hidden")
    assert len(request("get",{})["prepared_batches"])==3
    page.get_by_role("button",name="Rezepte",exact=True).click()
    page.locator(".recipegrid").wait_for()
    page.screenshot(path=str(output/"rezepte.png"),animations="disabled")
    page.get_by_role("button",name="Liste",exact=True).click()
    page.locator(".recipe-list").wait_for()
    page.locator("#recipe-sort").select_option("newest")
    assert page.get_by_role("columnheader",name="Hinzugefügt am").is_visible()
    page.screenshot(path=str(output/"rezepte-liste.png"),animations="disabled")
    page.locator("#recipe-favorites").select_option("rated")
    assert page.locator(".recipe-list tbody tr").count()==5
    page.screenshot(path=str(output/"rezepte-favoriten.png"),animations="disabled")
    page.locator("#recipe-added").select_option("unknown")
    assert page.locator(".recipe-list tbody").get_by_text("Unbekannt",exact=True).count()>0
    page.locator("#recipe-added").select_option("all")
    page.locator("#recipe-favorites").select_option("all")
    page.get_by_role("button",name="Kacheln",exact=True).click()
    page.get_by_role("button",name="Einkaufsliste",exact=True).click()
    page.locator(".shop-page").wait_for()
    page.screenshot(path=str(output/"einkaufsliste.png"),animations="disabled")
    page.get_by_role("button",name="Anleitung",exact=True).click()
    page.locator(".help-page").wait_for()
    page.get_by_text("Zeitbudget, Bewertungen und Entscheidungslogik",exact=True).click()
    page.screenshot(path=str(output/"anleitung.png"),animations="disabled")
    # Real browser smoke test for the new controls and their stored values.
    page.get_by_role("button", name="Rezepte", exact=True).click()
    card=page.locator(".recipe-card").filter(has_text="Brotzeit mit Käse")
    card.get_by_role("button",name="Bearbeiten",exact=True).click()
    page.locator("dialog").screenshot(path=str(output/"rezept-einstellungen.png"),animations="disabled")
    page.locator('select[name="meal_type"]').select_option("quick")
    page.locator('input[name="protein"]').fill("22")
    page.locator('select[name="breakfast_rule"]').select_option("weekday")
    page.get_by_role("button",name="Rezept speichern",exact=True).click()
    page.locator("dialog").wait_for(state="hidden")
    saved=next(r for r in request("get",{})["recipes"] if r["name"]=="Brotzeit mit Käse")
    assert saved["details"]["meal_type"]=="quick" and saved["details"]["breakfast_rule"]=="weekday" and saved["details"]["protein"]==22
    page.set_viewport_size({"width":390,"height":844})
    page.get_by_role("button",name="Wochenplan",exact=True).click()
    page.locator(".nutrition-panel").wait_for()
    page.screenshot(path=str(output/"mobil.png"),animations="disabled")
    page.get_by_role("button",name="Woche würfeln",exact=True).click()
    page.locator('select[name="recipe_pool"]').select_option("rated")
    page.get_by_role("button",name="Würfeln",exact=True).click()
    page.locator("dialog").wait_for(state="hidden")
    assert "Nur Favoriten" in page.locator("essensplanung-panel").inner_text() or page.get_by_text("Nur Favoriten:",exact=False).count()>0
    # Real end-to-end leftover wizard, including an explicit next-week change.
    store.today=lambda:date(2027,1,3)
    page.clock.set_fixed_time(datetime(2027,1,3,12,tzinfo=timezone.utc))
    source_recipe=by_name["Gemüse-Curry"]
    request("meal",{"day":"2027-01-03","slot":"dinner","recipe_id":source_recipe["id"]})
    result=request("recipe",{"name":"Reispfanne aus Resten","categories":["lunch","dinner"],"servings":2,"details":{"meal_type":"cook"},
        "ingredients":[{"name":"gekochter Reis","amount":400,"unit":"g"},{"name":"Paprika","amount":100,"unit":"g"}]})
    dest=next(r for r in result["recipes"] if r["name"]=="Reispfanne aus Resten")
    store.request("meal","2027-01-04",{"day":"2027-01-04","slot":"dinner","recipe_id":dest["id"]})
    page.set_viewport_size({"width":1600,"height":1240})
    page.evaluate("document.querySelector('essensplanung-panel').load()")
    page.locator('[data-act="leftover-register"][data-day="2027-01-03"][data-slot="dinner"]').click()
    page.get_by_role("button",name="Einzelne Zutat",exact=True).click()
    page.locator('input[name="name"]').fill("Reis")
    page.locator('input[name="quantity"]').fill("250")
    page.locator('input[name="best_before"]').fill("2027-01-04")
    page.locator("dialog").screenshot(path=str(output/"reste-erfassen.png"),animations="disabled")
    page.get_by_role("button",name="Speichern & einplanen",exact=True).click()
    page.locator('form[data-form="leftover-search"]').wait_for()
    page.locator('input[name="target_day"]').fill("2027-01-04")
    page.locator('select[name="recipe_pool"]').select_option("all")
    page.get_by_role("button",name="Passende Rezepte suchen",exact=True).click()
    page.locator('form[data-form="leftover-apply"]').wait_for()
    page.locator('button[data-act="leftover-select"]').filter(has_text="Reispfanne aus Resten").click()
    assert page.locator('#leftover-cover').input_value()=="250"
    assert "150 g" in page.locator("#leftover-remainder").inner_text()
    page.locator('input[name="replace"]').check()
    page.locator('input[name="confirmed"]').check()
    page.locator("dialog").screenshot(path=str(output/"reste-teilmenge.png"),animations="disabled")
    page.get_by_role("button",name="Rest & Mahlzeit einplanen",exact=True).click()
    page.locator(".week-table .leftover-badge").wait_for()
    assert "150 g" in page.locator(".week-table .leftover-badge").first.inner_text()
    target_result=store.request("get","2027-01-04",{})
    assert next(i for i in target_result["shopping"] if i["name"]=="gekochter Reis")["amount"]==150
    page.screenshot(path=str(output/"reste-wochenplan.png"),animations="disabled")
    page.get_by_role("button",name="Vorräte",exact=True).click()
    page.get_by_text("Zutatenreste",exact=True).wait_for()
    page.screenshot(path=str(output/"reste-vorrat.png"),animations="disabled")
    # 1.2.3: actual Sunday leftovers appear in the next week's stock bank.
    pizza=by_name["Pizza"]
    request("meal",{"day":"2027-01-03","slot":"lunch","recipe_id":pizza["id"]})
    registered=request("leftover",{"operation":"register","kind":"portion","source_day":"2027-01-03","source_slot":"lunch",
        "recipe_id":pizza["id"],"quantity":2,"location":"fridge","best_before":"2027-01-05"})
    pizza_stock=registered["leftover_focus"]["id"]
    request("leftover",{"operation":"register","kind":"ingredient","source_day":"2027-01-03","source_slot":"lunch",
        "name":"Paprika","quantity":100,"unit":"g","state":"raw","location":"fridge","best_before":"2027-01-05"})
    page.get_by_role("button",name="Wochenplan",exact=True).click()
    page.evaluate("document.querySelector('essensplanung-panel').load()")
    shelf=page.locator(".stock-bank")
    card=shelf.locator('[data-stock-id="'+pizza_stock+'"]')
    card.wait_for()
    assert "2 Portionen frei" in card.inner_text()
    assert shelf.get_by_text("Paprika",exact=True).is_visible()
    shelf.screenshot(path=str(output/"wochenplan-vorrat.png"),animations="disabled")
    bank=page.locator(".plan-recipe-bank")
    filter_select=page.locator("#bank-favorites")
    filter_select.select_option("rated")
    assert bank.get_by_role("button",name="Porridge ★",exact=False).count()==1
    assert bank.get_by_role("button",name="Reispfanne aus Resten",exact=False).count()==0
    assert page.evaluate("localStorage.getItem('essensplanung.week.recipeFilter')")=="rated"
    page.locator(".below").filter(has=filter_select).screenshot(path=str(output/"wochenplan-rezeptfilter.png"),animations="disabled")
    filter_select.select_option("unrated")
    assert bank.get_by_role("button",name="Porridge ★",exact=False).count()==0
    assert bank.get_by_role("button",name="Reispfanne aus Resten",exact=False).count()==1
    filter_select.select_option("all")
    # Tap/click path on mobile opens the same wizard without saving.
    page.set_viewport_size({"width":390,"height":844})
    card.click()
    assert page.locator('input[name="target_day"]').input_value()=="2027-01-04"
    page.get_by_role("button",name="Später einplanen",exact=True).click()
    page.set_viewport_size({"width":1600,"height":1240})
    # Native DragEvent with DataTransfer, against the actual shadow-DOM handlers.
    transfer=page.evaluate_handle("new DataTransfer()")
    card.dispatch_event("dragstart",{"dataTransfer":transfer})
    drop=page.locator('.mealbox[data-day="2027-01-05"][data-slot="dinner"]')
    drop.dispatch_event("dragover",{"dataTransfer":transfer})
    drop.dispatch_event("drop",{"dataTransfer":transfer})
    assert page.locator('input[name="target_day"]').input_value()=="2027-01-05"
    assert page.locator('select[name="target_slot"]').input_value()=="dinner"
    page.get_by_role("button",name="Zielmahlzeit prüfen",exact=True).click()
    page.locator('form[data-form="leftover-apply"]').wait_for()
    assert "2 fertige Portion(en) einplanen" in page.locator('form[data-form="leftover-apply"]').inner_text()
    page.locator('input[name="confirmed"]').check()
    page.locator("dialog").screenshot(path=str(output/"wochenplan-vorrat-dialog.png"),animations="disabled")
    page.get_by_role("button",name="Rest & Mahlzeit einplanen",exact=True).click()
    page.locator("dialog").wait_for(state="hidden")
    assert "Vorrat: 2 P." in drop.inner_text()
    assert card.count()==0
    reserved=store.request("get","2027-01-04",{})
    assert reserved["days"][1]["meals"]["dinner"]["prepared_covered"]==2
    assert next(b for b in reserved["prepared_batches"] if b["id"]==pizza_stock)["available"]==0
    assert not any(i["name"]=="Mozzarella" for i in reserved["shopping"])
    # 1.2.4: destructive week reset has a real preview, optional scope and
    # confirmation, and releases reservations without changing stock quantity.
    store.request("meal","2027-01-04",{"day":"2027-01-06","slot":"dinner","recipe_id":soup["id"],"locked":True})
    store.request("meal","2027-01-04",{"day":"2027-01-07","slot":"dinner","kind":"event","title":"Bei Freunden"})
    store.request("day_note","2027-01-04",{"day":"2027-01-04","note":"Brot vorbereiten"})
    page.evaluate("document.querySelector('essensplanung-panel').load()")
    page.locator('.mealbox[data-day="2027-01-07"][data-slot="dinner"]').get_by_text("Bei Freunden",exact=True).wait_for()
    page.get_by_role("button",name="Woche leeren",exact=True).click()
    page.get_by_role("button",name="Vorschau prüfen",exact=True).click()
    page.locator('form[data-form="clear-week-confirm"]').wait_for()
    assert "2 zu löschende Einträge · 2 bleiben erhalten" in page.locator("dialog").inner_text()
    page.locator("dialog").screenshot(path=str(output/"woche-leeren.png"),animations="disabled")
    # Cancel: the original plan must remain intact.
    page.get_by_role("button",name="Abbrechen",exact=True).click()
    assert "Vorrat: 2 P." in drop.inner_text()
    page.get_by_role("button",name="Woche leeren",exact=True).click()
    page.locator('input[name="include_locked"]').check()
    page.locator('input[name="include_events"]').check()
    page.get_by_role("button",name="Vorschau prüfen",exact=True).click()
    page.locator('form[data-form="clear-week-confirm"]').wait_for()
    assert "4 zu löschende Einträge · 0 bleiben erhalten" in page.locator("dialog").inner_text()
    page.locator('input[name="confirmed"]').check()
    page.get_by_role("button",name="Woche jetzt leeren",exact=True).click()
    page.locator("dialog").wait_for(state="hidden")
    cleared=store.request("get","2027-01-04",{})
    assert all(not store.meal_filled(m) for d in cleared["days"] for m in d["meals"].values())
    assert cleared["days"][0]["note"]=="Brot vorbereiten"
    assert next(b for b in cleared["prepared_batches"] if b["id"]==pizza_stock)["available"]==2
    assert next(l for l in cleared["food_leftovers"] if l["name"]=="Reis")["available"]==250
    assert not errors, errors
    browser.close()
    print("Expanded real dashboard previews and interactive smoke checks with synthetic data succeeded.")
