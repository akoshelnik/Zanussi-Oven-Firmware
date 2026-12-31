"""MQTT transport and command coordinator for Zanussi Oven."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from homeassistant.components import mqtt
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    DOMAIN,
    HA_PRINCIPAL_UUID,
    SUBSCRIBE_TOPICS,
    TOPIC_FIRMWARE_UPDATE,
    TOPIC_COMMAND,
    TOPIC_COMMAND_LOOKUP,
    TOPIC_REGISTRATION,
)
from .protocol import (
    decode_payload,
    decode_text_payload,
    is_final_result,
    make_command,
    make_lookup,
)

_LOGGER = logging.getLogger(__name__)
STORAGE_VERSION = 1


class OvenCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Owns MQTT subscriptions, persistent sequencing and serialized commands."""

    def __init__(self, hass, entry) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=None)
        self.entry = entry
        self.store = Store(hass, STORAGE_VERSION, f"{DOMAIN}_{entry.entry_id}.json")
        self.data = {
            "availability": "unknown",
            "state": {},
            "trusted_devices": {},
            "diagnostics": {},
            "firmware_update": {},
            "event": {},
            "command_result": {},
            "registration_result": {},
            "settings": {"mode": "manual", "duration_minutes": 15, "delay_minutes": 60},
        }
        self._persistent: dict[str, Any] = {
            "sequence": 0,
            "last_request_id": "",
            "last_authorization_epoch": 0,
        }
        self._unsubscribe = None
        self._command_lock = asyncio.Lock()
        self._result_event = asyncio.Event()
        self._registration_event = asyncio.Event()
        self._firmware_update_event = asyncio.Event()
        self._firmware_confirmation_event = asyncio.Event()

    async def async_start(self) -> None:
        """Restore sequence state and subscribe to retained device snapshots."""
        stored = await self.store.async_load()
        if isinstance(stored, dict):
            self._persistent.update(stored)
            settings = stored.get("settings")
            if isinstance(settings, dict):
                self.data["settings"].update(settings)
        try:
            for topic in SUBSCRIBE_TOPICS:
                unsub = await mqtt.async_subscribe(
                    self.hass, topic, self._message_received, qos=1
                )
                if self._unsubscribe is None:
                    self._unsubscribe = []
                self._unsubscribe.append(unsub)
        except Exception:
            await self.async_stop()
            raise

    async def async_stop(self) -> None:
        """Remove MQTT subscriptions."""
        if self._unsubscribe:
            for unsubscribe in self._unsubscribe:
                unsubscribe()
            self._unsubscribe = None

    @property
    def ha_client(self) -> dict[str, Any] | None:
        """Return the registered HA principal from the retained trust snapshot."""
        devices = self.data.get("trusted_devices", {}).get("devices", [])
        if not isinstance(devices, list):
            return None
        return next(
            (
                item
                for item in devices
                if isinstance(item, dict)
                and item.get("installation_uuid") == HA_PRINCIPAL_UUID
                and item.get("kind") == "home_assistant"
            ),
            None,
        )

    @property
    def registered(self) -> bool:
        """Whether this Home Assistant principal is active on the oven."""
        return bool(self.ha_client)

    async def _message_received(self, message) -> None:
        """Process an MQTT message without trusting malformed payloads."""
        topic = message.topic
        if topic.endswith("/availability"):
            payload = decode_text_payload(message.payload)
            if payload is None:
                return
            self.data["availability"] = payload
        elif topic.endswith("/event"):
            payload = decode_payload(message.payload)
            if payload is not None:
                self.data["event"] = payload
        else:
            payload = decode_payload(message.payload)
            if payload is None:
                _LOGGER.warning("Ignoring malformed JSON on %s", topic)
                return
            if topic.endswith("/state"):
                self.data["state"] = payload
                self._firmware_confirmation_event.set()
            elif topic.endswith("/trusted_devices"):
                self.data["trusted_devices"] = payload
            elif topic.endswith("/diagnostics"):
                self.data["diagnostics"] = payload
            elif topic == TOPIC_FIRMWARE_UPDATE:
                self.data["firmware_update"] = payload
                self._firmware_update_event.set()
                self._firmware_confirmation_event.set()
            elif topic.endswith("/command/result"):
                self.data["command_result"] = payload
                self._result_event.set()
            elif topic.endswith("/registration/result"):
                self.data["registration_result"] = payload
                self._registration_event.set()
        self.async_set_updated_data(self.data)

    async def async_register(self, code: str) -> None:
        """Send the physical one-time registration code once; never persist it."""
        if len(code) != 4 or not code.isdigit():
            raise HomeAssistantError("Registration code must contain exactly four digits")
        self._registration_event.clear()
        await mqtt.async_publish(
            self.hass,
            "zanussi_oven/v1/registration",
            json.dumps({"code": code}),
            qos=1,
            retain=False,
        )
        try:
            await asyncio.wait_for(self._registration_event.wait(), timeout=8)
        except TimeoutError as err:
            raise HomeAssistantError(
                "No registration result received. Check the physical registration window and MQTT connection."
            ) from err
        status = self.data["registration_result"].get("status", "unknown")
        if status != "registered":
            raise HomeAssistantError(f"Oven registration was not completed: {status}")

    async def async_set_setting(self, key: str, value: Any) -> None:
        """Update local program settings shown by the HA number/select entities."""
        self.data["settings"][key] = value
        self._persistent["settings"] = dict(self.data["settings"])
        await self.store.async_save(self._persistent)
        self.async_set_updated_data(self.data)

    async def async_apply_settings(self) -> None:
        """Send the currently selected program settings to the oven."""
        await self.async_command("set_program", dict(self.data["settings"]))

    async def async_command(
        self, command: str, arguments: dict[str, Any] | None = None
    ) -> str:
        """Send one command; reconcile prior request through read-only lookup first."""
        async with self._command_lock:
            if self.data.get("availability") != "online":
                raise HomeAssistantError("Zanussi Oven is offline or has not published availability")
            state = self.data.get("state", {})
            session_id = state.get("session_id")
            client = self.ha_client
            if not session_id:
                raise HomeAssistantError("Waiting for the oven's current MQTT session")
            if client is None:
                raise HomeAssistantError("Home Assistant is not registered on the oven")
            authorization_epoch = int(client.get("authorization_epoch", 0))
            if authorization_epoch < 1:
                raise HomeAssistantError("The oven did not publish a valid authorization epoch")

            await self._reconcile_previous()
            state = self.data.get("state", {})
            session_id = state.get("session_id")
            if not session_id:
                raise HomeAssistantError("The oven MQTT session changed; wait for its new state")
            client = self.ha_client
            if client is None:
                raise HomeAssistantError("Home Assistant registration is no longer active")
            authorization_epoch = int(client.get("authorization_epoch", 0))
            high_water = max(
                int(self._persistent.get("sequence", 0)),
                int(state.get("ha_sequence_high_water", 0) or 0),
                int(client.get("sequence_high_water", 0) or 0),
            )
            payload = make_command(
                sequence=high_water + 1,
                authorization_epoch=authorization_epoch,
                session_id=session_id,
                command=command,
                arguments=arguments,
            )
            self._persistent.update(
                {
                    "sequence": high_water + 1,
                    "last_request_id": payload["request_id"],
                    "last_authorization_epoch": authorization_epoch,
                }
            )
            await self.store.async_save(self._persistent)
            self._result_event.clear()
            await mqtt.async_publish(
                self.hass,
                TOPIC_COMMAND,
                json.dumps(payload, separators=(",", ":")),
                qos=1,
                retain=False,
            )
            await self._wait_for_result(payload["request_id"], authorization_epoch)
            return payload["request_id"]

    async def async_wait_for_firmware_status(
        self,
        status: str,
        request_id: str,
        expected_version: str,
        timeout: float = 20,
    ) -> None:
        """Wait for a firmware-update state correlated to this command request."""
        deadline = asyncio.get_running_loop().time() + timeout
        while True:
            self._firmware_update_event.clear()
            current = self.data.get("firmware_update", {}).get("status")
            reported_request_id = self.data.get("firmware_update", {}).get("request_id")
            installed_version = self.data.get("state", {}).get("firmware_version")
            if status == "installing" and installed_version == expected_version:
                return
            if reported_request_id == request_id:
                if current == status or (status == "installing" and current == "completed"):
                    return
                if current == "failed":
                    raise HomeAssistantError(
                        "The oven reported that the firmware update failed to start or complete"
                    )
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise HomeAssistantError(
                    f"The oven did not confirm firmware update state: {status}"
                )
            try:
                await asyncio.wait_for(self._firmware_update_event.wait(), timeout=remaining)
            except TimeoutError as err:
                raise HomeAssistantError(
                    f"The oven did not confirm firmware update state: {status}"
                ) from err

    async def async_wait_for_firmware_version(
        self,
        version: str,
        request_id: str,
        previous_session_id: str,
        timeout: float = 180,
    ) -> None:
        """Wait for the requested version and identify a confirmed OTA rollback."""
        deadline = asyncio.get_running_loop().time() + timeout
        while True:
            self._firmware_confirmation_event.clear()
            update = self.data.get("firmware_update", {})
            if update.get("request_id") == request_id and update.get("status") == "failed":
                raise HomeAssistantError(
                    "The oven reported that the firmware update failed"
                )
            state = self.data.get("state", {})
            installed = state.get("firmware_version")
            if installed == version:
                return
            current_session_id = state.get("session_id")
            if (
                current_session_id
                and current_session_id != previous_session_id
                and installed
                and update.get("status") == "available"
                and update.get("latest_version") == version
            ):
                raise HomeAssistantError(
                    f"Firmware update rolled back; the oven restarted with version {installed}"
                )
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise HomeAssistantError(
                    f"The oven did not report firmware version {version} after reboot"
                )
            try:
                await asyncio.wait_for(
                    self._firmware_confirmation_event.wait(), timeout=remaining
                )
            except TimeoutError as err:
                raise HomeAssistantError(
                    f"The oven did not report firmware version {version} after reboot"
                ) from err
    async def _reconcile_previous(self) -> None:
        """Resolve the prior request without ever retransmitting its command."""
        request_id = str(self._persistent.get("last_request_id", ""))
        epoch = int(self._persistent.get("last_authorization_epoch", 0))
        if not request_id or epoch < 1:
            return
        await self._lookup(request_id, epoch, timeout=15)
        result = self.data.get("command_result", {})
        if result.get("request_id") == request_id and result.get("result") == "pending":
            raise HomeAssistantError(
                "The previous command is still pending. No new command was sent."
            )

    async def _lookup(self, request_id: str, epoch: int, timeout: int) -> None:
        """Poll the read-only ledger lookup, not the command topic."""
        deadline = asyncio.get_running_loop().time() + timeout
        while asyncio.get_running_loop().time() < deadline:
            current = self.data.get("command_result", {})
            if is_final_result(current, request_id):
                return
            self._result_event.clear()
            await mqtt.async_publish(
                self.hass,
                TOPIC_COMMAND_LOOKUP,
                json.dumps(make_lookup(request_id, epoch), separators=(",", ":")),
                qos=1,
                retain=False,
            )
            try:
                await asyncio.wait_for(self._result_event.wait(), timeout=5)
            except TimeoutError:
                continue
        raise HomeAssistantError(
            "Could not reconcile the previous command. No new command was sent."
        )

    async def _wait_for_result(self, request_id: str, epoch: int) -> None:
        """Wait for correlated result; use lookup after timeout, never resend command."""
        await self._lookup(request_id, epoch, timeout=30)
        result = self.data.get("command_result", {})
        if result.get("request_id") != request_id:
            raise HomeAssistantError("The oven returned a result for a different request")
        if result.get("result") != "applied":
            reason = result.get("error_code") or result.get("result") or "unknown"
            raise HomeAssistantError(f"Oven rejected the command: {reason}")
