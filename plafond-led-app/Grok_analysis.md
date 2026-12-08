**Analysis of https://ldijkman.github.io/Tasmota-android-test/**

This is the official project website (GitHub Pages) for **Shelly & Tasmota Scan & Control** (also called Tasmota Scan & Control), a free, open-source Android app for local control of Tasmota- and Shelly-based smart switches, plugs, lamps, and related devices.

### Core Concept and Positioning
The app is designed as a lightweight, no-cloud alternative for basic home automation. It emphasizes simplicity for non-technical users (“If you can use a TV remote, you can use this app”) while offering substantial features. It is explicitly **not** a Home Assistant replacement—it requires no server, YAML, add-ons, MQTT broker, or ongoing maintenance beyond the devices themselves.

Key principles:
- Fully local (talks directly over Wi-Fi to devices).
- No account, no cloud, no ads, no tracking, no device limits.
- Open source (code in the repo; GitHub Actions builds the APK).
- Extremely small footprint (~280–300 KB).
- Schedules and timers run *on the devices themselves* (not the phone), so they continue working when the phone is off or away.
- Works with Tasmota (primary), Shelly (strong support, especially Gen2+/Gen3), and OpenBeken partially.

### Main Features
- **Discovery**: Fast network scan that finds Tasmota and Shelly devices by name/IP and recognizes them by MAC address (survives IP changes). Supports password-protected devices.
- **Control**: On/off, multi-relay devices, brightness/color temperature/color for compatible lamps and LED strips, energy monitoring (watts, daily use) on metered plugs.
- **Organization**: Groups (with color/name), scenes (one-tap multi-device states), customizable icons (built-in + thousands online) and “on” colors, tiles view, home-screen widgets (with auto-off countdown).
- **Timers/Schedules**: Up to 8 on/off schedules per device (fixed times or sunrise/sunset ± offset, day selection). Visual 24-hour timeline preview showing daylight and on-periods. Easy copy between devices (even Tasmota ↔ Shelly). Auto-off (PulseTime) with live countdown that also works from the physical button.
- **Device management**: Add/provision new Tasmota or Shelly devices from the app (no browser or official Shelly app needed for basic setup). Rename, firmware update (Shelly), open device web UI.
- **Extras**: Wall-panel/kiosk mode (old phone/tablet as always-on control panel), themes, share/backup of setup, sensors (temperature, humidity, etc.).
- **Remote access**: Via Tailscale VPN (no port forwarding). An always-on phone/tablet or Raspberry Pi can act as the Tailscale exit node / house server.
- **PC / House Server version**: Python script that runs the same UI in a browser (or dedicated window). Useful for always-on control from any device (including iPhone/iPad via browser + “Add to Home Screen”). Raspberry Pi guide provided.
- **Thermostat**: Significant recent work. Turns a Shelly 1 Gen3 + Sensor Add-on + DS18B20 into a thermostat. Script runs *on the Shelly* (heating or cooling/airco mode, Comfort/Eco levels driven by schedules, hysteresis, safety timeouts, stuck-sensor warnings, history via Google Sheets). App provides easy UI and script installation/updates. Strong safety notes (hardware frost/max thermostats recommended; script has watchdog that forces off).

Many short demo videos (with narration) cover nearly every feature.

### Strengths
- True local-first philosophy and privacy focus.
- Excellent usability for schedules (visual timeline is repeatedly highlighted as better than the official Shelly app).
- Mixed Tasmota + Shelly support in one place.
- Continuous development (frequent releases, detailed changelogs, thermostat is a major ongoing project).
- Transparent and educational site (setup guides, safety notes, AI-prompted beginner guides for new Shelly plugs, live demo with simulated devices).
- Extremely low resource use and no ongoing costs.

### Limitations / Caveats
- Android-focused (native APK). iOS users rely on the browser-based PC/house-server version.
- Not a full smart-home hub (no complex automations, presence, voice assistants natively, long-term analytics beyond basic energy and the optional Google Sheets charts).
- Thermostat is relatively new and explicitly experimental/safety-conscious; the developer stresses hardware backups.
- Sideloading required (not on Google Play). The site notes it is a registered developer app and often installs without extra Play Protect friction, but users must accept the “unknown source” warning.
- Relies on devices having working local HTTP APIs (standard for Tasmota and modern Shelly).

### Overall Assessment
This is a polished, actively maintained passion project aimed at people who want reliable, private, simple control of Tasmota/Shelly devices without the complexity or cloud dependency of larger platforms. The website itself is feature-rich, well-illustrated with screenshots and videos, and unusually thorough (including nerd-level thermostat script details, safety warnings, and PC/Raspberry Pi options).

It stands out among the several existing Tasmota control apps on the Play Store by combining Tasmota + Shelly support, local schedules with good UX, zero cost/ads, and open-source transparency. For users already running (or planning) Tasmota/Shelly devices who prefer local control over full Home Assistant, it appears to be one of the strongest lightweight options available.

**Links for further exploration**:
- Live demo: https://ldijkman.github.io/Tasmota-android-test/demo/
- GitHub repo & APK releases: https://github.com/ldijkman/Tasmota-android-test
- Latest changes and detailed feature list are documented on the site and in the repo.
