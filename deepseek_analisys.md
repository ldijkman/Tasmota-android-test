# Analysis: Shelly & Tasmota Scan & Control App

This is the project homepage for a **free, open-source Android app** that scans a local Wi-Fi network for Tasmota and Shelly smart switches, plugs, and lamps, and lets you control them directly—**no cloud, no account, no ads**.

---

## 1. What the App Does (Core Functionality)

| Feature | Description |
|---|---|
| **Device discovery** | Scans your Wi-Fi and lists every Tasmota/Shelly device with name and address; recognizes them by MAC address when IPs change. |
| **Direct control** | Tap a tile to toggle a switch on/off—no cloud round-trip. |
| **Timers with sunrise/sunset** | Up to 8 on/off schedules **stored in the switch itself**, so they run even when your phone is off. |
| **Groups & scenes** | Switch a whole room at once or set moods (e.g., "Movie night"). |
| **Lamp control** | Brightness, warm/cool white, and color for Tasmota lights and LED strips. |
| **Tiles & widgets** | Home-screen widgets for switches, groups, and scenes. |
| **Wi-Fi provisioning** | Add new Tasmota devices and include Shelly devices (incl. Bluetooth setup) from within the app. |
| **Auto-off** | Runs in the switch, so it works even if you press the physical button. |
| **Energy monitoring** | Shows real-time wattage for plugs with power meters. |
| **Wall panel mode** | Turns an old phone/tablet into a kiosk control panel; doubles as a Tailscale VPN server. |
| **Remote access** | Via Tailscale VPN—no router port forwarding needed. |

**Claimed size:** Under 300 KB, starts instantly. Downloaded **1,204 times** (Android).

---

## 2. Technical Approach

- **Protocols:** Direct HTTP over the local Wi-Fi to Tasmota (HTTP API) and Shelly Gen2+ (local API). OpenBeken is partly supported.
- **Timers live on the device:** Schedules are stored as `ShellySchedule` jobs / Tasmota rules, so automation survives phone-off, cloud-outage, or company bankruptcy.
- **No middleman:** The signal travels from phone → switch over your own Wi-Fi. No cloud account, no server in between.
- **Tailscale for remote access:** An old phone/tablet/Pi at home acts as a subnet router; you connect privately from anywhere.

---

## 3. Notable "Nerd" Features

1. **Thermostat in a Shelly (JavaScript script)** — A full heating/cooling thermostat that runs *inside* the Shelly Gen2/Gen3 with the Sensor Add-on (DS18B20). It:
   - Reads Comfort/Eco levels from KVS storage (written by the app's schedules).
   - Uses a **10-minute watchdog**: if the script crashes, the relay turns off automatically.
   - Has **stuck-heating warnings** and sensor-failure safety.
   - Explicitly warns that **frost protection must be mechanical hardware**—software can't be trusted for that.
   - Supports both heating and airco (cooling) modes.

2. **Tasmota Rules thermostat** — A no-script alternative using Tasmota's built-in Rules engine (Mem1/Mem2 thresholds, RuleTimer safety). The app can install this automatically.

3. **Google Sheets temperature history** — A second Shelly script pushes sensor readings (plus power data from up to 10 other devices) to a Google Form → Google Sheet every 10 minutes, rendered as an interactive chart on the page.

4. **PC version** — A Python program (`scan-control.py`) that runs the same app UI in a browser window, tested on Linux. Includes a **house server mode** (`--lan`) so every phone/tablet/iPad at home can use it via browser + PIN.

5. **Raspberry Pi guide** — Step-by-step for running the house server + Tailscale on a Pi as an always-on, low-power hub.

6. **Philips Hue support** — New, local-only (no Hue account), pairs via the Bridge button. **Not yet tested on real hardware** (a kit is on order).

---

## 4. Design Philosophy & Positioning

- **Explicitly *not* a Home Assistant replacement** — positioned for people who want *easy* automation without a server, YAML, or add-ons.
- **Anti-cloud, anti-lock-in:** "No dead devices when a company stops its support or goes bankrupt: your switches keep working."
- **Transparency:** Source on GitHub, GitHub builds the APK from that source, author is a Google-registered developer since Nov 2026.
- **Sideloaded, not Play Store:** Author cites fees, identity checks, and the 12-tester/14-day requirement as barriers for a free hobby app.

---

## 5. Caveats & Weaknesses (as presented)

| Issue | Detail |
|---|---|
| **Not tested on everything** | Shelly: tested on Shelly 1 Gen3, 1PM Gen3/Gen4, Duo Bulb Gen3, Plug M Gen3. Other models untested. Hue: untested on real hardware. PC version: Linux only (Windows/Mac automated tests only). Raspberry Pi: not tested yet. |
| **Old firmware warning** | The author's Shelly 1 Gen3 shipped with firmware 1.4; needed update to 2.2 for schedules to make sense. |
| **iOS** | No iPhone app; workaround is the house server in a browser (iPad 5th gen tested). |
| **Samsung Auto Blocker** | Blocks non-Play-Store installs (content truncated, but noted). |
| **No MQTT yet** | An idea, not built: would allow instant updates but risks clashing with Home Assistant/Mosquitto. |
| **Author fatigue** | Opening line: "Claude sucked me empty. Drained."—the project is a solo hobby effort with clear signs of scope creep and burnout humor. |

---

## 6. Page Quality & Tone

- **Voice:** Informal, humorous, self-deprecating ("Holy crap, that's some next-level nerd stuff 🤓"; Santa-themed easter eggs; "Please let me sleep 😴").
- **Structure:** Very long single page with many collapsible sections. Content is comprehensive but **overwhelming**—the author acknowledges this ("The page was getting overwhelming, so I folded some items").
- **Trust signals:** Real screenshots, version numbers, download counts, GitHub links, tested-device list, safety disclaimers (frost protection!).
- **Weaknesses:** Marketing-heavy phrasing ("If you can use a TV remote, you can use this app"), some claims unverified (Hue, PC on Windows/Mac, Pi), and the page mixes app promotion with personal blog-style tangents (Bluetooth trivia, Shelly company history).

---

## 7. Bottom Line

A **genuinely useful, privacy-first local smart-home controller** for Tasmota/Shelly users who want simple automation without Home Assistant or cloud dependence. Its standout ideas are **timers stored on the device** and a **watchdog-protected in-device thermostat**. It's clearly a labor of love by a solo developer—impressively broad in scope, but with **untested edges** (Hue, Windows/Mac, Pi) and a homepage that desperately needs trimming. Best suited for tinkerers comfortable with sideloading, local HTTP APIs, and the occasional rough edge.
