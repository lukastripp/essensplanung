from datetime import timedelta
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.util import dt as dt_util
from .native import native
SCAN_INTERVAL=timedelta(seconds=30)

class PrepSensor(BinarySensorEntity):
    _attr_name="Essensplanung Vorbereitung fällig"
    _attr_unique_id="essensplanung_vorbereitung_faellig"
    _attr_icon="mdi:calendar-clock"
    _attr_should_poll=True
    entity_id="binary_sensor.essensplanung_vorbereitung_faellig"
    def __init__(self,hass):
        self._data=native(hass)
    async def async_update(self):
        d=await self._data.get()
        today=next(x for x in d["days"] if x["day"]==dt_util.now().date().isoformat())
        self._attr_is_on=bool(today["note_recipes"] or today["note"])
        self._attr_extra_state_attributes={"notiz":today["note"],"rezepte":[r["name"] for r in d["recipes"] if r["id"] in [v["recipe_id"] for v in today["note_recipes"]]]}
async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([PrepSensor(hass)],True)
