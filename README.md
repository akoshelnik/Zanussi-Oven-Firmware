# Zanussi Oven

> **UNOFFICIAL INDEPENDENT COMMUNITY PROJECT — NOT AFFILIATED WITH ZANUSSI OR ELECTROLUX GROUP**
>
> Zanussi Oven is independently designed and developed software. It is not affiliated with, endorsed by, sponsored by, or officially supported by Zanussi or Electrolux Group. The Zanussi and Electrolux names and trademarks belong to their respective owners and are used only to identify compatible products. This project is provided independently, without warranty or support from the trademark owners.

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
