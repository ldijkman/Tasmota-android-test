# LSC / Tuya camera test (25 Dec 2026)

`Tuya.java` talks to Tuya's cloud like Home Assistant's Tuya integration (after tuya-device-sharing-sdk, MIT).
`fake_tuya.py <folder with live.m3u8>` = a pretend Tuya cloud on port 8099: User Code `AbC123`, the QR code counts as scanned after
3 questions, the login runs out at once (tests the renewal), camera 1 gives HLS, camera 2 does not. It checks signature and encryption
with Tuya's own Python library. `TuyaT.java` runs Tuya.java against it on a PC (stubs + org.json as in ../tapo/README.md).
Branch `emu-test`: the same on GitHub's Android emulators, with the app itself. Never tested with a real camera by Claude: Lubèrth does that.

## LSC / Tuya plugs, local (29.30)

- `fake_plug.py`: pretend plugs that speak Tuya's local protocol 3.1, 3.3, 3.4 and 3.5 (tcp 6668), packed by tinytuya itself (`pip install tinytuya`).
  `PLUG_VER=3.4 python3 fake_plug.py` = one plug on all addresses, `PLUG_VER=3.5L` = a colour lamp (used by the emulator test).
- `LanT.java`: runs `TuyaLan.java` on a PC against them (with the Android stubs of `tools/tapo/stubs` and org.json's source).
- `fake_tuya.py` also has the plug with its local key, so the whole way "Add" → card works on the emulator.

PC version (PC 1.35): `python3 tools/tuya/test_pc_lsc.py` = the Python code against the fake plugs and the fake cloud (50 checks); `python3 tools/tuya/test_pc_page.py` = the whole PC version in a browser, with a second device and the schedules (24 checks, about 3 minutes). `SC_TUYA_LOGIN` = address of the fake cloud. The Android house server: `emu/house.py` on branch `emu-test`.
