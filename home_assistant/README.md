# Zanussi Oven — Home Assistant integration

> **UNOFFICIAL INDEPENDENT COMMUNITY PROJECT — NOT AFFILIATED WITH ZANUSSI OR ELECTROLUX GROUP**
>
> Zanussi Oven is independently designed and developed software. It is not affiliated with, endorsed by, sponsored by, or officially supported by Zanussi or Electrolux Group. The Zanussi and Electrolux names and trademarks belong to their respective owners and are used only to identify compatible products. This project is provided independently, without warranty or support from the trademark owners.

The project now provides a custom Home Assistant integration for the built-in Marketplace. It uses the existing Home Assistant MQTT integration and the approved MQTT v1 contract. No broker credentials are copied into this integration and no YAML package is required.

## Install on Home Assistant OS

1. Confirm that the **MQTT** integration is already configured and connected to the same broker as the oven.
2. Open **Settings → Devices & services → Integrations → ⋮ → Custom repositories** (the wording may vary slightly by Home Assistant release).
3. Add `akoshelnik/Zanussi-Oven-Firmware` as an **Integration** repository.
4. Install **Zanussi Oven** from HACS.
5. Restart Home Assistant when prompted.
6. Open **Settings → Devices & services → Add integration**, search for **Zanussi Oven**, and complete the short setup form.
7. The device and its entities appear automatically when the oven publishes its retained MQTT snapshots.

The public distribution repository must remain available to HACS.

## First registration

1. Open the physical registration window on the oven using the agreed STOP hold (5 to less than 20 seconds; the code is displayed by the oven).
2. In Home Assistant, open **Developer tools → Actions** and run `zanussi_oven.register`.
3. Enter the currently displayed four-digit code in the `code` field.
4. Wait for the action to report successful registration. The code is sent once, non-retained, and is never stored by the integration.

Registration uses the firmware's fixed Home Assistant principal UUID. The MQTT broker account and ACL remain the authorization boundary; phone Bearer tokens are never sent through MQTT.

## Entities

- Sensors: status, command result, latest event, registration result, trusted devices, diagnostics.
- Controls: mode, duration, delay.
- Buttons: apply settings, START, STOP, reset error.

The integration also exposes actions:
- `zanussi_oven.register` — register the HA principal with the current one-time code.
- `zanussi_oven.set_program` — set and apply mode, duration and delay.
- `zanussi_oven.revoke_device` — revoke a trusted installation UUID.

## Command safety and persistence

Commands are published QoS 1 with `retain: false`. The integration serializes command requests, persists its sequence and last request identity in Home Assistant storage, reconciles a previous request using the read-only `command/lookup` topic, and never republishes a command after a timeout or reconnect. Each command carries the current `authorization_epoch` and retained `session_id`. A pending or unreconciled request blocks a later command rather than risking duplicate execution.

## Migration from the YAML package

Do **not** run the old `zanussi_oven_package.yaml` command scripts at the same time as this integration. Both use the same fixed Home Assistant principal and therefore must not maintain separate command sequence counters.

Back up the current HA configuration, remove the old package include (and its associated entities/scripts), restart Home Assistant, then install and configure this integration. Keep a copy of the YAML package as a manual rollback option, but do not enable both command producers simultaneously.

The old package remains in the repository for reference during migration.
