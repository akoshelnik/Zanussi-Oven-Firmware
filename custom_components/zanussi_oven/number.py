"""Program duration and delay controls."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import UnitOfTime
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, HA_PRINCIPAL_UUID
from .coordinator import OvenCoordinator


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Set up program number controls."""
    coordinator: OvenCoordinator = entry.runtime_data
    async_add_entities(
        OvenNumber(coordinator, entry, key, name, minimum, maximum, step)
        for key, name, minimum, maximum, step in (
            ("duration_minutes", "Duration", 5, 180, 5),
            ("delay_minutes", "Delay", 60, 480, 30),
        )
    )


class OvenNumber(CoordinatorEntity[OvenCoordinator], NumberEntity):
    """Editable program setting."""

    def __init__(self, coordinator, entry, key, name, minimum, maximum, step) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_name = name
        self._attr_unique_id = f"{HA_PRINCIPAL_UUID}_{key}"
        self._attr_native_min_value = minimum
        self._attr_native_max_value = maximum
        self._attr_native_step = step
        self._attr_native_value = coordinator.data["settings"][key]
        self._attr_native_unit_of_measurement = UnitOfTime.MINUTES
        self._attr_mode = NumberMode.SLIDER
        self._attr_has_entity_name = True
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, HA_PRINCIPAL_UUID)}, name=entry.title
        )

    @property
    def native_value(self):
        return self.coordinator.data["settings"][self._key]

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_setting(self._key, int(value))
