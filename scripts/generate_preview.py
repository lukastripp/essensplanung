"""Render actual dashboard screenshots with synthetic SQLite data and a mock HA host."""
from datetime import date
import importlib.util
import json
from pathlib import Path
import re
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
    data=request("get",{})
    bread=next(r for r in data["recipes"] if r["name"]=="Vollkornbrot")
    request("day_note", {"day":"2026-12-30","note":"Brot vorbereiten","recipes":[{"recipe_id":bread["id"],"shopping":True}]})
    request("shopping_manual", {"name":"Küchenrolle","quantity":2,"unit":"Stk"})
    # Use the standard installed Chrome on GitHub runners if available.
    chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable")
    browser = p.chromium.launch(headless=True, executable_path=chrome, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1600,"height":1080},device_scale_factor=1,locale="de-DE",timezone_id="Europe/Berlin")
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
    page.get_by_role("button",name="Rezepte",exact=True).click()
    page.locator(".recipegrid").wait_for()
    page.screenshot(path=str(output/"rezepte.png"),animations="disabled")
    page.get_by_role("button",name="Einkaufsliste",exact=True).click()
    page.locator(".shop-page").wait_for()
    page.screenshot(path=str(output/"einkaufsliste.png"),animations="disabled")
    page.get_by_role("button",name="Anleitung",exact=True).click()
    page.locator(".help-page").wait_for()
    page.screenshot(path=str(output/"anleitung.png"),animations="disabled")
    assert not errors, errors
    browser.close()
    print("Four real panel previews rendered successfully with demo data.")
