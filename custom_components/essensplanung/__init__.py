"""Local meal planning for a configurable household."""
import logging
import asyncio
import re
from datetime import timedelta
import sqlite3
from pathlib import Path

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import SOURCE_IMPORT
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .store import MealStore
from .import_transfer import ImportTransfers, commit_transfer
from .url_import import import_url

from .const import DATABASE_FILE, DOMAIN, VERSION, PANEL_COMPONENT, PANEL_PATH, PANEL_URL, PLATFORMS

BUNDLED_FRONTEND = Path(__file__).parent / "frontend" / "essensplanung-panel.js"
_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = vol.Schema({vol.Optional(DOMAIN): vol.Any(None, {})}, extra=vol.ALLOW_EXTRA)


async def async_setup(hass, config):
    """Register shared routes once and migrate the old YAML integration, if needed."""
    if not await hass.async_add_executor_job(BUNDLED_FRONTEND.is_file):
        _LOGGER.error("Essensplanung-Frontend fehlt: %s", BUNDLED_FRONTEND)
        return False

    await hass.http.async_register_static_paths([
        StaticPathConfig(PANEL_URL, str(BUNDLED_FRONTEND), False)
    ])
    websocket_api.async_register_command(hass, ws_request)
    if DOMAIN in config and not hass.config_entries.async_entries(DOMAIN):
        store = MealStore(hass.config.path(DATABASE_FILE))
        try:
            previously_migrated = await hass.async_add_executor_job(store.gui_initialized)
        except (OSError, sqlite3.Error):
            # Let the config entry display the actual database setup error.
            previously_migrated = False
        if not previously_migrated:
            hass.async_create_task(hass.config_entries.flow.async_init(
                DOMAIN, context={"source": SOURCE_IMPORT}, data={}
            ))
    return True


async def async_setup_entry(hass, entry):
    """Set up a single household from the UI or an imported YAML entry."""
    if DOMAIN in hass.data:
        raise ConfigEntryError("Essensplanung ist bereits aktiv.")
    store = MealStore(hass.config.path(DATABASE_FILE))
    store.today = lambda: dt_util.now().date()
    if entry.data.get("reuse_database") and not await hass.async_add_executor_job(Path(store.path).is_file):
        raise ConfigEntryNotReady("Vorhandene SQLite-Datei fehlt. Bitte das Backup wiederherstellen.")
    try:
        await hass.async_add_executor_job(
            store.initialize, entry.data.get("seed_demo", False), entry.data.get("initial_people")
        )
    except ValueError as err:
        raise ConfigEntryError(str(err)) from err
    except (OSError, sqlite3.Error) as err:
        raise ConfigEntryNotReady("SQLite-Datenbank konnte nicht geöffnet werden.") from err

    hass.data[DOMAIN] = store
    hass.data[DOMAIN + "_import_lock"] = asyncio.Lock()
    hass.data[DOMAIN + "_import_transfers"] = ImportTransfers()
    panel_registered = False
    platforms_started = False
    try:
        await panel_custom.async_register_panel(
            hass,
            webcomponent_name=PANEL_COMPONENT,
            frontend_url_path=PANEL_PATH,
            sidebar_title="Essensplanung",
            sidebar_icon="mdi:silverware-fork-knife",
            module_url=f"{PANEL_URL}?v={VERSION}",
            require_admin=False,
            embed_iframe=False,
            config={},
        )
        panel_registered = True
        platforms_started = True
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        await hass.async_add_executor_job(store.mark_gui_initialized)
    except Exception:
        if platforms_started:
            await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
        if panel_registered:
            frontend.async_remove_panel(hass, PANEL_PATH)
        _clear_runtime(hass)
        raise
    # SQLite is authoritative; never replay first-time setup choices.
    if dict(entry.data) != {"reuse_database": True}:
        hass.config_entries.async_update_entry(entry, data={"reuse_database": True})

    lock = asyncio.Lock()
    timer_lock = asyncio.Lock()

    async def reminder_tick(now):
        if hass.data.get(DOMAIN) is not store or lock.locked():
            return
        async with lock:
            try:
                due = await hass.async_add_executor_job(store.collect_due_reminders, dt_util.as_local(now))
                for task in due:
                    try:
                        await send_mobile(hass, task["service"], task["message"], "Essensplanung · Erinnerung")
                    except Exception:
                        store.log("warning", "Mobile Erinnerung nicht übergeben; erneuter Versuch folgt.")
                        _LOGGER.warning("Essensplanung: mobile Erinnerung konnte nicht übergeben werden.", exc_info=True)
                    else:
                        await hass.async_add_executor_job(store.mark_reminder_sent, task["day"], task["revision"], task["person"])
            except (OSError, sqlite3.Error):
                store.log("error", "Datenbankfehler bei der Erinnerungsprüfung.")
                _LOGGER.exception("Essensplanung: Erinnerungsprüfung fehlgeschlagen.")
    async def timer_tick(now):
        if hass.data.get(DOMAIN) is not store or timer_lock.locked():
            return
        async with timer_lock:
            try:
                due = await hass.async_add_executor_job(store.collect_due_timers,now)
                for task in due:
                    try:
                        await send_mobile(hass,task["service"],task["message"],"Essensplanung · Küchentimer")
                    except Exception:
                        _LOGGER.warning("Essensplanung: Timer-Nachricht nicht übergeben.",exc_info=True)
                    else:
                        await hass.async_add_executor_job(store.mark_timer_sent,task["id"],task["person"])
            except (OSError,sqlite3.Error):
                _LOGGER.exception("Essensplanung: Timerprüfung fehlgeschlagen.")
    entry.async_on_unload(async_track_time_interval(hass, reminder_tick, timedelta(minutes=1)))
    entry.async_on_unload(async_track_time_interval(hass, timer_tick, timedelta(seconds=10)))
    return True


def _clear_runtime(hass):
    for key in (DOMAIN, DOMAIN + "_native", DOMAIN + "_import_lock", DOMAIN + "_import_transfers"):
        hass.data.pop(key, None)


async def async_unload_entry(hass, entry):
    """Remove panel and entities; HA cancels registered intervals on unload."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    frontend.async_remove_panel(hass, PANEL_PATH)
    _clear_runtime(hass)
    # Retain database and migration marker, also on removal from the UI.
    return True


async def send_mobile(hass, service, message, title):
    if not isinstance(service, str) or not re.fullmatch(r"mobile_app_[a-z0-9_]+", service):
        raise ValueError("Ungültiger Handy-Benachrichtigungsdienst.")
    if not hass.services.has_service("notify", service):
        raise ValueError("Handy-Benachrichtigungsdienst nicht verfügbar.")
    await hass.services.async_call("notify", service,
        {"title": title, "message": message,
         "data": {"url": "/essensplanung", "clickAction": "/essensplanung"}}, blocking=True)


@websocket_api.websocket_command({
    vol.Required("type"): "essensplanung/request",
    vol.Required("action"): vol.In(
        ["get", "photo", "attendance", "attendance_import", "day_note", "meal", "move", "clear_week", "recipe", "archive", "generate", "settings", "diagnostics", "export_recipes", "import_recipes", "import_begin", "import_chunk", "import_commit", "import_cancel", "shopping_item", "shopping_product", "delete_recipe", "notify_services", "notify_test", "shopping_manual", "pantry", "pantry_consume", "prepared_batch", "leftover", "recipe_rating", "duplicate_recipe", "template", "recurring", "kitchen_timer", "recipe_url"]
    ),
    vol.Required("week"): cv.string,
    vol.Optional("data", default={}): dict,
})
@websocket_api.async_response
async def ws_request(hass, connection, msg):
    """Authenticated HA users share the household meal plan."""
    store = hass.data.get(DOMAIN)
    if store is None:
        connection.send_error(msg["id"], "not_ready", "Essensplanung ist noch nicht eingerichtet oder gerade nicht geladen.")
        return
    try:
        if msg["action"] in ("import_begin", "import_chunk", "import_commit", "import_cancel"):
            transfers = hass.data[DOMAIN + "_import_transfers"]
            owner, week, data = connection.user.id, msg["week"], msg["data"]
            action = msg["action"]
            if action == "import_begin":
                result = transfers.begin(owner, week, data.get("bytes"))
            elif action == "import_chunk":
                result = transfers.append(owner, week, data.get("token"), data.get("index"), data.get("fragment"))
            elif action == "import_cancel":
                result = transfers.cancel(owner, week, data.get("token"))
            else:
                parts = transfers.finish(owner, week, data.get("token"))
                result = await hass.async_add_executor_job(commit_transfer, store, week, parts)
            connection.send_result(msg["id"], result)
            return
        if msg["action"] == "recipe_url":
            if not connection.user.is_admin:
                raise ValueError("URL-Import ist aus Sicherheitsgründen für HA-Administratoren verfügbar.")
            lock=hass.data[DOMAIN+"_import_lock"]
            if lock.locked():
                raise ValueError("Ein URL-Import läuft bereits.")
            async with lock:
                recipe=await hass.async_add_executor_job(import_url,msg["data"].get("url"))
            connection.send_result(msg["id"],{"recipe":recipe})
            return
        if msg["action"] == "notify_services":
            services = hass.services.async_services().get("notify", {})
            connection.send_result(msg["id"], {"services": sorted(k for k in services if re.fullmatch(r"mobile_app_[a-z0-9_]+", k))})
            return
        if msg["action"] == "notify_test":
            try:
                await send_mobile(hass, msg["data"].get("service"), "Testnachricht aus der Essensplanung.", "Essensplanung")
            except Exception:
                connection.send_error(msg["id"], "notify_error", "Testnachricht konnte nicht übergeben werden. Handy-Dienst und Home-Assistant-Protokoll prüfen.")
                return
            connection.send_result(msg["id"], {"notice":"Testnachricht an Home Assistant übergeben."})
            return
        result = await hass.async_add_executor_job(
            store.request, msg["action"], msg["week"], msg["data"]
        )
    except (ValueError, TypeError, KeyError) as err:
        connection.send_error(msg["id"], "invalid_input", str(err))
    except (OSError, sqlite3.Error):
        _LOGGER.exception("Essensplanung: Datenbankfehler")
        connection.send_error(msg["id"], "database_error", "SQLite-Datenbank konnte nicht bearbeitet werden.")
    else:
        connection.send_result(msg["id"], result)
