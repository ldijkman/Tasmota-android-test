# Tasmota Scan & Control – Philips Hue Discussion

**Source:** Conversation with Grok about [https://ldijkman.github.io/Tasmota-android-test/](https://ldijkman.github.io/Tasmota-android-test/)  
**Date:** 10 December 2026

---

## Overview of the App

**Tasmota Scan & Control** (also called Shelly & Tasmota Scan & Control) is a free, open-source Android app for local control of Tasmota and Shelly Wi-Fi switches, plugs and lamps.

### Key points
- Fully local – no cloud, no account, no ads
- Extremely small (~280–300 KB)
- Finds devices in seconds
- Timers/schedules are stored **in the devices** themselves
- Supports Tasmota + Shelly (native firmware) + partial OpenBeken
- Open source, built with GitHub Actions
- Made by Dirk Lubèrth Dijkman with heavy help from Claude

Website: [https://ldijkman.github.io/Tasmota-android-test/](https://ldijkman.github.io/Tasmota-android-test/)  
GitHub: [https://github.com/ldijkman/Tasmota-android-test](https://github.com/ldijkman/Tasmota-android-test)

---

## Philips Hue Support

Philips Hue support was added in version **27.78** (early December 2026) and has been rapidly improved.

### Current Status (9–10 December 2026)
- ✅ Tested with real Hue Bridge + colour bulbs + Hue smart plugs
- Fully **local** (uses the Hue Bridge local API)
- No Hue account or cloud required

### How to set it up

1. Open the app → tap **☰** menu
2. Select **Philips Hue**
3. The app searches for the Hue Bridge (or enter IP manually)
4. Press the **round physical button** on the Hue Bridge
5. Tap **Pair** in the app
6. Lamps and plugs appear as cards

### What works

| Feature                  | Status     | Notes                              |
|--------------------------|------------|------------------------------------|
| On / Off                 | ✅ Working |                                    |
| Brightness               | ✅ Working |                                    |
| Colour                   | ✅ Working |                                    |
| Warm ↔ Cool white        | ✅ Working | Added in 27.89                     |
| Smart plugs              | ✅ On/Off  | Also act as Zigbee repeaters       |
| Schedules                | ✅ Working | Stored on the Bridge               |
| Groups                   | ✅ Working | Can mix with Tasmota/Shelly        |
| Custom icons             | ✅ Working |                                    |
| Add new lamps/plugs      | ✅ Working | From the app, no official Hue app  |

### Important Warning
> **⚠️ Use at your own risk**  
> The developer has never used the official Philips Hue app. He does not know what effect this app’s schedules and settings may have on existing timers, scenes or routines created in the official Hue app.

---

## Combining Hue with Tasmota & Shelly

### Groups
- You can drag Hue lamps into the same groups as Tasmota and Shelly devices.
- A single group switch controls everything together.

### Scenes
- Scenes work across brands.
- Example “Movie Night” scene can control:
  - Hue colour bulb
  - Tasmota floor lamp
  - Shelly plug

### Schedules
- Hue schedules are stored **on the Hue Bridge**
- Tasmota/Shelly schedules are stored on the individual devices
- Both appear together in the “Today” timeline

### Practical Tips
- Give Hue cards clear custom icons so they are easy to distinguish
- Hue smart plugs are useful as Zigbee repeaters
- Keep the official Hue app installed if you use advanced scenes, Entertainment areas or sensors
- Use Scan & Control for daily control and simple schedules

---

## Comparison: Official Hue App vs Scan & Control

| Feature                        | Official Hue App          | Scan & Control                  |
|--------------------------------|---------------------------|---------------------------------|
| Cloud / Account                | Required                  | None (fully local)              |
| Speed                          | Good                      | Very fast                       |
| On/Off + Brightness + Colour   | Excellent                 | Excellent                       |
| Schedules                      | Good                      | Clear visual timeline           |
| Groups & Scenes                | Excellent                 | Good (basic)                    |
| Sensors & Advanced Automations | Full support              | Not yet                         |
| Entertainment / Sync           | Excellent                 | None                            |
| Privacy                        | Cloud-based               | Completely local                |
| Mixing with Tasmota/Shelly     | Impossible                | Perfect                         |

---

## Recommendation

- Use **Scan & Control** for simple, fast, private daily control of Hue lights together with Tasmota and Shelly devices.
- Keep the official **Hue app** for advanced features (complex scenes, Entertainment, sensors, firmware updates).

---

*This summary was generated from a conversation analysing the project on 10 December 2026.*
