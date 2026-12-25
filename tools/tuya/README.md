# LSC / Tuya camera test (25 Dec 2026)

`Tuya.java` talks to Tuya's cloud like Home Assistant's Tuya integration (after tuya-device-sharing-sdk, MIT).
`fake_tuya.py <folder with live.m3u8>` = a pretend Tuya cloud on port 8099: User Code `AbC123`, the QR code counts as scanned after
3 questions, the login runs out at once (tests the renewal), camera 1 gives HLS, camera 2 does not. It checks signature and encryption
with Tuya's own Python library. `TuyaT.java` runs Tuya.java against it on a PC (stubs + org.json as in ../tapo/README.md).
Branch `emu-test`: the same on GitHub's Android emulators, with the app itself. Never tested with a real camera by Claude: Lubèrth does that.
