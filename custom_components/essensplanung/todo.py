from datetime import timedelta
from homeassistant.components.todo import TodoItem,TodoItemStatus,TodoListEntity,TodoListEntityFeature
from homeassistant.exceptions import HomeAssistantError
from .native import native,current_week

SCAN_INTERVAL=timedelta(seconds=30)
def summary(row):
    q=row["buy_quantities"] if row["status"]=="buy" else row["quantities"]
    qty=" + ".join(f"{p['amount']:g} {p['unit']}" for p in q)
    return row["name"]+(f" · {qty}" if qty else "")
class MealTodo(TodoListEntity):
    _attr_name="Essensplanung Einkaufsliste"
    _attr_unique_id="essensplanung_einkaufsliste"
    _attr_supported_features=TodoListEntityFeature.CREATE_TODO_ITEM|TodoListEntityFeature.UPDATE_TODO_ITEM
    _attr_should_poll=True
    entity_id="todo.essensplanung_einkaufsliste"
    def __init__(self,hass):
        self._data=native(hass)
        self._attr_todo_items=None
    async def async_update(self):
        d=await self._data.get()
        self._attr_todo_items=[TodoItem(uid=d["week"]+":"+r["key"],summary=summary(r),
            status=TodoItemStatus.COMPLETED if r["status"]=="done" else TodoItemStatus.NEEDS_ACTION)
            for r in d["shopping_grouped"] if r["status"]!="available"]
    async def async_create_todo_item(self,item):
        try:
            await self._data.mutate("shopping_manual",current_week(),{"name":item.summary,"quantity":None,"unit":""})
        except (ValueError,TypeError) as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_update_ha_state(force_refresh=True)
    async def async_update_todo_item(self,item):
        existing=next((x for x in self._attr_todo_items or [] if x.uid==item.uid),None)
        if not existing or item.summary!=existing.summary:
            raise HomeAssistantError("Produkt umbenennen oder bearbeiten bitte im Essensplanungs-Panel.")
        week,key=item.uid.split(":",1)
        if week!=current_week():
            raise HomeAssistantError("Woche hat gewechselt; Liste neu laden.")
        await self._data.mutate("shopping_item",week,{"key":key,"status":"done" if item.status==TodoItemStatus.COMPLETED else "buy"})
        await self.async_update_ha_state(force_refresh=True)
async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([MealTodo(hass)],True)
