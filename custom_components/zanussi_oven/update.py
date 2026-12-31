"""Firmware update entity for Zanussi Oven."""
from __future__ import annotations

from homeassistant.components.update import (
    UpdateDeviceClass,
    UpdateEntity,
    UpdateEntityFeature,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, HA_PRINCIPAL_UUID
from .coordinator import OvenCoordinator


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Set up the MQTT-backed firmware update entity."""
    coordinator: OvenCoordinator = entry.runtime_data
    async_add_entities([OvenFirmwareUpdate(coordinator, entry)])


class OvenFirmwareUpdate(CoordinatorEntity[OvenCoordinator], UpdateEntity):
    """Install a firmware release after the device reports it as available."""

    _attr_device_class = UpdateDeviceClass.FIRMWARE
    _attr_supported_features = UpdateEntityFeature.INSTALL | UpdateEntityFeature.PROGRESS
    _attr_name = "Firmware"

    def __init__(self, coordinator: OvenCoordinator, entry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{HA_PRINCIPAL_UUID}_firmware_update"
        self._attr_has_entity_name = True
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, HA_PRINCIPAL_UUID)},
            name=entry.title,
            manufacturer="Zanussi Oven Project",
            model="ESP32 MQTT v1",
        )

    @property
    def installed_version(self) -> str | None:
        """Return the firmware release currently reported by the device."""
        value = self.coordinator.data.get("state", {}).get("firmware_version")
        return value if isinstance(value, str) and value else None

    @property
    def latest_version(self) -> str | None:
        """Return the latest release reported by the firmware manifest check."""
        value = self.coordinator.data.get("firmware_update", {}).get("latest_version")
        return value if isinstance(value, str) and value else None

    @property
    def release_summary(self) -> str | None:
        """Return a short release summary supplied by the manifest."""
        value = self.coordinator.data.get("firmware_update", {}).get("summary")
        return value[:255] if isinstance(value, str) and value else None

    @property
    def release_url(self) -> str | None:
        """Return the release notes URL supplied by the manifest."""
        value = self.coordinator.data.get("firmware_update", {}).get("release_url")
        return value if isinstance(value, str) and value.startswith("https://") else None

    @property
    def in_progress(self) -> bool:
        """Reflect the installation state published by the oven."""
        return self.coordinator.data.get("firmware_update", {}).get("status") == "installing"

    @property
    def update_percentage(self) -> int | None:
        """Return OTA progress when the device reports a valid percentage."""
        value = self.coordinator.data.get("firmware_update", {}).get("progress")
        if isinstance(value, (int, float)) and 0 <= value <= 100:
            return int(value)
        return None

    async def async_install(
        self, version: str | None, backup: bool, **kwargs
    ) -> None:
        """Request installation through the authenticated MQTT command path."""
        if not self.latest_version or not self.installed_version:
            raise HomeAssistantError("Firmware update information is not available")
        if self.latest_version == self.installed_version:
            raise HomeAssistantError("The installed firmware is already up to date")
        if version is not None and version != self.latest_version:
            raise HomeAssistantError("Installing a specific firmware version is not supported")
        target_version = self.latest_version
        previous_session_id = self.coordinator.data.get("state", {}).get("session_id")
        if not isinstance(previous_session_id, str) or not previous_session_id:
            raise HomeAssistantError("The oven's current MQTT session is not available")
        request_id = await self.coordinator.async_command("install_update")
        await self.coordinator.async_wait_for_firmware_status(
            "installing",
            request_id=request_id,
            expected_version=target_version,
        )
        await self.coordinator.async_wait_for_firmware_version(
            target_version,
            request_id=request_id,
            previous_session_id=previous_session_id,
        )
