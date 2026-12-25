# 🔒 App safety: Shelly & Tasmota Scan & Control

Short version: **no malware, no trackers, no cloud, no account, no ads.** The app only talks to the switches in your own home network, plus GitHub (update check) and Google (only if you set up the temperature log yourself). One exception, also only if you add it yourself: an LSC / Tuya camera (test, since 29.27) comes through Tuya's cloud, with your Tuya login kept in the app. The code is open: anyone can check it. **Source code:** https://github.com/ldijkman/Tasmota-android-test/tree/main/plafond-led-app

## Checked by others

On 3 December 2026 Wolf, an admin of the Tasmota-DE Telegram group, reviewed the app and scanned it with [MobSF](https://mobsf.live/) (Mobile Security Framework), a free, well-known security scanner for apps. Thanks, Wolf!

- **No malware** found.
- **0 trackers** (MobSF checks against 400+ known trackers).
- Every web address in the app passed MobSF's malware check (GitHub, Google Docs, jsDelivr, unpkg, PayPal for the coffee link).

He found real issues too. They were fixed the same evening:

| Version | Fixed |
|---|---|
| 27.37 | The APK is a **release build** (before: a debug build, so data could be read over USB with `adb run-as`). |
| 27.37 | **Widgets only obey this app**: each install has its own secret; taps from other apps are ignored. |
| 27.37 | **Updates only from this project's GitHub releases**, and only an APK of this app. |
| 27.37 | Only the app's own page loads inside the app; web links open in your browser. |
| 27.37 | **No HTML in names** from setup files or from devices on the network; downloaded icons must be a plain SVG drawing. |
| 27.37 | Share setup warns that a file *with* the device password is not encrypted (the password is off by default). |
| 27.38 | Update downloads: every GitHub redirect is checked, and the APK must be signed with this app's own key. |
| 27.38 | A widget alarm only works for a switch saved in the app. |
| 27.39 | **No backups** of the app data (it can hold device passwords): no Google cloud backup, no phone-to-phone copy. On a new phone use ☰ → Share setup. |
| 27.39 | The widget setup screen only opens for a widget of this app. |
| 27.81 | **Home Wi-Fi check**: saved switches only get requests on your home Wi-Fi or with Tailscale on. On another Wi-Fi or mobile data nothing is sent (no passwords leave the phone); a banner says "switches paused", widgets say "Away". Home = a saved Wi-Fi (name + router), or a Wi-Fi where one of your own switches answers with its own MAC address (asked without a password). With Tailscale on and a strange Wi-Fi with the same addresses as home, each switch is first asked its MAC. On by default; Settings → 🔒 Home Wi-Fi check. |

## MobSF score of 27.39: 52/100, grade B

MobSF is careful by design: it warns about every pattern that *could* be risky. What is left, and why:

| MobSF says | What it means here |
|---|---|
| **High:** clear text traffic (http) | Tasmota and Shelly only speak **http** in your home network. Their own web pages are http too. There is no other way to talk to them. Away from home use Tailscale (encrypted VPN, no open ports). |
| **High:** can be installed on Android 7 | On purpose: old phones and tablets still make a fine wall panel. Android 10+ would give a higher score but lock them out. Even older? Use the house server (PC version): a Galaxy S3 mini from 2012 (Android 4) works in its browser. |
| Exported widgets (5) and widget setup screen | Must be "exported": the home screen (launcher) has to reach them. Since 27.37 they ignore anything without the app's secret. That secret is **not in the code**: each phone makes its own random one on the first start and keeps it in the app's private storage. The open source shows how the lock works, not the key. 👉 [Lubèrth asked about this](#widget-secret) |
| Exported HomeAlias, "hide the app's icon" | The optional **"Use as home screen"** setting (wall panel). It is off until you switch it on. It does not hide the app. |
| Location permission | Android only shows the **Wi-Fi name** to apps with location permission. The location only goes to **your own switches**, when you set their time zone and sunrise/sunset timers. Never to anyone else. |
| Install packages permission | For the **update button**. Only our own GitHub releases, only this app, only with our signature. |
| WebView with JavaScript, innerHTML | The app's screen is a web page inside the app (same page as the live demo and the PC version). Names from outside are cleaned before they are shown. |
| IP address disclosure | Example addresses in the code, like `192.168.4.1` (the address of a new Tasmota in setup mode). |
| "Hardcoded secret" `…RPt0pYqiIyfdxY6s1mQtsV7g/copy` | The **public** link to the Google Sheet template that everyone copies. Not a secret. |
| Anti-VM: `Build.MODEL` | The phone model, shown in the app's device info. No VM detection. |
| "Malware permissions 6/25" | Internet, Wi-Fi state, location, install packages: normal for a network app with an update button. |

<a id="widget-secret"></a>

> **Lubèrth asked: "The code is open on GitHub. Can't anyone read the widget secret there?"**
>
> No. The code only shows *how* the secret is made, not the secret itself. Each phone makes its own random one (24 random bytes) on the first start. It stays in the app's private storage, where other apps can't read it, and it can't be copied over USB or through a backup. Every phone has a different one.
>
> Think of a lock whose design is public, where every phone cuts its own random key. Knowing the design doesn't open the door. 🔑

## Heard in a chat: right or wrong?

After the review, the app was discussed in a Telegram group. Some points were right, some were not. Here are the facts.

| Claim | Right? | Facts |
|---|---|---|
| Debug build, widgets open to other apps, XSS via setup import, self-updater without limits | ✅ **Right** | <span style="color:#3ddc84">✅ **Fixed in 27.37–27.39** (see the table above).</span> |
| "Your phone is a mobile device: on another Wi-Fi the app still sends http" | ✅ **Right** | On a hotel or café Wi-Fi with the same kind of addresses, requests (with the Tasmota password in the URL) could reach a stranger's device.<br><span style="color:#3ddc84">✅ **Fixed in 27.81:** the home Wi-Fi check: saved switches only get requests on your home Wi-Fi or over Tailscale.</span> |
| "Java is dead, he means JavaScript" | ❌ Wrong | The Android part is Java ([`MainActivity.java`](plafond-led-app/app/src/main/java/nl/dijkman/plafondled/MainActivity.java), the widgets). The screen is HTML and JavaScript. Android apps are written in Java and Kotlin. |
| "Python is the brain" | ❌ Wrong | In the PC version, Python is only a small local proxy: it serves the page and relays http to the switches (the browser blocks that itself because of CORS). All logic is the same HTML/JavaScript as in the Android app. |
| "Tasmota is written in C#" | ❌ Wrong | Tasmota is C and C++ (Arduino / ESP-IDF). C# does not run on an ESP8266 or ESP32. |
| "Stolen icons, stolen fonts" | ❌ Wrong | Icons come from open sets that may be used in apps, credited in the app under About: Material Design Icons by Pictogrammers (Apache 2.0), Game-icons.net by Lorc and Delapouite (CC BY 3.0), Healthicons (MIT). The app has **no fonts of its own**: it uses the phone's fonts. |
| "Outdated or stolen libraries" | ❌ Wrong | The app uses **no outside libraries** at all (the reviewer noticed that himself). |
| "It can update itself into a completely different app" | ❌ Wrong | Updates only come from this project's GitHub releases, only with this app's package name and signing key (27.38). Android also refuses an update signed with another key. |
| "Made for Android 7, full of holes" | ❌ Wrong | It **targets** Android 14 (API 34) and gets its rules. "Min SDK 24" only means it can *also* be installed on older phones. |
| "The AI just put green ticks on everything" | ❌ Wrong | The fixes came from a human review and a MobSF scan. Each one was checked: attack names tested in the demo, the new APK downloaded and inspected, and MobSF run again on 27.39. |
| "Sends unencrypted into the public network" | ⚠️ Partly | At home, http only goes to your own switches in your own network, like Tasmota's own web page. Away from home, Tailscale encrypts everything. The other-Wi-Fi case is the "mobile device" point above. |

## Check it yourself

1. Download the APK: https://github.com/ldijkman/Tasmota-android-test/releases/latest
2. Upload it at https://mobsf.live/ (free) or scan it with [VirusTotal](https://www.virustotal.com/).
3. Or read the code: [the whole app source](https://github.com/ldijkman/Tasmota-android-test/tree/main/plafond-led-app), [`index.html`](plafond-led-app/app/src/main/assets/index.html) (the whole app screen) and the [Java bridge](plafond-led-app/app/src/main/java/nl/dijkman/plafondled/) (passes the page's requests on to the switches), and for the PC version the one-file [Python bridge](pc/scan-control.py) (a small local "pipe": serves the same page and relays http to the switches, because the browser blocks that itself: CORS).

The APK is built by GitHub Actions straight from this code ([build.yml](.github/workflows/build.yml)), not on someone's PC. The signing certificate is `CN=Dirk Luberth Dijkman`, SHA-256 `cccdadb9a49364700891985accb449f7813adf5678e55cc3539f085dd618b524`.

## Other scanners

Free, and you can use them yourself on the APK:

| Scanner | What it checks |
|---|---|
| [VirusTotal](https://www.virustotal.com/) | About 70 antivirus engines at once: the best check for **malware**. |
| [Hybrid Analysis](https://www.hybrid-analysis.com/) | Runs the APK in a sandbox and shows what it does, plus antivirus engines. |
| [MetaDefender](https://metadefender.opswat.com/) | Many antivirus engines: a second malware opinion. |
| [Exodus Privacy](https://exodus-privacy.eu.org/) | **Trackers** and permissions (the website lists Play Store apps; for this APK use their app or offline tool). |
| [MobSF](https://mobsf.live/) | Security check of the code and settings (the scan above). |

## Your data

- Switch names, groups, scenes and passwords stay **on your phone**.
- The temperature log (optional) goes to **your own** Google Sheet. Anyone with its link can read the temperatures (and so see when you heat or are home): keep the link to yourself.
- The website counts visits with GoatCounter (no cookies, no personal data). The app counts nothing.

## Found something?

Please tell us: [GitHub Issues](https://github.com/ldijkman/Tasmota-android-test/issues), the Telegram group [t.me/Tasmota_Shelly](https://t.me/Tasmota_Shelly) or [Facebook](https://m.facebook.com/luberth.dijkman/). Fixes usually come the same day.

## In simple words

**Is it safe?** Yes, the risk is **low**. The app is like a remote control for the lights and heating in your house. It does not spy on you, it shows no ads, and it does not send your things to strangers.

**What can go wrong?** Your lamps and switches talk in "plain speech" (http): anyone in your house Wi-Fi could listen. That is how Tasmota and Shelly work, with or without this app. So the most important thing is: **keep your Wi-Fi password secret.**

✅ **Do**

- Keep your **Wi-Fi password** secret and strong.
- Change your **router's factory password** (the admin login of the modem/router, often on a sticker): a new, own password.
- Give your switches a **web password** too (Tasmota: Configuration → Configure Other → Web Admin Password; Shelly: Settings → Authentication, since app 27.42). Enter the same password in the app.
- Update the app when it asks.
- Away from home? Use **Tailscale**: it is like a locked tunnel to your house.
- Keep your **Google Sheet link** to yourself.
- Only download the app from **this website or its GitHub**.

❌ **Don't**

- Don't open the app's **Share setup file** from a stranger.
- Don't send your own setup file **with passwords** to others.
- Don't control your house on **hotel or café Wi-Fi without Tailscale**. Since 27.81 the app pauses your switches there by itself (home Wi-Fi check).
- Don't make your switches reachable from the internet (no "port forwarding" in your router).
- Don't install the app from other websites or app stores: they could change it.

🌐 **Website:** https://ldijkman.github.io/Tasmota-android-test/ · 🎮 **Live demo:** https://ldijkman.github.io/Tasmota-android-test/demo/

*Built together with Claude, by Anthropic. Reviewed by humans.*
