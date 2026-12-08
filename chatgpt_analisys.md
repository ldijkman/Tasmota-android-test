I’ll analyze the project from both a technical and practical perspective: what it does, how it works, its Android compatibility, security implications, and possible improvements.

The important distinction is whether this is simply an Android-friendly interface for Tasmota or whether it implements additional device-control functionality.

# **1. What the project actually is**



Promising open-source project

Local network control



The website presents **Tasmota Scan & Control**, an Android application developed by Dirk Lubèrth Dijkman.

It is considerably more than a simple Tasmota remote control.

Its main purpose is to provide a lightweight home-automation system that communicates directly with devices on your local Wi-Fi network.

Its advertised capabilities include:

- Automatic discovery of Tasmota and Shelly devices.
- Switching relays, plugs and lights.
- Groups and scenes.
- Scheduling based on fixed times, sunrise and sunset.
- Automatic switch-off timers.
- Energy consumption monitoring.
- Light brightness, colour and colour temperature.
- Android home-screen widgets.
- Remote access through Tailscale.
- A thermostat implemented directly on Shelly hardware.

An especially interesting design decision is that schedules and automation run on the devices themselves, not on the Android phone.

That means your phone can be switched off without stopping the schedules.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://ldijkman.github.io\&sz=32)

Dirk Lubèrth Dijkman+1



# **2. Technical architecture**

The project appears to use three main layers:

**Android application**

User interface, scanning, configuration, groups and widgets

Local Wi-Fi / HTTP / device APIs

**Tasmota**

ESP8266 / ESP32

Relays, lights, sensors

**Shelly**

Gen1 / Gen2+

Relays, scripts, schedules

**Optional remote-access layer**

Tailscale VPN / house server

The most interesting architectural feature is the distributed automation model:

- The phone configures the devices.
- The devices execute their own schedules.
- The network is used for discovery and communication.
- Remote access is optional.

This is a sensible approach for a home automation system that should continue operating independently.

[image](https://www.google.com/s2/favicons?domain=https://ldijkman.github.io\&sz=32)

Dirk Lubèrth Dijkman+1

# **3. Software implementation**

This is one of the most interesting aspects of the project.

The Android application is not a conventional native Android application with every screen written in Java.

It uses a hybrid architecture:

| Component            | Technology                              |
| -------------------- | --------------------------------------- |
| Android application  | Java                                    |
| User interface       | HTML, CSS, JavaScript                   |
| Embedded browser     | Android WebView                         |
| Device communication | Java HTTP bridge                        |
| Tasmota interface    | HTTP command API                        |
| PC version           | Python local proxy + same JavaScript UI |
| Build system         | GitHub Actions                          |
| License              | GPL-3.0                                 |

The repository documents this architecture explicitly.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub+1



### **How communication works**

For example, the application can send a command equivalent to:

```
http://192.168.1.100/cm?cmnd=Power%20TOGGLE
```

It can also retrieve device status:

```
http://192.168.1.100/cm?cmnd=Status
```

And configure Tasmota timers through the same HTTP interface.

The interesting implementation decision is that Java performs the HTTP requests outside the WebView.

This avoids the browser's Cross-Origin Resource Sharing (CORS) restrictions.

**My assessment:** This is a pragmatic architecture for a small application. It avoids unnecessary dependencies and allows the same HTML/JavaScript interface to run on Android and desktop.

One potential disadvantage is that the JavaScript interface and Java bridge need to remain carefully synchronized as functionality grows.

# **4. Security analysis**

Several meaningful security improvements

The project has a dedicated security review, including a reported MobSF analysis.

The review describes a number of earlier vulnerabilities that were addressed in versions 27.37–27.39 and a further network-security improvement in 27.81.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://ldijkman.github.io\&sz=32)

Shelly & Tasmota Scan & Control



Here are the important findings.

| Area                  | Assessment                                     |
| --------------------- | ---------------------------------------------- |
| Cloud dependency      | None for normal operation                      |
| Analytics/tracking    | None claimed                                   |
| Application source    | Public                                         |
| APK build             | GitHub Actions                                 |
| APK updates           | Restricted to project releases and signing key |
| Widget authentication | Per-install random secret                      |
| Imported HTML         | Input sanitization implemented                 |
| Network encryption    | HTTP locally                                   |
| Remote access         | Tailscale VPN                                  |

### **The most important security issue: HTTP**

Tasmota normally communicates over unencrypted HTTP.

This means that device credentials and commands can potentially be observed by someone with access to the relevant network traffic.

The application cannot simply solve this problem independently because it is also a limitation of the underlying device interface.

The developer has introduced a particularly useful protection in version 27.81:

- The application checks whether the phone is on the home network.
- Saved devices are paused on unfamiliar Wi-Fi networks.
- Tailscale provides an alternative secure connection when away from home.

This is a good improvement.

I would nevertheless recommend:

1. Set a password on every Tasmota device.
2. Keep IoT devices on a separate Wi-Fi network or VLAN.
3. Never expose Tasmota HTTP interfaces through router port forwarding.
4. Use Tailscale for remote access.
5. Keep the application updated.

### **Privacy considerations**

There are a few details worth understanding.

- Android location permission is required for Wi-Fi information and sunrise/sunset configuration.
- Location information can be sent to your own devices for astronomical scheduling.
- Optional temperature history can use Google Sheets.
- Anyone possessing the shared Google Sheet link may be able to read its data, depending on its sharing settings.
- GitHub is contacted for application updates.

The security page is unusually transparent about these details.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://ldijkman.github.io\&sz=32)

Shelly & Tasmota Scan & Control+1



# **5. Automation and thermostat functionality**

Particularly interesting feature

The thermostat implementation deserves special attention.

The developer has implemented a thermostat using a Shelly Gen2/Gen3 device, a temperature sensor and a JavaScript script running directly on the Shelly.

[Addon_DS18B20.png - Shelly Plus AddON - Shelly community](https://images.openai.com/static-rsc-4/UtSYnrHze6ugxxwmISr7uLmhndhoyNNL6JoFKLLjff-IGtkQNctfoqJ8H9fFOB3QySKCeAJmtSWfyH6LDZE66rn81PEK6-oNOPEA2EuI6ZNKcFdfMG1NdB8_n4qSMDgpzaHVJkLWNyQM44LxeD5oTosJ1uw-zaR08PlSCxE2O5s?purpose=inline)

[Smart Climate Control for Any Space - Shelly USA](https://images.openai.com/static-rsc-4/WvRkn4IaQ1ByGKFTdaHvtJcqVDuMifUgpbbXFGiglgcrFPZ_H4Z4mzS4LI8KhjWboJrk396X6pK6w-xFHSI1lB1DOFFmXLjh9WM9aKl-YSUp-nCouI3YraVGh1thWTExJx6GaJhnw8GoFq3cimTErGR-8TS9RVNyenPSdQLZPnw?purpose=inline)

[Shelly DS18B20 lämpötila-anturi, 3 m, musta – Verkkokauppa.com](https://images.openai.com/static-rsc-4/4ZoyKKKhLmOm-YnHTZBWh7FL-gXE931YMNQarx82HqKt2h1s7Qz7yRpIX7AwJoTvSSigufl_3PqYE9wmEGfFZGeNWhj178CE-LoRE7ZX-mG2gAenTpcI01n_sYiPKAprKXNtGtnP1K0O59xrYA9AcL_6fLO8Gs878cHkJwKIKn8?purpose=inline)

8

The architecture works approximately like this:

1. A DS18B20 measures room temperature.
2. The Shelly script reads the temperature.
3. The application configures Comfort and Eco temperatures.
4. Schedules change the operating mode.
5. The Shelly independently controls the heating relay.

The example source includes:

- Adjustable temperature setpoints.
- Heating and cooling modes.
- Hysteresis.
- Minimum switching intervals.
- Sensor-failure handling.
- Watchdog-based automatic switch-off.
- Detection of heating that fails to raise the room temperature.

An especially good design choice is the watchdog mechanism: the heating relay automatically switches off if the script stops renewing its safety timer.

However, this is not a certified heating controller.

The developer correctly warns that independent hardware frost protection and overtemperature protection are still necessary.

I consider this an excellent example of moving automation logic from the phone into the actual device.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://ldijkman.github.io\&sz=32)

Dirk Lubèrth Dijkman+1



# **6. Strengths and weaknesses**

| Strengths                   | Weaknesses / limitations                  |
| --------------------------- | ----------------------------------------- |
| No central server required  | No built-in HTTPS for Tasmota             |
| Lightweight application     | Android-specific app                      |
| Local control               | One `/24` network per scan                |
| Schedules run independently | Limited to eight schedule sets per device |
| Supports Tasmota and Shelly | OpenBeken only partly supported           |
| Widgets and scenes          | No full Home Assistant integration        |
| Open source                 | Relatively small contributor community    |
| Desktop version             | Some desktop platforms less tested        |

A few details deserve additional attention.

**Device discovery:** Scanning one `/24` network at a time is a limitation for larger or segmented networks.

**Device compatibility:** The project is strongest with Tasmota and newer Shelly devices. OpenBeken support is incomplete, and ESPHome is explicitly unsupported.

**Application maintenance:** The repository contains a substantial development history, but the public GitHub page showed only two stars when inspected. That is not evidence of poor software, but it does indicate limited visible community adoption.

**Documentation:** The website is extensive and helpful, although the README and security page do not always show exactly the same application version. Version information should be checked against the actual APK release before installing.

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub+2

# **7. My overall evaluation**

# **8.5/10**

**Overall concept and architecture**

My qualitative assessment, not an independent laboratory test.

**Architecture**

9/10

**Ease of use**

9/10

**Local-first design**

10/10

**Security approach**

8/10

**Device compatibility**

8/10

**Community maturity**

6/10

I particularly like three decisions:

1. **Local-first:** No mandatory cloud, subscription or central server.
2. **Automation on the hardware:** The phone is not a single point of failure.
3. **Simple architecture:** HTML/JavaScript with a relatively small Java bridge makes the application approachable for further development.

The biggest opportunities for improvement are network security, broader device discovery, automated compatibility testing and more independent contributors.

One important qualification: I have inspected the published website, repository documentation and security disclosures, but have not independently compiled and penetration-tested the APK or audited every source-code path.

# **8. Where to investigate further**

These are the most useful project resources:

**Source code**

Complete Android project, PC version, scripts and development history.

[GitHub repository](https://github.com/ldijkman/Tasmota-android-test?utm_source=chatgpt.com)

**Android implementation**

Main application source directory.

[Android source code](https://github.com/ldijkman/Tasmota-android-test/tree/main/plafond-led-app?utm_source=chatgpt.com)

**Security assessment**

[Application security report](https://ldijkman.github.io/Tasmota-android-test/safety.html?utm_source=chatgpt.com)

**Try it without hardware**

[Interactive browser demo](https://ldijkman.github.io/Tasmota-android-test/demo/?utm_source=chatgpt.com)

**Latest Android release**

[GitHub APK releases](https://github.com/ldijkman/Tasmota-android-test/releases/latest?utm_source=chatgpt.com)

# **9. What kind of deeper analysis would be most useful?**

There are three substantially different directions I could take this investigation:

**Choose the next investigation**

**A. Source-code audit**

Examine the actual Java, HTML and JavaScript implementation, network scanning, device communication and architecture.

**B. Security audit**

Examine vulnerabilities, HTTP authentication, network isolation, credentials, WebView security and remote access.

**C. Development and improvements**

Identify missing features, bugs, scalability limitations and opportunities to improve the application.

Start detailed investigation&#x20;

My recommendation is **A followed by B**. The actual source code is where we can distinguish between features that are advertised, features that are implemented, and potential problems that aren't apparent from the website.
