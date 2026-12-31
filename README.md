# Zanussi Oven

> **UNOFFICIAL INDEPENDENT COMMUNITY PROJECT — NOT AFFILIATED WITH ZANUSSI OR ELECTROLUX GROUP**
>
> Zanussi Oven is independently designed and developed software. It is not affiliated with, endorsed by, sponsored by, or officially supported by Zanussi or Electrolux Group. The Zanussi and Electrolux names and trademarks belong to their respective owners and are used only to identify compatible products. This project is provided independently, without warranty or support from the trademark owners.

Public distribution repository for the **Zanussi Oven Home Assistant integration** and released ESP32-C3 firmware.

## Android application

The latest debug-signed Android APK is available from [the public download page](https://akoshelnik.github.io/Zanussi-Oven-Firmware/android/latest.apk). Versioned APKs are retained under [site/android](site/android/). This build is intended for testing and is not a Play Store release.

## Home Assistant integration

The integration uses Home Assistant's built-in MQTT integration and the approved `zanussi_oven/v1` MQTT contract.

- [Installation and configuration](home_assistant/README.md)
- HACS repository: `akoshelnik/Zanussi-Oven-Firmware`
- Integration source: [custom_components/zanussi_oven](custom_components/zanussi_oven/)

## Firmware and OTA

Signed ESP32-C3 OTA and factory firmware images and the ESPHome HTTP OTA manifest are published through [GitHub Pages](https://akoshelnik.github.io/Zanussi-Oven-Firmware/) only after the release pipeline verifies the RSA-3072 signature and artifact metadata. The factory image includes the signed application and the bootloader configuration required for rollback; the device validates signed OTA applications and rejects OTA downgrades.

The public repository contains distribution artifacts only. Development source, Android source, tests, signing keys, and development workflows remain in the private source repository.

## Status

The Home Assistant integration distribution is being prepared. OTA manifest publication is not enabled until firmware-side authenticated update handling and release validation are complete.
