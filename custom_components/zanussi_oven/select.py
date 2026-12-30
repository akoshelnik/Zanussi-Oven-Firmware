"""Program mode selector."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, HA_PRINCIPAL_UUID
from .coordinator import OvenCoordinator


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Set up the mode selector."""
    coordinator: OvenCoordinator = entry.runtime_data
    async_add_entities([OvenModeSelect(coordinator, entry)])


class OvenModeSelect(CoordinatorEntity[OvenCoordinator], SelectEntity):
    """Select manual or automatic program mode."""

    def __init__(self, coordinator, entry) -> None:
        super().__init__(coordinator)
        self._attr_name = "Mode"
        self._attr_unique_id = f"{HA_PRINCIPAL_UUID}_mode"
        self._attr_options = ["manual", "auto"]
        self._attr_has_entity_name = True
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, HA_PRINCIPAL_UUID)}, name=entry.title
        )

    @property
    def current_option(self):
        return self.coordinator.data["settings"]["mode"]

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_setting("mode", option)
