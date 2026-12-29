"""Common native entity access. One cached SQLite snapshot per update window."""
import asyncio
import time
from datetime import timedelta
from homeassistant.util import dt as dt_util

def current_week():
    today=dt_util.now().date()
    return (today-timedelta(days=today.weekday())).isoformat()

class NativeData:
    def __init__(self,hass):
        self.hass=hass
        self.store=hass.data["essensplanung"]
        self.lock=asyncio.Lock()
        self.snapshot=None
        self.last=0
    async def get(self,force=False):
        async with self.lock:
            week=current_week()
            if force or not self.snapshot or self.snapshot["week"]!=week or time.monotonic()-self.last>10:
                self.snapshot=await self.hass.async_add_executor_job(self.store.request,"get",week,{})
                self.last=time.monotonic()
            return self.snapshot
    async def mutate(self,action,week,data):
        async with self.lock:
            result=await self.hass.async_add_executor_job(self.store.request,action,week,data)
            self.last=0
            return result

def native(hass):
    if "essensplanung_native" not in hass.data:
        hass.data["essensplanung_native"]=NativeData(hass)
    return hass.data["essensplanung_native"]

def meal_name(meal,recipes):
    return meal.get("title") or " + ".join(recipes.get(r,"") for r in meal.get("recipe_ids",[])) or meal.get("note") or "Nicht geplant"
