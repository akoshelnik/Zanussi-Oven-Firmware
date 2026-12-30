"""Config flow for Zanussi Oven."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_NAME

from .const import DOMAIN, HA_PRINCIPAL_UUID, NAME


class ZanussiOvenConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up the oven using the already configured Home Assistant MQTT integration."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Create the single Home Assistant MQTT principal entry."""
        await self.async_set_unique_id(HA_PRINCIPAL_UUID)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(
                title=user_input[CONF_NAME],
                data={CONF_NAME: user_input[CONF_NAME]},
            )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_NAME, default=NAME): str}
            ),
            description_placeholders={
                "mqtt": "The Home Assistant MQTT integration must already be connected."
            },
        )
