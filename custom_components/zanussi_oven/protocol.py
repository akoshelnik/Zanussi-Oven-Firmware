"""Pure MQTT v1 helpers shared by the integration and its tests."""
from __future__ import annotations

import json
import uuid
from typing import Any

TERMINAL_RESULTS = frozenset({"applied", "rejected"})
UNKNOWN_REQUEST_ERRORS = frozenset(
    {
        "request_not_found",
        "unauthorized",
        "stale_authorization",
        "authorization_epoch_required",
        "invalid_authorization_epoch",
    }
)


def decode_payload(payload: bytes | str) -> dict[str, Any] | None:
    """Decode a JSON object MQTT payload; reject malformed/non-object payloads."""
    try:
        value = json.loads(payload.decode("utf-8") if isinstance(payload, bytes) else payload)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def decode_text_payload(payload: bytes | str) -> str | None:
    """Normalize an MQTT text payload decoded by Home Assistant or supplied as bytes."""
    if isinstance(payload, str):
        return payload
    try:
        return payload.decode("utf-8")
    except (AttributeError, UnicodeDecodeError):
        return None


def is_final_result(result: dict[str, Any] | None, request_id: str) -> bool:
    """Return true only for a correlated terminal or explicitly unknown result."""
    if not result or result.get("request_id") != request_id:
        return False
    return (
        result.get("result") in TERMINAL_RESULTS
        or result.get("error_code") in UNKNOWN_REQUEST_ERRORS
    )


def make_lookup(request_id: str, authorization_epoch: int) -> dict[str, Any]:
    """Build a read-only ledger lookup request."""
    return {
        "request_id": request_id,
        "authorization_epoch": int(authorization_epoch),
    }


def make_command(
    *,
    sequence: int,
    authorization_epoch: int,
    session_id: str,
    command: str,
    arguments: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one non-retained MQTT v1 command with a fresh UUIDv4."""
    if sequence < 1 or authorization_epoch < 1 or not session_id:
        raise ValueError("A positive sequence, authorization epoch and session are required")
    if command not in {"set_program", "start", "stop", "reset_error", "revoke_device", "install_update"}:
        raise ValueError("Unsupported command")
    args = dict(arguments or {})
    if command == "set_program":
        if args.get("mode") not in {"manual", "auto"}:
            raise ValueError("Unsupported program mode")
        duration = int(args.get("duration_minutes", 15))
        delay = int(args.get("delay_minutes", 60))
        if not 5 <= duration <= 180 or duration % 5:
            raise ValueError("Duration must be 5..180 minutes in 5-minute steps")
        if not 60 <= delay <= 480 or delay % 30:
            raise ValueError("Delay must be 60..480 minutes in 30-minute steps")
        args = {
            "mode": args["mode"],
            "duration_minutes": duration,
            "delay_minutes": delay,
        }
    elif command == "revoke_device":
        target = args.get("installation_uuid")
        try:
            uuid.UUID(str(target))
        except (ValueError, TypeError, AttributeError) as err:
            raise ValueError("A valid installation UUID is required") from err
        args = {"installation_uuid": str(target)}
    else:
        args = {}
    return {
        "schema_version": 1,
        "request_id": str(uuid.uuid4()),
        "sequence": int(sequence),
        "authorization_epoch": int(authorization_epoch),
        "session_id": session_id,
        "command": command,
        "arguments": args,
    }
