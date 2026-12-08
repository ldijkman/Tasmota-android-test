# CLAUDE.md: how we work on this repo

Read this first in every new chat. It is the handover from earlier chats with Claude.

## Who and what

- Owner: **Dirk Lubèrth Dijkman**. Call him **Lubèrth**. GitHub: `ldijkman`.
- Android app **"Shelly & Tasmota Scan & Control"** (package `nl.dijkman.plafondled`): finds and controls Tasmota and Shelly devices on the local Wi-Fi. Free, no cloud, no ads, no account.
- Website (GitHub Pages): https://ldijkman.github.io/Tasmota-android-test/
- Live demo (the app running in a browser with simulated devices): https://ldijkman.github.io/Tasmota-android-test/demo/
- Lubèrth is on a Samsung S21 (often), an A40, and a Linux Mint PC with Chromium.
- `safety.md` → `site/safety.html` (built by `python3 tools/make_safety.py`; run it after every edit of safety.md; GitHub strips target=_blank in .md): app safety page (Wolf's review, MobSF score 52/100 B for 27.39, each warning explained); "🔒 App safety" item in all three menus.
- More background: `Lubèrth.md` (links he shares), `TODO.md` (open ideas), `site/llms.txt` (every app version and feature).

## Handover (8 Dec 2026, end of a long chat)

- **App 27.80** is the latest release (build 416, 8 Dec 2026): iPhone drag fix (drag listeners on `document` + `noScroll` touchmove blocker), tested OK by Lubèrth on Apple through the house server. Lubèrth can delete the old `pending-27.76` and `pending-27.80` branches on GitHub.
- **App 27.81** (build 418, 8 Dec 2026) = latest: 🔒 **home Wi-Fi check** (`Home.java`; gate in `Auth.request`, `DeviceWidget.request`; scan uses `scanGet`/`Auth.requestRaw`: no password away). Home = saved SSID+BSSID (prefs `home`) or a saved switch proving its MAC without password (`/shelly`, Tasmota `Status 5`); JS `syncHome()` → `Tasmota.homeSync`, banner `#awayCard`, Settings box `#homeBox` (`hwT`; note `homeT`/`showHome` are the home-screen-app toggle). Not armed until first scan with switches or first proof. Widgets state `away`. PC version has no check yet. Not tested on a real phone yet.
- **Philips Hue** (27.78/27.79, untested): Lubèrth bought a Hue starter kit + 3 Hue smart plugs. When they arrive: test pairing, the cards (plugs = on/off only), then next steps from TODO (rooms, scenes, Bridge schedules `/schedules`, Hue in Tiles/Scenes, `tas_hue` in the house store). Nerd item `#philips-hue` has a 5-picture swipe strip (`.hue-strip`, `img/hue-*.jpg`, swipe hints above/under), piggy-bank and "Philips is freaking expensive" lines.
- **New pages (English only, not translated):** `site/nl-alert.html` (turn off NL-Alert on Android phones/wall panels, iPhone, iPad) and `site/factory-reset.html` (factory reset old phones/tablets, big warning). Both in the website's dark blue, sticky header with their own ☰, linked to each other and in all three menus ("🚨 Turn off NL-Alert", "♻️ Factory reset old phone"; website menu uses absolute `/Tasmota-android-test/…` links so the language pages work).
- **Menus:** "💡 Philips Hue (test)" with a rainbow colour fade (`.huefade`, CSS in the shared menu style line in all three menus; also on the Hue nerd heading).
- **Website extras added 7–8 Dec:** Wemos D1 mini step-by-step guide (flash online, Configure Wi-Fi in the installer, template line with 📋 Copy, HTTP API, 💡 no-port tip, photo), BMP180 in the sensor chooser (amber pin warning), "❄️ airco mode (cool) coming soon" (on/off relay only), nerd idea `#mqtt-idea` (broker on the house server, checkbox per switch), floating red note `#aiOut` "No Ai until Thursday 03:00" (hides itself after 10 Dec 03:00; remove the code later), line under the AI cost ("shit 💩 load of devices for my tiny house"), "drained" screenshot in the Claude strip.
- **GitHub security:** SECURITY.md, private vulnerability reporting, CodeQL (default setup), Dependabot + malware alerts on; security updates/auto PRs OFF on purpose (they would build releases). 13 CodeQL alerts left = false positives / won't fix.
- **Translation tools gotcha:** some pairs span two lines in `make_uk/ru/bg.py`; when removing a pair, remove both lines (a broken pair silently stops that page from rebuilding: check `grep -c` on the language page after every run).
- **Local test servers die between tool calls:** start `python3 -m http.server` and Playwright in the same command.
- Lubèrth's weekly usage was at 96% on 8 Dec; it resets Thursday.

## Lubèrth's rules (always)

- **Ask before changing the website or the app.** An explicit request ("add…", "change…") counts as the go-ahead.
- **Ask before every app release.** He answers "Yes".
- **Short answers.** He dislikes long text. English only (he prefers it, also for all software).
- **Screenshots (7 Dec 2026, no blur):** local IP addresses (10.x, 192.168.x, 172.16–31.x), MACs, Wi-Fi names and hostnames are fine to show. Only replace what can be reached **from the internet**: public IP addresses, DuckDNS/domain names of his house, Google form and sheet links (the middle → random letters of the same length), email addresses (→ `name@example.com`). Paint the made-up value over it in the same font and colour.
- **Never commit secrets.** The signing key and password were shredded; never bring them back.
- No GitHub traffic stats. No YouTube embeds: videos play from the website itself.
- Don't draw other companies' logos. The Facebook and YouTube icons in the menus are the official ones Lubèrth supplied (`site/img/facebook.png`, `youtube.png`); the Telegram item uses our own group photo (`telegram-group.png`: amber lamp + Telegram badge, no text so it reads at 20 px).

## Repo layout

- `plafond-led-app/app/src/main/assets/index.html`: the whole app UI (a WebView). Bridge to Android: `window.Tasmota`, plus `appCall` and `appGetText`.
- `plafond-led-app/app/src/main/java/.../MainActivity.java`: Android side (`openBrowser`, deep links `tasmotascan://…`).
- `plafond-led-app/app/build.gradle`: `versionCode` / `versionName`.
- `site/index.html`: the website (English). Language pages `site/{nl,de,fr,pl,es,uk,ru,bg}/index.html` are **generated**: never edit them by hand.
- `site/chart-setup.html`: the PC guide for the Google Sheet links (screenshots `site/img/setup-*.jpg`, its own menu, Why free? pop-up, link checker, video).
- `site/open.html`: opens the app (`open.html#thermostat`, `#tiles`, `#scenes`, `#history`).
- `site/llms.txt`: feature and version history for AI readers.
- `demo/demo-bridge.js`: simulates the devices for the live demo (subnet `10.10.100.`, living-room thermostat at `.153`). Hash routes: `#thermostat`, `#tiles`, `#scenes`, `#history`, `#schedules`. Share pages: `demo/thermostat.html`, `chart.html`, `schedules.html`, `live.html`.
- `demo/*.mp4`: the videos (copied to the site root on deploy).
- `site/shelly-temperature-log.js`: the Shelly log script (sends a row to Google every 10 minutes on round times). `site/shelly-thermostat-example.js`: the thermostat script.
- `tools/`:
  - `make_{nl,de,fr,pl,es,uk,ru,bg}.py` build the language pages from `site/index.html` (`uk` = Ukrainian, since 3 Dec 2026; flag 🇺🇦 first in the `.lang` row; `ru` = Russian, since 5 Dec 2026, a neutral grey "RU" badge last in the first row, no flag; `bg` = Bulgarian, since 6 Dec 2026, flag 🇧🇬 first in the second row (under 🇺🇦; `.lang` is a grid of 8 columns), banner "Shelly е от София, България!" at the top of the Bulgarian page because Shelly comes from Sofia).
  - `make_thermo.py` builds `assets/thermostat-script.js` (`window.SH_THERMO_CODE`, `window.SH_LOG_CODE`).
  - `make_jscode.py` colours the code boxes on the website.

## Translations

After **every** edit of `site/index.html`, run all eight:
```
for l in nl de fr pl es uk ru bg; do python3 tools/make_$l.py 2>&1 | grep -i "not found"; done
```
- Each tool has a list of `(english, translation)` pairs. Add new pairs before the last `\n]\n` (`k = x.rindex('\n]\n')`).
- "NOT FOUND" means a pair whose English text no longer exists: remove or update that pair.
- Changes in `site/chart-setup.html` and the demo are English only.

## Deploy (website + demo)

```
git add …; git commit -qm "message

Co-Authored-By: Claude <noreply@anthropic.com>"
git pull -q --rebase && git push -q
sleep 120; gh run list -w pages.yml -L 1 --json conclusion
```
- If it says `failure`, it is almost always a GitHub hiccup ("No artifacts named github-pages"). Re-run with `gh workflow run pages.yml --ref main` and check again; retry a few times.
- `.github/workflows/pages.yml` copies `site/.` plus the demo files and every video explicitly. **Add new demo files and mp4s to that copy line.**

## App release

Only after Lubèrth says yes:
1. Raise `versionCode` (+1) and `versionName` (e.g. 27.27 → 27.28) in `plafond-led-app/app/build.gradle`.
2. Update "(version X)" in `Readme.md`.
3. Add the version to `site/llms.txt`.
4. Add a line to **Latest app changes** in `site/index.html` (the `<h4>date · versions</h4><ul>` list), then run the translation tools.
5. Push. `build.yml` builds the APK and publishes the GitHub release. Check with `gh api repos/ldijkman/Tasmota-android-test/releases/latest -q .name`.

The app compares build numbers, so 27.10 counts as newer than 27.9.

## Testing locally

- Demo: copy `demo/demo-bridge.js` to `/tmp/demo/`, then inject it into the app page:
  `sed "0,/<script>/s//<script src=\"demo-bridge.js\"><\/script>\n<script>/" plafond-led-app/app/src/main/assets/index.html > /tmp/demo/index.html`
  Serve with `python3 -m http.server 8790` and test with Playwright (phone size 412×900).
- Website: serve `site/` on port 8767.

## Google Sheet temperature log (History)

- Template to copy: https://docs.google.com/spreadsheets/d/1HCsWZXrQn0fVuhQW6h_RPt0pYqiIyfdxY6s1mQtsV7g/copy (copies keep the same form ENTRY numbers).
- Form link: **Tools › Manage form › Go to live form** (ends in `/viewform`).
- Chart link (since 27.30): the Sheet's **share link** (Share ▾ › Copy link, "Anyone with the link", Viewer). The app turns it into a gviz query and loads only the chosen period. **Publish to web** (CSV, `output=csv`) still works and is only needed for a chart on a website (browser CORS); both can be on at once. Lubèrth shares links between PC and phone through a Claude chat.
- Stored on the Shelly in KVS: `th_glog` (form link), `th_gcsv` (CSV link), `th_glogv` (log script version, `LOG_VER` in the app, now 5).
- ⚡ **Power lines** (since 27.31): template Form has questions `x1`…`x10` (entry numbers in `ENTRY` of the log script; only copies made after 3 Dec 2026 have them, the app warns via `HV.hasX`). KVS `pwr_x1`…`pwr_x10` = `{n, k, u|c}` (k: `t` Tasmota Status 8, `s2` Shelly Gen2+ apower/aenergy, `s1` Gen1 /meter/0, `self`); own prefix so the `th_*` list stays short. The script sends the 10-min average watts from the energy counter; chart draws them as steps on a right W axis. App: `pwrFind`, `hvPower`. Since 27.33 a new chart link keeps the old one in KVS `th_gold`; `hvFetchAll` merges both Sheets (doubles removed). Demo: Plafond LED (x1) and Kitchen have energy meters. Video: `shelly-tasmota-power-lines.mp4`.
- The device column is "name + last 6 characters of the MAC" (e.g. `Garage 1ae708`). The app matches rows on the MAC, so renaming a Shelly keeps its chart.
- Lubèrth's own published CSV (the website's live chart filters on "Living room"): see `site/index.html` (`tlog`).
- Shelly limits: about 25 KB of script RAM, KVS values up to 256 bytes, scripts can't reach the 4 MB flash. **Very small stack**: never chain calls (a function calling itself, even 10×, stops the script with "Too much recursion"); continue the next step from a Timer or an HTTP answer (see `xNext` in the log script).

## Videos

- Portrait 1080×1920, 30 fps, about 1–2 minutes.
- **Voice: Kokoro** (free, open-source text-to-speech, runs offline; Python `kokoro_onnx`, model `kokoro-q8.onnx` + `voices.npz`). Voice **`af_heart`** (American English, female), `speed` 0.88–0.92, `lang='en-us'`. Lubèrth likes this voice: keep it unless he asks. Other voices to offer: `am_michael` (male), `bf_emma` (British female).
- Pipeline from earlier chats lived in `/tmp` (gone in a new session): draw a frame per scene with PIL, make the voice with `kokoro_onnx` (`/home/claude/work/tts/`, if still there), one mp4 per scene, then concat.
- Emoji don't render in the frame text: write plain words.
- Spoken name: write **"Loo-bairt Dike-mun"** in the voice text (Lubèrth chose it, 6 Dec 2026); the screen text stays "Lubèrth Dijkman".
- End every video with the website, the live demo, and "Built together with Claude, by Anthropic".
- Add new videos to the website video list (`<button class="vcard" data-v="…mp4">`) and to `pages.yml`.

## Website features (know these before changing things)

- **Visitor counts: GoatCounter**, code `tasmota-scan-control` (one script line before `</head>`). Counting only, no visible counter (Lubèrth chose that). Footer note: "Visitor counts with GoatCounter: no cookies, no personal data." The app itself has no tracking at all.
- **Share circles**: round amber circle with a **black** icon (`.rshare`; `.vsh.fsh` is added automatically to figures in the screenshot strips). Big figures have their own share page with a preview picture:
  - `kit.html` → `img/og-thermostat-kit.jpg`, anchor `#thermostat-kit`
  - `chart.html` → `og-live-chart.jpg`, anchor `#temp-history`
  - `wiring.html` → `og-heating-wiring.jpg`, anchor `#heating-wiring`
  - `schedules.html` → `og-schedules.jpg`, anchor `#garden-schedules`
  - `pi.html` → `og-raspberry-pi.jpg`, anchor `#raspberry-pi`
  - demo share pages → `og-thermostat-demo.jpg`, `og-history-demo.jpg`, `og-schedules-demo.jpg`, `og-live-demo.jpg`; PC guide → `og-chart-setup.jpg`
  - On phones the share sends the picture file too (`navigator.share` with `files`), otherwise the link.
- **Videos**: list in `<section id="videos">`, cards `<button class="vcard" data-v="name.mp4">`, player `<dialog id="player">`. Link straight to a video: `…/#video-name` (e.g. `#video-chart-setup-on-a-pc`). A card with `data-guide="url"` shows a floating guide link over the video.
- **Three hamburger menus with the same handy links**:
  - website `#fmList`
  - PC guide `#menuPanel` (top right, under the share circle)
  - live demo `#dmPan` (floating, bottom left)

  Last items: 💜 Why free?, the Facebook icon + "Lubèrth" (https://m.facebook.com/luberth.dijkman/), the YouTube icon + "YouTube" (https://youtube.com/@luberthdijkman), and the Telegram icon + "Telegram t.me/Tasmota_Shelly" (https://t.me/Tasmota_Shelly). Menus must fit the screen and scroll (`max-height: calc(100dvh - …)`).
- **Why free?**: each page has its own pop-up (website `#why`, PC guide `#why`, demo `demoWhy()`). `…/#why` opens it on the website. Donations: PayPal https://paypal.me/ldijkman, text "☕ I like coffee" (not "Buy me a coffee"). In the footer and the FAQ it's only a ☕ cup.
- **Comments**: section `#cmt` on the website, its own Google Form + published CSV (`const CMT` in `site/index.html`); comments show after Lubèrth checks them.
- **Hall of Fame**: https://github.com/ldijkman/Tasmota-android-test/discussions/3 (people who got the chart working). Discussions and Issues are linked in the menus.
- **Live chart** (`#temp-history`): reads Lubèrth's published CSV, shows only "Living room" rows. Gestures: two fingers drag/pinch, mouse drag/wheel, double tap = now, ⓘ pop-up (closed by default on the website), a label per line at the cursor that stays after letting go. Under it: screenshot strip, the "Do not try to set it up on a phone: it's Hell 😈" line, and a bordered box explaining the Google Sheet with the big amber PC-guide button.
- **Thermostat kit** (`#thermostat-kit`): Shelly 1 Gen3 (potential-free contact), Plus Add-on, DS18B20, robbshop.nl links; the firmware note (update 1.4 → 2.x) above "Share this thermostat".
- **Tasmota thermostat** nerd item (`#tasmota-thermostat`, 3 Dec 2026): Tasmota Rules thermostat with sensor chooser DS18B20 / DHT22 (AM2301) / BME280 / NTC (ANALOG) that rewrites the code (Mem1 on below / Mem2 off above, TelePeriod 60, RuleTimer1 180 s sensor watchdog, PowerOnState 0), copy button. Tested a little by Lubèrth on a Wemos D1 mini (7 Dec 2026); step-by-step D1 mini guide (flash online, Configure Wi-Fi, template line, HTTP API) with photo `img/tt-d1-parts.jpg`. Option 2 (the app's Heating screen for a Tasmota thermostat, +/− changes Mem1/Mem2) not built yet.
- **Raspberry Pi** nerd item (`#raspberry-pi`, 3 Dec 2026): Pi as house server (PC version `--lan --no-open`, systemd service `scan-control`) + Tailscale subnet router, 5 steps with 📋 copy buttons (`.aiask` with `data-p`/`data-msg`). Not tested on a real Pi.
- **Foldable nerd items** (3 Dec 2026): a script wraps every `h3.ao-head` + what follows (until the next one) in `<details class="nerd-fold">`, closed at the start; a link or menu item to an id inside opens it (`openTo`). The three Shelly script boxes (`div.jsbox`) fold the same way (`details.js-fold`); the live chart `#temp-history` stays open. New nerd items: just start them with `<h3 class="ao-head" id="…">`. Hint text `#nfTap` ("Tap to open", translated).
- **Nerd stuff**: Add-on drawings (NTC on VREF+R1 OUT bridged to ANALOG IN; DHT22; "do not connect a DHT22 and DS18B20s at the same time"; no I2C so no BME280 — Tasmota on an ESP can) and the Shelly Add-on manual swipe strip.
- **Latest app changes**: dialog `#chg` on the website, newest date first.
- **Latest website changes**: dialog `#wchg` on the website (green), opened by `…/#webchanges`; menu item in all three menus. **Add a line there after every website change** (newest date first; English only).
- Text on the site can say "Claude says it takes about 3 minutes… What the F…. 🤯" and "My woodstove f*cks up the data 😅": Lubèrth's humour, keep it.

## PC guide (`site/chart-setup.html`)

- Steps 1–6 with Lubèrth's PC screenshots (`img/setup-*.jpg`, private parts blurred), the 2-min video at the top (big ▶ overlay, tap to play), a green "a bit different from the video" box.
- **Paste boxes** in steps 2 and 3 (amber border, heartbeat while empty, ✓ green / ✗ red with the reason; `/formResponse` is fixed to `/viewform`). Step 4 shows ✅/⬜ and, when both are OK, ✉️ Email, 💬 WhatsApp, 📋 Copy with a ready message. Links never leave the browser except through those buttons.
- "Make my copy" button has a heartbeat animation (off with reduced motion).

## Live demo details

- An **Info** button (green) opens the demo explanation (links to the app, the website, videos, Why free?, Reset demo); **Share this demo** (amber) under it.
- Share buttons on the Heating, History and Schedules screens.
- `demoCsv()` makes 3 days of fake readings for History.

## App features to keep in mind

- 🔒 **Security (27.37, after Wolf's review in Tasmota-DE)**: APK is a **release** build (`assembleRelease`, not debuggable). Widget taps carry a per-install secret (`Sec.java`: `Sec.sign`/`Sec.ok`); new widget actions must use them. Updates only from `UPDATE_PREFIX` (our GitHub releases) and only an APK with our package name (`isOwnApk`). WebViewClient lets only `file:///android_asset/` load; web links go to the browser. Names from setup files and devices go through `safeTxt`/`safeList` (look-alike chars for `< > " ' \``); custom icons through `safeIcons` (SVG path only). Still use `esc()` in new HTML.

- 🔑 **Shelly device passwords** (27.42): `Auth.java` logs in when a switch answers 401 with WWW-Authenticate (Gen2+ digest SHA-256/MD5, Gen1 basic, user `admin`); passwords per host from JS `syncAuth()` → `Tasmota.setAuth(json)` (`*` = default `tas_pw`, per switch `d.pw`). Widgets use `d.pw` (= `devPw`). Tasmota keeps its password in the URL. PC version: `AUTH` dict, same logic in `http()`. Since 27.47 / PC 1.8 the last login question per host is remembered (`CHAL`, nc counts up) so the password goes along straight away: 1 request instead of 2 (Shellys choke on many connections).
- 🌡️ **Tasmota thermostat with Rules** (27.66): Edit › Thermostat › Use as thermostat (`ttEdit`) puts the website's Rule1 in any normal Tasmota (`TT_RULE`, Mem1 on below / Mem2 off above, RuleTimer1 180 s, TelePeriod 60, PowerOnState 0); `d.tth` = sensor key (e.g. `DS18B20#Temperature`); Heating screen card `ttCard`, `ttAdj` (Backlog Mem1; Mem2), `ttMode` (Rule1 1 / Rule1 0 + Power1 0). Demo Kitchen uses it. The USE_THERMOSTAT driver card (`tasThCard`, 27.65) only shows for such builds; Lubèrth prefers "our way" (no own builds). Video `shelly-tasmota-thermostat-rules.mp4`.
- Start screen (27.64): Android `windowBackground` = `@drawable/splash` (amber lamp), page shows the same via `html.ld::after`. Keep screen on › Dim to = 1–100% slider (27.62/27.63).
- Thermostat script on the Shelly: name **"Thermostat (Scan & Control)"** (`TH_NAME`, `TH_VERSION = 7`; v7 = log 30 lines max 120 chars, log page without extra copies (out_of_memory fix)). Log script: **"Temperature log (Scan & Control)"** (`LOG_NAME`, `LOG_VER`; older log scripts are updated by the app when History opens). Both need "run on startup" on.
- 🔒 **Thermostat lock** (on by default, per phone): tap 🔒 to unlock, 10 s without a tap locks again; locked buttons make the lock blink; off in Edit → Thermostat.
- Warnings: "heating X min, temperature does not rise", with a beep (per phone) and Silence 1 h / Until fixed.
- 📈 **History**:
  - range buttons, remembered; loads only that period, loads more on demand
  - ◀ ▶ Now, swipe, two-finger drag, pinch
  - labels per line and a time box; ⓘ pop-up
  - "Rows in the Sheet from" chips: grouped per Shelly, active one amber ✓, foldable
  - "Use the same Sheet as …" for a second Shelly
  - "🖥️ Easier on a PC" box linking the guide
- Deep links: `tasmotascan://history` etc., or `open.html#history`.
- Ideas not done yet: see `TODO.md` (e.g. warning when the app is closed, a 24 h buffer on the Shelly, a one-tap link that fills both Google links in the app).

- 💡 **Philips Hue** (27.78, not tested on a real Bridge; Lubèrth ordered one): ☰ › Philips Hue (`openSheet('hue')`, `hueRender`, `hueFind`, `huePair`, `hueSet`; localStorage `tas_hue` = {ip,key}). HTTP PUT = `Tasmota.post` with a `put:` prefix on the URL (Auth.request, HouseServer.allowed, PC 1.10 `http()`). Demo: Bridge at `10.10.100.50` (`hueApi` in demo-bridge.js). Nerd item `#philips-hue`. 27.79: Hue lamps as cards on the main list (`hueCards` in `#hueCards`, labelled "Philips Hue · test", refresh 15 s, a slider being dragged survives a re-render); demo starts paired (`tas_demo_hue`). Next: rooms/scenes/sensors, schedules on the Bridge, Hue in Tiles/Scenes, `tas_hue` in the house store.

## PC version (since 1 December 2026)

- `pc/scan-control.py` (one file, Python standard library only, GPL-3.0 header with Lubèrth's name + "Written together with Claude"). `VERSION` at the top (now 1.10; 1.10 = `put:` prefix for HTTP PUT (Hue); 1.9 = `AUTH` saved in `~/.scan-control/auth.json` (0600), loaded at start; 1.7 = Shelly device passwords via `/api/auth` + `auth_header`; 1.8 = login sent straight away, `CHAL`). Since 1.6: `/manifest.json`, `/icon-{180,192,512}.png` (drawn by `icon_png`, no files), `/sw.js`, served without the PIN; Android Chrome installs only over https or with the `chrome://flags` insecure-origins flag. No `tailscale serve`: it would arrive as 127.0.0.1 and skip the PIN.
- Serves the app's index.html (downloaded from GitHub raw main at start, cached in `~/.scan-control/`; `--local DIR` for testing) at http://127.0.0.1:8800 with an injected `pc-bridge.js` (inside the .py) that implements `window.Tasmota`: get/post/scan/scanRange via `/api/*`, wifiInfo, tailscaleInfo/tailscale (via the `tailscale` CLI), location (browser geolocation), keepScreenOn (Wake Lock).
- Security: only 127.0.0.1, a random token header (X-PC-Token), Host check, http only to private/Tailscale addresses.
- Opens Chrome/Chromium/Edge with `--app=`. Linux needs `sudo tailscale up --accept-routes`, and once `sudo tailscale set --operator=$USER` for the on/off switch.
- `.github/workflows/pc.yml` builds `ScanControl.exe` (PyInstaller, windows-latest) and uploads it + the .py to the release tag **`pc`** (pre-release, never "latest": the app's update check must keep pointing to the APK).
- Tested by Lubèrth on Linux Mint 21.2 with his real switches. Windows and Mac: not tested yet (testers wanted on the website).
- Website: nerd item `#pc-version` at the end of the chart section (Linux screenshot slide `.pcv-shots`, testers line), red heartbeat "💻 PC version" and "🎬 PC version video" in all three menus (and "30 euro thermostat" in amber with a heartbeat, class `.kitnew`; "🍓 Pi house server + Tailscale" with a pink sparkle (no ✨ emoji), class `.pinew`), floating "💻 PC version" button left of Download on PC (Windows ? red · Linux ✓ green · Mac ? red).
- **House server** (`--lan`, since 1.4): binds 0.0.0.0; other devices get a PIN page (salted hash in `~/.scan-control/lan.json`, 5 wrong = 1 min wait), then a `sc_lan` cookie (1 year). This PC (127.0.0.1) needs no PIN. Shared setup: `/api/store` ↔ `~/.scan-control/shared-setup.json`; the bridge syncs only these localStorage keys: `tas_devs`, `tas_devs_ordered`, `tas_groups`, `tas_my_icons`, `tas_pw`, `tas_scenes`, `tas_kwh_price`, `tas_range`, `tas_name`, `tas_ip`, `tas_show_off`, `tas_thlock`, `hv_devs_*` (not `hv_devs_open`). QR code (since 1.5): a small built-in encoder (`qr_matrix`, byte mode, level M, versions 1–10, verified with OpenCV); printed in the terminal (black on white ANSI) and shown on this PC behind a `📱 Open on phone` button (`/qr.svg?i=`, `/api/lan`, local only).
- Download count: GitHub resets an asset's count when `pc.yml` replaces it, so `pc.yml` keeps a running total in the release notes (`Earlier downloads: N`); the website (`#pcCount`) shows that total + the current counts (hidden while 0).
- `.github/workflows/pc-test.yml` + `pc/test_pc.py`: automatic test on Windows (.py and .exe), macOS and Linux runners, 16 checks incl. the house server (all passed 2 Dec 2026). Humans must still test with real switches.
- Test locally: fake devices on 127.0.0.2/.3 port 80 and scan range `127.0.0.1-5`; a second "device" = Playwright on the container's own IP.

## House server on the phone (since 27.58; tested on an iPad 5th gen, 6 Dec 2026)

- ☰ → "House server on this phone" (`openSheet('house')`, hidden in the PC version): toggle + PIN (4–8 digits, salted SHA-256 in prefs `house`) + the addresses (`http://<wifi ip>:8800`, Tailscale 100.x).
- `HouseServer.java`: plain `ServerSocket` on port 8800, the same endpoints as the PC version (`/api/get|post|scan|auth|store|wifi|ts`, `/login`, PIN cookie `sc_lan`, `X-PC-Token`). Switch traffic goes through the app's own `Bridge` (`HouseServer.api`, ids `hs:N` in `callback`). http only to private/Tailscale addresses (`allowed`).
- `HouseService.java`: foreground service (type `specialUse`), notification "House server on", wake + Wi-Fi lock; started again at app start when it was on.
- `assets/house/` (bridge, PIN page, manifest, sw.js) is **copied from `pc/scan-control.py` by `python3 tools/make_house.py`**: run it after changing those parts of the PC version.
- The phone's own app shares its setup with the house store (`HS_SHARE` keys, `Tasmota.houseStoreGet/Set`), like the PC bridge.

## Lubèrth's own setup

- Google Sheet "Shelly thermostat log" with Living room (`…043f98`) and Garage (`…1ae708`) rows; the Garage was called "Thermostaat" before.
- He works on the website a lot from his phone; screenshots come as `NN.jpg` or `Screenshot_…`.
- Facebook: https://m.facebook.com/luberth.dijkman/ · YouTube videos are uploaded by him (Claude writes title + description).
- His Claude usage runs out before the end of the week: keep answers short, and suggest a new chat for a new topic.

## Hardware Lubèrth uses

- Shelly 1 Gen3 + Shelly Plus Add-on + DS18B20 (the "30 euro thermostat"); a wood stove often makes the readings odd.
- Two thermostats: "Living room" and "Garage".
- New Shellys can come with old firmware (1.4): update to 2.x first.
