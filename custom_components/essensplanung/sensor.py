from datetime import timedelta
from homeassistant.components.sensor import SensorEntity
from homeassistant.util import dt as dt_util
from .native import native,meal_name

SCAN_INTERVAL=timedelta(seconds=30)
SENSORS={
    "heute_fruehstueck":("Frühstück heute","mdi:coffee-outline"),
    "heute_mittagessen":("Mittagessen heute","mdi:weather-sunny"),
    "heute_abendessen":("Abendessen heute","mdi:weather-night"),
    "offene_einkaeufe":("Offene Einkäufe","mdi:cart-outline"),
    "rezeptanzahl":("Rezepte im Bestand","mdi:book-open-variant"),
    "laufende_timer":("Laufende Küchentimer","mdi:timer-outline"),
}
class PlanSensor(SensorEntity):
    _attr_should_poll=True
    def __init__(self,hass,key):
        self._data=native(hass)
        self.key=key
        self._attr_name="Essensplanung "+SENSORS[key][0]
        self._attr_icon=SENSORS[key][1]
        self.entity_id="sensor.essensplanung_"+key
        self._attr_unique_id="essensplanung_"+key
    async def async_update(self):
        try:
            d=await self._data.get()
            self._attr_available=True
            if self.key.startswith("heute_"):
                slot={"heute_fruehstueck":"breakfast","heute_mittagessen":"lunch","heute_abendessen":"dinner"}[self.key]
                row=next(x for x in d["days"] if x["day"]==dt_util.now().date().isoformat())
                m=row["meals"][slot]
                value=meal_name(m,{r["id"]:r["name"] for r in d["recipes"]})
                self._attr_native_value=value[:255]
                self._attr_extra_state_attributes={"portionen":m.get("demand",0),"vorbereiten":m.get("cook_total",0),"restemahlzeit":bool(m.get("source_day"))}
            elif self.key=="offene_einkaeufe":
                self._attr_native_value=sum(x["status"]=="buy" for x in d["shopping_grouped"])
            elif self.key=="rezeptanzahl":
                self._attr_native_value=sum(not x["archived"] for x in d["recipes"])
            else:
                self._attr_native_value=sum(x["state"]=="running" for x in d["timers"])
        except Exception:
            self._attr_available=False
            raise

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([PlanSensor(hass,k) for k in SENSORS],True)
