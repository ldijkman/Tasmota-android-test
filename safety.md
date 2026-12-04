# 🔒 App safety: Shelly & Tasmota Scan & Control

Short version: **no malware, no trackers, no cloud, no account, no ads.** The app only talks to the switches in your own home network, plus GitHub (update check) and Google (only if you set up the temperature log yourself). The code is open: anyone can check it.

## Checked by others

On 3 December 2026 Wolf, a member of the Tasmota-DE Telegram group, reviewed the app and scanned it with [MobSF](https://mobsf.live/) (Mobile Security Framework), a free, well-known security scanner for apps. Thanks, Wolf!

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

## MobSF score of 27.39: 52/100, grade B

MobSF is careful by design: it warns about every pattern that *could* be risky. What is left, and why:

| MobSF says | What it means here |
|---|---|
| **High:** clear text traffic (http) | Tasmota and Shelly only speak **http** in your home network. Their own web pages are http too. There is no other way to talk to them. Away from home use Tailscale (encrypted VPN, no open ports). |
| **High:** can be installed on Android 7 | On purpose: old phones and tablets still make a fine wall panel. Android 10+ would give a higher score but lock them out. |
| Exported widgets (5) and widget setup screen | Must be "exported": the home screen (launcher) has to reach them. Since 27.37 they ignore anything without the app's secret. |
| Exported HomeAlias, "hide the app's icon" | The optional **"Use as home screen"** setting (wall panel). It is off until you switch it on. It does not hide the app. |
| Location permission | Android only shows the **Wi-Fi name** to apps with location permission. The location only goes to **your own switches**, when you set their time zone and sunrise/sunset timers. Never to anyone else. |
| Install packages permission | For the **update button**. Only our own GitHub releases, only this app, only with our signature. |
| WebView with JavaScript, innerHTML | The app's screen is a web page inside the app (same page as the live demo and the PC version). Names from outside are cleaned before they are shown. |
| IP address disclosure | Example addresses in the code, like `192.168.4.1` (the address of a new Tasmota in setup mode). |
| "Hardcoded secret" `…RPt0pYqiIyfdxY6s1mQtsV7g/copy` | The **public** link to the Google Sheet template that everyone copies. Not a secret. |
| Anti-VM: `Build.MODEL` | The phone model, shown in the app's device info. No VM detection. |
| "Malware permissions 6/25" | Internet, Wi-Fi state, location, install packages: normal for a network app with an update button. |

## Check it yourself

1. Download the APK: https://github.com/ldijkman/Tasmota-android-test/releases/latest
2. Upload it at https://mobsf.live/ (free) or scan it with [VirusTotal](https://www.virustotal.com/).
3. Or read the code: [`index.html`](plafond-led-app/app/src/main/assets/index.html) (the whole app screen) and the [Java bridge](plafond-led-app/app/src/main/java/nl/dijkman/plafondled/).

The APK is built by GitHub Actions straight from this code ([build.yml](.github/workflows/build.yml)), not on someone's PC. The signing certificate is `CN=Dirk Luberth Dijkman`, SHA-256 `cccdadb9a49364700891985accb449f7813adf5678e55cc3539f085dd618b524`.

## Your data

- Switch names, groups, scenes and passwords stay **on your phone**.
- The temperature log (optional) goes to **your own** Google Sheet. Anyone with its link can read the temperatures (and so see when you heat or are home): keep the link to yourself.
- The website counts visits with GoatCounter (no cookies, no personal data). The app counts nothing.

## Found something?

Please tell us: [GitHub Issues](https://github.com/ldijkman/Tasmota-android-test/issues) or the Telegram group [t.me/Tasmota_Shelly](https://t.me/Tasmota_Shelly). Fixes usually come the same day.

*Built together with Claude, by Anthropic. Reviewed by humans.*
