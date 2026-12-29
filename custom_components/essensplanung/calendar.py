from datetime import datetime,time,timedelta
from homeassistant.components.calendar import CalendarEntity,CalendarEvent
from homeassistant.util import dt as dt_util
from .native import native

SCAN_INTERVAL=timedelta(seconds=30)
SLOTS={"breakfast":("Frühstück",8),"lunch":("Mittagessen",12),"dinner":("Abendessen",18),"prep":("Vorbereitung",9)}
class MealCalendar(CalendarEntity):
    _attr_name="Essensplanung"
    _attr_unique_id="essensplanung_calendar"
    _attr_should_poll=True
    entity_id="calendar.essensplanung"
    def __init__(self,hass):
        self._data=native(hass)
        self._event=None
    @property
    def event(self):
        return self._event
    async def async_get_events(self,hass,start_date,end_date):
        start_date=dt_util.as_local(start_date)
        end_date=dt_util.as_local(end_date)
        rows=await hass.async_add_executor_job(self._data.store.calendar_entries,start_date.date().isoformat(),end_date.date().isoformat())
        events=[]
        for r in rows:
            label,hour=SLOTS[r["slot"]]
            start=datetime.combine(datetime.fromisoformat(r["day"]).date(),time(hour),tzinfo=start_date.tzinfo)
            end=start+timedelta(minutes=30)
            if start<end_date and end>start_date:
                events.append(CalendarEvent(start=start,end=end,summary=f"{label}: {r['name']}",description=r["description"]))
        return sorted(events,key=lambda e:e.start)
    async def async_update(self):
        now=dt_util.now()
        events=await self.async_get_events(self.hass,now,now+timedelta(days=90))
        self._event=events[0] if events else None
async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([MealCalendar(hass)],True)
