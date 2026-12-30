"""Sensors for Zanussi Oven."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, HA_PRINCIPAL_UUID
from .coordinator import OvenCoordinator


@dataclass(frozen=True, kw_only=True)
class OvenSensorDescription(SensorEntityDescription):
    value_key: str


SENSORS = (
    OvenSensorDescription(key="status", name="Status", value_key="status"),
    OvenSensorDescription(key="command_result", name="Command result", value_key="result"),
    OvenSensorDescription(key="latest_event", name="Latest event", value_key="sequence"),
    OvenSensorDescription(key="registration_result", name="Registration result", value_key="status"),
    OvenSensorDescription(key="trusted_devices", name="Trusted devices", value_key="active_count"),
    OvenSensorDescription(key="diagnostics", name="Diagnostics", value_key="clock_synchronized"),
)


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Set up all diagnostic and state sensors."""
    coordinator: OvenCoordinator = entry.runtime_data
    async_add_entities(OvenSensor(coordinator, entry, description) for description in SENSORS)


class OvenSensor(CoordinatorEntity[OvenCoordinator], SensorEntity):
    """Expose a single value and the complete MQTT object as attributes."""

    entity_description: OvenSensorDescription

    def __init__(self, coordinator, entry, description) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._entry = entry
        self._attr_unique_id = f"{HA_PRINCIPAL_UUID}_{description.key}"
        self._attr_has_entity_name = True
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, HA_PRINCIPAL_UUID)},
            name=entry.title,
            manufacturer="Zanussi Oven Project",
            model="ESP32 MQTT v1",
        )

    @property
    def native_value(self) -> Any:
        if self.entity_description.key == "status":
            return self.coordinator.data.get("state", {}).get("status")
        payload = self.coordinator.data.get(self.entity_description.key, {})
        return payload.get(self.entity_description.value_key) if isinstance(payload, dict) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        key = self.entity_description.key
        if key == "status":
            return dict(self.coordinator.data.get("state", {}))
        if key == "command_result":
            return dict(self.coordinator.data.get("command_result", {}))
        if key == "latest_event":
            return dict(self.coordinator.data.get("event", {}))
        if key == "registration_result":
            return dict(self.coordinator.data.get("registration_result", {}))
        if key == "trusted_devices":
            return dict(self.coordinator.data.get("trusted_devices", {}))
        if key == "diagnostics":
            return dict(self.coordinator.data.get("diagnostics", {}))
        return {}
