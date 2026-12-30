# To do (ideas for later)

Ideas we talked about and want to build later. Nothing here is in the app yet.

## Maybe (ideas, not decided)

- [ ] **Small "?" on each app screen** (Lubèrth, 29 Dec 2026: "make a maybe todo"): opens the right topic of the [How it works](https://ldijkman.github.io/Tasmota-android-test/manual.html) page, for example Rules → `manual.html#rules`. Needs an app release. First as a test version, only after his yes.

- [ ] **eWeLink login in the app, for everybody** (Lubèrth, 29 Dec 2026: "put it on todo"): people with a Sonoff on its original firmware log in on eWeLink's own page and need no PC program any more.
  - Needs a small helper on the internet (for example a free Cloudflare Worker) that keeps our App Secret. Not in the app, also not encrypted (the app would need the key too), and not as a GitHub secret (only the build robot can use those).
  - The helper makes the signed login link and swaps the code for a login pass. It stores nothing and never sees a password. The app gets the Sonoff keys straight from eWeLink.
  - Lubèrth: Cloudflare account, new Worker, paste the code, type App ID + App Secret there as secrets (never in chat), give Claude the Worker address.
  - Claude: write the Worker, then the login in the app as a test version on a branch. The page `site/ewelink.html` (redirect URL) is there already.
  - First thing to learn: does our free account give the device keys (`devicekey`)? If not, stop.
  - App ID valid until 29 Dec 2027. Until then: `site/sonoff-key.py` once on a PC, or Tasmota.

## 👉 Next for Rules + ESPHome — brainstorm 30 Dec 2026 (Lubèrth: "ok todo")

"What can Homey / Home Assistant do that we can't?" Build order (suggested, ask before each step):

- [ ] **1. Messages**: Then = "send me a message" (washing machine done, freezer too warm, device gone). First: a mockup. To decide: how it gets to the phone without a cloud (the Android app asks the house server, also in the background? away from home through Tailscale). Not on iPhone / iPad without extra work.
- [ ] **2. Holiday mode**: lamps go on and off as if somebody is home, run by the house server.
- [ ] **3. Motion sensors (Hue + IKEA) as "When" in Rules.** **IKEA only for now: the Hue sensor is too expensive for him (30 Dec 2026, 20:14). Don't build Hue motion without a tester.** **Waiting for the IKEA sensor: Lubèrth orders it first** (advice: one of each: Hue indoor motion sensor; IKEA MYGGSPRAY (Matter, add with the IKEA app, no batteries in the box) or the older VALLHORN; maybe a door / window sensor too).
  - He adds them in the Hue / IKEA app, then sends the text of ☰ › Philips Hue › Show Bridge data and the hub data of ☰ › IKEA. Learn the real fields from that.
  - Must react at once: `rules_watch` / `Rules.java` read only every 30 s. IKEA: the hub's event stream (already used for the buttons, but by the app / this PC's page: the house server itself must listen). Hue: event stream of the Bridge (API v2, https), not used by us yet.
  - Needs: "motion" and "no motion for N minutes", Only if = dark, off again after N minutes.
  - He also has a Tapo T100 motion sensor, but no Tapo hub (H100 / H200); hubs are not in our app.
- [ ] **4. ESPHome, small (test)**: lamps + plugs on/off + brightness. Dropped on 19 Dec because schedules need reflashing; now schedules can run on the house server.
  - Only devices with `web_server:` in their YAML (say so in the app). REST: GET `/light/<name>`, POST `/light/<name>/turn_on?brightness=0-255`, `/turn_off`, `/toggle`, the same for `/switch/`. The names changed in the 2026 versions (`light/Name` instead of `light-object_id`): support both. Possible login (user + password).
  - Not the native API (port 6053, often encrypted): too much work for now.
  - Test on a spare Wemos D1 mini.
- **Left out on purpose:** voice, own Zigbee / Z-Wave / Matter radio, TV, music, blinds, locks, vacuum cleaners, solar. We stay small, free, no cloud, no account.

## ⚡ Rules (When / Then) + scenes that run by themselves — plan 29 Dec 2026
- Lubèrth's idea after "what could Home Assistant do that is useful for us". Mockup (8 screens, dark + amber, private to his Claude account): https://claude.ai/artifact/6a2k7PjdaWYSxy7LnaZfxy. **DONE in app 29.57 + PC 1.38 (29 Dec 2026)**, except step 4.
- **New screen "Rules" after Scenes** (his choice): List → Tiles → Scenes → Rules → Heating (`SW_VIEWS`, `swPages`, a `.fnav-b` button). Suggested: show the button only with a rule or a house server, else only in ☰.
- A rule = When (sensor, watts, time, sun, switch, coming home, device gone) + Only if (optional) + Then (scene first, or one device) + Only between (hours).
- **Labels (his choice):** 🏠 House server (must be on) / 📟 In the device (always works).
- **Red bar (his choice)** "Rules are paused: house server is off" + Turn on. No PIN set yet = open the House server screen; another phone or PC can't start it: say where to do it.
- **Scenes:** scene editor gets "Run by itself" (new rule with that scene filled in); ⚡ on the scene tile + next time; deleting a scene warns "N rules use this scene".
- **Build order:**
  1. ✅ DONE, PC 1.37 (`scene_run`) and phone 29.57 (`Scenes.java`). The house server learns to run a scene itself, all brands, with brightness / white / colour (now only the page's `runScene` can): Java (`HouseService`) and Python (`pc/scan-control.py`). Pays off twice: IKEA buttons could run scenes without the app open.
  2. ✅ DONE. Rules with time + sun → scene (like `WizSched`, `wiz_loop`).
  3. ✅ DONE. Sensor + watts (the House log already reads them once a minute, so a rule can be up to a minute late).
  4. Later: 📟 rules in Tasmota / Shelly / Hue Bridge / IKEA hub, coming home, messages, holiday mode.
- **Watch out:** a rule fires again only after the value went back past the limit (no flapping); two house servers = pick one that runs the rules; never for heating or frost protection (the thermostat stays in the device).
- Test: live demo first, on a branch, then his P115 (watts) → a lamp. Release only after his yes. `pc/**` on any branch publishes the PC release: keep that part local until the yes.

## 🌡️ Smarter on/off thermostat (TPI/PID) — idea 28 Dec 2026
- Our thermostat now is plain on-below / off-above (hysteresis). Make it **modulate the relay in time** instead: shorter on-pulses as it nears the target, like Nest/Tado do on a dumb relay (TPI = time-proportional-and-integral, or a simple PID duty cycle).
- Result: less overshoot, the boiler cycles less. Works on the **existing Shelly / Tasmota relay — no OpenTherm board, no custom build**. 🟢
- Where it lives: Tasmota rules on the device, or the house server pulsing the relay (like WiZ schedules). Decide which.
- Settable: cycle length (e.g. 10/15 min), min on-time, how aggressive. Keep plain on/off as the default.
- Not OpenTherm (that's its own nerd item): this is the no-hardware step before it.
- Build on a branch; Lubèrth tests on a real Shelly before any release.

## 📤 Export setup to a file or QR — idea 28 Dec 2026
- One step to move everything to a new phone: all `tas_*` / `hv_*` setup (devices, groups, scenes, links, icons, colours, passwords?) out to a file (or a QR / a few QR codes for small setups), and import it on the new phone.
- There is already a backup into app prefs (28.44) and the house store shares setup; this is a user-visible export/import so a new phone is set up in one go.
- Think about secrets: device passwords, Hue/IKEA tokens, Tapo/eWeLink/Tuya keys — warn, or leave them out and re-enter, or protect the file.
- 🟢 Uses data the app already has.

## 💡 After a power cut: on / off / as before (Hue + IKEA lamps) — idea 15 Dec 2026
- 🎬 **BILRESA + scenes, next steps** (15 Dec 2026; 28.67 has "Via this app" scenes, which only work while the app / PC version runs):
  - **Scene on the hub:** "Copy scene to the hub button" = turn one of our Scenes into a hub scene (button trigger), so it works with the phone off. Only the IKEA lamps/plugs of the scene can go on the hub (the hub can't switch Tasmota, Shelly or Hue).
  - **Smart mix:** the IKEA part of the scene on the hub (always works), the Tasmota/Shelly/Hue part via the app while it runs; one press = the whole scene.
- Smart bulbs come back on at full brightness after a 230 V power cut (Lubèrth saw it on all lamps). Normal, but settable.
- Edit of a Hue / IKEA lamp: choice "After a power cut: On (full) / Off / As before".
- Hue (v1 API): PUT `/api/<key>/lights/<id>/config` `{"startup":{"mode":"safety|powerfail|custom"}}` (safety = full warm white, powerfail = last state); read it from `config.startup`. Older bulbs may not have it.
- IKEA DIRIGERA: PATCH device attribute `startupOnOff`: `startOn` / `startOff` / `startPrevious` (public GRILLPLATS hub data shows `"startupOnOff": "startPrevious"` on the outlet; check Lubèrth's own in ☰ › IKEA › hub data).
- Tasmota has this already (`PowerOnState`); maybe show it in Edit too. Shelly: `initial_state` (on / off / restore_last).
- Test on Lubèrth's real Hue Bridge, KAJPLATS and the Innr RB 279 T-2.

## Done in 26.7
- Thermostat 0.1 °C steps, hold − / + to repeat, send after 1.5 s, wheel picker (Heating screen and Edit), border around the Edit thermostat part.

## 🔒 Home Wi-Fi check (safety, from Wolf's "mobile device" point) — DONE in 27.81 (Android; PC version still open)
- Only talk to saved switches (app and widgets) on the **home Wi-Fi** (name + router BSSID, more than one allowed) or when **Tailscale** is on.
- Foreign Wi-Fi or mobile data without Tailscale: send nothing (no passwords leave the phone), banner "Not on your home Wi-Fi: switches paused", widgets show "away".
- Current Wi-Fi becomes "home" after the first scan; button "This is home too"; on/off in Edit (on by default).
- Same addresses as home (e.g. both 192.168.1.x) with Tailscale on: first ask the device's MAC without the password, only continue if it is our switch.
- After building: change "Planned" to fixed in `safety.md`.

## Heating screen: real fire
- Replace the 🔥 emoji with a more real fire. Two options:
  - a live **particle fire** (glowing particles that rise and cool down, drawn in the app, almost no extra size), or
  - a short loop made from **your own wood-stove video** (about 10 s, close up, phone steady, in the dark).
- Only animates while it is really heating; respects "reduce motion".


## Thermostat: sensor log to Google Forms / Sheets (optional, off by default)
- Idea from Lubèrth (did this before with an Arduino): the thermostat script sends every 5–10 min
  an HTTPS request to a Google Form; each send becomes a row in a Google Sheet -> make a graph there.
- Script: `Shelly.call("HTTP.GET", {url: FORM + "?entry.111=" + temp + "&entry.222=" + target + "&entry.333=" + heating, timeout: 15})`
  (`FORM` = `https://docs.google.com/forms/d/e/<form id>/formResponse`; field numbers from the form's "pre-filled link").
- App: in Edit (thermostat part) a field for the form link + the entry numbers, stored in KVS (e.g. `th_glog`);
  the script only sends when it is filled in. Short how-to (make form, find entry numbers, Insert → Chart).
- Notes: uses the user's own Google account (the only cloud part, so optional); no internet = only that line is lost,
  the thermostat keeps working; not more often than every 5 min. Alternative: a small Google Apps Script web app.
- Fully local alternative: keep the last 24 h in the Shelly and draw the graph in the app (see "history graph").
- Template: Lubèrth makes the form once; the app's **Make my copy** button opens its `/copy` link, so every user
  gets his own copy in his own Google account. Each Shelly logs to its own copy: nobody sees other people's data.
  (Copying on a phone may need "Desktop site" in Chrome: check and put it in the how-to.)
- Charts:
  1. In Google Sheets itself: Insert → Chart (room temperature and target over time). No app work needed.
  2. In the app, on the Heating screen: read the history from the user's Sheet and draw a chart:
     day / week / month, room temperature line, target line, orange bands while the boiler was heating
     (e.g. you see the boiler resting on wood-stove evenings).
     The Sheet must be readable: "Publish to web → CSV" gives a secret link; the app explains that anyone
     with that link can read the temperatures. (Alternative: a small Apps Script that returns JSON with a key.)
- Easy setup (about 2 minutes, most Android users have a Google account):
  1. One ready-made template form (fields: temperature, target, heating). In the app a button **Make my copy**
     opens the form's `/copy` link: one tap and the user has the form in his own Google account.
  2. In the form: Send → copy link, paste that link in the app.
  3. The app reads the form page itself and finds the `entry.` numbers automatically (nobody needs to know them).
     Fallback: if Google changes its page and this fails, the app asks for the numbers by hand.
  4. The user links the Sheet once (Responses → Link to Sheets) and makes the chart (Insert → Chart),
     with a short how-to and a small picture in the app.

## Thermostat warning: also when the app is closed
- 27.8 beeps only while the app is open (option A).
- B: Android background notification: a small foreground service polls each thermostat's /state every few minutes
  and shows a notification with sound when `alarm` is set (needs notification permission, uses some battery).
- C: the Shelly script itself sends a push (ntfy.sh, Pushover or Telegram) when the alarm starts; works with the phone off,
  but needs internet and a topic/token set in Edit (KVS e.g. `th_push`).

## History: download only the period on screen
DONE in the app (not yet released): the last range is remembered and only that period is loaded (gviz link: Google sends only those rows; published CSV: app keeps only the period). ◀ past the start, zooming out or a bigger range loads everything once. (when the Sheet gets big)
- Now the app and the website download the whole CSV every time: about 80 KB a week, 350 KB a month, 4 MB a year (144 rows a day).
- Google can filter the Sheet itself (Sheet shared "Anyone with the link", gviz):
  `https://docs.google.com/spreadsheets/d/<id>/gviz/tq?tqx=out:csv&gid=<gid>&tq=select * where A >= datetime '2026-10-30 00:00:00'`
  (column A = Timestamp; URL-encode the query).
- App: fetch only the window on screen (6 h / 24 h / 7 days / 30 days), ◀ fetches the previous period. The app's native GET has no
  Google login cookies, so no login redirect (the website ran into that in a logged-in browser).
- Website: keep the full published CSV for now (only my own Sheet), or start a new Sheet each year.
- Test first: Lubèrth's test link for the rows since 29 Nov 06:00 (his copy 1q9Gce…, gid 412549564).
- Optional extra: a "last 24 hours" ring buffer in the Shelly's script RAM (~25 KB, lost on restart) for History without Google.

## Other ideas from earlier
- Thermostat: Boost (warm for an hour) and Away (one low temperature until you are back).
- Temperature history graph (hourly min/max kept by the script, longer history on the phone or wall panel).
- Wall panel mode for an old tablet.
- Text, link and hashtags when sharing a video from the website.

## History: two Shellys in one Sheet (seen 29 November 2026)
DONE (app, not yet released): no fallback to all rows; chips "Rows in the Sheet from:" to add an old name (remembered per Shelly); log script reads the name on every send and the app updates older log scripts (LOG_VER 2, KVS th_glogv). Website chart filter done (Living room / Living). Since 27.18 the device column is "name mac6" and the app matches on the MAC. Garage time drift: the Shelly (firmware 1.4.0) rebooted every 10 min, probably on Google's big reply; update firmware.
- When no rows match this Shelly's name/id, the app now shows ALL rows (another Shelly's data). Show "No data yet for this Shelly" instead (hvChart: `if (mine.length) HV.rows = mine`).
- Renaming a Shelly (Thermostaat → Garage) leaves the old rows under the old name. Option: remember earlier names per Shelly (local), or match by id as well.
- Website live chart: filter on the LivingRoom device ("Living room"), so a second Shelly in the same Sheet does not mix in.
- Garage Shelly logged at :41:15, :51:21, :01:28 (drifting, not round times): probably no SNTP time yet on the new Shelly. Check; maybe the log script should wait for valid time before planning round times.
- Log script reads the device name once at start (`let NAME = ...`). After renaming a Shelly, rows keep the old name until the script restarts, and the app chart shows all Shellys (Living chart got the Garage zigzag). Read the name on every send; and/or send the id in an extra column.

## Chart setup: use the Share link instead of Publish to web — DONE in 27.30 (guide, app text, video)
- App users only need the Sheet's Share link ("Anyone with the link → Viewer", copied on the Form Responses 1 tab): easier, and the app loads only the chosen period. Publish to web is only needed for a chart on a website (browser CORS).
- Plan: guide step 3 → Share way (Publish to web folded as "only for a chart on your own website"); paste-box message; app setup text step 3 (release); note under the video; later new screenshots (Share button, General access, Anyone with the link + Viewer, Copy link) and remake step 3 of the video.

## Spare columns x1–x10 in the Google Sheet — DONE in 27.31 as ⚡ Power lines (watts of other switches). Still open: other sources (outside weather, other sensors).
- Add 10 (or more) numeric spare questions `x1` … `x10` to the **template** Form, so every new copy has the same entry numbers.
- Log script: sends the value assigned to each x-column (empty when unused).
- App (History settings): assign a sensor to each x-column and give it a name ("x1 = outside", "x2 = boiler supply"), stored in KVS on the Shelly; the chart shows those names.
- Old copies without x-columns keep working (no x-lines). Why not one free-text "extra" column: numeric columns chart and filter (gviz) per column.

## Maybe: https on the house server (phone) — idea 6 Dec 2026, Lubèrth advises against it
- Optional switch "https (self-signed)" on the House server screen, **off by default**.
- Certificate made by Android's own KeyStore (`KeyPairGenerator` EC secp256r1 in `AndroidKeyStore`, `setCertificateSubject`, 10 years), `SSLContext` + `KeyManagerFactory` → `SSLServerSocket` on the same port 8800; fall back to http if TLS fails; cookie gets `; Secure`; addresses/QR become `https://`; show the SHA-256 fingerprint.
- Every browser warns once (self-signed); Chrome still won't install it as an app. A trusted cert needs a domain + Let's Encrypt + router port forward.
- Not for the internet: at home and over Tailscale the traffic is already private/encrypted. About 1 hour of work + testing on a real phone. A first version was written and thrown away (6 Dec 2026).


- 💡 Philips Hue (wish, 7 Dec 2026): find the Hue Bridge on the network, press its button once for a key, then list lamps (`/api/<key>/lights`: count, names, models, on/off, brightness, colour, reachable), sensors and rooms; switch, dim and colour locally, no cloud.

- 💡 IKEA (future wish, 8 Dec 2026): DIRIGERA hub (Zigbee TRÅDFRI + new Matter-over-Thread KAJPLATS bulbs since Nov 2025). No official API: unofficial local https API on port 8443 with a pairing button (community libs, e.g. dirigera python, DirigeraClient Java), or via Matter. Lubèrth ordered DIRIGERA + KAJPLATS bulbs + a wall socket (10 Dec 2026): build it now, like Hue.
  - **Projects to copy from (12 Dec 2026, all unofficial, reverse-engineered; firmware updates may break them):**
    - Python [Leggin/dirigera](https://github.com/Leggin/dirigera) (`pip install dirigera`): the easiest code to read, most others build on it.
    - TypeScript [lpgera/dirigera](https://github.com/lpgera/dirigera) (`npx dirigera authenticate` gets a token).
    - Java dvdgeisler/DirigeraClient (dump tool in its releases), Rust crate `dirigera` (token tool).
    - Home Assistant nrbrt/dirigera_platform (HACS; fork of the abandoned sanjoyg one), Homey favoretti/net.favoretti.ikea.dirigera, Node-RED node-red-contrib-dirigera.
    - Docs: [wjtje/DIRIGERA](https://github.com/wjtje/DIRIGERA) (hub info, how to get a token).
  - **API notes:**
    - Base `https://<hub-ip>:8443/v1/`, self-signed cert: pin it at pairing, trust only that hub.
    - Pairing: OAuth with PKCE (`/v1/oauth/authorize` with a code_challenge, press the button under the hub, then `/v1/oauth/token`) → Bearer token. Like the Hue link button.
    - `GET /v1/devices` = all bulbs/plugs. `PATCH /v1/devices/<id>` with `[{"attributes":{"isOn":true}}]` (also lightLevel, colour). Websocket `wss://<hub-ip>:8443/v1` pushes changes.
    - Matter doesn't help: the app can't speak Matter, use the hub API. Start IKEA in a new chat.
  - **DONE in 28.23 (needs a test on the real hub):** (a) IKEA schedules on the hub (plan below), (b) auto-off, linked cards (`linkFollow`/`linkBoxAdd` for key `ikea:<id>`), IKEA in Tiles and Scenes. Small: header text "· 1 lamp and plug" → "· 1 device" / "· N devices" in `ikeaRender`.
  - **Schedules:** the hub runs them itself (also with the phone off) as scenes with a trigger: time of day + days, or sunrise/sunset with offset (`/v1/scenes`, see Leggin/dirigera). Plan: same Schedules screen as Tasmota/Shelly/Hue, one hidden scene per slot (named like Hue `SC <lamp> t<n>`). Test on the real hub: negative offsets, max number of scenes.

- 📱 iPhone drag fix: DONE in 27.80 (8 Dec 2026), tested OK on Apple.

- 🍓 Pi SD image (wish, 11 Dec 2026, Lubèrth chose it): GitHub Actions workflow downloads Raspberry Pi OS Lite (arm64), loop-mounts it (sudo on ubuntu runner), adds pc/scan-control.py + systemd service `scan-control` (`--lan --no-open`, enabled), hostname `scancontrol`, compresses to .img.xz (~450 MB) and uploads it to a release tag `pi` (pre-release, never latest). Wi-Fi/user via Raspberry Pi Imager's OS customisation. House server PIN: set on first visit (`http://scancontrol.local:8800`). Website: nerd item #raspberry-pi gets the download + steps. Lubèrth tests it on a real Pi.

## 💡 Schedules: more than on/off (15 Dec 2026, after 28.69)
- 28.69 done: IKEA bulbs, brightness per On time (hub scene `lightLevel`), tested OK by Lubèrth.
- **White or colour per On time (IKEA):** pick the same 3 whites + 8 colours as the button actions (`IKEA_BCH`, `ikeaBtnAttrs`), e.g. a warm 20 % at sunset. Store in the scene action (`colorTemperature` or `colorHue`/`colorSaturation`), read back in `ikeaMine`, extra field in the Timer JSON (like `Bri`).
- **Philips Hue lamps:** brightness (and later white/colour) per On time. The Bridge schedule/rule body can carry `bri` (1–254), `ct`, `hue`/`sat` next to `on:true` (`hueBody`, `hueSched`).

## Coming home / leaving (idea, 19 Dec 2026, "maybe later")
- House server checks every 30 s if Lubèrth's phone is home: MAC in `ip neigh` (same network) or ping of a fixed IP (DHCP reservation) on each home network: his phone can be on Ziggo (192.168.178.x, where the Pi is) or bangert (10.10.100.x). Arrive = seen again; gone = 10 min not seen (phones sleep).
- Actions: arrive after sunset → porch light (+ auto-off), arrive → scene, everyone gone → all off / heating eco, 2 days gone → holiday mode.
- Alternative: the Android app tells the house server when it joins a home Wi-Fi (less reliable: background limits).
- Other brainstorm ideas from that day: washing machine done (watts drop), House log alarms (freezer, frost, Flood), holiday mode, TV/wall dashboard for the Pi, scenes on a schedule, Shelly BLU sensors via a Gen3 Shelly, energy cost per day/month, backup in one file. ESPHome dropped (schedules need reflashing).

- ✅ DONE 19 Dec (images 208e3e6-sc2, tools/cam on branch cam-fw-build; not yet tried on the real board): **Camera flash page: Improv Wi-Fi** (19 Dec 2026, Lubèrth: "add it later"): add an Improv serial listener to our esp32cam-rtsp build (cam-fw.yml patch step) that writes SSID/password into the IotWebConf wifi parameters, `saveConfig()`, restart; then ESP Web Tools shows "Configure Wi-Fi" after Install. Now: phone → open AP `ESP32CAM-RTSP-<mac>` → http://192.168.4.1. Also fix the AP name on cam-flash.html (it has the MAC at the end), and say the AP password must be at least 8 characters (else it never joins the home Wi-Fi; Lubèrth 19 Dec); Change settings = user admin + that password. Camera works: OV2640 found, on Wi-Fi at 10.10.100.141.
