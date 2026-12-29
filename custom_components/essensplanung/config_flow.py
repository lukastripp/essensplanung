"""Native Home Assistant configuration and one-time legacy YAML import."""
from pathlib import Path

import voluptuous as vol
from homeassistant import config_entries

from .const import DATABASE_FILE, DOMAIN
from .store import MAX_PEOPLE


def parse_people(value):
    """Allow one to twenty named household members."""
    if not isinstance(value, str):
        raise ValueError("invalid_people")
    names = [name.strip() for name in value.split(",")]
    if not 1 <= len(names) <= MAX_PEOPLE or any(
        not name or len(name) > 60 or any(ord(char) < 32 for char in name)
        for name in names
    ):
        raise ValueError("invalid_people")
    if len({name.casefold() for name in names}) != len(names):
        raise ValueError("duplicate_people")
    return names


class EssensplanungConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        path = Path(self.hass.config.path(DATABASE_FILE))
        if await self.hass.async_add_executor_job(path.is_file):
            return await self.async_step_existing()
        errors = {}
        if user_input is not None:
            try:
                names = parse_people(user_input["people"])
            except ValueError as err:
                errors["people"] = str(err)
            else:
                return self.async_create_entry(
                    title="Essensplanung",
                    data={"initial_people": names, "seed_demo": user_input["seed_demo"]},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required("people", default="Person A, Person B"): str,
                vol.Required("seed_demo", default=False): bool,
            }),
            errors=errors,
        )

    async def async_step_existing(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is not None:
            return self.async_create_entry(
                title="Essensplanung", data={"reuse_database": True}
            )
        return self.async_show_form(step_id="existing", data_schema=vol.Schema({}))

    async def async_step_import(self, user_input=None):
        """Automatically adopt legacy YAML without opening a second instance."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        path = Path(self.hass.config.path(DATABASE_FILE))
        exists = await self.hass.async_add_executor_job(path.is_file)
        return self.async_create_entry(
            title="Essensplanung",
            data={"reuse_database": exists} if exists else {"seed_demo": False},
        )
