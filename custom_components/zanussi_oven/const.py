"""Constants for the Zanussi Oven integration."""
from __future__ import annotations

DOMAIN = "zanussi_oven"
NAME = "Zanussi Oven"
HA_PRINCIPAL_UUID = "00000000-0000-4000-8000-000000000001"
BASE_TOPIC = "zanussi_oven/v1"
TOPIC_AVAILABILITY = f"{BASE_TOPIC}/availability"
TOPIC_STATE = f"{BASE_TOPIC}/state"
TOPIC_EVENT = f"{BASE_TOPIC}/event"
TOPIC_TRUSTED_DEVICES = f"{BASE_TOPIC}/trusted_devices"
TOPIC_DIAGNOSTICS = f"{BASE_TOPIC}/diagnostics"
TOPIC_FIRMWARE_UPDATE = f"{BASE_TOPIC}/firmware/update"
TOPIC_COMMAND = f"{BASE_TOPIC}/command"
TOPIC_COMMAND_RESULT = f"{BASE_TOPIC}/command/result"
TOPIC_COMMAND_LOOKUP = f"{BASE_TOPIC}/command/lookup"
TOPIC_REGISTRATION = f"{BASE_TOPIC}/registration"
TOPIC_REGISTRATION_RESULT = f"{BASE_TOPIC}/registration/result"
SUBSCRIBE_TOPICS = (
    TOPIC_AVAILABILITY,
    TOPIC_STATE,
    TOPIC_EVENT,
    TOPIC_TRUSTED_DEVICES,
    TOPIC_DIAGNOSTICS,
    TOPIC_FIRMWARE_UPDATE,
    TOPIC_COMMAND_RESULT,
    TOPIC_REGISTRATION_RESULT,
)
PLATFORMS = ("sensor", "button", "number", "select", "update")
