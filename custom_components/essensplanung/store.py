"""SQLite persistence and planning logic. No Home Assistant dependency."""
from collections import deque
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
import base64
import binascii
import json
import hashlib
import logging
import math
import random
import re
import unicodedata
import uuid
import sqlite3

_LOGGER = logging.getLogger(__name__)
ACTION_LABELS = {
    "attendance": "Anwesenheit ändern", "attendance_import": "Anwesenheitsimport", "day_note": "Tagesnotiz speichern",
    "meal": "Mahlzeit speichern", "move": "Mahlzeit verschieben", "clear_week": "Wochenplan leeren",
    "recipe": "Rezept speichern", "archive": "Archivstatus ändern",
    "generate": "Woche würfeln", "settings": "Einstellungen speichern",
    "export_recipes": "Rezept-Export", "import_recipes": "Rezept-Import",
    "leftover": "Reste erfassen und einplanen", "prepared_batch": "Vorbereitete Portionen", "pantry_consume": "Vorrat buchen", "get": "Wochenplan abrufen", "photo": "Rezeptfoto abrufen", "shopping_manual":"Manueller Einkauf", "pantry":"Vorrat ändern", "recipe_rating":"Rezeptbewertung", "duplicate_recipe":"Rezept duplizieren", "template":"Wochenvorlage", "recurring":"Wiederholung", "kitchen_timer":"Küchentimer",
    "shopping_item": "Einkaufsliste ändern", "shopping_product": "Vorrat/Kategorie ändern", "delete_recipe": "Rezept löschen",
}

MEALS = ("breakfast", "lunch", "dinner")
EVENT_TYPES = ("away", "friends", "celebration", "holiday", "other")
MAX_MEAL_RECIPES = 12
# Planning never needs the base64 photo payload; load it only on demand or duplication.
RECIPE_PLANNING_COLUMNS = "id,name,categories,servings,ingredients,instructions,url,favorite,archived,calories,season_mode,season_months,details,created_at"
# The primary recipe stays in the existing meal row; additional recipes are
# normalized so all links retain referential integrity and the original IDs.
PLANNED_RECIPES = """SELECT day,slot,recipe_id FROM meal WHERE kind='meal' AND recipe_id IS NOT NULL
    UNION ALL SELECT e.day,e.slot,e.recipe_id FROM meal_extra e
    JOIN meal m ON m.day=e.day AND m.slot=e.slot WHERE m.kind='meal'"""
MAX_PEOPLE = 20
NUTRIENTS = ("protein", "carbs", "fat", "fiber")
LOCATIONS = ("freezer", "fridge", "pantry")
DEFAULT_PLANNING = {"time_budgets": [None]*7, "reuse_fresh": False}

MEAL_TYPES = ("auto", "cook", "quick", "to_go", "prep")
BREAKFAST_RULES = ("auto", "everyday", "weekend", "weekday")
DEFAULT_DETAILS = {"prep_minutes":None,"cook_minutes":None,"rest_minutes":None,"tags":[],"tools":[],"cookbooks":[],
                   "meal_type":"auto","breakfast_rule":"auto"}
SHOP_CATEGORIES = (
    "Obst & Gemüse", "Brot & Backwaren", "Milchprodukte & Eier",
    "Fleisch & Fisch", "Tiefkühl", "Konserven & Gläser", "Mehl, Reis & Nudeln",
    "Gewürze & Öle", "Getränke", "Sonstiges"
)
# Conservative synonyms: meaningful varieties (e.g. Dinkel-/Roggen-/Weizenmehl,
# oil types and branded products) remain separate.
PRODUCT_ALIASES = {
    "eier": ("ei", "Eier"), "ei": ("ei", "Eier"), "hühnereier": ("ei", "Eier"), "hühnerei": ("ei", "Eier"),
    "speisesalz": ("salz", "Salz"), "tafelsalz": ("salz", "Salz"),
    "salz": ("salz", "Salz"), "oliven öl": ("olivenöl", "Olivenöl"),
    "pfeffer": ("pfeffer", "Pfeffer"),
    "nudeln": ("nudeln", "Nudeln"), "pasta": ("nudeln", "Nudeln"),
    "tomaten": ("tomate", "Tomaten"), "tomate": ("tomate", "Tomaten"),
    "zwiebeln": ("zwiebel", "Zwiebeln"), "zwiebel": ("zwiebel", "Zwiebeln"),
    "kartoffeln": ("kartoffel", "Kartoffeln"), "kartoffel": ("kartoffel", "Kartoffeln"),
    "möhren": ("karotte", "Karotten"), "karotten": ("karotte", "Karotten"), "karotte": ("karotte", "Karotten"),
    "äpfel": ("apfel", "Äpfel"), "apfel": ("apfel", "Äpfel"),
}
UNIT_MAP = {
    "mg": ("g", .001), "milligramm": ("g", .001),
    "g": ("g", 1), "gr": ("g", 1), "gramm": ("g", 1),
    "kg": ("g", 1000), "kilogramm": ("g", 1000),
    "ml": ("ml", 1), "milliliter": ("ml", 1),
    "cl": ("ml", 10), "dl": ("ml", 100), "l": ("ml", 1000), "liter": ("ml", 1000),
    "tl": ("ml", 5), "teelöffel": ("ml", 5), "el": ("ml", 15), "esslöffel": ("ml", 15),
    "stk": ("Stk.", 1), "stück": ("Stk.", 1), "stücke": ("Stk.", 1), "st": ("Stk.", 1),
    "prise": ("Prise", 1), "prisen": ("Prise", 1),
    "packung": ("Packung", 1), "packungen": ("Packung", 1),
}

def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().replace("–", "-").split())

def product_identity(name):
    key = normalized(name)
    return PRODUCT_ALIASES.get(key, (key, name.strip()))

def product_defaults(key):
    # Ordered rules intentionally prefer specific product types over generic words.
    if re.search(r"tiefkühl|\btk\b|gefroren", key):
        return "Tiefkühl", False
    if re.search(r"konserv|dose|\bglas\b|passiert|gehackte tomaten|tomatenmark|eingelegt", key):
        return "Konserven & Gläser", False
    if re.search(r"öl$|olivenöl|sonnenblumenöl|rapsöl|salz$|pfeffer|gewürz|zimt|paprikapulver|curry|muskat|kümmel|oregano|thymian|rosmarin|kurkuma|vanille|backpulver|\bhefe\b", key):
        return "Gewürze & Öle", bool(re.search(r"öl$|salz$|pfeffer|gewürz|zimt|paprikapulver|curry|muskat|kümmel|oregano|thymian|rosmarin|kurkuma", key))
    if re.search(r"mehl|reis|nudel|pasta|spaghetti|penne|fusilli|haferflock|grieß|couscous|bulgur|linsen|bohnen trocken|stärke|zucker|hafer|saat|kerne|nüsse|mandeln", key):
        return "Mehl, Reis & Nudeln", bool(re.search(r"mehl|\breis\b|nudel|pasta|spaghetti|penne|fusilli|zucker|stärke", key))
    if re.search(r"butternut|hokkaido", key):
        return "Obst & Gemüse", False
    if re.search(r"milch|joghurt|quark|sahne|käse|butter|skyr|\bei\b|eier|schmand|crème|creme fraiche|mozzarella", key):
        return "Milchprodukte & Eier", bool(re.search(r"^(?:(?:vollmilch|milch|haltbare milch|h-milch)(?:\s|$)|ei$|eier$|hühnerei$|hühnereier$)", key))
    if re.search(r"fleisch|hähnchen|huhn|pute|schinken|speck|wurst|rind|schwein|lachs|fisch|garnelen|hackfleisch", key):
        return "Fleisch & Fisch", False
    if re.search(r"brot|brötchen|baguette|toast|laugen|tortilla|wrap", key):
        return "Brot & Backwaren", False
    if re.search(r"apfel|birne|banane|beere|tomate|zwiebel|kartoffel|karotte|möhre|paprika|kürbis|butternut|hokkaido|spargel|rhabarber|salat|gurke|zucchini|brokkoli|blumenkohl|kohl|lauch|pilz|champignon|knoblauch|sellerie|zitrone|orange|mandarine|avocado|spinat|petersilie|schnittlauch|obst|gemüse|ingwer|traube|pflaume|kirsche|pfirsich|mango|melone", key):
        return "Obst & Gemüse", False
    if re.search(r"wasser|saft|tee|kaffee|wein|bier|getränk", key):
        return "Getränke", False
    return "Sonstiges", False

def canonical_product(db,name):
    key, label = product_identity(name)
    row = db.execute("SELECT product_key FROM product_alias WHERE alias=?", (key,)).fetchone()
    if row:
        key = row["product_key"]
        pref = db.execute("SELECT display_name FROM shopping_product WHERE product_key=?", (key,)).fetchone()
        label = pref["display_name"] if pref and pref["display_name"] else key
    return key,label

def base_unit(unit):
    u=normalized(unit).rstrip(".")
    return UNIT_MAP.get(u,(u or "ohne Einheit",1))

def printable_quantity(unit,qty):
    if unit=="g" and qty>=1000:
        unit,qty="kg",qty/1000
    elif unit=="ml" and qty>=1000:
        unit,qty="l",qty/1000
    return {"amount":round(qty,3),"unit":unit}

def grouped_shopping(db, week, contributions):
    products={}
    def add(ing,quantity,source):
        key,name=canonical_product(db,ing["name"])
        p=products.setdefault(key,{"key":key,"name":name,"totals":{},"unknown_count":0,"sources":[],"manual_ids":[]})
        if source:
            p["sources"].append(source)
            if source.get("manual_id"):
                p["manual_ids"].append(source["manual_id"])
        if quantity is None:
            p["unknown_count"]+=1
        else:
            unit,factor=base_unit(ing["unit"])
            p["totals"][unit]=p["totals"].get(unit,0)+quantity*factor
    for entry in contributions:
        add(entry[0],entry[1],entry[2] if len(entry)>2 else None)
    for row in db.execute("SELECT * FROM shopping_manual WHERE week=?", (week,)):
        add({"name":row["name"],"unit":row["unit"]},row["quantity"],{"name":"Manuell","manual_id":row["id"],"product_name":row["name"],"quantity":row["quantity"],"unit":row["unit"]})
    pantry={r["product_key"]:dict(r) for r in db.execute("SELECT * FROM pantry")}
    # Low reserve / marked-low products are included even without a recipe.
    for key,r in pantry.items():
        minimum=r["minimum"]
        if key not in products and (r["status"] in ("low","empty") or minimum is not None and r["quantity"] is not None and r["quantity"]<minimum):
            products[key]={"key":key,"name":r["name"],"totals":{},"unknown_count":0,"sources":[{"name":"Vorrat auffüllen"}],"manual_ids":[]}
    prefs={r["product_key"]:r for r in db.execute("SELECT * FROM shopping_product")}
    states={r["product_key"]:r["status"] for r in db.execute("SELECT * FROM shopping_week WHERE week=?", (week,))}
    aliases={}
    for r in db.execute("SELECT * FROM product_alias"):
        aliases.setdefault(r["product_key"],[]).append(r["alias"])
    result=[]
    for key,p in products.items():
        category,stock=product_defaults(key)
        pref=prefs.get(key)
        if pref:
            category=pref["category"] or category
            stock=bool(pref["stock"]) if pref["stock"] is not None else stock
        p["name"]=pref["display_name"] or p["name"] if pref else p["name"]
        totals=p.pop("totals")
        need=dict(totals)
        r=pantry.get(key)
        default="available" if stock else "buy"
        unknown_buy=bool(p["unknown_count"])
        if r:
            if r["status"]=="enough":
                default="available"
            elif r["status"] in ("low","empty"):
                default="buy"
            if r["quantity"] is not None:
                unit,factor=base_unit(r["unit"])
                reserve=(r["minimum"] or 0)*factor
                required=totals.get(unit,0)+reserve
                need[unit]=max(0,required-r["quantity"]*factor)
                default="buy" if unknown_buy or any(q>1e-8 for q in need.values()) else "available"
            elif r["status"] in ("low","empty") and not need:
                unknown_buy=True
        status=states.get(key,default)
        dates=sorted({src["day"] for src in p["sources"] if src.get("day")})
        date_check=bool(r and r["best_before"] and dates and r["best_before"]<dates[-1])
        if date_check and key not in states:
            status="buy"
            need=dict(totals)
        p.update(usage_days=dates,stock_date_check=date_check,category=category,stock=stock,status=status,shop=pref["shop"] if pref else "",
                 quantities=[printable_quantity(u,q) for u,q in sorted(totals.items())],
                 buy_quantities=[printable_quantity(u,q) for u,q in sorted(need.items()) if q>1e-8],
                 buy_unknown=unknown_buy,pantry=r,aliases=aliases.get(key,[]))
        # Explicit "buy" restores full planned demand, even if measured stock covered it.
        if status=="buy" and not p["buy_quantities"] and not unknown_buy:
            p["buy_quantities"]=p["quantities"]
            p["buy_unknown"]=not bool(p["quantities"])
        result.append(p)
    return sorted(result,key=lambda x:(SHOP_CATEGORIES.index(x["category"]),normalized(x["name"])))

SEASON_RULES = [
    (re.compile(r"butternut|hokkaido|kürbis(?!kern|gewürz|öl|mehl|saat)", re.I), {9, 10, 11}, "Kürbis"),
    (re.compile(r"spargel", re.I), {4, 5, 6}, "Spargel"),
    (re.compile(r"erdbeer", re.I), {5, 6, 7}, "Erdbeeren"),
    (re.compile(r"rhabarber", re.I), {4, 5, 6}, "Rhabarber"),
]

def effective_season(recipe):
    mode = recipe.get("season_mode", "auto")
    months = recipe.get("season_months", [])
    if mode == "all":
        return [], []
    if mode in ("prefer", "only"):
        return months, []
    # Exclude clearly conserved/frozen products from fresh-produce heuristics.
    def fresh(text):
        return not re.search(r"tiefkühl|\btk\b|gefroren|konserve|aus dem glas|aus der dose|pulver|getrocknet|marmelade", text, re.I)
    texts = [recipe["name"]] + [i["name"] for i in recipe["ingredients"]]
    hits = [(m, label) for pattern, m, label in SEASON_RULES if any(fresh(t) and pattern.search(t) for t in texts)]
    if not hits:
        return [], []
    return sorted(set.intersection(*(m for m, _ in hits))), [label for _, label in hits]

def season_weight(recipe, month):
    months = recipe.get("effective_season", [])
    mode = recipe.get("season_mode", "auto")
    hits = recipe.get("season_detected", [])
    if months and month in months:
        return 3
    if mode == "only" or (mode == "auto" and hits):
        return 0
    return 1

def effective_meal_type(recipe):
    """Conservative suggestions for older/imported recipes; explicit choices always win.

    Preparation is about the recipe itself (baking bread), not the meal made
    with its finished product (bread with toppings). Unknown mains count as
    cooking so they cannot accidentally occupy both main meals.
    """
    details = recipe["details"]
    if details["meal_type"] in MEAL_TYPES[1:]:
        return details["meal_type"]
    name = normalized(recipe["name"])
    meal_words = r"brotzeit|abendbrot|belegt|schnitt(?:e|en)|sandwich|frühstück|fruehstueck|brunch|toast mit|wrap|brot mit (?:käse|aufschnitt|aufstrich|wurst|ei)|brötchen mit (?:käse|aufschnitt|aufstrich|wurst|ei)|\+"
    if re.search(meal_words, name):
        if re.search(r"rührei|ruehrei|spiegelei|brunch|brötchen.*(?:\+|und|mit)\s*ei|omelett", name):
            return "quick"
        if re.search(r"brotzeit|abendbrot|belegt|schnitt(?:e|en)|sandwich|wrap|toast mit|brot mit|brötchen mit", name):
            return "to_go"
    # A bare generic "Brot" may intentionally be an existing simple meal.
    baking = r"brot\b|brötchen\b|broetchen\b|krustis|krossis|krusties|kosakenbrot|laugenstangen|sauerteig|baguette"
    generic_bread = name in ("brot", "brötchen", "broetchen", "toast")
    baking_evidence = any(re.search(r"mehl|hefe|sauerteig", normalized(i["name"])) for i in recipe["ingredients"]) or bool(re.search(r"backen|backofen|teig kneten", normalized(recipe.get("instructions",""))))
    if (not generic_bread or baking_evidence) and re.search(baking, name) and not re.search(meal_words, name):
        return "prep"
    if re.search(r"^(?:brot|brötchen|broetchen|toast)$|shake|smoothie|bircher|joghurt|quark|skyr|müsli|muesli|overnight oats|sandwich|wrap|brotzeit|abendbrot|couscous.sal(at|ad)", name):
        return "quick" if re.search(r"warm|gekocht", name) else "to_go"
    if re.search(r"porridge|rührei|ruehrei|spiegelei|gemüseomelett|müslibrei|milchreis", name) and "breakfast" in recipe["categories"]:
        return "quick"
    if details["cook_minutes"] == 0 and details["prep_minutes"] is not None and details["prep_minutes"] <= 15:
        return "quick"
    return "cook"

def effective_breakfast_rule(recipe):
    rule = recipe["details"]["breakfast_rule"]
    if rule in BREAKFAST_RULES[1:]:
        return rule
    name = normalized(recipe["name"])
    if re.search(r"brunch|rührei|ruehrei|spiegelei|omelett|pfannkuchen|waffel|brötchen.*(?:\+|und|mit)|frühstück.*brötchen|brötchen.*frühstück", name):
        return "weekend"
    if effective_meal_type(recipe) == "cook":
        return "weekend"
    # Regular breakfasts need not obey the long main-meal repetition gap.
    return "everyday"

def recipe_fits_slot(recipe, slot):
    """Midday/evening are flexible main-meal times; breakfast stays separate."""
    cats = recipe["categories"]
    return slot in cats if slot == "breakfast" else any(s in cats for s in ("lunch", "dinner"))

SEED_WEEK = "2026-12-28"
# Fictional, optional demo week. Existing households are never reseeded.
SEED = [
    ["", "Pizza", ""],
    ["Porridge", "Linseneintopf", "Gemüseomelett"],
    ["Vollkornbrot", "Ofenkartoffeln", ""],
    ["Rührei", "Gemüsesuppe", "Pasta mit Pesto"],
    ["Porridge", "Couscous-Salat", "Gemüse-Curry"],
    ["Porridge", "Couscous-Salat", "Kartoffel-Lauch-Suppe"],
    ["Rührei", "Gemüsesuppe", "Ofengemüse"],
]
DAY_NOTES = {2: "Brot vorbereiten", 3: "Vorräte kontrollieren"}

def parse_date(value):
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("Datum muss JJJJ-MM-TT sein.")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("Ungültiges Datum.") from None


def clean(value, max_length=1000):
    if not isinstance(value, str) or len(value) > max_length:
        raise ValueError(f"Text muss höchstens {max_length} Zeichen enthalten.")
    return value.strip()


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Ganzzahl zwischen {low} und {high} erforderlich.")
    return value


def boolean(value):
    if type(value) is not bool:
        raise ValueError("Ein/Aus-Wert erforderlich.")
    return int(value)


def amount(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 < value <= 100000:
        raise ValueError("Zutatenmenge muss positiv sein (oder leer).")
    return value


class MealStore:
    def __init__(self, path):
        self.path = str(path)
        self.today = date.today
        # Bounded application events; no recipe contents or SQL parameters.
        self._events = deque(maxlen=150)
        self._event_lock = Lock()

    def log(self, level, message):
        with self._event_lock:
            self._events.appendleft({"time": datetime.now(timezone.utc).isoformat(),
                                     "level": level, "message": message})

    def events(self):
        with self._event_lock:
            return list(self._events)

    @contextmanager
    def connect(self, write=False):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def gui_initialized(self):
        """Check the migration marker without creating or changing a database."""
        path = Path(self.path)
        if not path.is_file():
            return False
        db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
        try:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='meta'").fetchone():
                return False
            return db.execute("SELECT 1 FROM meta WHERE key='gui_initialized' AND value='1'").fetchone() is not None
        finally:
            db.close()

    def mark_gui_initialized(self):
        with self.connect(True) as db:
            db.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('gui_initialized','1')")
        self.log("info", "Grafische Einrichtung aktiv. Bestehende Daten bleiben erhalten.")

    def initialize(self, seed_demo=True, initial_people=None):
        with self.connect(True) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY, value TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS recipe (
                id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                categories TEXT NOT NULL, servings INTEGER NOT NULL DEFAULT 2,
                ingredients TEXT NOT NULL DEFAULT '[]', instructions TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL DEFAULT '', favorite INTEGER NOT NULL DEFAULT 0,
                archived INTEGER NOT NULL DEFAULT 0, calories REAL, photo TEXT NOT NULL DEFAULT '')""")
            db.execute("""CREATE TABLE IF NOT EXISTS attendance (
                day TEXT PRIMARY KEY, a INTEGER NOT NULL DEFAULT 1,
                b INTEGER NOT NULL DEFAULT 1, note TEXT NOT NULL DEFAULT '')""")
            # Slot-specific overrides inherit the old day-level settings when absent.
            # Keeping the existing table preserves all historical attendance and notes.
            db.execute("""CREATE TABLE IF NOT EXISTS meal_attendance (
                day TEXT NOT NULL REFERENCES attendance(day) ON DELETE CASCADE,
                slot TEXT NOT NULL CHECK(slot IN ('breakfast','lunch','dinner')),
                a INTEGER CHECK(a IN (0,1)), b INTEGER CHECK(b IN (0,1)),
                PRIMARY KEY(day,slot))""")
            db.execute("""CREATE TABLE IF NOT EXISTS meal (
                day TEXT NOT NULL, slot TEXT NOT NULL,
                recipe_id INTEGER REFERENCES recipe(id), note TEXT NOT NULL DEFAULT '',
                locked INTEGER NOT NULL DEFAULT 0, portions INTEGER,
                PRIMARY KEY(day,slot))""")
            db.execute("CREATE INDEX IF NOT EXISTS meal_recipe ON meal(recipe_id,day)")
            version = db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()
            if version and version["value"] not in ("1", "2", "3", "4", "5", "6", "7", "8"):
                raise ValueError("Nicht unterstützte Datenbankversion.")
            # Additive, transactional migration: preserve every existing meal and recipe.
            columns = {r["name"] for r in db.execute("PRAGMA table_info(meal)")}
            if "kind" not in columns:
                db.execute("ALTER TABLE meal ADD COLUMN kind TEXT NOT NULL DEFAULT 'meal' CHECK(kind IN ('meal','event'))")
            if "title" not in columns:
                db.execute("ALTER TABLE meal ADD COLUMN title TEXT NOT NULL DEFAULT ''")
            if "event_type" not in columns:
                db.execute("ALTER TABLE meal ADD COLUMN event_type TEXT NOT NULL DEFAULT ''")
            db.execute("""CREATE TABLE IF NOT EXISTS meal_extra (
                day TEXT NOT NULL, slot TEXT NOT NULL,
                position INTEGER NOT NULL CHECK(position>=1),
                recipe_id INTEGER NOT NULL REFERENCES recipe(id),
                PRIMARY KEY(day,slot,position), UNIQUE(day,slot,recipe_id),
                FOREIGN KEY(day,slot) REFERENCES meal(day,slot) ON DELETE CASCADE)""")
            db.execute("CREATE INDEX IF NOT EXISTS meal_extra_recipe ON meal_extra(recipe_id,day)")
            db.execute("""CREATE TABLE IF NOT EXISTS day_recipe (
                day TEXT NOT NULL REFERENCES attendance(day) ON DELETE CASCADE,
                recipe_id INTEGER NOT NULL REFERENCES recipe(id),
                position INTEGER NOT NULL CHECK(position>=0),
                shopping INTEGER NOT NULL DEFAULT 1 CHECK(shopping IN (0,1)),
                portions INTEGER CHECK(portions BETWEEN 1 AND 20),
                PRIMARY KEY(day,recipe_id), UNIQUE(day,position))""")
            db.execute("CREATE INDEX IF NOT EXISTS day_recipe_recipe ON day_recipe(recipe_id,day)")
            recipe_columns = {r["name"] for r in db.execute("PRAGMA table_info(recipe)")}
            if "season_mode" not in recipe_columns:
                db.execute("ALTER TABLE recipe ADD COLUMN season_mode TEXT NOT NULL DEFAULT 'auto'")
            if "season_months" not in recipe_columns:
                db.execute("ALTER TABLE recipe ADD COLUMN season_months TEXT NOT NULL DEFAULT '[]'")
            db.execute("""CREATE TABLE IF NOT EXISTS person (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, position INTEGER NOT NULL,
                active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
                notify TEXT NOT NULL DEFAULT '')""")
            db.execute("""CREATE TABLE IF NOT EXISTS person_attendance (
                day TEXT NOT NULL REFERENCES attendance(day) ON DELETE CASCADE,
                slot TEXT NOT NULL CHECK(slot IN ('day','breakfast','lunch','dinner')),
                person_id TEXT NOT NULL REFERENCES person(id),
                home INTEGER NOT NULL CHECK(home IN (0,1)),
                PRIMARY KEY(day,slot,person_id))""")
            db.execute("""CREATE TABLE IF NOT EXISTS shopping_product (
                product_key TEXT PRIMARY KEY, category TEXT, stock INTEGER CHECK(stock IN (0,1)))""")
            db.execute("""CREATE TABLE IF NOT EXISTS shopping_week (
                week TEXT NOT NULL, product_key TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('buy','available','done')),
                PRIMARY KEY(week,product_key))""")
            db.execute("""CREATE TABLE IF NOT EXISTS day_reminder (
                day TEXT PRIMARY KEY REFERENCES attendance(day) ON DELETE CASCADE,
                time TEXT NOT NULL, days_before INTEGER NOT NULL, recipients TEXT NOT NULL,
                revision TEXT NOT NULL, sent TEXT NOT NULL DEFAULT '[]', attempts TEXT NOT NULL DEFAULT '{}')""")
            def column(table, name, definition):
                if name not in {r["name"] for r in db.execute(f"PRAGMA table_info({table})")}:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
            column("person", "packed_slots", "TEXT NOT NULL DEFAULT '[]'")
            column("person", "nutrition", "TEXT NOT NULL DEFAULT '{}'")
            db.execute("""CREATE TABLE IF NOT EXISTS prepared_batch(
                id TEXT PRIMARY KEY, recipe_id INTEGER NOT NULL REFERENCES recipe(id),
                quantity INTEGER NOT NULL CHECK(quantity BETWEEN 0 AND 1000),
                location TEXT NOT NULL, ready_on TEXT NOT NULL, best_before TEXT,
                origin_day TEXT, planned INTEGER NOT NULL DEFAULT 0 CHECK(planned IN (0,1)),
                note TEXT NOT NULL DEFAULT '', UNIQUE(origin_day,recipe_id))""")
            column("prepared_batch", "actual_source_day", "TEXT")
            column("prepared_batch", "actual_source_slot", "TEXT")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS actual_leftover_source ON prepared_batch(actual_source_day,actual_source_slot,recipe_id) WHERE actual_source_day IS NOT NULL")
            db.execute("""CREATE TABLE IF NOT EXISTS food_leftover(
                id TEXT PRIMARY KEY, name TEXT NOT NULL, quantity REAL NOT NULL CHECK(quantity>=0),
                unit TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('prepared','raw')),
                ready_on TEXT NOT NULL, best_before TEXT, location TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
                source_slot TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS food_leftover_use(
                day TEXT NOT NULL, slot TEXT NOT NULL, leftover_id TEXT NOT NULL REFERENCES food_leftover(id),
                recipe_id INTEGER NOT NULL REFERENCES recipe(id), quantity REAL NOT NULL CHECK(quantity>0),
                ingredient_index INTEGER NOT NULL, ingredient_name TEXT NOT NULL, ingredient_unit TEXT NOT NULL,
                ingredient_amount REAL, recipe_servings INTEGER NOT NULL, covered_amount REAL,
                covered_portions INTEGER NOT NULL, deduct INTEGER NOT NULL DEFAULT 0 CHECK(deduct IN (0,1)),
                used INTEGER NOT NULL DEFAULT 0 CHECK(used IN (0,1)), PRIMARY KEY(day,slot),
                FOREIGN KEY(day,slot) REFERENCES meal(day,slot) ON DELETE CASCADE)""")
            db.execute("CREATE INDEX IF NOT EXISTS food_leftover_reservations ON food_leftover_use(leftover_id)")
            column("meal", "prepared_id", "TEXT REFERENCES prepared_batch(id)")
            column("meal", "prepared_portions", "INTEGER")
            column("meal", "prepared_used", "INTEGER NOT NULL DEFAULT 0")
            db.execute("CREATE INDEX IF NOT EXISTS meal_prepared ON meal(prepared_id)")
            column("recipe", "details", "TEXT NOT NULL DEFAULT '{}'")

            # Older versions recorded no creation time. NULL is intentional;
            # never substitute the upgrade time for an unknown original date.
            column("recipe", "created_at", "TEXT")
            column("meal", "cook_portions", "INTEGER")
            column("meal", "source_day", "TEXT")
            column("meal", "source_slot", "TEXT")
            column("shopping_product", "shop", "TEXT NOT NULL DEFAULT ''")
            column("shopping_product", "display_name", "TEXT NOT NULL DEFAULT ''")
            db.execute("""CREATE TABLE IF NOT EXISTS meal_participation(
                day TEXT NOT NULL, slot TEXT NOT NULL, person_id TEXT NOT NULL REFERENCES person(id),
                eats INTEGER NOT NULL CHECK(eats IN (0,1)), PRIMARY KEY(day,slot,person_id))""")
            db.execute("""CREATE TABLE IF NOT EXISTS recipe_rating(
                recipe_id INTEGER NOT NULL REFERENCES recipe(id) ON DELETE CASCADE,
                person_id TEXT NOT NULL REFERENCES person(id), rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                PRIMARY KEY(recipe_id,person_id))""")
            db.execute("""CREATE TABLE IF NOT EXISTS shopping_manual(
                id TEXT PRIMARY KEY, week TEXT NOT NULL, name TEXT NOT NULL, quantity REAL, unit TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS product_alias(alias TEXT PRIMARY KEY, product_key TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS pantry(
                product_key TEXT PRIMARY KEY, name TEXT NOT NULL, quantity REAL, unit TEXT NOT NULL DEFAULT '',
                minimum REAL, status TEXT NOT NULL DEFAULT 'unknown', best_before TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS week_template(
                id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE, content TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS recurring_meal(
                id TEXT PRIMARY KEY, weekday INTEGER NOT NULL, slot TEXT NOT NULL,
                recipe_id INTEGER NOT NULL REFERENCES recipe(id) ON DELETE CASCADE, portions INTEGER,
                start_day TEXT NOT NULL, interval_weeks INTEGER NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS kitchen_timer(
                id TEXT PRIMARY KEY, name TEXT NOT NULL, due REAL NOT NULL, recipients TEXT NOT NULL,
                sent TEXT NOT NULL DEFAULT '[]', attempts TEXT NOT NULL DEFAULT '{}', state TEXT NOT NULL DEFAULT 'running')""")
            column("recurring_meal", "auto", "INTEGER NOT NULL DEFAULT 1")
            db.execute("""CREATE TABLE IF NOT EXISTS recurring_applied(
                rule_id TEXT NOT NULL REFERENCES recurring_meal(id) ON DELETE CASCADE,
                day TEXT NOT NULL, PRIMARY KEY(rule_id,day))""")
            db.execute("CREATE INDEX IF NOT EXISTS meal_source ON meal(source_day,source_slot)")
            if not version or version["value"] in ("1","2","3"):
                for pos, k in enumerate(("a", "b")):
                    old = db.execute("SELECT value FROM meta WHERE key=?", ("person_"+k,)).fetchone()
                    db.execute("INSERT OR IGNORE INTO person(id,name,position) VALUES(?,?,?)",
                               (k, old["value"] if old else "Person "+k.upper(), pos))
                    db.execute(f"""INSERT OR IGNORE INTO person_attendance(day,slot,person_id,home)
                        SELECT day,'day',?,{k} FROM attendance""", (k,))
                    db.execute(f"""INSERT OR IGNORE INTO person_attendance(day,slot,person_id,home)
                        SELECT day,slot,?,{k} FROM meal_attendance WHERE {k} IS NOT NULL""", (k,))
            if not version:
                db.execute("INSERT INTO meta VALUES('schema','8')")
                if initial_people is not None:
                    # Fresh households only: preserve every existing person on upgrade.
                    if not 1 <= len(initial_people) <= MAX_PEOPLE:
                        raise ValueError("Ungültige Personenanzahl.")
                    db.execute("DELETE FROM person")
                    for pos, name in enumerate(initial_people):
                        name = clean(name, 60)
                        if not name:
                            raise ValueError("Bitte einen Namen eingeben.")
                        pid = ("a", "b")[pos] if pos < 2 else "p_" + uuid.uuid4().hex[:12]
                        db.execute("INSERT INTO person(id,name,position) VALUES(?,?,?)", (pid, name, pos))
                if seed_demo:
                    self.seed(db)
            elif version["value"] != "8":
                db.execute("UPDATE meta SET value='8' WHERE key='schema'")
        self.log("info", "SQLite initialisiert; Schema 8 bereit.")

    def seed(self, db):
        start = parse_date(SEED_WEEK)
        for i, row in enumerate(SEED):
            day = (start + timedelta(days=i)).isoformat()
            if i in DAY_NOTES:
                db.execute("INSERT INTO attendance(day,note) VALUES(?,?)", (day, DAY_NOTES[i]))
            for slot, name in zip(MEALS, row):
                if not name:
                    continue
                rid = self.get_or_add(db, name, slot)
                db.execute("INSERT INTO meal(day,slot,recipe_id) VALUES(?,?,?)", (day, slot, rid))

    @staticmethod
    def get_or_add(db, name, slot):
        name = clean(name, 120)
        if not name:
            raise ValueError("Bitte einen Gerichtsnamen angeben.")
        row = db.execute("SELECT id,categories FROM recipe WHERE name=?", (name,)).fetchone()
        if row:
            cats = json.loads(row["categories"])
            if slot not in cats:
                cats.append(slot)
            db.execute("UPDATE recipe SET categories=?, archived=0 WHERE id=?", (json.dumps(cats), row["id"]))
            return row["id"]
        return db.execute("INSERT INTO recipe(name,categories,created_at) VALUES(?,?,?)", (name, json.dumps([slot]), datetime.now(timezone.utc).isoformat())).lastrowid

    @staticmethod
    def recipe_dict(row):
        out = dict(row)
        out["has_photo"] = bool(out.get("has_photo", False))
        for k in ("categories", "ingredients", "season_months"):
            out[k] = json.loads(out.get(k, "[]"))
        for k in ("favorite", "archived"):
            out[k] = bool(out[k])
        out["details"] = {**DEFAULT_DETAILS, **json.loads(out.get("details", "{}"))}
        out["effective_season"], out["season_detected"] = effective_season(out)
        out["effective_meal_type"] = effective_meal_type(out)
        out["effective_breakfast_rule"] = effective_breakfast_rule(out)
        return out

    @staticmethod
    def require_recipe(db, rid):
        rid = integer(rid, 1, 2147483647)
        if not db.execute("SELECT 1 FROM recipe WHERE id=?", (rid,)).fetchone():
            raise ValueError("Rezept nicht gefunden.")
        return rid

    def request(self, action, week, data):
        if action == "diagnostics":
            return self.diagnostics(boolean(data.get("check", False)))
        label = ACTION_LABELS.get(action, "Unbekannte Aktion")
        try:
            result = self._request(action, week, data)
        except (sqlite3.Error, OSError):
            self.log("error", f"{label}: SQLite-/Dateifehler.")
            raise
        except (ValueError, TypeError, KeyError):
            if action not in ("get", "photo"):
                self.log("warning", f"{label}: ungültige Eingabe.")
            raise
        if action not in ("get", "photo"):
            self.log("info", f"{label}: erfolgreich.")
        return result

    def diagnostics(self, check=False):
        path = Path(self.path)
        result = {"status": "error", "database": path.name, "sqlite_version": sqlite3.sqlite_version,
                  "checked_at": datetime.now(timezone.utc).isoformat(), "sizes": {},
                  "tables": [], "integrity": None}
        try:
            for label, suffix in (("database", ""), ("wal", "-wal"), ("shm", "-shm"), ("journal", "-journal")):
                try:
                    result["sizes"][label] = Path(str(path) + suffix).stat().st_size
                except FileNotFoundError:
                    result["sizes"][label] = None if not suffix else 0
            # Open existing database only, read-only; never create a fresh database here.
            db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=3)
            try:
                db.execute("BEGIN")
                db.execute("SELECT 1").fetchone()
                result["schema"] = db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0]
                result["journal_mode"] = db.execute("PRAGMA journal_mode").fetchone()[0]
                result["page_size"] = db.execute("PRAGMA page_size").fetchone()[0]
                result["page_count"] = db.execute("PRAGMA page_count").fetchone()[0]
                result["free_pages"] = db.execute("PRAGMA freelist_count").fetchone()[0]
                for table in ("recipe", "attendance", "meal_attendance", "meal", "meal_extra", "day_recipe", "person", "person_attendance", "shopping_product", "shopping_week", "day_reminder", "meal_participation", "recipe_rating", "shopping_manual", "product_alias", "pantry", "week_template", "recurring_meal", "recurring_applied", "kitchen_timer", "prepared_batch", "food_leftover", "food_leftover_use", "meta"):
                    result["tables"].append({"name": table, "rows": db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]})
                result["status"] = "ok"
                if check:
                    good = db.execute("PRAGMA quick_check(1)").fetchone()[0] == "ok"
                    result["integrity"] = "ok" if good else "error"
                    if not good:
                        result["status"] = "error"
                    self.log("info" if good else "error", "SQLite-Schnellprüfung: " + ("OK." if good else "Fehler erkannt."))
            finally:
                db.close()
        except (sqlite3.Error, OSError, TypeError):
            result["status"] = "error"
            result["error"] = "Datenbank konnte nicht vollständig gelesen werden. Home-Assistant-Systemprotokoll prüfen."
            self.log("error", "SQLite-Diagnose fehlgeschlagen.")
            _LOGGER.warning("Essensplanung: SQLite-Diagnose fehlgeschlagen.", exc_info=True)
        result["logs"] = self.events()
        return result

    def export_recipes(self, db, data):
        ids = data.get("ids")
        photos = boolean(data.get("photos", False))
        if ids is not None:
            if not isinstance(ids, list) or not ids or len(ids) > 500:
                raise ValueError("Bitte 1 bis 500 Rezepte auswählen.")
            ids = {self.require_recipe(db, rid) for rid in ids}
        columns = "id,name,categories,servings,ingredients,instructions,url,favorite,archived,calories,season_mode,season_months,details"
        if photos:
            columns += ",photo"
        recipes = []
        where = "" if ids is None else " WHERE id IN (" + ",".join("?" for _ in ids) + ")"
        for row in db.execute(f"SELECT {columns} FROM recipe{where} ORDER BY name COLLATE NOCASE", tuple(ids or ())):
            r = self.recipe_dict(row)
            r.pop("id")
            r.pop("has_photo")
            r.pop("effective_season", None)
            r.pop("season_detected", None)
            r.pop("effective_meal_type", None)
            r.pop("effective_breakfast_rule", None)
            recipes.append(r)
        return {"recipes": recipes}

    def import_recipes(self, db, data):
        recipes = data["recipes"]
        replace = boolean(data.get("replace", False))
        if not isinstance(recipes, list) or not 1 <= len(recipes) <= 500:
            raise ValueError("Bitte 1 bis 500 Rezepte pro Importdatei.")
        seen = set()
        saved = skipped = 0
        for r in recipes:
            if not isinstance(r, dict):
                raise ValueError("Ungültiges Rezeptobjekt.")
            name = clean(r["name"], 120)
            if not name or name.casefold() in seen:
                raise ValueError("Leerer oder doppelter Rezeptname in der Importdatei.")
            seen.add(name.casefold())
            existing = db.execute("SELECT id FROM recipe WHERE name=?", (name,)).fetchone()
            if existing and not replace:
                skipped += 1
                continue
            # IDs from external data never determine the target; existing names retain their IDs.
            accepted = ("name", "categories", "servings", "calories", "ingredients", "instructions", "url", "favorite", "photo", "archived", "season_mode", "season_months", "details")
            values = {k: r[k] for k in accepted if k in r}
            if existing:
                values["id"] = existing["id"]
            try:
                self.save_recipe(db, values)
            except (ValueError, TypeError, KeyError) as err:
                raise ValueError(f"Rezept „{name}“: {err}") from err
            saved += 1
        return f"{saved} Rezept(e) importiert, {skipped} vorhandene übersprungen."

    def _request(self, action, week, data):
        start = parse_date(week)
        if start.weekday() != 0:
            raise ValueError("Wochenbeginn muss ein Montag sein.")
        end = start + timedelta(days=6)
        # Auto recurrence is an explicit opt-in on each rule; do not alter past weeks.
        today=self.today()
        if action=="get" and end>=today:
            with self.connect(True) as db:
                recurring_count=self.apply_recurring(db,start,auto=True)
            if recurring_count:
                self.log("info",f"{recurring_count} wiederkehrende Mahlzeit(en) automatisch eingeplant.")
        with self.connect(action not in ("get", "photo", "export_recipes") and not (action=="leftover" and data.get("operation")=="suggest") and not (action=="clear_week" and data.get("operation")=="preview")) as db:
            if action == "export_recipes":
                return self.export_recipes(db, data)
            if action == "photo":
                rid = self.require_recipe(db, data["id"])
                return {"photo": db.execute("SELECT photo FROM recipe WHERE id=?", (rid,)).fetchone()["photo"]}
            notice = ""
            leftover_focus = None
            if action in ("attendance", "day_note", "meal"):
                day = parse_date(data["day"])
                if not start <= day <= end:
                    raise ValueError("Tag liegt außerhalb der geöffneten Woche.")
                day = day.isoformat()
                if action == "attendance":
                    person = self.require_person(db, data["person"])
                    slot = data.get("slot")
                    if slot is not None and slot not in MEALS:
                        raise ValueError("Unbekannte Mahlzeit.")
                    home = boolean(data["home"])
                    db.execute("INSERT OR IGNORE INTO attendance(day) VALUES(?)", (day,))
                    if slot is None:
                        db.execute("DELETE FROM person_attendance WHERE day=? AND person_id=?", (day, person))
                    self.set_presence(db, day, slot or "day", person, home)
                elif action == "day_note":
                    db.execute("INSERT OR IGNORE INTO attendance(day) VALUES(?)", (day,))
                    db.execute("UPDATE attendance SET note=? WHERE day=?", (clean(data.get("note", ""), 500), day))
                    if "recipes" in data:
                        self.save_day_recipes(db, day, data["recipes"])
                    if "reminder" in data:
                        self.save_reminder(db, day, data["reminder"])
                else:
                    self.save_meal(db, day, data)
            elif action == "attendance_import":
                notice = self.import_attendance(db, data)
            elif action == "move":
                self.move_meal(db, start, end, data)
            elif action == "clear_week":
                preview=self.clear_week_preview(db,start,end,data)
                if data.get("operation")=="preview":
                    return preview
                notice=self.clear_week(db,start,end,data,preview)
            elif action == "recipe":
                self.save_recipe(db, data)
            elif action == "import_recipes":
                notice = self.import_recipes(db, data)
            elif action == "delete_recipe":
                notice = self.delete_recipe(db, data)
            elif action == "shopping_item":
                self.save_shopping_item(db, start.isoformat(), data)
            elif action == "shopping_product":
                self.save_shopping_product(db, data)
            elif action == "shopping_manual":
                self.manual_product(db, start.isoformat(), data)
            elif action == "pantry":
                self.save_pantry(db, data)
            elif action == "pantry_consume":
                self.consume_pantry(db, data)
            elif action == "prepared_batch":
                notice = self.batch_action(db, data)
            elif action == "leftover":
                if data.get("operation")=="suggest":
                    return self.leftover_suggest(db,data)
                notice,leftover_focus = self.leftover_action(db,data)
            elif action == "recipe_rating":
                self.rate_recipe(db,data)
            elif action == "duplicate_recipe":
                notice = self.duplicate_recipe(db,data)
            elif action == "template":
                notice = self.template_action(db,start,data)
            elif action == "recurring":
                notice = self.recurring_action(db,start,data)
            elif action == "kitchen_timer":
                self.timer_action(db,data)
            elif action == "archive":
                rid = self.require_recipe(db, data["id"])
                db.execute("UPDATE recipe SET archived=? WHERE id=?", (boolean(data["archived"]), rid))
            elif action == "generate":
                notice = self.generate(db, start, data)
            elif action == "settings":
                self.save_settings(db, data)
            elif action != "get":
                raise ValueError("Unbekannte Aktion.")
            result=self.snapshot(db, start, notice)
            if leftover_focus:
                result["leftover_focus"]=leftover_focus
            return result

    @staticmethod
    def people(db, active_only=False):
        where = " WHERE active=1" if active_only else ""
        return [{**dict(r), "active": bool(r["active"]), "packed_slots": json.loads(r["packed_slots"]), "nutrition": json.loads(r["nutrition"])} for r in db.execute(
            "SELECT id,name,position,active,notify,packed_slots,nutrition FROM person" + where + " ORDER BY position,id")]

    @staticmethod
    def require_person(db, person, active=True):
        if not isinstance(person, str) or not db.execute("SELECT 1 FROM person WHERE id=?" + (" AND active=1" if active else ""), (person,)).fetchone():
            raise ValueError("Unbekannte oder deaktivierte Person.")
        return person

    @staticmethod
    def set_presence(db, day, slot, person, home):
        db.execute("""INSERT INTO person_attendance(day,slot,person_id,home) VALUES(?,?,?,?)
            ON CONFLICT(day,slot,person_id) DO UPDATE SET home=excluded.home""", (day, slot, person, home))

    def settings(self, db):
        people = self.people(db)
        values = {f"person_{p['id']}": p["name"] for p in people if p["id"] in ("a", "b")}
        values["people"] = people
        stored = db.execute("SELECT value FROM meta WHERE key='planning'").fetchone()
        values["planning"] = {**DEFAULT_PLANNING, **(json.loads(stored[0]) if stored else {})}
        return values

    def save_settings(self, db, data):
        if "planning" in data:
            planning = data["planning"]
            if not isinstance(planning, dict):
                raise ValueError("Ungültige Planungseinstellungen.")
            current = self.settings(db)["planning"]
            budgets = planning.get("time_budgets", current["time_budgets"])
            if not isinstance(budgets, list) or len(budgets)!=7:
                raise ValueError("Zeitbudget für sieben Wochentage erforderlich.")
            current["time_budgets"] = [None if v is None else integer(v, 0, 10080) for v in budgets]
            current["reuse_fresh"] = bool(boolean(planning.get("reuse_fresh", current["reuse_fresh"])))
            db.execute("INSERT OR REPLACE INTO meta VALUES('planning',?)", (json.dumps(current),))
        if "people" not in data:
            # Backward compatibility with the earlier two-person settings payload.
            for k in ("a", "b"):
                if "person_"+k in data:
                    name = clean(data["person_"+k], 60) or "Person "+k.upper()
                    db.execute("UPDATE person SET name=? WHERE id=?", (name,k))
            return
        people = data["people"]
        if not isinstance(people, list) or not 1 <= len(people) <= 100:
            raise ValueError("Ungültige Personenliste.")
        seen = set()
        current = {p["id"] for p in self.people(db)}
        active = 0
        for pos, p in enumerate(people):
            if not isinstance(p, dict):
                raise ValueError("Ungültige Person.")
            pid = p.get("id")
            if pid is not None:
                self.require_person(db, pid, active=False)
                if pid in seen:
                    raise ValueError("Doppelte Person.")
                seen.add(pid)
            else:
                pid = "p_" + uuid.uuid4().hex[:12]
            name = clean(p["name"], 60)
            if not name:
                raise ValueError("Bitte einen Namen eingeben.")
            notify = clean(p.get("notify", ""), 120)
            if notify.startswith("notify."):
                notify = notify[7:]
            if notify and not re.fullmatch(r"mobile_app_[a-z0-9_]+", notify):
                raise ValueError("Nur notify.mobile_app_… ist als Handy-Dienst erlaubt.")
            enabled = boolean(p.get("active", True))
            active += enabled
            packed = p.get("packed_slots")
            if packed is None:
                old = db.execute("SELECT packed_slots FROM person WHERE id=?", (pid,)).fetchone()
                packed = json.loads(old[0]) if old else []
            if not isinstance(packed,list) or any(t not in MEALS for t in packed):
                raise ValueError("Ungültige automatische Essensportionen.")
            db.execute("""INSERT INTO person(id,name,position,active,notify,packed_slots) VALUES(?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET name=excluded.name,position=excluded.position,
                active=excluded.active,notify=excluded.notify,packed_slots=excluded.packed_slots""", (pid, name, pos, enabled, notify, json.dumps([t for t in MEALS if t in packed])))
            if "nutrition" in p:
                nutrition = p["nutrition"]
                if not isinstance(nutrition, dict):
                    raise ValueError("Ungültiges Ernährungsprofil.")
                target = nutrition.get("target")
                # User-entered orientation only; never calculate or prescribe a value.
                if target is not None:
                    target = integer(target, 1, 20000)
                margin = nutrition.get("margin")
                if margin is not None:
                    margin = integer(margin, 0, 20000)
                update = {"target":target, "margin":margin, "show":bool(boolean(nutrition.get("show",False))),
                          "consider":bool(boolean(nutrition.get("consider",False))), "macros":bool(boolean(nutrition.get("macros",False)))}
                db.execute("UPDATE person SET nutrition=? WHERE id=?", (json.dumps(update),pid))
        if current - seen:
            raise ValueError("Personen bitte deaktivieren statt entfernen.")
        if not 1 <= active <= MAX_PEOPLE:
            raise ValueError(f"Mindestens eine und maximal {MAX_PEOPLE} aktive Personen sind möglich.")

    def import_attendance(self, db, data):
        """Apply a multi-week roster to one person only, atomically."""
        person = self.require_person(db, data.get("person"))
        days = data.get("days")
        if not isinstance(days, list) or not 1 <= len(days) <= 90:
            raise ValueError("Bitte 1 bis 90 Tage pro Anwesenheitsimport.")
        seen = set()
        changes = []
        for entry in days:
            if not isinstance(entry, dict):
                raise ValueError("Ungültiger Dienstplantag.")
            day = parse_date(entry.get("date")).isoformat()
            if day in seen:
                raise ValueError("Doppeltes Datum im Dienstplan.")
            seen.add(day)
            slots = [(slot, boolean(entry[slot])) for slot in MEALS if slot in entry]
            if not slots:
                raise ValueError("Je Datum mindestens eine Mahlzeit festlegen.")
            changes.extend((day, slot, home) for slot, home in slots)
        # Import dates need not belong to the currently opened week. The other
        # person, existing notes, preparation recipes and planned meals remain untouched.
        db.executemany("INSERT OR IGNORE INTO attendance(day) VALUES(?)", [(day,) for day in seen])
        for day, slot, home in changes:
            self.set_presence(db, day, slot, person, home)
        return f"Anwesenheit für {len(seen)} Tag(e) übernommen ({len(changes)} Mahlzeiten)."

    @staticmethod
    def save_shopping_item(db, week, data):
        key = clean(data["key"], 250)
        status = data.get("status")
        if not key or status not in ("buy", "available", "done", "default"):
            raise ValueError("Ungültiger Einkaufsstatus.")
        if status == "default":
            db.execute("DELETE FROM shopping_week WHERE week=? AND product_key=?", (week,key))
        else:
            db.execute("""INSERT INTO shopping_week(week,product_key,status) VALUES(?,?,?)
                ON CONFLICT(week,product_key) DO UPDATE SET status=excluded.status""", (week,key,status))

    @staticmethod
    def save_shopping_product(db, data):
        key = clean(data["key"],250)
        category = data.get("category")
        if not key or (category is not None and category not in SHOP_CATEGORIES):
            raise ValueError("Ungültige Produktkategorie.")
        stock = data.get("stock")
        if stock is not None:
            stock = boolean(stock)
        db.execute("""INSERT INTO shopping_product(product_key,category,stock) VALUES(?,?,?)
            ON CONFLICT(product_key) DO UPDATE SET category=excluded.category,stock=excluded.stock""", (key,category,stock))
        if "shop" in data or "display_name" in data:
            row=db.execute("SELECT shop,display_name FROM shopping_product WHERE product_key=?", (key,)).fetchone()
            db.execute("UPDATE shopping_product SET shop=?,display_name=? WHERE product_key=?",(
                clean(data.get("shop",row["shop"]),100),clean(data.get("display_name",row["display_name"]),120),key))
        if "aliases" in data:
            aliases=data["aliases"]
            if not isinstance(aliases,list) or len(aliases)>40:
                raise ValueError("Maximal 40 Synonyme.")
            db.execute("DELETE FROM product_alias WHERE product_key=?", (key,))
            for raw in aliases:
                alias=product_identity(clean(raw,120))[0]
                if not alias or alias==key:
                    continue
                if db.execute("SELECT 1 FROM product_alias WHERE alias=?", (alias,)).fetchone() or db.execute("SELECT 1 FROM product_alias WHERE product_key=?", (alias,)).fetchone() or db.execute("SELECT 1 FROM product_alias WHERE alias=?", (key,)).fetchone():
                    raise ValueError("Synonym bereits zugeordnet oder verkettet.")
                if db.execute("SELECT 1 FROM pantry WHERE product_key=?", (alias,)).fetchone():
                    raise ValueError("Für dieses Synonym besteht ein eigener Vorrat. Bestand zuerst im Vorräte-Tab zusammenführen.")
                db.execute("INSERT INTO product_alias VALUES(?,?)",(alias,key))
        # A stock-setting change shouldn't silently override an explicit purchased status.
        if data.get("week") is not None:
            week = parse_date(data["week"]).isoformat()
            if parse_date(week).weekday() != 0:
                raise ValueError("Ungültige Woche.")
            db.execute("DELETE FROM shopping_week WHERE week=? AND product_key=? AND status!='done'", (week,key))

    @staticmethod
    def reminder_dict(r):
        return {"enabled": True, "time": r["time"], "days_before": r["days_before"],
                "recipients": json.loads(r["recipients"]), "sent": json.loads(r["sent"])}

    def save_reminder(self, db, day, reminder):
        if reminder is None:
            db.execute("DELETE FROM day_reminder WHERE day=?", (day,))
            return
        if not isinstance(reminder, dict):
            raise ValueError("Ungültige Erinnerung.")
        if not boolean(reminder.get("enabled", True)):
            db.execute("DELETE FROM day_reminder WHERE day=?", (day,))
            return
        clock = reminder.get("time", "18:00")
        if not isinstance(clock, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", clock):
            raise ValueError("Erinnerungszeit muss HH:MM sein.")
        offset = integer(reminder.get("days_before", 1),0,7)
        recipients = reminder.get("recipients", [])
        if not isinstance(recipients,list) or not 1<=len(recipients)<=MAX_PEOPLE:
            raise ValueError("Bitte mindestens einen Empfänger auswählen.")
        recipients = sorted(set(self.require_person(db,p) for p in recipients))
        for pid in recipients:
            if not db.execute("SELECT notify FROM person WHERE id=?", (pid,)).fetchone()["notify"]:
                raise ValueError("Bitte für jeden Empfänger zuerst den Handy-Benachrichtigungsdienst in den Einstellungen hinterlegen.")
        existing = db.execute("SELECT * FROM day_reminder WHERE day=?", (day,)).fetchone()
        sent, attempts = [], {}
        if existing and existing["time"] == clock and existing["days_before"] == offset:
            if json.loads(existing["recipients"]) == recipients:
                return
            sent = [p for p in json.loads(existing["sent"]) if p in recipients]
            attempts = {p:t for p,t in json.loads(existing["attempts"]).items() if p in recipients}
        db.execute("""INSERT INTO day_reminder(day,time,days_before,recipients,revision,sent,attempts) VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(day) DO UPDATE SET time=excluded.time,days_before=excluded.days_before,
            recipients=excluded.recipients,revision=excluded.revision,sent=excluded.sent,attempts=excluded.attempts""",
            (day,clock,offset,json.dumps(recipients),uuid.uuid4().hex,json.dumps(sent),json.dumps(attempts)))

    def collect_due_reminders(self, now):
        """Claim due deliveries with persistent 10-minute retry throttling.
        now is an aware datetime in Home Assistant's local time zone.
        """
        today = now.date()
        tasks = []
        with self.connect(True) as db:
            rows = db.execute("""SELECT r.*,a.note FROM day_reminder r JOIN attendance a ON a.day=r.day
                WHERE r.day BETWEEN ? AND ?""", (today.isoformat(),(today+timedelta(days=7)).isoformat())).fetchall()
            persons = {p["id"]:p for p in self.people(db,active_only=True)}
            for r in rows:
                due = datetime.combine(parse_date(r["day"])-timedelta(days=r["days_before"]),
                                       datetime.strptime(r["time"], "%H:%M").time())
                if now.replace(tzinfo=None)<due:
                    continue
                sent = set(json.loads(r["sent"]))
                attempts = json.loads(r["attempts"])
                names = [x["name"] for x in db.execute("""SELECT recipe.name FROM day_recipe
                    JOIN recipe ON recipe.id=day_recipe.recipe_id WHERE day_recipe.day=? ORDER BY day_recipe.position""", (r["day"],))]
                message = r["note"].strip() or "Tagesnotiz"
                if names:
                    message += " · " + ", ".join(names)
                message = f"{parse_date(r['day']).strftime('%d.%m.%Y')}: {message}"[:1000]
                claimed = False
                for pid in json.loads(r["recipients"]):
                    person = persons.get(pid)
                    if pid in sent or not person or not person["notify"]:
                        continue
                    if now.timestamp()-attempts.get(pid,0)<600:
                        continue
                    attempts[pid] = now.timestamp()
                    claimed = True
                    tasks.append({"day":r["day"],"revision":r["revision"],"person":pid,
                                  "service":person["notify"],"message":message})
                if claimed:
                    db.execute("UPDATE day_reminder SET attempts=? WHERE day=?", (json.dumps(attempts),r["day"]))
        return tasks

    def mark_reminder_sent(self, day, revision, pid):
        with self.connect(True) as db:
            row = db.execute("SELECT sent FROM day_reminder WHERE day=? AND revision=?", (day,revision)).fetchone()
            if row:
                sent = set(json.loads(row["sent"]))
                sent.add(pid)
                db.execute("UPDATE day_reminder SET sent=? WHERE day=? AND revision=?", (json.dumps(sorted(sent)),day,revision))
        self.log("info", "Mobile Tagesnotiz-Erinnerung übergeben.")

    def delete_recipe(self, db, data):
        rid = self.require_recipe(db, data["id"])
        force = boolean(data.get("force",False))
        name = db.execute("SELECT name FROM recipe WHERE id=?", (rid,)).fetchone()["name"]
        if db.execute("SELECT 1 FROM prepared_batch WHERE recipe_id=?", (rid,)).fetchone():
            raise ValueError("Rezept ist mit vorbereiteten Portionen verknüpft. Bestand zuerst auflösen oder Rezept archivieren.")
        links = db.execute(f"WITH planned AS ({PLANNED_RECIPES}) SELECT day,slot FROM planned WHERE recipe_id=?", (rid,)).fetchall()
        note_count = db.execute("SELECT COUNT(*) FROM day_recipe WHERE recipe_id=?", (rid,)).fetchone()[0]
        if any(db.execute("SELECT 1 FROM meal WHERE (day=? AND slot=? AND source_day IS NOT NULL) OR (source_day=? AND source_slot=?)", (l["day"],l["slot"],l["day"],l["slot"])).fetchone() for l in links):
            raise ValueError("Zuerst Resteverknüpfungen zu diesem Rezept lösen.")
        if (links or note_count) and not force:
            raise ValueError(f"Rezept ist {len(links)}-mal im Wochenplan und {note_count}-mal in Tagesnotizen verknüpft. Archivieren oder Löschen ausdrücklich bestätigen.")
        for link in links:
            day,slot = link["day"],link["slot"]
            m = self.read_meals(db,day,day)[(day,slot)]
            ids = [r for r in m["recipe_ids"] if r!=rid]
            # Do not destroy the whole historical meal when removing the final link.
            title = m["title"] or (name if not ids else "")
            self.save_meal(db,day,{**m,"slot":slot,"recipe_ids":ids,"title":title,"cook_portions":m["cook_portions"] if ids else None})
        db.execute("DELETE FROM day_recipe WHERE recipe_id=?", (rid,))
        for t in db.execute("SELECT id,content FROM week_template").fetchall():
            rows=json.loads(t["content"])
            kept=[m for m in rows if rid not in m["recipe_ids"]]
            if len(kept)!=len(rows):
                db.execute("UPDATE week_template SET content=? WHERE id=?",(json.dumps(kept,ensure_ascii=False),t["id"]))
        db.execute("DELETE FROM recipe WHERE id=?", (rid,))
        return "Rezept gelöscht. Bestehende Mahlzeiten/Notizen als Planung erhalten."

    def save_day_recipes(self, db, day, recipes):
        if not isinstance(recipes, list) or len(recipes) > MAX_MEAL_RECIPES:
            raise ValueError(f"Maximal {MAX_MEAL_RECIPES} Rezepte je Tagesnotiz.")
        seen = set()
        values = []
        for i, item in enumerate(recipes):
            if not isinstance(item, dict):
                raise ValueError("Ungültige Rezeptverknüpfung.")
            rid = self.require_recipe(db, item["recipe_id"])
            if rid in seen:
                raise ValueError("Ein Rezept darf je Tagesnotiz nur einmal vorkommen.")
            seen.add(rid)
            shopping = boolean(item.get("shopping", True))
            portions = item.get("portions")
            if portions is not None:
                portions = integer(portions, 1, 20)
            values.append((day, rid, i, shopping, portions))
        for batch in db.execute("SELECT recipe_id,quantity,planned FROM prepared_batch WHERE origin_day=?", (day,)):
            if not batch["planned"]:
                continue
            matching = next((v for v in values if v[1]==batch["recipe_id"]),None)
            original = db.execute("SELECT portions,shopping FROM day_recipe WHERE day=? AND recipe_id=?", (day,batch["recipe_id"])).fetchone()
            if not matching or not original or matching[3]!=original["shopping"] or matching[4]!=original["portions"]:
                raise ValueError("Zuerst die geplante Vorbereitungscharge im Vorräte-Tab auflösen oder als zubereitet bestätigen.")
        db.execute("DELETE FROM day_recipe WHERE day=?", (day,))
        db.executemany("INSERT INTO day_recipe(day,recipe_id,position,shopping,portions) VALUES(?,?,?,?,?)", values)

    @staticmethod
    def empty_meal():
        return {"recipe_id": None, "recipe_ids": [], "note": "", "locked": False,
                "portions": None, "kind": "meal", "title": "", "event_type": "", "cook_portions": None, "source_day": None, "source_slot": None, "prepared_id":None, "prepared_portions":None, "prepared_used":False, "food_leftover":None}

    @staticmethod
    def meal_filled(m):
        return bool(m.get("recipe_ids") or m.get("title") or m.get("note") or m.get("kind") == "event")

    def read_meals(self, db, first, last):
        rows = {}
        for r in db.execute("SELECT * FROM meal WHERE day BETWEEN ? AND ?", (first, last)):
            m = {k: r[k] for k in ("recipe_id", "note", "locked", "portions", "kind", "title", "event_type", "cook_portions", "source_day", "source_slot", "prepared_id", "prepared_portions", "prepared_used")}
            m["locked"] = bool(m["locked"])
            m["prepared_used"] = bool(m["prepared_used"])
            m["recipe_ids"] = [m["recipe_id"]] if m["recipe_id"] is not None else []
            rows[(r["day"], r["slot"])] = m
        for r in db.execute("SELECT * FROM meal_extra WHERE day BETWEEN ? AND ? ORDER BY day,slot,position", (first, last)):
            rows[(r["day"], r["slot"])]["recipe_ids"].append(r["recipe_id"])
        for r in db.execute("""SELECT u.*,l.name AS leftover_name,l.unit AS leftover_unit,l.state,l.ready_on,l.best_before
                               FROM food_leftover_use u JOIN food_leftover l ON l.id=u.leftover_id
                               WHERE u.day BETWEEN ? AND ?""", (first,last)):
            rows[(r["day"],r["slot"])]["food_leftover"]={**dict(r),"used":bool(r["used"]),"deduct":bool(r["deduct"])}
        for m in rows.values():
            m.setdefault("food_leftover",None)
        return rows

    def save_meal(self, db, day, data):
        slot = data["slot"]
        if slot not in MEALS:
            raise ValueError("Unbekannte Mahlzeit.")
        kind = data.get("kind", "meal")
        if kind not in ("meal", "event"):
            raise ValueError("Unbekannter Mahlzeitentyp.")
        title = clean(data.get("title", ""), 120)
        event_type = data.get("event_type", "")
        raw_ids = data.get("recipe_ids", [data["recipe_id"]] if data.get("recipe_id") is not None else [])
        if not isinstance(raw_ids, list) or len(raw_ids) > MAX_MEAL_RECIPES:
            raise ValueError(f"Maximal {MAX_MEAL_RECIPES} Rezepte je Mahlzeit.")
        name = clean(data.get("new_name", ""), 120)
        note = clean(data.get("note", ""), 500)
        locked = boolean(data.get("locked", False))
        portions = data.get("portions")
        if kind == "event":
            if not title:
                raise ValueError("Platzhalter braucht einen Titel.")
            if raw_ids or name or portions is not None:
                raise ValueError("Ein Platzhalter darf keine Rezepte oder Portionen enthalten.")
            if not event_type:
                event_type = "other"
            if event_type not in EVENT_TYPES:
                raise ValueError("Unbekannte Ereigniskategorie.")
            ids = []
        else:
            event_type = ""
            # Old clients used new_name as a replacement; the multi-recipe editor appends it.
            if name and "recipe_ids" not in data:
                raw_ids = []
            ids = [self.require_recipe(db, rid) for rid in raw_ids]
            if len(set(ids)) != len(ids):
                raise ValueError("Ein Rezept darf je Mahlzeit nur einmal vorkommen.")
            if name:
                rid = self.get_or_add(db, name, slot)
                if rid not in ids:
                    ids.append(rid)
            if len(ids) > MAX_MEAL_RECIPES:
                raise ValueError(f"Maximal {MAX_MEAL_RECIPES} Rezepte je Mahlzeit.")
            if portions is not None:
                portions = integer(portions, 1, 20)
        cook = data.get("cook_portions")
        source_day, source_slot = data.get("source_day"), data.get("source_slot")
        if cook is not None:
            cook = integer(cook,1,100)
        if source_day:
            source_day = parse_date(source_day).isoformat()
            if source_slot not in MEALS or (source_day,MEALS.index(source_slot)) >= (day,MEALS.index(slot)):
                raise ValueError("Reste müssen aus einer früheren Mahlzeit stammen.")
            if (parse_date(day)-parse_date(source_day)).days > 7:
                raise ValueError("Reste-Verknüpfung maximal sieben Tage zurück; Lagerfähigkeit selbst prüfen.")
            source = self.read_meals(db,source_day,source_day).get((source_day,source_slot))
            if not source or not source["recipe_ids"] or source["kind"]!="meal" or source["source_day"] or source["prepared_id"] or source["food_leftover"]:
                raise ValueError("Ursprungsmahlzeit fehlt oder ist selbst ein Rest.")
            if kind!="meal" or cook is not None:
                raise ValueError("Restemahlzeit darf keine neue Kochmenge haben.")
            ids = source["recipe_ids"]
        else:
            source_day = source_slot = None
        if cook is not None and (not ids or kind!="meal"):
            raise ValueError("Kochmenge benötigt ein Rezept.")
        old = self.read_meals(db,day,day).get((day,slot),self.empty_meal())
        if db.execute("SELECT 1 FROM meal WHERE source_day=? AND source_slot=?", (day,slot)).fetchone():
            if ids!=old["recipe_ids"] or kind!="meal" or source_day:
                raise ValueError("Zuerst die verknüpften Restemahlzeiten lösen.")
        prepared = data.get("prepared_id") or None
        if old["food_leftover"] and (ids!=old["recipe_ids"] or kind!="meal" or prepared or source_day or cook!=old["cook_portions"] or portions!=old["portions"]):
            raise ValueError("Zutatenrest zuerst lösen bzw. gebuchte Entnahme zurücknehmen.")
        if old["prepared_used"] and (prepared!=old["prepared_id"] or ids!=old["recipe_ids"] or kind!="meal" or source_day or cook is not None or portions!=old["portions"]):
            raise ValueError("Gebuchte Entnahme zuerst rückgängig machen, bevor die Mahlzeit geändert wird.")
        if prepared and (kind!="meal" or cook is not None or source_day or not isinstance(prepared,str)):
            raise ValueError("Vorbereitete Portionen nicht mit Kochmenge, Ereignis oder Restemahlzeit kombinieren.")
        if "participation" in data:
            participation = data["participation"]
            if not isinstance(participation,dict):
                raise ValueError("Ungültige Essens-Teilnahme.")
            db.execute("DELETE FROM meal_participation WHERE day=? AND slot=?", (day,slot))
            for person,eats in participation.items():
                self.require_person(db,person)
                if eats is not None:
                    db.execute("INSERT INTO meal_participation VALUES(?,?,?,?)",(day,slot,person,boolean(eats)))
        reserve = None
        used = bool(old["prepared_used"] and prepared)
        if prepared:
            batch = db.execute("SELECT * FROM prepared_batch WHERE id=?", (prepared,)).fetchone()
            if not batch:
                raise ValueError("Vorbereitete Charge nicht gefunden.")
            if batch["recipe_id"] not in ids:
                ids.append(batch["recipe_id"])
            if len(ids)>MAX_MEAL_RECIPES:
                raise ValueError("Zu viele Rezeptverknüpfungen.")
            if used:
                reserve=old["prepared_portions"]
            else:
                if batch["ready_on"]>day or batch["best_before"] and batch["best_before"]<day:
                    raise ValueError("Charge für dieses Datum nicht verfügbar.")
                demand=self.meal_demand(db,day,slot,{"kind":kind,"portions":portions})
                reserve=integer(demand if data.get("prepared_portions") is None else data["prepared_portions"],1,100)
                if not demand or reserve>demand:
                    raise ValueError("Reservierung darf den aktuellen Portionsbedarf nicht überschreiten.")
                if reserve>self.batch_available(db,prepared,exclude=(day,slot)):
                    raise ValueError("Nicht ausreichend freie vorbereitete Portionen.")
        if not ids and not title and not note and not locked and portions is None and cook is None and kind != "event":
            db.execute("DELETE FROM meal WHERE day=? AND slot=?", (day, slot))
        else:
            db.execute("""INSERT INTO meal(day,slot,recipe_id,note,locked,portions,kind,title,event_type,cook_portions,source_day,source_slot,prepared_id,prepared_portions,prepared_used)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(day,slot) DO UPDATE SET
                recipe_id=excluded.recipe_id,note=excluded.note,locked=excluded.locked,portions=excluded.portions,
                kind=excluded.kind,title=excluded.title,event_type=excluded.event_type,cook_portions=excluded.cook_portions,source_day=excluded.source_day,source_slot=excluded.source_slot,prepared_id=excluded.prepared_id,prepared_portions=excluded.prepared_portions,prepared_used=excluded.prepared_used""",
                (day, slot, ids[0] if ids else None, note, locked, portions, kind, title, event_type, cook, source_day, source_slot,prepared,reserve,used))
            db.execute("DELETE FROM meal_extra WHERE day=? AND slot=?", (day, slot))
            db.executemany("INSERT INTO meal_extra(day,slot,position,recipe_id) VALUES(?,?,?,?)",
                           [(day, slot, i, rid) for i, rid in enumerate(ids[1:], 1)])

    def clear_week_preview(self,db,start,end,data):
        """Only plan deletion; preserve actual booked withdrawals and other weeks."""
        include_locked=boolean(data.get("include_locked",False))
        include_events=boolean(data.get("include_events",False))
        first,last=start.isoformat(),end.isoformat()
        rows=self.read_meals(db,first,last)
        keep={}
        for key,row in rows.items():
            if row["prepared_used"] or (row["food_leftover"] and row["food_leftover"]["used"]):
                keep[key]="Entnahme oder Verbrauch bereits gebucht"
            elif row["locked"] and not include_locked:
                keep[key]="Fixierte Mahlzeit"
            elif row["kind"]=="event" and not include_events:
                keep[key]="Ereignis / Platzhalter"
        # A retained target must never lose its source, including in another week.
        links=[dict(r) for r in db.execute(
            "SELECT day,slot,source_day,source_slot FROM meal WHERE source_day BETWEEN ? AND ? ORDER BY day,slot",
            (first,last))]
        changed=True
        while changed:
            changed=False
            for link in links:
                source=(link["source_day"],link["source_slot"])
                target=(link["day"],link["slot"])
                if source in rows and source not in keep and (target not in rows or target in keep):
                    keep[source]="Restemahlzeit außerhalb der Woche verknüpft" if target not in rows else "Quelle einer erhaltenen Restemahlzeit"
                    changed=True
        def entry(key,row):
            names=[r["name"] for rid in row["recipe_ids"] for r in db.execute("SELECT name FROM recipe WHERE id=?",(rid,))]
            return {"day":key[0],"slot":key[1],"name":row["title"] or " + ".join(names) or row["note"] or "Leeres fixiertes Feld"}
        ordered=sorted(rows,key=lambda key:(key[0],MEALS.index(key[1])))
        remove=[entry(k,rows[k]) for k in ordered if k not in keep]
        retained=[{**entry(k,rows[k]),"reason":keep[k]} for k in ordered if k in keep]
        # Include the exact database state and relevant cross-week dependencies.
        # The token is compared again inside the deletion transaction.
        state={"week":first,"include_locked":include_locked,"include_events":include_events,
               "rows":[[list(k),rows[k]] for k in ordered],"links":links,"retained":retained,"remove":remove}
        token=hashlib.sha256(json.dumps(state,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
        return {"week":first,"end":last,"remove":remove,"retained":retained,"token":token}

    def clear_week(self,db,start,end,data,preview):
        if data.get("operation")!="execute" or not boolean(data.get("confirmed",False)):
            raise ValueError("Wochenplan nur nach ausdrücklicher Bestätigung leeren.")
        if data.get("token")!=preview["token"]:
            raise ValueError("Die Woche hat sich seit der Vorschau geändert. Bitte erneut prüfen.")
        # Cascades delete meal_extra and unused ingredient reservations. Actual
        # stock quantities remain untouched. Remove later targets before sources.
        entries=preview["remove"]
        for item in reversed(entries):
            db.execute("DELETE FROM meal WHERE day=? AND slot=?",(item["day"],item["slot"]))
        if entries:
            # Do not silently restore this week's auto-recurrences on the next
            # GET. Retain all rules and all other dates; manual Apply still works.
            for rule in db.execute("SELECT id,weekday,start_day,interval_weeks FROM recurring_meal WHERE auto=1").fetchall():
                delta=(start-parse_date(rule["start_day"])).days//7
                if delta>=0 and delta%rule["interval_weeks"]==0:
                    day=(start+timedelta(days=rule["weekday"])).isoformat()
                    db.execute("INSERT OR IGNORE INTO recurring_applied VALUES(?,?)",(rule["id"],day))
        count=len(preview["retained"])
        return f"{len(entries)} Mahlzeit(en)/Einträge geleert."+(f" {count} geschützte Einträge bleiben erhalten." if count else "")

    def move_meal(self, db, start, end, data):
        """Atomically move/swap whole meals, including titles, events and all recipes."""
        day1, day2 = parse_date(data["from_day"]), parse_date(data["to_day"])
        slot1, slot2 = data["from_slot"], data["to_slot"]
        if not (start <= day1 <= end and start <= day2 <= end and slot1 in MEALS and slot2 in MEALS):
            raise ValueError("Nur Zellen der geöffneten Woche sind erlaubt.")
        a, b = (day1.isoformat(), slot1), (day2.isoformat(), slot2)
        if a == b:
            return
        rows = self.read_meals(db, min(a[0], b[0]), max(a[0], b[0]))
        ra, rb = rows.get(a, self.empty_meal()), rows.get(b, self.empty_meal())
        if any(m["source_day"] or m["prepared_id"] or m["food_leftover"] for m in (ra,rb)) or any(db.execute("SELECT 1 FROM meal WHERE source_day=? AND source_slot=?",x).fetchone() for x in (a,b)):
            raise ValueError("Verknüpfte Restemahlzeiten bitte vor dem Verschieben lösen.")
        if ra["locked"] or rb["locked"]:
            raise ValueError("Fixierte Mahlzeiten können nicht verschoben werden.")
        if not self.meal_filled(ra):
            raise ValueError("Keine Mahlzeit zum Verschieben vorhanden.")
        if slot1 != slot2:
            for source, target in ((ra, b), (rb, a)):
                for rid in source["recipe_ids"]:
                    cats = json.loads(db.execute("SELECT categories FROM recipe WHERE id=?", (rid,)).fetchone()["categories"])
                    if not recipe_fits_slot({"categories":cats}, target[1]):
                        raise ValueError("Mindestens ein Rezept passt nicht in die Zielkategorie.")
        for source, target in ((ra, b), (rb, a)):
            self.save_meal(db, target[0], {**source, "slot": target[1]})

    def save_recipe(self, db, data):
        rid = data.get("id")
        name = clean(data["name"], 120)
        if not name:
            raise ValueError("Gericht braucht einen Namen.")
        cats = data["categories"]
        if not isinstance(cats, list) or not cats or any(c not in MEALS for c in cats):
            raise ValueError("Mindestens eine Mahlzeit-Kategorie auswählen.")
        cats = [m for m in MEALS if m in cats]
        ingredients = data.get("ingredients", [])
        if not isinstance(ingredients, list) or len(ingredients) > 100:
            raise ValueError("Maximal 100 Zutaten.")
        cleaned = []
        for ing in ingredients:
            n = clean(ing["name"], 120)
            if not n:
                raise ValueError("Zutat braucht einen Namen.")
            cleaned.append({"name": n, "amount": amount(ing.get("amount")), "unit": clean(ing.get("unit", ""), 30)})
        url = clean(data.get("url", ""), 2000)
        if url and not url.startswith(("https://", "http://")):
            raise ValueError("Rezeptlink muss mit https:// oder http:// beginnen.")
        calories = data.get("calories")
        if calories is not None:
            if isinstance(calories, bool) or not isinstance(calories, (int, float)) or not math.isfinite(calories) or not 0 <= calories <= 10000:
                raise ValueError("kcal pro Portion müssen zwischen 0 und 10000 liegen.")
        photo = data.get("photo")
        if photo is not None:
            if not isinstance(photo, str) or len(photo) > 2500000:
                raise ValueError("Rezeptfoto ist zu groß.")
            if photo:
                if not photo.startswith("data:image/jpeg;base64,"):
                    raise ValueError("Rezeptfoto muss als JPEG gespeichert werden.")
                try:
                    raw = base64.b64decode(photo.split(",", 1)[1], validate=True)
                except (ValueError, binascii.Error):
                    raise ValueError("Ungültiges Rezeptfoto.") from None
                if not raw.startswith(b"\xff\xd8\xff"):
                    raise ValueError("Ungültiges JPEG-Foto.")
        values = (name, json.dumps(cats), integer(data.get("servings", 2), 1, 20),
                  json.dumps(cleaned, ensure_ascii=False), clean(data.get("instructions", ""), 16000),
                  url, boolean(data.get("favorite", False)), calories)
        duplicate = db.execute("SELECT id FROM recipe WHERE name=?", (name,)).fetchone()
        if duplicate and duplicate["id"] != rid:
            raise ValueError("Es gibt bereits ein Gericht mit diesem Namen.")
        if rid is None:
            rid = db.execute("INSERT INTO recipe(name,categories,servings,ingredients,instructions,url,favorite,calories,created_at) VALUES(?,?,?,?,?,?,?,?,?)", (*values, datetime.now(timezone.utc).isoformat())).lastrowid
        else:
            rid = self.require_recipe(db, rid)
            old_name = db.execute("SELECT name FROM recipe WHERE id=?", (rid,)).fetchone()[0]
            if old_name != name:
                for linked in db.execute("SELECT id,details FROM recipe WHERE json_extract(details,'$.prepared_side')=? COLLATE NOCASE", (old_name,)).fetchall():
                    linked_details=json.loads(linked["details"])
                    linked_details["prepared_side"]=name
                    db.execute("UPDATE recipe SET details=? WHERE id=?", (json.dumps(linked_details,ensure_ascii=False),linked["id"]))
            db.execute("UPDATE recipe SET name=?,categories=?,servings=?,ingredients=?,instructions=?,url=?,favorite=?,calories=? WHERE id=?", (*values, rid))
        if photo is not None:
            db.execute("UPDATE recipe SET photo=? WHERE id=?", (photo, rid))
        if "archived" in data:
            db.execute("UPDATE recipe SET archived=? WHERE id=?", (boolean(data["archived"]), rid))
        if "season_mode" in data or "season_months" in data:
            current = db.execute("SELECT season_mode,season_months FROM recipe WHERE id=?", (rid,)).fetchone()
            mode = data.get("season_mode", current["season_mode"])
            months = data.get("season_months", json.loads(current["season_months"]))
            if mode not in ("auto", "all", "prefer", "only") or not isinstance(months,list) or len(months)>12:
                raise ValueError("Ungültige Saison-Einstellung.")
            months = sorted(set(integer(m,1,12) for m in months))
            if mode in ("prefer","only") and not months:
                raise ValueError("Bitte mindestens einen Saisonmonat auswählen.")
            db.execute("UPDATE recipe SET season_mode=?,season_months=? WHERE id=?", (mode,json.dumps(months),rid))
        if "details" in data:
            details = data["details"]
            if not isinstance(details,dict):
                raise ValueError("Ungültige Rezeptdetails.")
            current = json.loads(db.execute("SELECT details FROM recipe WHERE id=?", (rid,)).fetchone()[0])
            updated = {**DEFAULT_DETAILS, **current}
            for key in ("prep_minutes","cook_minutes","rest_minutes"):
                if key in details:
                    updated[key] = None if details[key] is None else integer(details[key],0,10080)
            for key in ("tags","tools","cookbooks"):
                if key in details:
                    vals = details[key]
                    if not isinstance(vals,list) or len(vals)>30:
                        raise ValueError("Maximal 30 Schlagwörter je Gruppe.")
                    updated[key] = list(dict.fromkeys(clean(x,60) for x in vals if clean(x,60)))
            for key, allowed in (("meal_type", MEAL_TYPES), ("breakfast_rule", BREAKFAST_RULES)):
                if key in details:
                    if details[key] not in allowed:
                        raise ValueError("Ungültige Mahlzeitenart oder Frühstücksregel.")
                    updated[key] = details[key]
            for key in NUTRIENTS:
                if key in details:
                    value = details[key]
                    if value is not None and (isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=10000):
                        raise ValueError("Ungültiger Nährwert pro Portion.")
                    if value is None:
                        updated.pop(key,None)
                    else:
                        updated[key]=value
            if "prepared_side" in details:
                side = clean(details["prepared_side"],120)
                if side and normalized(side)==normalized(name):
                    raise ValueError("Ein Rezept kann nicht seine eigene vorbereitete Beilage sein.")
                if side:
                    updated["prepared_side"]=side
                else:
                    updated.pop("prepared_side",None)
            if "portable_leftovers" in details:
                if boolean(details["portable_leftovers"]):
                    updated["portable_leftovers"]=True
                else:
                    updated.pop("portable_leftovers",None)
            db.execute("UPDATE recipe SET details=? WHERE id=?", (json.dumps(updated,ensure_ascii=False),rid))
        return rid

    def presence(self, db, day):
        result = db.execute("SELECT note FROM attendance WHERE day=?", (day,)).fetchone()
        persons = self.people(db, active_only=True)
        people = [p["id"] for p in persons]
        values = {(r["slot"], r["person_id"]): bool(r["home"]) for r in db.execute(
            "SELECT slot,person_id,home FROM person_attendance WHERE day=?", (day,))}
        attendance = {slot: {p: values.get((slot,p), values.get(("day",p), True)) for p in people} for slot in MEALS}
        overrides = {(r["slot"],r["person_id"]):bool(r["eats"]) for r in db.execute("SELECT slot,person_id,eats FROM meal_participation WHERE day=?", (day,))}
        participation = {slot:{p["id"]:overrides.get((slot,p["id"]),attendance[slot][p["id"]] or slot in p["packed_slots"]) for p in persons} for slot in MEALS}
        explicit = {slot:{p:overrides[(slot,p)] for p in people if (slot,p) in overrides} for slot in MEALS}
        return {"note": result["note"] if result else "", "attendance": attendance,"participation":participation,"participation_overrides":explicit}

    def generate(self, db, start, data):
        gap = integer(data.get("gap", 14), 0, 60)
        profile = data.get("profile","balanced")
        if profile not in ("balanced","work","quick","holiday","pantry"):
            raise ValueError("Unbekanntes Planungsprofil.")
        recipe_pool = data.get("recipe_pool", "all")
        if recipe_pool not in ("all", "rated"):
            raise ValueError("Unbekannte Rezept-Auswahl.")
        rated_only = recipe_pool == "rated"
        ratings = {(r["recipe_id"], r["person_id"]): r["rating"] for r in db.execute("SELECT * FROM recipe_rating")}
        rated_ids = {rid for (rid, _), rating in ratings.items() if 1 <= rating <= 5}
        use_leftovers = boolean(data.get("use_leftovers",False))
        auto_batch = boolean(data.get("auto_batch",False))
        use_prepared = boolean(data.get("use_prepared",False))
        settings=self.settings(db)
        planning=settings["planning"]
        profiles={p["id"]:p["nutrition"] for p in settings["people"] if p["active"]}
        reuse=boolean(data.get("reuse_fresh",planning["reuse_fresh"]))
        fill_only = boolean(data.get("fill_only", True))
        days = [(start + timedelta(days=i)).isoformat() for i in range(7)]
        target = data.get("target")
        if target is not None:
            if not isinstance(target, dict) or target.get("day") not in days or target.get("slot") not in MEALS:
                raise ValueError("Ungültige Zielmahlzeit.")
        all_recipes = [self.recipe_dict(r) for r in db.execute("SELECT id,name,categories,servings,ingredients,instructions,url,favorite,archived,calories,season_mode,season_months,details,(photo!='') AS has_photo FROM recipe")]
        by_id = {r["id"]:r for r in all_recipes}
        recipes = [r for r in all_recipes if not r["archived"] and r["effective_meal_type"] != "prep"
                   and (not rated_only or r["id"] in rated_ids)]
        if rated_only and not recipes:
            raise ValueError("Keine bewerteten, planbaren Favoriten vorhanden. Bewerte zuerst ein Mahlzeitenrezept oder wähle alle Rezepte.")
        if data.get("apply_recurring"):
            self.apply_recurring(db,start)
        history = {}
        for r in db.execute(f"""WITH planned AS ({PLANNED_RECIPES}) SELECT m.day,m.recipe_id FROM planned m
            WHERE m.recipe_id IS NOT NULL AND m.day BETWEEN ? AND ?
              AND EXISTS(SELECT 1 FROM person p WHERE p.active=1 AND COALESCE(
                (SELECT eats FROM meal_participation WHERE day=m.day AND slot=m.slot AND person_id=p.id),
                CASE WHEN EXISTS(SELECT 1 FROM json_each(p.packed_slots) WHERE value=m.slot) THEN 1 ELSE
                COALESCE((SELECT home FROM person_attendance WHERE day=m.day AND slot=m.slot AND person_id=p.id),
                (SELECT home FROM person_attendance WHERE day=m.day AND slot='day' AND person_id=p.id),1) END)=1)""",
            ((start - timedelta(days=60)).isoformat(), (start - timedelta(days=1)).isoformat())):
            history.setdefault(r["recipe_id"], []).append(parse_date(r["day"]))
        existing = self.read_meals(db, days[0], days[-1])
        targets = []
        used = {}
        presences = {day:self.presence(db,day) for day in days}
        for day in days:
            p = presences[day]
            for slot in MEALS:
                people = sum(p["participation"][slot].values())
                row = existing.get((day,slot), self.empty_meal())
                chosen = (target is None or (day == target["day"] and slot == target["slot"]))
                protected = row["kind"] == "event" or bool(row["title"]) or len(row["recipe_ids"]) > 1 or row["source_day"] or row["prepared_id"] or row["food_leftover"] or row["cook_portions"] or db.execute("SELECT 1 FROM meal WHERE source_day=? AND source_slot=?", (day,slot)).fetchone()
                if chosen and people and not row["locked"] and not protected and not (fill_only and self.meal_filled(row)):
                    targets.append((day,slot,row))
                elif people:
                    for rid in row["recipe_ids"]:
                        used[rid] = used.get(rid, 0) + 1
        # Reserve at most one active lunch/dinner cooking session per day.
        # Count all protected/manual meals (including archived linked recipes).
        # A leftover is already cooked; breakfast is planned independently.
        target_keys = {(day,slot) for day,slot,_ in targets}
        def cooking(day,slot,row):
            return (row["kind"]=="meal" and not row["source_day"] and
                    any(by_id[rid]["effective_meal_type"] in ("cook","prep") for rid in row["recipe_ids"] if rid in by_id and not (
                        row["prepared_id"] and db.execute("SELECT 1 FROM prepared_batch WHERE id=? AND recipe_id=? AND ready_on<=? AND (best_before IS NULL OR best_before>=?)", (row["prepared_id"],rid,day,day)).fetchone()
                        and (row["prepared_portions"] or 0)>=self.meal_demand(db,day,slot,row,presences[day]))))
        def base_candidates(day,slot):
            return [r for r in recipes if recipe_fits_slot(r,slot) and season_weight(r,parse_date(day).month)>0]
        def away(day,slot):
            return not all(presences[day]["attendance"][slot].values())
        def away_eaters(day,slot):
            p=presences[day]
            return any(eats and not p["attendance"][slot][pid] for pid,eats in p["participation"][slot].items())
        def home_count(day,slot):
            return sum(presences[day]["attendance"][slot].values())
        cook_slots = {}
        conflicts = 0
        for day in days:
            preserved = 0
            for slot in ("lunch","dinner"):
                row=existing.get((day,slot),self.empty_meal())
                if (day,slot) not in target_keys and cooking(day,slot,row) and (row["cook_portions"] or self.meal_demand(db,day,slot,row,presences[day])):
                    preserved += 1
            if preserved:
                conflicts += int(preserved>1)
                continue
            possible=[slot for slot in ("lunch","dinner") if (day,slot) in target_keys and home_count(day,slot)>0
                      and not away_eaters(day,slot) and any(r["effective_meal_type"]=="cook" for r in base_candidates(day,slot))]
            if possible:
                # Most people home first, dinner on ties. Never ask an away
                # participant to cook/eat a home-only recipe during this slot.
                cook_slots[day] = max(possible,key=lambda slot:(home_count(day,slot),slot=="dinner"))
        pantry={r["product_key"]:dict(r) for r in db.execute("SELECT * FROM pantry")}
        stock_prefs={r["product_key"]:r["stock"] for r in db.execute("SELECT product_key,stock FROM shopping_product")}
        generated=set()
        prepared_count=leftover_count=over_budget=0
        # The in-memory plan reflects only kept cells and newly generated cells.
        planned={k:m for k,m in existing.items() if k not in target_keys}
        ingredient_keys={r["id"]:{canonical_product(db,i["name"])[0] for i in r["ingredients"]
                         if product_defaults(canonical_product(db,i["name"])[0])[0] in ("Obst & Gemüse","Milchprodukte & Eier","Fleisch & Fisch")
                         and not product_defaults(canonical_product(db,i["name"])[0])[1]} for r in all_recipes}
        notes_by_day={}
        note_time={}
        for n in db.execute("SELECT day,recipe_id,shopping FROM day_recipe WHERE day BETWEEN ? AND ?",(days[0],days[-1])):
            note_time[n["day"]]=note_time.get(n["day"],0)+(by_id[n["recipe_id"]]["details"]["prep_minutes"] or 0)
            if reuse and n["shopping"]:
                notes_by_day.setdefault(n["day"],set()).update(ingredient_keys[n["recipe_id"]])
        def portable(r):
            return r["effective_meal_type"]=="to_go" or r["details"].get("portable_leftovers",False)
        def save_planned(day,slot,payload):
            self.save_meal(db,day,{"slot":slot,**payload})
            planned[day,slot]=self.read_meals(db,day,day).get((day,slot),self.empty_meal())
            generated.add((day,slot))
        def batch_for(r,day,demand):
            return next((b for b in self.batches(db) if b["recipe_id"]==r["id"] and b["ready_on"]<=day
                         and (not b["best_before"] or day<=b["best_before"]) and b["available"]>=demand),None)
        by_name={normalized(r["name"]):r for r in all_recipes}

        count = missing = fallback = cleared = 0
        for day, slot, row in targets:
            candidates = base_candidates(day,slot)
            d = parse_date(day)
            weekend = d.weekday()>=5
            main_cook = slot!="breakfast" and cook_slots.get(day)==slot
            if slot=="breakfast":
                candidates=[r for r in candidates if r["effective_breakfast_rule"] != ("weekday" if weekend else "weekend")]
                if away_eaters(day,slot):
                    candidates=[r for r in candidates if r["effective_meal_type"]=="to_go"]
                if weekend:
                    special=[r for r in candidates if r["effective_breakfast_rule"]=="weekend"]
                    if special:
                        candidates=special
            elif main_cook:
                candidates=[r for r in candidates if r["effective_meal_type"]=="cook"]
            else:
                allowed=("to_go",) if away(day,slot) else ("quick","to_go")
                candidates=[r for r in candidates if r["effective_meal_type"] in allowed]
            demand=self.meal_demand(db,day,slot,row,presences[day])
            # Use explicit prepared batches before new cooking, never treat
            # baking recipes alone as meals. Prepared stock may be out of season.
            if use_prepared and not main_cook and not self.meal_filled(row):
                for batch in self.batches(db):
                    r=by_id[batch["recipe_id"]]
                    if (batch["available"]>=demand and batch["ready_on"]<=day and
                        (not batch["best_before"] or day<=batch["best_before"]) and
                        not r["archived"] and r["effective_meal_type"]!="prep" and (not rated_only or r["id"] in rated_ids)
                        and recipe_fits_slot(r,slot)
                        and (not away_eaters(day,slot) or portable(r))
                        and (slot!="breakfast" or r["effective_breakfast_rule"]!=("weekday" if weekend else "weekend"))):
                        save_planned(day,slot,{"recipe_id":r["id"],"prepared_id":batch["id"],"portions":row["portions"],"note":row["note"]})
                        count+=1
                        prepared_count+=1
                        used[r["id"]]=used.get(r["id"],0)+1
                        break
                if (day,slot) in generated:
                    continue
            if (use_leftovers or auto_batch) and not main_cook and not self.meal_filled(row):
                prev=(parse_date(day)-timedelta(days=1)).isoformat()
                for (sd,ss),src in self.read_meals(db,prev,day).items():
                    may_expand=auto_batch and (sd,ss) in generated and ss!="breakfast" and any(by_id[rid]["effective_meal_type"]=="cook" for rid in src["recipe_ids"])
                    if sd!=prev or (not src["cook_portions"] and not may_expand) or src["source_day"] or src["prepared_id"] or not src["recipe_ids"]:
                        continue
                    allocated=sum(self.meal_demand(db,r["day"],r["slot"],self.read_meals(db,r["day"],r["day"])[(r["day"],r["slot"])]) for r in db.execute("SELECT day,slot FROM meal WHERE source_day=? AND source_slot=?",(sd,ss)).fetchall())
                    free=(src["cook_portions"] or 0)-self.meal_demand(db,sd,ss,src)-allocated
                    if (free>=demand or may_expand and self.meal_demand(db,sd,ss,src)+allocated+demand<=100) and all(
                        any(x["id"]==rid and recipe_fits_slot(x,slot) and season_weight(x,d.month)>0
                            and (slot!="breakfast" or x["effective_breakfast_rule"]!=("weekday" if weekend else "weekend"))
                            and (not away_eaters(day,slot) or portable(x))
                            for x in recipes) for rid in src["recipe_ids"]):
                        save_planned(day,slot,{"source_day":sd,"source_slot":ss,"portions":row["portions"],"note":row["note"]})
                        for rid in src["recipe_ids"]:
                            used[rid]=used.get(rid,0)+1
                        count+=1
                        leftover_count+=1
                        break
                else:
                    pass
                if self.read_meals(db,day,day).get((day,slot),{}).get("source_day"):
                    continue
            if not candidates:
                missing += 1
                # A deliberate reroll must not retain an incompatible old
                # second cooking meal or a bread-baking recipe. Keep its note,
                # portion override and participation; never touch protected cells.
                if not fill_only and row["recipe_ids"]:
                    self.save_meal(db,day,{"slot":slot,"note":row["note"],"portions":row["portions"]})
                    cleared += 1
                continue
            old = row.get("recipe_id")
            alternatives = [r for r in candidates if r["id"] != old]
            if alternatives:
                candidates = alternatives
            def recent(r):
                return any(0 <= (d - prev).days < gap for prev in history.get(r["id"], []))
            # Weekday breakfast intentionally repeats the familiar choices.
            if slot!="breakfast" or weekend and all(r["effective_breakfast_rule"]=="weekend" for r in candidates):
                fresh = [r for r in candidates if not used.get(r["id"]) and not recent(r)]
                if fresh:
                    candidates = fresh
                else:
                    fallback += 1
                    min_use = min(used.get(r["id"], 0) for r in candidates)
                    candidates = [r for r in candidates if used.get(r["id"], 0) == min_use]
                    older = [r for r in candidates if not recent(r)]
                    if older:
                        candidates = older
            participants=[pid for pid,eats in presences[day]["participation"][slot].items() if eats]
            budget=planning["time_budgets"][d.weekday()]
            existing_time=note_time.get(day,0)+sum(by_id[rid]["details"].get("prep_minutes") or 0 for (pd,ps),m in planned.items()
                              if pd==day and not m["source_day"] for rid in m["recipe_ids"]
                              if not m["prepared_id"] or not db.execute("SELECT 1 FROM prepared_batch WHERE id=? AND recipe_id=?", (m["prepared_id"],rid)).fetchone())
            related=set()
            if reuse:
                for (pd,ps),m in planned.items():
                    if abs((d-parse_date(pd)).days)<=3 and not m["source_day"]:
                        for rid in m["recipe_ids"]:
                            related.update(ingredient_keys[rid])
                for pd,keys in notes_by_day.items():
                    if abs((d-parse_date(pd)).days)<=3:
                        related.update(keys)
            def nutrition_factor(r):
                # Modest symmetric preference toward a user-supplied orientation;
                # no restriction, meal removal, portion adjustment or compensation.
                if r["calories"] is None or row["portions"] not in (None,len(participants)):
                    return 1
                scores=[]
                for pid in participants:
                    pref=profiles.get(pid,{})
                    if not pref.get("consider") or not pref.get("target"):
                        continue
                    intended=sum(presences[day]["participation"][sl].get(pid,False) for sl in MEALS)
                    if not intended:
                        continue
                    # Compare full-day projections when the other participating
                    # meals already have values; incomplete days use neutral
                    # per-meal orientation, never assume a missing meal is zero.
                    others=0
                    complete=True
                    for other in MEALS:
                        if other==slot or not presences[day]["participation"][other].get(pid):
                            continue
                        m=planned.get((day,other))
                        if (not m or m["kind"]=="event" or not m["recipe_ids"] or
                            m["portions"] not in (None,sum(presences[day]["participation"][other].values())) or
                            any(by_id[rid]["calories"] is None for rid in m["recipe_ids"])):
                            complete=False
                            break
                        others+=sum(by_id[rid]["calories"] for rid in m["recipe_ids"])
                    expected=pref["target"] if complete else pref["target"]/intended
                    tolerance=(pref.get("margin") or 0)/(1 if complete else intended)
                    projected=r["calories"]+(others if complete else 0)
                    distance=max(0,abs(projected-expected)-tolerance)
                    scores.append(1.15-.3*min(1,distance/max(expected,1)))
                return sum(scores)/len(scores) if scores else 1
            def weight(r):
                personal=[ratings.get((r["id"],pid),3) for pid in participants] or [3]
                base=(2 if r["favorite"] or r["id"] in rated_ids else 1)*season_weight(r,d.month)*(0.5+sum(personal)/len(personal)/3)
                base*=nutrition_factor(r)
                active=r["details"].get("prep_minutes")
                if budget is not None and active is not None:
                    base*=2.0 if existing_time+active<=budget else .45
                if reuse and ingredient_keys[r["id"]]:
                    base*=1+len(ingredient_keys[r["id"]]&related)/len(ingredient_keys[r["id"]])

                details=r["details"]
                times=[details[k] for k in ("prep_minutes","cook_minutes","rest_minutes")]
                known=any(t is not None for t in times)
                total=sum(t or 0 for t in times)
                if profile=="quick" or profile=="work" and d.weekday()<5:
                    if known:
                        base*=3 if total<=30 else 1 if total<=60 else .3
                if profile=="holiday" or profile=="work" and d.weekday()>=5:
                    if known and total>=45:
                        base*=1.6
                available=0
                for ing in r["ingredients"]:
                    key,_=canonical_product(db,ing["name"])
                    stock=pantry.get(key)
                    if stock:
                        if stock["best_before"] and stock["best_before"]<day:
                            continue
                        sufficient=stock["status"]=="enough" if stock["quantity"] is None else False
                        if stock["quantity"] is not None and ing["amount"] is not None:
                            su,sf=base_unit(stock["unit"]);iu,inf=base_unit(ing["unit"])
                            demand=self.meal_demand(db,day,slot,row) or 1
                            sufficient=su==iu and stock["quantity"]*sf>=ing["amount"]*inf*demand/r["servings"]
                        if sufficient:
                            available+=1
                            if stock["best_before"] and (parse_date(stock["best_before"])-d).days<=3:
                                available+=.5
                    elif stock_prefs.get(key,product_defaults(key)[1]):
                        available+=.5
                if r["ingredients"]:
                    base*=1+(3 if profile=="pantry" else .7)*available/len(r["ingredients"])
                return base
            rid = random.choices(candidates, weights=[weight(r) for r in candidates], k=1)[0]["id"]
            chosen=by_id[rid]
            payload={"recipe_id":rid,"note":row["note"],"portions":row["portions"]}
            if use_prepared:
                side=by_name.get(normalized(chosen["details"].get("prepared_side","")))
                if side and side["id"]!=rid and not side["archived"] and (not away_eaters(day,slot) or portable(side)):
                    batch=batch_for(side,day,demand)
                    if batch:
                        payload.update(recipe_ids=[rid,side["id"]],prepared_id=batch["id"])
                        prepared_count+=1
            save_planned(day,slot,payload)
            if budget is not None and chosen["details"].get("prep_minutes") is not None and existing_time+chosen["details"]["prep_minutes"]>budget:
                over_budget+=1
            used[rid] = used.get(rid, 0) + 1
            count += 1
        return (f"{count} Mahlzeit(en) gewürfelt."
                + (f" Nur Favoriten: {len(recipes)} bewertete Mahlzeitenrezepte im Auswahlbestand." if rated_only else "")
                + (f" {fallback} mit gelockertem Wiederholungsabstand (kleiner Bestand)." if fallback else "")
                + (f" {missing} ohne passendes Rezept (Mahlzeitenart, Anwesenheit, Saison{' oder Favoritenfilter' if rated_only else ''})." if missing else "")
                + (f" {cleared} nicht passend belegte Felder beim Neuwürfeln geleert." if cleared else "")
                + (f" {prepared_count} mit vorbereiteten Portionen." if prepared_count else "")
                + (f" {leftover_count} als Restemahlzeit verknüpft." if leftover_count else "")
                + (f" {over_budget} über dem bevorzugten Arbeitszeitbudget." if over_budget else "")
                + (f" Hinweis: An {conflicts} Tag(en) bleiben mehrere bereits bestehende Kochmahlzeiten unverändert." if conflicts else ""))

    def snapshot(self, db, start, notice=""):
        days = []
        today=self.today().isoformat()
        presence_cache={}
        def presence_for(day):
            if day not in presence_cache:
                presence_cache[day]=self.presence(db,day)
            return presence_cache[day]
        recipes = [self.recipe_dict(r) for r in db.execute("SELECT id,name,categories,servings,ingredients,instructions,url,favorite,archived,calories,season_mode,season_months,details,created_at,(photo!='') AS has_photo FROM recipe ORDER BY name COLLATE NOCASE")]
        by_id = {r["id"]: r for r in recipes}
        for r in recipes:
            r["history"] = []
            r["meal_links"] = 0
            r["note_links"] = 0
            r["ratings"] = {}
        for r in db.execute(f"WITH planned AS ({PLANNED_RECIPES}) SELECT recipe_id,COUNT(*) AS n FROM planned GROUP BY recipe_id"):
            by_id[r["recipe_id"]]["meal_links"] = r["n"]
        for r in db.execute("SELECT recipe_id,COUNT(*) AS n FROM day_recipe GROUP BY recipe_id"):
            by_id[r["recipe_id"]]["note_links"] = r["n"]
        for rating in db.execute("SELECT * FROM recipe_rating"):
            by_id[rating["recipe_id"]]["ratings"][rating["person_id"]] = rating["rating"]
        history = [dict(r) for r in db.execute(f"""WITH planned AS ({PLANNED_RECIPES}) SELECT m.day,m.slot,m.recipe_id FROM planned m
            WHERE m.recipe_id IS NOT NULL AND EXISTS(SELECT 1 FROM person p WHERE p.active=1 AND COALESCE(
                (SELECT eats FROM meal_participation WHERE day=m.day AND slot=m.slot AND person_id=p.id),
                CASE WHEN EXISTS(SELECT 1 FROM json_each(p.packed_slots) WHERE value=m.slot) THEN 1 ELSE
                COALESCE((SELECT home FROM person_attendance WHERE day=m.day AND slot=m.slot AND person_id=p.id),
                (SELECT home FROM person_attendance WHERE day=m.day AND slot='day' AND person_id=p.id),1) END)=1)
            ORDER BY m.day DESC, m.slot""")]
        for item in history:
            by_id[item["recipe_id"]]["history"].append({"day": item["day"], "slot": item["slot"]})
        for r in db.execute("SELECT day,recipe_id FROM day_recipe ORDER BY day DESC"):
            by_id[r["recipe_id"]]["history"].append({"day": r["day"], "slot": "prep"})
        for r in recipes:
            r["history"].sort(key=lambda h: h["day"], reverse=True)
            past=[h for h in r["history"] if h["day"]<today]
            future=[h for h in r["history"] if h["day"]>=today]
            r["stats"]={"past":len(past),"upcoming":len(future),"last":past[0]["day"] if past else None}
        aggregate = {}
        contributions = []
        missing = []

        def add_ingredients(recipe, portions, day, slot, food=None):
            if not recipe["ingredients"]:
                missing.append({"day": day, "slot": slot, "name": recipe["name"]})
            for index,ing in enumerate(recipe["ingredients"]):
                name, unit, quantity = ing["name"], ing["unit"], ing["amount"]
                required=None if quantity is None else quantity*portions/recipe["servings"]
                if food and food["deduct"] and food["recipe_id"]==recipe["id"] and food["ingredient_index"]==index:
                    valid=(food["ingredient_name"]==name and food["ingredient_unit"]==unit and
                           food["ingredient_amount"]==quantity and food["recipe_servings"]==recipe["servings"] and
                           food["ready_on"]<=day and (food["used"] or not food["best_before"] or day<=food["best_before"]))
                    if valid and required is not None:
                        required=max(0,required-food["covered_amount"])
                        if required<=1e-9:
                            continue
                    elif valid and required is None and portions==food["covered_portions"]:
                        continue
                contributions.append((ing, required, {"day":day,"slot":slot,"name":recipe["name"]}))
                key = (name.casefold(), unit.casefold(), quantity is None)
                if key not in aggregate:
                    aggregate[key] = {"name": name, "unit": unit, "amount": None if quantity is None else 0}
                if quantity is not None:
                    aggregate[key]["amount"] += required

        first, last = start.isoformat(), (start+timedelta(days=6)).isoformat()
        day_recipes = {}
        for r in db.execute("SELECT day,recipe_id,shopping,portions FROM day_recipe WHERE day BETWEEN ? AND ? ORDER BY day,position", (first, last)):
            day_recipes.setdefault(r["day"], []).append({"recipe_id": r["recipe_id"], "shopping": bool(r["shopping"]), "portions": r["portions"]})
        reminders = {r["day"]: self.reminder_dict(r) for r in db.execute("SELECT * FROM day_reminder WHERE day BETWEEN ? AND ?", (first,last))}
        leftover_candidates = []
        batches={b["id"]:b for b in self.batches(db)}
        all_meals = self.read_meals(db,(start-timedelta(days=7)).isoformat(),(start+timedelta(days=13)).isoformat())
        allocated = {}
        for (d,sl),row in all_meals.items():
            if row["source_day"]:
                k=(row["source_day"],row["source_slot"])
                allocated[k] = allocated.get(k,0)+self.meal_demand(db,d,sl,row,presence_for(d))
        for (d,sl),row in all_meals.items():
            if d<=last and row["recipe_ids"] and not row["source_day"] and not row["prepared_id"] and row["kind"]=="meal":
                demand = self.meal_demand(db,d,sl,row,presence_for(d))
                total = max(row["cook_portions"] or 0,demand + allocated.get((d,sl),0))
                leftover_candidates.append({"day":d,"slot":sl,"recipe_ids":row["recipe_ids"],"remaining":max(0,total-demand-allocated.get((d,sl),0))})
        for i in range(7):
            day = (start + timedelta(days=i)).isoformat()
            p = presence_for(day)
            slots = {m: all_meals.get((day,m), self.empty_meal()) for m in MEALS}
            for slot, m in slots.items():
                demand = self.meal_demand(db,day,slot,m,p)
                planned = allocated.get((day,slot),0)
                total = 0 if m["source_day"] or m["kind"]=="event" else max(m["cook_portions"] or 0,demand+planned)
                m["demand"], m["cook_total"], m["allocated"] = demand,total,planned
                batch=batches.get(m["prepared_id"])
                m["prepared_covered"]=min(demand,m["prepared_portions"] or 0) if batch else 0
                m["prepared_shortfall"]=bool(batch and demand!=(m["prepared_portions"] or 0))
                m["prepared_recipe_id"]=batch["recipe_id"] if batch else None
                if m["food_leftover"]:
                    food=m["food_leftover"]
                    r=by_id.get(food["recipe_id"],{})
                    idx=food["ingredient_index"]
                    ing=r.get("ingredients",[])[idx] if 0<=idx<len(r.get("ingredients",[])) else {}
                    food["recipe_required"]=(ing.get("amount")*demand/r["servings"] if ing.get("amount") is not None and r.get("servings") else None)
                    food["review"]=bool(demand!=food["covered_portions"] or ing.get("name")!=food["ingredient_name"] or
                        ing.get("unit")!=food["ingredient_unit"] or ing.get("amount")!=food["ingredient_amount"] or r.get("servings")!=food["recipe_servings"] or
                        (not food["used"] and food["best_before"] and day>food["best_before"]))
                    food["remaining_amount"]=(max(0,food["recipe_required"]-(food["covered_amount"] or 0)) if not food["review"] and food["recipe_required"] is not None else None)
                if batch and not m["prepared_used"] and (batch["ready_on"]>day or batch["best_before"] and batch["best_before"]<day):
                    m["prepared_shortfall"]=True
                    m["prepared_covered"]=0
                if m["source_day"] or not total or m["kind"]=="event":
                    continue
                for rid in m["recipe_ids"]:
                    quantity=total-(m["prepared_covered"] if rid==m["prepared_recipe_id"] else 0)
                    if quantity>0:
                        add_ingredients(by_id[rid], quantity, day, slot, m["food_leftover"])
            prep = day_recipes.get(day, [])
            for item in prep:
                recipe = by_id[item["recipe_id"]]
                if item["shopping"]:
                    add_ingredients(recipe, item["portions"] or recipe["servings"], day, "prep")
            days.append({"day": day, "attendance": p["attendance"], "participation":p["participation"],"participation_overrides":p["participation_overrides"], "note": p["note"],
                         "note_recipes": prep, "reminder": reminders.get(day), "meals": slots, "nutrition":self.day_nutrition(p,slots,by_id)})
        shopping = sorted(aggregate.values(), key=lambda x: (x["name"].casefold(),x["unit"]))
        for item in shopping:
            if item["amount"] is not None:
                item["amount"] = round(item["amount"], 3)
        return {"week": start.isoformat(), "days": days, "recipes": recipes, "shopping": shopping, "shopping_grouped": grouped_shopping(db, first, contributions), "shopping_categories": list(SHOP_CATEGORIES), "missing": missing, "notice": notice, "settings": self.settings(db),
                "leftover_candidates":leftover_candidates, "food_leftovers":self.food_leftovers(db), "prepared_batches":list(batches.values()), "pantry":self.pantry_items(db), "templates":[dict(r) for r in db.execute("SELECT id,name FROM week_template ORDER BY name")],
                "recurring":[dict(r) for r in db.execute("SELECT * FROM recurring_meal ORDER BY weekday,slot")], "timers":self.timers(db)}

    def meal_demand(self,db,day,slot,row,presence=None):
        if row["kind"]=="event":
            return 0
        p=presence or self.presence(db,day)
        n=sum(p["participation"][slot].values())
        # Preserve legacy behavior for absent meals. A new explicit participation
        # override or per-person packed default includes portions independently.
        return (row.get("portions") or n) if n else 0

    @staticmethod
    def day_nutrition(presence, slots, by_id):
        """One serving per participating person. Overrides of aggregate portions are ambiguous."""
        metrics=("calories",*NUTRIENTS)
        result={}
        for pid in presence["participation"]["breakfast"]:
            values={k:{"value":0,"known":0,"expected":0} for k in metrics}
            for slot,row in slots.items():
                if not presence["participation"][slot].get(pid):
                    continue
                ids=row["recipe_ids"]
                # A blank, event or title-only meal is unknown, not zero.
                count=sum(presence["participation"][slot].values())
                ambiguous=row.get("portions") not in (None,count)
                for key in metrics:
                    metric=values[key]
                    metric["expected"]+=max(1,len(ids))
                    if row["kind"]=="event" or ambiguous:
                        continue
                    for rid in ids:
                        r=by_id[rid]
                        n=r["calories"] if key=="calories" else r["details"].get(key)
                        if n is not None:
                            metric["known"]+=1
                            metric["value"]+=n
            result[pid]={k:{**v,"value":round(v["value"],2)} for k,v in values.items()}
        return result

    @staticmethod
    def batch_available(db, bid, exclude=None):
        row=db.execute("SELECT quantity FROM prepared_batch WHERE id=?", (bid,)).fetchone()
        if not row:
            return 0
        allocated=sum(r["prepared_portions"] or 0 for r in db.execute(
            "SELECT day,slot,prepared_portions FROM meal WHERE prepared_id=? AND prepared_used=0", (bid,))
            if (r["day"],r["slot"])!=exclude)
        return row["quantity"]-allocated

    def batches(self,db):
        return [{**dict(r),"planned":bool(r["planned"]),"available":self.batch_available(db,r["id"])}
                for r in db.execute("SELECT * FROM prepared_batch ORDER BY COALESCE(best_before,'9999-12-31'),ready_on,id")]

    def batch_action(self,db,data):
        op=data.get("operation")
        bid=data.get("id")
        old=db.execute("SELECT * FROM prepared_batch WHERE id=?", (bid,)).fetchone() if bid else None
        if op in ("consume","undo"):
            day=parse_date(data["day"]).isoformat()
            slot=data["slot"]
            row=self.read_meals(db,day,day).get((day,slot))
            if not row or not row["prepared_id"] or row["prepared_id"]!=bid or not old:
                raise ValueError("Reservierung nicht gefunden.")
            if op=="consume":
                if row["prepared_used"] or old["planned"] or day>self.today().isoformat():
                    raise ValueError("Nur aktuelle/vergangene, zubereitete und noch nicht gebuchte Portionen entnehmen.")
                if row["prepared_portions"]>self.meal_demand(db,day,slot,row) or row["prepared_portions"]>old["quantity"]:
                    raise ValueError("Reservierung zuerst an den Portionsbedarf anpassen.")
                delta=-row["prepared_portions"]
            else:
                if not row["prepared_used"]:
                    raise ValueError("Keine gebuchte Entnahme.")
                delta=row["prepared_portions"]
            if not 0<=old["quantity"]+delta<=1000:
                raise ValueError("Mengenbestand nach Buchung nicht darstellbar.")
            db.execute("UPDATE prepared_batch SET quantity=quantity+? WHERE id=?", (delta,bid))
            db.execute("UPDATE meal SET prepared_used=? WHERE day=? AND slot=?", (op=="consume",day,slot))
            return "Entnahme gebucht." if op=="consume" else "Entnahme zurückgebucht."
        if op=="delete":
            if not old:
                raise ValueError("Charge nicht gefunden.")
            if db.execute("SELECT 1 FROM meal WHERE prepared_id=?", (bid,)).fetchone():
                raise ValueError("Zuerst die verknüpften Mahlzeiten lösen. Gebuchte Entnahmen bleiben in der Historie.")
            db.execute("DELETE FROM prepared_batch WHERE id=?", (bid,))
            return "Charge entfernt."
        if op!="save":
            raise ValueError("Unbekannte Vorratsaktion.")
        if bid and not old:
            raise ValueError("Charge nicht gefunden.")
        rid=self.require_recipe(db,data["recipe_id"])
        qty=integer(data["quantity"],0,1000)
        location=data.get("location","freezer")
        if location not in LOCATIONS:
            raise ValueError("Ungültiger Lagerort.")
        ready=parse_date(data["ready_on"]).isoformat()
        best=parse_date(data["best_before"]).isoformat() if data.get("best_before") else None
        if best and best<ready:
            raise ValueError("Datum für Lagerfähigkeit liegt vor der Zubereitung.")
        origin=parse_date(data["origin_day"]).isoformat() if data.get("origin_day") else None
        planned=boolean(data.get("planned",False))
        if planned and not origin:
            raise ValueError("Geplante Charge benötigt eine bereits gespeicherte Tagesnotiz.")
        if origin and (not old or planned):
            note=db.execute("SELECT portions FROM day_recipe WHERE day=? AND recipe_id=?", (origin,rid)).fetchone()
            if not note or ready<origin:
                raise ValueError("Verknüpfte Vorbereitung oder Bereitschaftsdatum ungültig.")
            if planned and qty>(note["portions"] or db.execute("SELECT servings FROM recipe WHERE id=?", (rid,)).fetchone()[0]):
                raise ValueError("Geplante Portionen überschreiten die Menge der Tagesnotiz.")
        if old:
            if old["actual_source_day"] and rid!=old["recipe_id"]:
                raise ValueError("Ein erfasster Mahlzeitenrest kann nicht umgewidmet werden.")
            linked=db.execute("SELECT day,prepared_portions,prepared_used FROM meal WHERE prepared_id=?", (bid,)).fetchall()
            if linked and (old["recipe_id"]!=rid or old["origin_day"]!=origin or old["planned"]==0 and planned):
                raise ValueError("Verknüpfte Charge kann nicht umgewidmet werden.")
            if qty<sum(r["prepared_portions"] for r in linked if not r["prepared_used"]):
                raise ValueError("Menge liegt unter den reservierten Portionen.")
            if any(not r["prepared_used"] and (r["day"]<ready or best and r["day"]>best) for r in linked):
                raise ValueError("Datum widerspricht einer reservierten Mahlzeit.")
        if origin and db.execute("SELECT 1 FROM prepared_batch WHERE origin_day=? AND recipe_id=? AND id!=?", (origin,rid,bid or '')).fetchone():
            raise ValueError("Für dieses Vorbereitungsrezept besteht bereits eine Charge.")
        db.execute("""INSERT INTO prepared_batch(id,recipe_id,quantity,location,ready_on,best_before,origin_day,planned,note)
            VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET recipe_id=excluded.recipe_id,quantity=excluded.quantity,
            location=excluded.location,ready_on=excluded.ready_on,best_before=excluded.best_before,origin_day=excluded.origin_day,
            planned=excluded.planned,note=excluded.note""", (bid or uuid.uuid4().hex,rid,qty,location,ready,best,origin,planned,clean(data.get("note",""),250)))
        return "Vorbereitete Portionen gespeichert."

    @staticmethod
    def food_available(db, lid):
        row=db.execute("SELECT quantity FROM food_leftover WHERE id=?", (lid,)).fetchone()
        if not row:
            return 0
        reserved=db.execute("SELECT COALESCE(SUM(quantity),0) FROM food_leftover_use WHERE leftover_id=? AND used=0", (lid,)).fetchone()[0]
        return round(max(0,row["quantity"]-reserved),6)

    def food_leftovers(self,db):
        return [{**dict(r),"available":self.food_available(db,r["id"]),
                 "reservations":[{**dict(u),"used":bool(u["used"])} for u in db.execute(
                     "SELECT day,slot,quantity,used FROM food_leftover_use WHERE leftover_id=? ORDER BY day,slot",(r["id"],))]}
                for r in db.execute("SELECT * FROM food_leftover ORDER BY ready_on DESC,id")]

    @staticmethod
    def leftover_match(db, name, candidate):
        # Remove explicit preparation descriptors for discovery only, never for a conversion.
        def key(text):
            value=re.sub(r"\b(?:gekocht(?:e[rsnm]?)?|gegart(?:e[rsnm]?)?|ungekocht(?:e[rsnm]?)?|roh(?:e[rsnm]?)?|trocken(?:e[rsnm]?)?)\b"," ",normalized(text))
            value=" ".join(value.strip(" ,()-").split())
            return canonical_product(db,value)[0] if value else ""
        a,b=key(name),key(candidate)
        if not a or not b:
            return 0
        if a==b:
            return 2
        # Word boundaries give useful suggestions such as Reis / Basmatireis only
        # if the stored wording actually contains a separate matching word.
        return int(bool(re.search(r"(?<!\w)"+re.escape(a)+r"(?!\w)",b) or re.search(r"(?<!\w)"+re.escape(b)+r"(?!\w)",a)))

    @staticmethod
    def explicit_ingredient_state(name):
        n=normalized(name)
        if re.search(r"\b(?:ungekocht(?:e[rsnm]?)?|roh(?:e[rsnm]?)?|trocken(?:e[rsnm]?)?)\b",n):
            return "raw"
        if re.search(r"\b(?:gekocht(?:e[rsnm]?)?|gegart(?:e[rsnm]?)?)\b",n):
            return "prepared"
        return None

    def leftover_target_protected(self,db,day,slot,row):
        return bool(row["locked"] or row["kind"]=="event" or row["title"] or len(row["recipe_ids"])>1
                    or row["source_day"] or row["prepared_id"] or row["food_leftover"] or row["cook_portions"]
                    or db.execute("SELECT 1 FROM meal WHERE source_day=? AND source_slot=?",(day,slot)).fetchone())

    def leftover_other_cooking(self,db,day,slot):
        if slot=="breakfast":
            return False
        for other in ("lunch","dinner"):
            if other==slot:
                continue
            row=self.read_meals(db,day,day).get((day,other),self.empty_meal())
            demand=self.meal_demand(db,day,other,row)
            if row["kind"]=="event" or row["source_day"] or not (demand or row["cook_portions"]):
                continue
            batch=db.execute("SELECT recipe_id,ready_on,best_before FROM prepared_batch WHERE id=?",(row["prepared_id"],)).fetchone() if row["prepared_id"] else None
            for rid in row["recipe_ids"]:
                recipe=self.recipe_dict(db.execute(f"SELECT {RECIPE_PLANNING_COLUMNS} FROM recipe WHERE id=?",(rid,)).fetchone())
                covered=batch and batch["recipe_id"]==rid and (row["prepared_portions"] or 0)>=demand and batch["ready_on"]<=day and (not batch["best_before"] or batch["best_before"]>=day)
                if recipe["effective_meal_type"] in ("cook","prep") and not covered:
                    return True
        return False

    def leftover_suggest(self,db,data):
        kind=data.get("kind")
        table={"ingredient":"food_leftover","portion":"prepared_batch"}.get(kind)
        if not table:
            raise ValueError("Unbekannte Rest-Art.")
        lid=clean(data["id"],64)
        lot=db.execute(f"SELECT * FROM {table} WHERE id=?",(lid,)).fetchone()
        if not lot:
            raise ValueError("Rest nicht gefunden.")
        lot=dict(lot)
        day=parse_date(data["target_day"]).isoformat()
        slot=data.get("target_slot")
        if slot not in MEALS:
            raise ValueError("Ungültige Zielmahlzeit.")
        pool=data.get("recipe_pool","all")
        if pool not in ("all","rated"):
            raise ValueError("Unbekannte Rezept-Auswahl.")
        source_day=lot["ready_on"] if kind=="ingredient" else lot.get("actual_source_day")
        source_slot=lot.get("source_slot") if kind=="ingredient" else lot.get("actual_source_slot")
        if day<lot["ready_on"] or lot["best_before"] and day>lot["best_before"]:
            raise ValueError("Ziel liegt außerhalb des eingetragenen Lagerzeitraums.")
        if source_slot and source_day==day and MEALS.index(slot)<=MEALS.index(source_slot):
            raise ValueError("Ziel muss nach der Ursprungsmahlzeit liegen.")
        if day<self.today().isoformat():
            raise ValueError("Bitte einen heutigen oder zukünftigen Tag auswählen.")
        row=self.read_meals(db,day,day).get((day,slot),self.empty_meal())
        current_names=[r[0] for rid in row["recipe_ids"] for r in db.execute("SELECT name FROM recipe WHERE id=?",(rid,))]
        demand=self.meal_demand(db,day,slot,row)
        available=self.food_available(db,lid) if kind=="ingredient" else self.batch_available(db,lid)
        result={"target_day":day,"target_slot":slot,"demand":demand,"available":available,"current":row["title"] or " + ".join(current_names),
                "current_ids":row["recipe_ids"],"requires_replace":bool(self.meal_filled(row)),"choices":[],"blocked":""}
        if self.leftover_target_protected(db,day,slot,row):
            result["blocked"]="Ziel ist fixiert, ein Ereignis oder bereits mit einer Menge/Resten verknüpft. Bitte anderes Feld wählen oder Verknüpfung bewusst lösen."
        elif not demand:
            result["blocked"]="Für diese Mahlzeit sind keine Portionen geplant. Bitte Essens-Teilnahme prüfen."
        elif available<=0 or kind=="portion" and lot["planned"]:
            result["blocked"]="Keine freien, tatsächlich zubereiteten Reste verfügbar."
        if result["blocked"]:
            return result
        p=self.presence(db,day)
        away=any(eats and not p["attendance"][slot][pid] for pid,eats in p["participation"][slot].items())
        other_cook=self.leftover_other_cooking(db,day,slot)
        rated={r["recipe_id"] for r in db.execute("SELECT DISTINCT recipe_id FROM recipe_rating")}
        recipes=(db.execute(f"SELECT {RECIPE_PLANNING_COLUMNS} FROM recipe WHERE id=?",(lot["recipe_id"],)) if kind=="portion"
                 else db.execute(f"SELECT {RECIPE_PLANNING_COLUMNS} FROM recipe WHERE archived=0 ORDER BY name COLLATE NOCASE"))
        for raw in recipes:
            r=self.recipe_dict(raw)
            rid=r["id"]
            if r["effective_meal_type"]=="prep" or not recipe_fits_slot(r,slot):
                continue
            if kind=="ingredient" and (pool=="rated" and rid not in rated or not season_weight(r,parse_date(day).month)):
                continue
            if kind=="ingredient" and slot=="breakfast":
                weekend=parse_date(day).weekday()>=5
                if r["effective_breakfast_rule"]==("weekday" if weekend else "weekend"):
                    continue
            full_prepared=kind=="portion" and available>=demand
            portable=r["effective_meal_type"]=="to_go" or (full_prepared and r["details"].get("portable_leftovers",False))
            if away and not portable:
                continue
            if other_cook and not full_prepared and r["effective_meal_type"]=="cook":
                continue
            common={"recipe_id":rid,"name":r["name"],"rated":rid in rated,"meal_type":r["effective_meal_type"],"current":rid in row["recipe_ids"]}
            if kind=="portion":
                result["choices"].append({**common,"use":min(available,demand),"additional":max(0,demand-available)})
                continue
            for index,ing in enumerate(r["ingredients"]):
                match=self.leftover_match(db,lot["name"],ing["name"])
                if not match:
                    continue
                need=ing["amount"]*demand/r["servings"] if ing["amount"] is not None else None
                lu,lf=base_unit(lot["unit"])
                ru,rf=base_unit(ing["unit"])
                # Only propose a numeric deduction when ingredient preparation is
                # explicitly the same and units are convertible. Unknown state never
                # implies a 1:1 conversion, even if both quantities are in grams.
                comparable=match==2 and self.explicit_ingredient_state(ing["name"])==lot["state"] and lu==ru
                use=min(available,need*rf/lf) if comparable and need is not None else available
                covered=min(need,use*lf/rf) if comparable and need is not None else 0
                result["choices"].append({**common,"ingredient_index":index,"ingredient":ing["name"],"recipe_unit":ing["unit"],
                    "required":need,"match":match,"comparable":comparable,"ratio":lf/rf if comparable else None,"suggested_use":round(use,6),"suggested_cover":round(covered,6)})
        result["choices"].sort(key=lambda c:(not c["current"],not c.get("comparable",False),-c.get("match",0),not c["rated"],c["name"].casefold()))
        return result

    def leftover_action(self,db,data):
        op=data.get("operation")
        if op=="register":
            kind=data.get("kind")
            ready=parse_date(data["source_day"]).isoformat()
            if ready>self.today().isoformat():
                raise ValueError("Nur tatsächlich übrig gebliebene Mengen erfassen; die Herkunft liegt in der Zukunft.")
            slot=data.get("source_slot") or None
            if slot is not None and slot not in MEALS:
                raise ValueError("Ungültige Ursprungsmahlzeit.")
            best=parse_date(data["best_before"]).isoformat() if data.get("best_before") else None
            if best and best<ready:
                raise ValueError("Lagerdatum darf nicht vor der Erfassung liegen.")
            location=data.get("location","fridge")
            if location not in LOCATIONS:
                raise ValueError("Ungültiger Lagerort.")
            note=clean(data.get("note",""),250)
            lid=uuid.uuid4().hex
            if kind=="portion":
                if not slot:
                    raise ValueError("Ursprungsmahlzeit für fertiges Gericht auswählen.")
                meal=self.read_meals(db,ready,ready).get((ready,slot),self.empty_meal())
                rid=self.require_recipe(db,data["recipe_id"])
                if meal["kind"]!="meal" or rid not in meal["recipe_ids"]:
                    raise ValueError("Rezept gehört nicht zur Ursprungsmahlzeit.")
                if db.execute("SELECT 1 FROM meal WHERE source_day=? AND source_slot=?",(ready,slot)).fetchone():
                    raise ValueError("Diese Mahlzeit hat bereits geplante Resteverknüpfungen. Erst prüfen/auflösen, um Reste nicht doppelt zu erfassen.")
                if db.execute("SELECT 1 FROM prepared_batch WHERE actual_source_day=? AND actual_source_slot=? AND recipe_id=?",(ready,slot,rid)).fetchone():
                    raise ValueError("Für dieses Gericht wurden bereits Reste erfasst. Unter Vorräte die Menge bearbeiten.")
                qty=integer(data["quantity"],1,1000)
                db.execute("""INSERT INTO prepared_batch(id,recipe_id,quantity,location,ready_on,best_before,planned,note,actual_source_day,actual_source_slot)
                              VALUES(?,?,?,?,?,?,0,?,?,?)""",(lid,rid,qty,location,ready,best,note,ready,slot))
            elif kind=="ingredient":
                name=clean(data["name"],120)
                qty=amount(data["quantity"])
                unit=clean(data["unit"],30)
                state=data.get("state")
                if not name or qty is None or not unit or state not in ("prepared","raw"):
                    raise ValueError("Zutat, positive Menge, Einheit und Zustand angeben.")
                db.execute("INSERT INTO food_leftover VALUES(?,?,?,?,?,?,?,?,?,?)",(lid,name,qty,unit,state,ready,best,location,note,slot))
            else:
                raise ValueError("Unbekannte Rest-Art.")
            return "Tatsächliche Reste gespeichert. Jetzt oder später einplanen.",{"id":lid,"kind":kind}
        if op=="plan":
            suggestion=self.leftover_suggest(db,data)
            if suggestion["blocked"]:
                raise ValueError(suggestion["blocked"])
            if "expected_target" in data and data["expected_target"]!={k:suggestion[k] for k in ("current","current_ids","demand","requires_replace")}:
                raise ValueError("Die Zielmahlzeit hat sich seit der Suche geändert. Bitte erneut prüfen.")
            if not boolean(data.get("confirmed",False)):
                raise ValueError("Eignung und Lagerfähigkeit für den Zieltag ausdrücklich bestätigen.")
            if suggestion["requires_replace"] and not boolean(data.get("replace",False)):
                raise ValueError("Bestehende Mahlzeit nur nach ausdrücklicher Bestätigung ersetzen.")
            kind=data["kind"]
            rid=self.require_recipe(db,data["recipe_id"])
            day,slot=suggestion["target_day"],suggestion["target_slot"]
            choices=[c for c in suggestion["choices"] if c["recipe_id"]==rid and
                        (kind=="portion" or c["ingredient_index"]==data.get("ingredient_index"))]
            if not choices:
                raise ValueError("Rezept passt nicht mehr zur Zielmahlzeit oder zum Rest. Vorschläge erneut laden.")
            c=choices[0]
            if "expected_choice" in data and data["expected_choice"]!=c:
                raise ValueError("Restmenge oder Rezept hat sich seit der Suche geändert. Bitte erneut prüfen.")
            prev=self.read_meals(db,day,day).get((day,slot),self.empty_meal())
            payload={"slot":slot,"recipe_id":rid,"note":prev["note"],"portions":prev["portions"]}
            if kind=="portion":
                self.save_meal(db,day,{**payload,"prepared_id":data["id"],"prepared_portions":int(c["use"])})
                return f"{c['use']} Restportion(en) eingeplant; {c['additional']} neu zuzubereiten.",None
            qty=amount(data["quantity"])
            if qty is None or qty>suggestion["available"]+1e-8:
                raise ValueError("Restmenge überschreitet den freien Bestand.")
            lot=db.execute("SELECT * FROM food_leftover WHERE id=?",(data["id"],)).fetchone()
            raw=db.execute(f"SELECT {RECIPE_PLANNING_COLUMNS} FROM recipe WHERE id=?",(rid,)).fetchone()
            recipe=self.recipe_dict(raw)
            ing=recipe["ingredients"][c["ingredient_index"]]
            cover=data.get("covered_amount")
            if cover is None or cover==0:
                cover=0
            else:
                cover=amount(cover)
            if cover and (c["required"] is None or cover>c["required"]+1e-6):
                raise ValueError("Anzurechnende Rezeptmenge darf den bekannten Bedarf nicht überschreiten.")
            if cover and c["comparable"]:
                _,lf=base_unit(lot["unit"]);_,rf=base_unit(ing["unit"])
                if cover>qty*lf/rf+1e-6:
                    raise ValueError("Anzurechnende Menge überschreitet die eingesetzte vergleichbare Restmenge.")
            if cover and not boolean(data.get("confirm_cover",False)):
                raise ValueError("Anrechnung in der Rezept-Einheit bestätigen.")
            self.save_meal(db,day,payload)
            db.execute("""INSERT INTO food_leftover_use(day,slot,leftover_id,recipe_id,quantity,ingredient_index,ingredient_name,ingredient_unit,
                ingredient_amount,recipe_servings,covered_amount,covered_portions,deduct,used) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,0)""",
                (day,slot,data["id"],rid,qty,c["ingredient_index"],ing["name"],ing["unit"],ing["amount"],
                 recipe["servings"],cover,suggestion["demand"],int(bool(cover))))
            return "Zutatenrest reserviert und Mahlzeit eingeplant. Bestätigte Anrechnung reduziert den Einkaufsbedarf.",None
        if op in ("release","consume","undo"):
            day=parse_date(data["day"]).isoformat()
            slot=data["slot"]
            row=db.execute("SELECT * FROM food_leftover_use WHERE day=? AND slot=?",(day,slot)).fetchone()
            if not row:
                raise ValueError("Restreservierung nicht gefunden.")
            if op=="release":
                if row["used"]:
                    raise ValueError("Gebuchte Entnahme zuerst rückgängig machen.")
                db.execute("DELETE FROM food_leftover_use WHERE day=? AND slot=?",(day,slot))
                return "Reservierung gelöst; Rezept und Restbestand bleiben erhalten.",None
            lot=db.execute("SELECT * FROM food_leftover WHERE id=?",(row["leftover_id"],)).fetchone()
            if op=="consume":
                if row["used"] or day>self.today().isoformat() or row["quantity"]>lot["quantity"]+1e-8:
                    raise ValueError("Entnahme noch nicht möglich oder bereits gebucht.")
                if lot["best_before"] and lot["best_before"]<day:
                    raise ValueError("Eingetragenes Lagerdatum überschritten; Rest zuerst prüfen.")
                change=-row["quantity"]
            else:
                if not row["used"]:
                    raise ValueError("Keine gebuchte Entnahme.")
                change=row["quantity"]
            db.execute("UPDATE food_leftover SET quantity=MAX(0,quantity+?) WHERE id=?",(change,lot["id"]))
            db.execute("UPDATE food_leftover_use SET used=? WHERE day=? AND slot=?",(op=="consume",day,slot))
            return ("Restverbrauch gebucht." if op=="consume" else "Restverbrauch zurückgebucht."),None
        if op=="discard":
            lid=clean(data["id"],64)
            if not db.execute("SELECT 1 FROM food_leftover WHERE id=?",(lid,)).fetchone():
                raise ValueError("Rest nicht gefunden.")
            free=self.food_available(db,lid)
            db.execute("UPDATE food_leftover SET quantity=MAX(0,quantity-?) WHERE id=?",(free,lid))
            if not db.execute("SELECT 1 FROM food_leftover_use WHERE leftover_id=?",(lid,)).fetchone():
                db.execute("DELETE FROM food_leftover WHERE id=?",(lid,))
            return "Freier Restbestand entfernt; Reservierungen bleiben erhalten.",None
        raise ValueError("Unbekannte Resteverwaltungsaktion.")

    def consume_pantry(self,db,data):
        key=clean(data["key"],250)
        row=db.execute("SELECT quantity,unit FROM pantry WHERE product_key=?", (key,)).fetchone()
        qty=amount(data["quantity"])
        if not row or row["quantity"] is None or qty is None or qty>row["quantity"]:
            raise ValueError("Verbrauch überschreitet den erfassten Mengenbestand.")
        db.execute("""UPDATE pantry SET quantity=MAX(0,quantity-?),
                   status=CASE WHEN quantity-?<=0 THEN 'empty'
                   WHEN minimum IS NOT NULL AND quantity-?<minimum THEN 'low' ELSE status END
                   WHERE product_key=?""", (qty,qty,qty,key))

    def manual_product(self,db,week,data):
        if data.get("delete"):
            db.execute("DELETE FROM shopping_manual WHERE week=? AND id=?",(week,clean(data["id"],64)))
            return
        name=clean(data["name"],120)
        if not name:
            raise ValueError("Produktname fehlt.")
        qty=amount(data.get("quantity"))
        unit=clean(data.get("unit",""),30)
        mid=data.get("id")
        if mid:
            if not db.execute("SELECT 1 FROM shopping_manual WHERE week=? AND id=?",(week,mid)).fetchone():
                raise ValueError("Einkaufseintrag nicht gefunden.")
            db.execute("UPDATE shopping_manual SET name=?,quantity=?,unit=? WHERE id=?",(name,qty,unit,mid))
        else:
            db.execute("INSERT INTO shopping_manual VALUES(?,?,?,?,?)",(uuid.uuid4().hex,week,name,qty,unit))
        key,_=canonical_product(db,name)
        db.execute("INSERT INTO shopping_week VALUES(?,?,'buy') ON CONFLICT(week,product_key) DO UPDATE SET status='buy'",(week,key))

    def pantry_items(self,db):
        rows=[]
        for r in db.execute("SELECT * FROM pantry ORDER BY name COLLATE NOCASE"):
            rows.append(dict(r))
        return rows

    def save_pantry(self,db,data):
        name=clean(data.get("name",""),120)
        key=clean(data.get("key",""),250) or canonical_product(db,name)[0]
        if not key:
            raise ValueError("Produktname fehlt.")
        alias=db.execute("SELECT product_key FROM product_alias WHERE alias=?",(key,)).fetchone()
        if alias and not data.get("delete"):
            key=alias["product_key"]
        if data.get("delete"):
            db.execute("DELETE FROM pantry WHERE product_key=?",(key,))
            return
        if not name:
            raise ValueError("Produktname fehlt.")
        def nonnegative(n):
            return 0 if type(n) in (int,float) and n==0 else amount(n)
        quantity=nonnegative(data.get("quantity"))
        minimum=nonnegative(data.get("minimum"))
        unit=clean(data.get("unit",""),30)
        status=data.get("status","unknown")
        if status not in ("unknown","enough","low","empty"):
            raise ValueError("Ungültiger Vorratsstatus.")
        best=data.get("best_before") or None
        if best:
            best=parse_date(best).isoformat()
        db.execute("""INSERT INTO pantry VALUES(?,?,?,?,?,?,?) ON CONFLICT(product_key) DO UPDATE SET
            name=excluded.name,quantity=excluded.quantity,unit=excluded.unit,minimum=excluded.minimum,status=excluded.status,best_before=excluded.best_before""",
            (key,name,quantity,unit,minimum,status,best))

    def rate_recipe(self,db,data):
        rid=self.require_recipe(db,data["id"])
        pid=self.require_person(db,data["person"],active=False)
        rating=integer(data["rating"],0,5)
        if rating:
            db.execute("INSERT INTO recipe_rating VALUES(?,?,?) ON CONFLICT(recipe_id,person_id) DO UPDATE SET rating=excluded.rating",(rid,pid,rating))
        else:
            db.execute("DELETE FROM recipe_rating WHERE recipe_id=? AND person_id=?",(rid,pid))

    def duplicate_recipe(self,db,data):
        rid=self.require_recipe(db,data["id"])
        r=self.recipe_dict(db.execute("SELECT * FROM recipe WHERE id=?",(rid,)).fetchone())
        r.pop("id")
        r["name"]=clean(data["name"],120)
        r["archived"]=False
        self.save_recipe(db,r)
        return "Rezept als eigene Variante gespeichert."

    def template_action(self,db,start,data):
        op=data.get("operation")
        if op=="save":
            name=clean(data["name"],100)
            if not name:
                raise ValueError("Vorlagenname fehlt.")
            rows=self.read_meals(db,start.isoformat(),(start+timedelta(days=6)).isoformat())
            content=[]
            for (day,slot),m in sorted(rows.items(),key=lambda x:(x[0][0],MEALS.index(x[0][1]))):
                if not self.meal_filled(m):
                    continue
                row={**m,"prepared_id":None,"prepared_portions":None,"prepared_used":False,"offset":(parse_date(day)-start).days,"slot":slot}
                if row["source_day"]:
                    src=(parse_date(row["source_day"])-start).days
                    if src<0:
                        row.update(source_day=None,source_slot=None)
                    else:
                        row["source_offset"]=src
                row.pop("source_day",None)
                row.pop("food_leftover",None)
                content.append(row)
            if not content:
                raise ValueError("Woche ist leer.")
            if db.execute("SELECT 1 FROM week_template WHERE name=?",(name,)).fetchone():
                raise ValueError("Vorlagenname bereits vorhanden.")
            db.execute("INSERT INTO week_template VALUES(?,?,?)",(uuid.uuid4().hex,name,json.dumps(content,ensure_ascii=False)))
            return "Wochenvorlage gespeichert."
        tid=clean(data["id"],64)
        if op=="delete":
            db.execute("DELETE FROM week_template WHERE id=?",(tid,))
            return "Vorlage gelöscht."
        if op!="apply":
            raise ValueError("Unbekannte Vorlagenaktion.")
        row=db.execute("SELECT content FROM week_template WHERE id=?",(tid,)).fetchone()
        if not row:
            raise ValueError("Vorlage fehlt.")
        count=0
        for m in json.loads(row["content"]):
            day=(start+timedelta(days=m["offset"])).isoformat()
            current=self.read_meals(db,day,day).get((day,m["slot"]),self.empty_meal())
            if current["locked"] or self.meal_filled(current):
                continue
            if any(not db.execute("SELECT 1 FROM recipe WHERE id=? AND archived=0",(rid,)).fetchone() for rid in m["recipe_ids"]):
                continue
            if "source_offset" in m:
                source_day=(start+timedelta(days=m["source_offset"])).isoformat()
                source=self.read_meals(db,source_day,source_day).get((source_day,m["source_slot"]))
                if not source or source["recipe_ids"]!=m["recipe_ids"] or source["source_day"]:
                    continue
                m["source_day"]=source_day
            self.save_meal(db,day,m)
            count+=1
        return f"{count} freie Mahlzeiten aus Vorlage übernommen."

    def recurring_action(self,db,start,data):
        op=data.get("operation")
        if op=="delete":
            db.execute("DELETE FROM recurring_meal WHERE id=?",(clean(data["id"],64),))
            return "Wiederholung entfernt."
        if op=="apply":
            return f"{self.apply_recurring(db,start)} wiederkehrende Mahlzeiten eingeplant."
        if op!="save":
            raise ValueError("Unbekannte Wiederholungsaktion.")
        weekday=integer(data["weekday"],0,6)
        slot=data["slot"]
        if slot not in MEALS:
            raise ValueError("Ungültige Mahlzeit.")
        rid=self.require_recipe(db,data["recipe_id"])
        portions=data.get("portions")
        if portions is not None:
            portions=integer(portions,1,20)
        interval=integer(data.get("interval_weeks",1),1,12)
        origin=parse_date(data.get("start_day",start.isoformat()))
        origin=origin-timedelta(days=origin.weekday())
        auto=boolean(data.get("auto",True))
        db.execute("INSERT INTO recurring_meal(id,weekday,slot,recipe_id,portions,start_day,interval_weeks,auto) VALUES(?,?,?,?,?,?,?,?)",(uuid.uuid4().hex,weekday,slot,rid,portions,origin.isoformat(),interval,auto))
        if auto and start+timedelta(days=6)>=self.today():
            self.apply_recurring(db,start,auto=True)
        return "Wiederholung gespeichert."

    def apply_recurring(self,db,start,auto=False):
        count=0
        for r in db.execute("SELECT * FROM recurring_meal "+("WHERE auto=1 " if auto else "")+"ORDER BY rowid").fetchall():
            delta=(start-parse_date(r["start_day"])).days//7
            if delta<0 or delta%r["interval_weeks"]:
                continue
            day=(start+timedelta(days=r["weekday"])).isoformat()
            if auto and (parse_date(day)<self.today() or db.execute("SELECT 1 FROM recurring_applied WHERE rule_id=? AND day=?",(r["id"],day)).fetchone()):
                continue
            meal=self.read_meals(db,day,day).get((day,r["slot"]),self.empty_meal())
            recipe=db.execute(f"SELECT {RECIPE_PLANNING_COLUMNS} FROM recipe WHERE id=? AND archived=0",(r["recipe_id"],)).fetchone()
            if meal["locked"] or self.meal_filled(meal):
                db.execute("INSERT OR IGNORE INTO recurring_applied VALUES(?,?)",(r["id"],day))
                continue
            if not recipe or not season_weight(self.recipe_dict(recipe),parse_date(day).month):
                continue
            if not sum(self.presence(db,day)["participation"][r["slot"]].values()):
                continue
            self.save_meal(db,day,{"slot":r["slot"],"recipe_id":r["recipe_id"],"portions":r["portions"],"locked":True})
            db.execute("INSERT OR IGNORE INTO recurring_applied VALUES(?,?)",(r["id"],day))
            count+=1
        return count

    def timers(self,db):
        return [{**dict(r),"recipients":json.loads(r["recipients"]),"sent":json.loads(r["sent"])} for r in db.execute("SELECT id,name,due,recipients,sent,state FROM kitchen_timer ORDER BY due DESC LIMIT 50")]

    def timer_action(self,db,data):
        op=data.get("operation")
        if op in ("cancel","delete"):
            tid=clean(data["id"],64)
            if op=="delete":
                db.execute("DELETE FROM kitchen_timer WHERE id=?",(tid,))
            else:
                db.execute("UPDATE kitchen_timer SET state='cancelled' WHERE id=?",(tid,))
            return
        if op!="start":
            raise ValueError("Unbekannte Timer-Aktion.")
        name=clean(data.get("name","Küchentimer"),100)
        minutes=integer(data["minutes"],1,1440)
        recipients=data.get("recipients",[])
        if not isinstance(recipients,list) or len(recipients)>MAX_PEOPLE:
            raise ValueError("Ungültige Empfänger.")
        recipients=sorted(set(self.require_person(db,p) for p in recipients))
        people={p["id"]:p for p in self.people(db,True)}
        if any(not people[p]["notify"] for p in recipients):
            raise ValueError("Zuerst Handy zuordnen.")
        if db.execute("SELECT COUNT(*) FROM kitchen_timer WHERE state='running'").fetchone()[0]>=30:
            raise ValueError("Maximal 30 laufende Timer.")
        db.execute("INSERT INTO kitchen_timer(id,name,due,recipients) VALUES(?,?,?,?)",(uuid.uuid4().hex,name or "Küchentimer",datetime.now(timezone.utc).timestamp()+60*minutes,json.dumps(recipients)))

    def collect_due_timers(self,now):
        timestamp=now.timestamp()
        tasks=[]
        with self.connect(True) as db:
            people={p["id"]:p for p in self.people(db,True)}
            for r in db.execute("SELECT * FROM kitchen_timer WHERE state IN ('running','finished') AND due<=?",(timestamp,)).fetchall():
                if r["state"]=="running":
                    db.execute("UPDATE kitchen_timer SET state='finished' WHERE id=?",(r["id"],))
                if timestamp-r["due"]>86400:
                    continue
                attempts=json.loads(r["attempts"])
                sent=set(json.loads(r["sent"]))
                claimed=False
                for pid in json.loads(r["recipients"]):
                    if pid in sent or not people.get(pid,{}).get("notify") or timestamp-attempts.get(pid,0)<60:
                        continue
                    attempts[pid]=timestamp
                    claimed=True
                    tasks.append({"id":r["id"],"person":pid,"service":people[pid]["notify"],"message":r["name"]+" ist abgelaufen."})
                if claimed:
                    db.execute("UPDATE kitchen_timer SET attempts=? WHERE id=?",(json.dumps(attempts),r["id"]))
        return tasks

    def mark_timer_sent(self,tid,pid):
        with self.connect(True) as db:
            row=db.execute("SELECT sent FROM kitchen_timer WHERE id=?",(tid,)).fetchone()
            if row:
                sent=set(json.loads(row["sent"]))
                sent.add(pid)
                db.execute("UPDATE kitchen_timer SET sent=? WHERE id=?",(json.dumps(sorted(sent)),tid))

    def calendar_entries(self,first,last):
        first,last=parse_date(first),parse_date(last)
        if last<first or (last-first).days>400:
            raise ValueError("Kalenderbereich maximal 400 Tage.")
        with self.connect() as db:
            rows=self.read_meals(db,first.isoformat(),last.isoformat())
            names={r["id"]:r["name"] for r in db.execute("SELECT id,name FROM recipe")}
            out=[]
            for (day,slot),m in sorted(rows.items(),key=lambda x:(x[0][0],MEALS.index(x[0][1]))):
                title=m["title"] or " + ".join(names[r] for r in m["recipe_ids"]) or m["note"]
                if title:
                    out.append({"day":day,"slot":slot,"name":title,"description":m["note"]})
            for r in db.execute("SELECT day,note FROM attendance WHERE day BETWEEN ? AND ? ORDER BY day",(first.isoformat(),last.isoformat())):
                linked=[x["name"] for x in db.execute("SELECT recipe.name FROM day_recipe JOIN recipe ON recipe.id=day_recipe.recipe_id WHERE day_recipe.day=?",(r["day"],))]
                if r["note"] or linked:
                    out.append({"day":r["day"],"slot":"prep","name":r["note"] or "Vorbereitung","description":", ".join(linked)})
            return out
