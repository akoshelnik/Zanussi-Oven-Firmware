"""Zanussi Oven Home Assistant integration."""
from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, PLATFORMS
from .coordinator import OvenCoordinator

SERVICE_REGISTER = "register"
SERVICE_SET_PROGRAM = "set_program"
SERVICE_REVOKE_DEVICE = "revoke_device"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up MQTT transport and all entities."""
    coordinator = OvenCoordinator(hass, entry)
    try:
        await coordinator.async_start()
    except Exception as err:
        raise ConfigEntryNotReady(f"Could not subscribe to the Home Assistant MQTT integration: {err}") from err
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(
        entry, [Platform(platform) for platform in PLATFORMS]
    )

    async def handle_register(call: ServiceCall) -> None:
        await coordinator.async_register(call.data["code"])

    async def handle_set_program(call: ServiceCall) -> None:
        await coordinator.async_command(
            "set_program",
            {
                "mode": call.data["mode"],
                "duration_minutes": call.data["duration_minutes"],
                "delay_minutes": call.data["delay_minutes"],
            },
        )

    async def handle_revoke_device(call: ServiceCall) -> None:
        await coordinator.async_command(
            "revoke_device", {"installation_uuid": call.data["installation_uuid"]}
        )

    hass.services.async_register(
        DOMAIN,
        SERVICE_REGISTER,
        handle_register,
        schema=vol.Schema({vol.Required("code"): vol.All(cv.string, vol.Length(min=4, max=4))}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_PROGRAM,
        handle_set_program,
        schema=vol.Schema(
            {
                vol.Required("mode"): vol.In(["manual", "auto"]),
                vol.Required("duration_minutes"): vol.All(vol.Coerce(int), vol.Range(min=5, max=180)),
                vol.Required("delay_minutes"): vol.All(vol.Coerce(int), vol.Range(min=60, max=480)),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_REVOKE_DEVICE,
        handle_revoke_device,
        schema=vol.Schema({vol.Required("installation_uuid"): cv.string}),
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload entities and MQTT subscriptions."""
    coordinator: OvenCoordinator = entry.runtime_data
    unload_ok = await hass.config_entries.async_unload_platforms(
        entry, [Platform(platform) for platform in PLATFORMS]
    )
    if unload_ok:
        await coordinator.async_stop()
        for service in (SERVICE_REGISTER, SERVICE_SET_PROGRAM, SERVICE_REVOKE_DEVICE):
            if hass.services.has_service(DOMAIN, service):
                hass.services.async_remove(DOMAIN, service)
    return unload_ok
