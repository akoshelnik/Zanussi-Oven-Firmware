"""Command buttons for Zanussi Oven."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, HA_PRINCIPAL_UUID
from .coordinator import OvenCoordinator


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Set up command buttons."""
    coordinator: OvenCoordinator = entry.runtime_data
    async_add_entities(
        OvenButton(coordinator, entry, key, name, command)
        for key, name, command in (
            ("apply_settings", "Apply settings", "apply_settings"),
            ("start", "START", "start"),
            ("stop", "STOP", "stop"),
            ("reset_error", "Reset error", "reset_error"),
        )
    )


class OvenButton(CoordinatorEntity[OvenCoordinator], ButtonEntity):
    """A non-retained MQTT command button."""

    def __init__(self, coordinator, entry, key, name, command) -> None:
        super().__init__(coordinator)
        self._command = command
        self._attr_name = name
        self._attr_unique_id = f"{HA_PRINCIPAL_UUID}_{key}"
        self._attr_has_entity_name = True
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, HA_PRINCIPAL_UUID)}, name=entry.title
        )

    async def async_press(self) -> None:
        if self._command == "apply_settings":
            await self.coordinator.async_apply_settings()
        else:
            await self.coordinator.async_command(self._command)
