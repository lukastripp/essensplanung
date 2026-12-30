"""Optional browser smoke test with Playwright, using the real SQLite store and a mock HA host."""
import importlib.util
from pathlib import Path
import tempfile
import shutil
from playwright.sync_api import sync_playwright

root = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("meal_store", root / "custom_components/essensplanung/store.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
with tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
    store = mod.MealStore(Path(temp)/"preview.sqlite3")
    store.initialize()
    browser = p.chromium.launch(headless=True, executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1450,"height":920})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.expose_function("mealRequest", lambda q: {"services": []} if q["action"] == "notify_services" else store.request(q["action"],q["week"],q.get("data",{})))
    page.set_content("""<style>html,body{height:100%;margin:0;font:16px Arial;color:#24342d;background:#edf2ef;--primary-text-color:#24342d;--secondary-text-color:#66766d;--card-background-color:white;--secondary-background-color:#f5f8f6;--divider-color:#dbe5df}</style><essensplanung-panel></essensplanung-panel>""")
    page.add_script_tag(path=str(root/"custom_components/essensplanung/frontend/essensplanung-panel.js"))
    page.add_script_tag(path=str(root/"custom_components/essensplanung/frontend/essensplanung-panel.js"))
    assert page.evaluate("""() => !!customElements.get('essensplanung-panel') && !customElements.get('essensplanung-card')""")
    page.evaluate("""() => {let e=document.querySelector('essensplanung-panel');e.panel={config:{}};e.hass={callWS:q=>window.mealRequest(q)};e.narrow=false;}""")
    page.get_by_role("button",name="Startwoche").wait_for()
    page.get_by_role("button",name="Einstellungen").click()
    page.locator('input[name="person-name-0"]').fill("Test A")
    page.get_by_role("button",name="Speichern",exact=True).click()
    page.get_by_text("Test A",exact=True).first.wait_for()
    assert page.evaluate("""() => !!document.querySelector('essensplanung-panel').shadowRoot.querySelector('main') && !document.querySelector('essensplanung-panel').shadowRoot.querySelector('ha-card')""")
    page.get_by_role("button",name="Startwoche").wait_for()
    page.get_by_role("button",name="Startwoche").click()
    page.get_by_role("button",name="Pizza",exact=True).first.wait_for()
    # A away all day; B home for breakfast and lunch, away for dinner.
    a_day = page.locator('[data-act="attendance-day"][data-day="2026-12-28"][data-person="a"]')
    b_dinner = page.locator('[data-act="attendance"][data-day="2026-12-28"][data-person="b"][data-slot="dinner"]')
    a_day.click()
    page.wait_for_function("""() => document.querySelector('essensplanung-panel').data.days[0].attendance.breakfast.a === false""")
    b_dinner.click()
    page.wait_for_function("""() => document.querySelector('essensplanung-panel').data.days[0].attendance.dinner.b === false""")
    assert b_dinner.get_attribute("aria-pressed") == "false"
    assert page.locator('[data-act="attendance"][data-day="2026-12-28"][data-person="b"][data-slot="breakfast"]').get_attribute("aria-pressed") == "true"
    assert page.locator('.mealbox.off[data-day="2026-12-28"][data-slot="dinner"]').count()==1
    page.screenshot(path=str(root.parent/"essensplanung-panel-preview-v1.1.1.png"),full_page=True)
    # Restore original attendance before other smoke checks.
    a_day.click()
    page.wait_for_function("""() => document.querySelector('essensplanung-panel').data.days[0].attendance.breakfast.a === true""")
    b_dinner.click()
    page.wait_for_function("""() => document.querySelector('essensplanung-panel').data.days[0].attendance.dinner.b === true""")
    page.get_by_role("button",name="Pizza",exact=True).first.click()
    page.get_by_role("heading",name="Pizza",exact=True).wait_for()
    page.get_by_role("button",name="Rezept bearbeiten").click()
    page.locator("input[name=calories]").fill("550")
    page.locator("textarea[name=ingredients]").fill("200 | g | Mehl\n100 | g | Tomaten")
    page.get_by_role("button",name="Rezept speichern").click()
    page.get_by_role("button",name="Pizza",exact=True).first.click()
    assert page.get_by_text("550",exact=True).count()>0
    page.get_by_role("button",name="Schließen").click()
    page.get_by_role("button",name="Woche würfeln").click()
    page.get_by_role("button",name="Würfeln",exact=True).click()
    page.get_by_text("Mahlzeit(en) gewürfelt.",exact=False).wait_for()
    page.get_by_role("button",name="Einkaufsliste").click()
    page.get_by_role("heading",name="Einkaufsliste").wait_for()
    page.get_by_role("button",name="Wochenplan").click()
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path=str(root.parent/"essensplanung-panel-mobile-preview-v1.1.1.png"),full_page=True)
    assert not errors, errors
    browser.close()
    print("Browser smoke test passed")
