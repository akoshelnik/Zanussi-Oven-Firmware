# Zanussi Oven

Public distribution repository for the **Zanussi Oven Home Assistant integration** and released ESP32-C3 firmware.

## Home Assistant integration

The integration uses Home Assistant's built-in MQTT integration and the approved `zanussi_oven/v1` MQTT contract.

- [Installation and configuration](home_assistant/README.md)
- HACS repository: `akoshelnik/Zanussi-Oven-Firmware`
- Integration source: [custom_components/zanussi_oven](custom_components/zanussi_oven/)

## Firmware and OTA

Released firmware binaries and the ESPHome HTTP OTA manifest will be published through [GitHub Pages](https://akoshelnik.github.io/Zanussi-Oven-Firmware/) after the OTA update path and release pipeline have passed validation.

The public repository contains distribution artifacts only. Development source, Android source, tests, secrets, and development workflows remain in the private source repository.

## Status

The Home Assistant integration distribution is being prepared. OTA manifest publication is not enabled until firmware-side authenticated update handling and release validation are complete.
