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

## Handover (10 Dec 2026)

- **Why free? terminal (13 Dec 2026):** `#why` on `site/index.html` and `site/nerd.html` has the same Linux Mint terminal look (CSS block right before `<dialog id="why"`, title `~/why-free`, shorter title under 480 px, `.gdc-x` = blue round ×, h3/h4 green with `## `, prompt `cat why-free.txt` at the top, last prompt line `.tp.end` closes). `chart-setup.html` and the demo's `demoWhy()` are not changed yet.
- **Dust close (13 Dec 2026, Lubèrth's idea):** `tmDust(el)` (in the terminal menus script, so the demo gets it too) draws the terminal's rect as 4–6 px squares (title/menu/body colours + random text colours) on a fixed canvas that fall with gravity (G .16 px/frame², small up-kick, sideways sway), start left→right + bottom first, fade (~1.5 s; off with reduced motion). `tmHide(el)` = dust + display none for `#aiOut`; `#why`/`#chg`/`#wchg` get a wrapped `close()`.
- **Swedish website (13 Dec 2026):** `tools/make_sv.py` (built from make_de.py's pair list, 514 pairs + banner "🇸🇪 IKEA kommer från Sverige! 🇸🇪"), page `site/sv/index.html`, flag 🇸🇪 after 🇧🇬 in the `.lang` row, hreflang + sitemap. Add new pairs to make_sv.py too (9 tools now).
- **Website changes terminal (13 Dec 2026):** `#wchg` the same way (CSS copy `#why`→`#wchg`, title `~/website-changes`, prompt `cat website-changes.txt`); the why script also does `go('wchg')`. Note: the CSS block right before `<dialog id="why"` is now the `#chg` copy; find the why block by its comment `Why free? as a Linux Mint terminal`. Website changes list: start a new `<h4>date</h4><ul>` each day.
- **App changes terminal (13 Dec 2026, index + nerd):** `#chg` = same terminal as `#why`: a CSS copy of the why block (`#why`→`#chg`, `.why-sc`→`.chg-body`, title `~/app-changes`) right after it, same header (– □ ×, `.tmb` menus), prompt lines `cat app-changes.txt` / `./news` inside `.chg-body` (so nerd's fetched copy keeps them). The why script runs for both (`go('why')`, `go('chg')` after DOMContentLoaded, `dataset.tw`); `keep()` pins the position before folding (a modal dialog with inset 0 re-centres when it shrinks, and the click then fell outside and closed it). `tmAct`/Enter also know `#chg`.
- **Demo Info + Why (13 Dec 2026):** demo Info panel = tips + 4 picture cards (`.dc`, images `../img/…`); `demoWhy()` fetches `../`, injects the website’s `#why` CSS block (found by its comment “Why free? as a Linux Mint terminal”, since the chg/wchg copies sit between it and the dialog) + dialog + the two terminal scripts (old dialog = `demoWhyOld` fallback). Last two terminal menus open to the left (`:nth-last-child(-n+2) .tmd`).
- **Terminal Enter (13 Dec 2026):** keydown Enter (capture) with the mouse over `#aiOut`/`#why` (`tmXY` + elementFromPoint) clicks the last-line link (`.tl a` / `.tp.end a`); not when focus is in an input or on a link.
- **Terminal – □ (13 Dec 2026):** real buttons `.twb.twm` (fold) and `.twb.twx` (`tmAct('max')`) in `#aiOut` and `#why`; the old `::before` "– □" on the close button is off (`content:none`).
- **Terminal menus (13 Dec 2026, index + nerd):** every `.tmf` top item has a `.tmd` dropdown (`tmOpen`, `tmAct(a, el)`: copy, sel, zin/zout/z0 = `zoom` on `.why-sc`/`#apkJoke`, max, retro (class `retro` green on black), why, chg, wchg, news, find = `#srchBtn`); mouse (hover:hover + pointer:fine) opens on hover.
- **Why free? terminal like the note (13 Dec 2026, index + nerd):** same `.tmb` File menu, last line `./news` (calls `showNews()` = shows `#aiOut` again; note closes now hide with display none, not remove) + `.tcb` cursor closes; script after `</dialog>`: title tap = fold (`#why.fold` height 30px: modal dialog has inset 0, so height auto would stretch), hold-drag moves (`pin`), edges/corners resize (`rs`), backdrop close only outside the rect.
- **Terminal note menu bar (13 Dec 2026):** real `.tmb` div (was `::after` text); `.tmf` File opens `.tmd` (APK, Windows 64-bit, Win7 32-bit, .py, PC help, all versions); a document click closes it.
- **Terminal note resize + last line (13 Dec 2026):** last line `.tp.tl` = prompt + link `cat why-free.txt` (opens `#why`) + `.tcb` cursor (closes). Edges/corners resize (`edge()`, 9 px mouse / 16 px touch, not when folded; class `rs` = inner span scrolls). Translation pair key now `'🎬 Watch the video</a><br><span class="tp tl">'`.
- **Website top note (13 Dec 2026):** `#aiOut` gets class `term` (script after it) = Linux Mint terminal look (CSS block right before `<div id="aiOut"`: title bar via `::before` (lubèrth@scan-control), File/Edit/View/Search/Terminal/Help menu bar via `::after`, close × = blue circle with – □ drawn by its `::before`, monospace, `.tp` prompt lines, blinking `.tc` cursor, z-index 72 above `#pgZoom` 69). The last prompt line closes the note (onclick). Tap the title bar (y ≤ 28 px, also – □) toggles class `fold` (only the title bar). Hold + drag the title bar moves the note (pointer events, sets left/top, transform none; touchstart preventDefault in the bar). Lines: Hue, Network scan, PC Win7, IKEA, swipe (video link `#video-shelly-tasmota-new-13-december`). Translation pair `'🎬 Watch the video</a><br><span class="tp" role="button"'` in the 8 tools.
- **App 28.38** (versionCode 395, 13 Dec 2026): pull to refresh (IIFE before `</body>`): `#ptr` circle, touchstart only when the main page / open Tiles-Scenes-Heating view is at scrollTop 0 (ignores inputs, sliders, `.brow`, `.grip`, `.strip`, dialogs, menus, `dragging`), locks vertical-down after 8 px, pull = dy×0.5 (max 120), ready at 70; release runs `refreshAllDevs` + `hueLoad(true)` + `ikeaLoad(true)` (9 s cap), re-renders, toast "✓ Updated". Lubèrth can delete `pending-28.38`.
- **App 28.37** (versionCode 394, 13 Dec 2026): the one main `footer.foot` moves into the open `tileView`/`scenesView`/`thermoView` (MutationObserver on `hidden`, script before `</body>`) and back to `main`; CSS `.schedview > .foot`. Lubèrth can delete `pending-28.37`.
- **App 28.36** (versionCode 393, 13 Dec 2026): `calm(e)` in the swipe IIFE: after a finger swipe the view keeps inline `animation:none` (removing `.sw-drag` restarted `.schedview` svIn = the bounce); a MutationObserver clears it when the view is hidden, so button opens still animate. Lubèrth can delete `pending-28.36`.
- **App 28.35** (versionCode 392, 13 Dec 2026): swipe wraps (`(i + dir + P.length) % P.length` in touchmove and `swGo`); touchmove/touchend/touchcancel also registered on the touchstart target (a redrawn tile is detached, its events no longer bubble to document: the swipe got stuck halfway); `move` dedupes by `e.timeStamp`. Lubèrth can delete `pending-28.35`.
- **App 28.34** (versionCode 391, 13 Dec 2026): swipe follows the finger (IIFE after `swGo`): touchstart (same ignores + `swNow`), touchmove locks direction after 12 px (vertical = abort), opens the next view at once (`.sw-drag`: no animation, shadow) and moves current/next with `translate3d`; touchend snaps (> W/3 or flick > .45 px/ms) or slides back, 240 ms, then closes the old view, re-adds `noscroll`, `swDots`; rubber band ×0.25 at the ends; touchcancel = back. Tests: touch at y=650 in the demo (y=450 is the chip row, correctly ignored). Lubèrth can delete `pending-28.34`.
- **Video 13 Dec 2026:** `demo/shelly-tasmota-new-13-december.mp4` (1:37, poster `img/poster-new-13-december.jpg`): swipe between screens, IKEA timers on the hub, auto-off on the lamp screen (exact countdown, note), same auto-off list, sensor updated time + battery. First card in the video list, in `pages.yml`, title translated (8 tools). Scripts `tools/video/film_dec13.py` (demo served on :8766, `swGo` for swipes, arrow overlay) + `render_dec13.py`.
- **App 28.33** (versionCode 390, 13 Dec 2026): swipe navigation (after `closeThermo`): `SW_VIEWS`, `swPages` (Heating only when `#fnTh` visible), `swNow` (null when menu/modal or another `.schedview` is open), `swGo(dir)`, `swDots` (`#swDots`, 1.3 s), touchstart/touchend on document (|dx|>70, >2×|dy|, <700 ms; ignores 28 px edges, `dragging`, `ssArr`, inputs/canvas/.grip/.strip/.td-sl/[data-noswipe], and any sideways-scrollable ancestor); CSS `.sw-l`/`.sw-r` slide-in. Tested with synthetic touches only. Lubèrth can delete `pending-28.33`.
- **App 28.32** (versionCode 389, 13 Dec 2026): `aoSelHtml(min, id='edPulse', after='')`, `aoSelChg(id)`, `aoSelMin(id)`; light sheets `ikeaLtHtml`/`hueLtHtml` have "Auto-off" (`ltAo`, saves at once via `ikeaAutoSet`/`hueAutoSet`) + `AO_NOTE(hub|Bridge)` (only when switched on with this app; not schedules/remote/IKEA-Hue app/Google/Alexa), note also in the Edit screens. Lubèrth can delete `pending-28.32`.
- **App 28.31** (versionCode 388, 13 Dec 2026): IKEA auto-off `ikeaTm[id]` = {sc, end: exact ms, at: hub scene minute}; countdown uses `end`; the 1 s ticker (`.icd`) calls `ikeaSet(id,{isOn:false},true)` at 0:00 if still on; `ikeaAutoClean` uses `at`. Lubèrth can delete `pending-28.31`.
- **App 28.30** (versionCode 387, 13 Dec 2026): `ikeaSeenTxt(d)` under the values on `ikeaSensorCard` (`d.lastSeen`, 24 h HH:MM, date if not today, red > 3 h; class `.hint.ikea-seen`, excluded from the `.h-dn` hide rules). Demo ik-5 has `lastSeen`. Not checked whether the real hub sends lastSeen for TIMMERFLOTTE. Lubèrth can delete `pending-28.30`.
- **App 28.29** (versionCode 386, 13 Dec 2026): `AO_LIST`, `aoSelHtml(min)`, `aoSelChg`, `aoSelMin` (minutes) for `hueEditBase` + `ikeaEditBase` auto-off (same list as Tasmota's `edPulse`, Other… 1–1080 min); CSS `.edpulse select{min-width:0}` + `#editView .edpulse input{width:90px}` (Other… squeezed the select). IKEA/Hue bulbs have no device off-delay: auto-off = hub scene / Bridge timer, only started by our app. Lubèrth can delete `pending-28.29`.
- **App 28.28** (versionCode 385, 12 Dec 2026): SHOW_ITEMS `bat` "Battery (IKEA sensors)" (default on); `ikeaSensorCard` battery in `<span class="bat">` (red under 20 %); CSS `.h-bat .dev .bat`, `.h-dn` hint rule skips hints with `.bat`. Lubèrth can delete `pending-28.28`.
- **App 28.27** (versionCode 384, 12 Dec 2026): ☰ › IKEA › ⏰ Timers on the hub (sheet `ikeatimers`, `ikeaTimersLoad`, `ikeaTrigTxt`, `ikeaActTxt`, `ikeaWhen`, `ikeaTmCopy`; read only; GET /v1/scenes; labels ours "Scan & Control" vs "IKEA app"). DIRIGERA has no web page (only the API on :8443). Demo hub has IKEA-app scenes `Good morning` (07:00 Mon–Fri) and `Movie night` (no timer). Lubèrth can delete `pending-28.27`.
- **PC 1.13** (12 Dec 2026): IKEA DIRIGERA in the PC version. Python `ikea_raw` (`http.client` imported as `httpclient`: the module's own `http()` hides the name; TLS :8443, SHA-256 pin of the hub cert, TOFU at `ikea_pair_start`), `ikea_pair_start/finish`, `ikea_request` (private IPv4, `/v1/` paths only), `ikea_find` (8443 sweep); token + pin in `~/.scan-control/ikea.json` (0600, `ikea_load` at start). Endpoints `/api/ikea`, `/api/ikeapairstart|ikeapairfinish|ikeafind|ikeapaired|ikeaforget`; bridge methods only when `__PC.ikea` (the house server copy doesn't set it). Tested here against a fake self-signed hub (pairing, cards, PATCH, pin mismatch refused); not on the real hub yet. `tools/make_house.py` not run (gated anyway).
- **Matter test (branch `pending-matter`, DROPPED 12 Dec 2026: Lubèrth doesn't want the ~10.5 MB APK; he adds KAJPLATS with the IKEA app, then they show up via the hub API. Branch kept for reference, never merge):** Lubèrth won't use the IKEA app, so the app becomes its own Matter controller for KAJPLATS (Matter over Thread). Step 1 (JS `mtDecode` QR `MT:`/11-21 digit code with Verhoeff, `mtHtml` box in ☰ › IKEA; Java `Tasmota.scanCode` = Google code scanner `play-services-code-scanner` (no CAMERA permission); `Tasmota.ikeaThread` → `Ikea.thread` reads GET /v1/hub/thread, keeps dataset (network key) in `Ikea.DATASET`, JS gets name/channel/PAN only). Step 2 (`Matter.java`, dependency `com.google.matter:matter-android-demo-sdk:1.0` from Maven Central = connectedhomeip CHIP controller, abiFilters arm64-v8a, `tools:overrideLibrary` keeps minSdk 24, Matter needs API 27): BLE scan FFF6 + discriminator, GATT wrapped with `AndroidBleManager.getCallback()`, `pairDevice(gatt, connId, node, pin, NetworkCredentials.forThread(dataset))`, attestation delegate continues (test SDK has no IKEA PAA), nodes in prefs `matter`; `Tasmota.matterAdd/matterCmd/matterInfo/matterForget`, progress `window.__mtStep`. Test buttons On/Off/40%/100%/Red/Warm. APK ~10.5 MB (was 350 KB). Probe workflow `.github/workflows/matter-probe.yml` (javap of the SDK) only on that branch. Not tested on a real bulb yet.
- **App 28.26** (versionCode 383, 12 Dec 2026): `schedSaving`/`schedSavingSet` in `doSaveTimers` (finally clears); `closeSchedView` refuses with a toast while saving (Android back handler still consumes); CSS `#schedView.saving`. Lubèrth's real TIMMERFLOTTE works with 28.25: hub reports 2 devices (temp + humidity, both named "Kamer"); offered to merge same-name sensors into one card. Website IKEA swipe slide `.ikea-strip` (`img/ikea-cards.jpg`, `img/ikea-cards2.jpg`). Lubèrth can delete `pending-28.26`.
- **App 28.25** (versionCode 382, 12 Dec 2026): IKEA sensors (`ikeaIsSensor`: environmentSensor / currentTemperature / currentRH; `ikeaClimate` scales Matter hundredths) as `ikeaSensorCard` in the list (not in `ikeaDevList`, not switched by `groupPower`, no auto-off/links in `ikeaEdit`), icon `thermostat`; sheet `ikeadata` (`ikeaDataLoad`, `ikeaRaw`, `ikeaDataCopy`). Demo sensor `ik-5` TIMMERFLOTTE. Not tested with Lubèrth's real TIMMERFLOTTE yet. Lubèrth can delete `pending-28.25`.
- **IKEA video (12 Dec 2026):** `demo/shelly-tasmota-ikea.mp4` (2:25, poster `img/poster-ikea.jpg`), first card in the video list + card in nerd `#ikea`; in `pages.yml`; title translated (8 tools). Scripts `tools/video/film_ikea.py` (demo starts unpaired: init removes `tas_ikea`; demo-bridge `ikeaTok` follows `tas_ikea.ip`) + `render_ikea.py`. Nerd IKEA tips: hub firmware update out of the box; IKEA app camera permission for QR.
- **App 28.24** (versionCode 381, 12 Dec 2026): IKEA card label `IKEA` (was `IKEA · test`). Lubèrth tested colour on a KAJPLATS E14 CWS bulb: works. Website IKEA section renamed "… hub in our App", motorbike story, screenshot `img/ikea-cards.jpg`, credits; nerd page got the floating download bar + QR. Lubèrth can delete `pending-28.24`.
- **App 28.23** (versionCode 380, 12 Dec 2026): IKEA schedules/auto-off/links/Tiles/Scenes (not tested on the real hub yet). Key `ikea:<device id>` in shared code: `ikeaKey`, `urlFor` → `ikeaCmdUrl` → `ikeasched:` → `ikeaSched` (Timers/TimerN/Timers 0|1/Status 7/Power/Latitude, like Hue). Slot = one hub scene (`POST/PUT/DELETE /v1/scenes`), name `SC t<n> E|M|T|D|A`, type userScene, trigger `time` {days Sun..Sat, time} or `sunriseSunset` {type, offset min}, `disabled` = paused, action `{type:'device', deviceId, attributes:{isOn}}`; `ikeaScenes` cache 4 s, `ikeaMine` matches name + action deviceId. Status 7 = phone clock + sun from hub `attributes.coordinates` (PATCH hub coordinates only when it has none). Auto-off: `tas_ikea_auto` minutes, one-time scene "SC auto-off" (time trigger today's weekday), `tas_ikea_timers` {id:{sc,end}}, `ikeaAutoClean` deletes it 90 s after end (else it repeats weekly), countdown `.icd`. `ikeaEdit` (editView: name PATCH customName, icon/oc in `tas_ikea_meta`, auto-off, link box). `ikeaDevList()` = pseudo devs for Tiles (`renderTiles`), Scenes (`runScene`, `editScene`), Today (`schedDevs`), copy schedules (`hueCopyDevs`); `isOn`/`quickToggle`/`editDev` handle `ikea:` keys. Demo hub has scenes + coordinates. Android widgets don't do IKEA (scene widgets skip them). Lubèrth can delete `pending-28.23`.
- **IKEA tested OK by Lubèrth (12 Dec 2026, 28.22 on the A40, real hub 10.10.100.128):** GRILLPLATS plug (Matter) + KAJPLATS GU10 WS 575lm (white spectrum, no colour) added with the IKEA app, then visible in our app: on/off, brightness, White slider, presets, rename all work. Adding KAJPLATS with the IKEA app was "hell". To do: text "1 lamp and plug" → "1 device"; next steps schedules (hub scenes), auto-off, links, tiles.
- **App 28.22** (versionCode 379, 12 Dec 2026): IKEA ➕ Add lamps and plugs (`ikeaAddHtml`, `ikeaJoin`, `ikeaHub` = device type gateway; PATCH `permittingJoin` true 60 s, poll, false). Zigbee only, untested on real hub; Matter KAJPLATS needs IKEA app (no known API). Lubèrth's real hub 10.10.100.128 paired OK with 28.21. Lubèrth can delete `pending-28.22`.
- **App 28.21** (versionCode 378, 12 Dec 2026) 💡 **IKEA DIRIGERA (test, not tested on the real hub yet)**: Java `Ikea.java` (raw HTTP/1.1 over TLS to :8443 because HttpURLConnection has no PATCH; cert SHA-256 pinned at `pairStart` (TOFU), token + pin in prefs `ikea`, never in JS; only private IPs, paths `/v1/…`, `Home.check`). Bridge: `Tasmota.ikea(ip, method, path, body, id)`, `ikeaPairStart`, `ikeaPairFinish` (polled every 2.5 s, 60 s), `ikeaPaired`, `ikeaForget`, `ikeaFind(prefix)` (port 8443 sweep). JS: `tas_ikea` = {ip}, `ikeaRender` (sheet `ikea`), `ikeaLoad` (GET /devices, lights + outlets, 15 s via `ikeaTick`), `ikeaSet`/`ikeaSend` (one PATCH per attribute kind, 250 ms throttle), `ikeaCard` (`.ikea-dev`, data-ikea, "IKEA · test"), `ikeaIn`/`ikeaDropSave`/`tas_ikea_meta`/`tas_ikea_order` (groups + drag; `hueMerge(cards, hues, iks)`), `groupPower` includes IKEA, light sheet `ikealight` (`ikeaLtHtml`, ct slider in mired, Kelvin to hub, `ikeaK` fixes KAJPLATS mired bounds; name = PATCH customName). Demo hub `10.10.100.60` (`ikeaApi`, `tas_demo_ikea`, pairing "button" after 5 s). Not yet: adding devices, schedules, auto-off, links, tiles, PC/house server. Lubèrth can delete `pending-28.21`.
- **11–12 Dec 2026 (one long chat), latest app 28.20 (versionCode 377, build 507):**
  - 28.12 blue "(same Wi-Fi)" on Share setup / Copy from a phone + video links; 28.13 Bluetooth in Find new devices (`fnBle`, `fnPickBle`, after the Wi-Fi scan); 28.14 `adnFind` never names another device (MAC end `adn.suf` must match).
  - 28.15 ☰ › 🧪 Experimental (`openSheet('exp')`, `expHtml`) › 🔒 Router check (`expRouter`, Java `Tasmota.routerCheck` → `router()`: SSDP IGD + SOAP GetGenericPortMappingEntry). Not tested on a real router yet.
  - Today view (28.15–28.17): slider `.td-sl` (grey track, blue ball, 10 px wider so the ball is under the line), `tdPick`/`tdPickM` (stays until `closeToday`), blue line `#tdPick` "HH:MM · N on", thin red `.td-now` with time `.td-nowt`, every hour numbered (`mi`, `mi2`).
  - 28.18 card `#scanTop` (Scan network + range) under `#netRow`; `#scanCard` keeps `#gfRow` + `#scanList`.
  - 28.19 mouse only ((hover:hover) and (pointer:fine)): `#detFab` 64 px, help bubbles `#mTip` from `MTIPS` (selector → text), Settings › 🖱️ Mouse help bubbles (`tas_mtips`). Phones unchanged. `body:has(#pcQrBtn)`/`#demoQrBtn` lifts the pencil.
  - 28.20 Coming up today starts folded at every start (`tas_up_fold` = '1' at load).
  - Demo: `demo/#today` opens Today (load + hashchange); "📱 Open on phone" QR button (mouse only, `img/qr-demo.svg`).
  - Website: Today picture under "Wow, that's easy!" (tap to enlarge, `imgPop`, `#imgpop`), "▶ Try it in the live demo"; floating QR `#qrFloat` bottom left (PC only, Santa walks through); APK note fixed "350 KB", bigger ×; PC button "Win 7/8.1 ✓"; video `shelly-tasmota-new-12-december.mp4` (`tools/video/film_today.py`, `render_today.py`).
  - Other: `linux_mint.md` (title bar trick, NPO wall script); TODO.md IKEA notes (projects, API, schedules plan). Lubèrth is picking up the IKEA hub.

- **App 27.80** (build 416, 8 Dec 2026): iPhone drag fix (drag listeners on `document` + `noScroll` touchmove blocker), tested OK by Lubèrth on Apple through the house server. Lubèrth can delete the old `pending-27.76` and `pending-27.80` branches on GitHub.
- **App 27.81** (build 418, 8 Dec 2026) 🔒 **home Wi-Fi check** (`Home.java`; gate in `Auth.request`, `DeviceWidget.request`; scan uses `scanGet`/`Auth.requestRaw`: no password away). Home = saved SSID+BSSID (prefs `home`) or a saved switch proving its MAC without password (`/shelly`, Tasmota `Status 5`); JS `syncHome()` → `Tasmota.homeSync`, banner `#awayCard`, Settings box `#homeBox` (`hwT`; note `homeT`/`showHome` are the home-screen-app toggle). Not armed until first scan with switches or first proof. Widgets state `away`. PC version has no check yet. Not tested on a real phone yet.
- **App 27.82** (build 421, 8 Dec 2026): during the install check (`updChecking`, `.upd-chk`) only Hide reacts to touch (overlay swallows other events, z-index top). Website 8 Dec evening: floating top bar `#topBar` with multilevel menus (generated by a Python list; Android, Apple, Linux, Windows, Thermostat, Demo, Nerd, More, App changes, Website changes, Why free?; phones slide sideways with `.tb-more` ‹ › hints), fireworks `#fw` on 31 Dec + 1 Jan, AI cost counts 2 accounts from 8 Dec.
- **App 27.83** (build 426, 8 Dec 2026): thermostat Edit uses `.tt-chk` checkboxes; Tasmota Rules thermostat = same options as Shelly (`TT_RULE(k, test, cool)`, `ttIsCool`, `ttWriteRule`, `ttLvSet`, app-side warning `ttWatch` with `tas_ttstuck`, Open console `/cs`). Device cards (`thMini`) and tiles (`thFacts`, `thWide`, `thTile`) only show temp + active level; tap opens `openThermo()`. Not tested on a real Tasmota yet.
- **App 27.85** (build 429, 8 Dec 2026): Tasmota thermostat info line folds (▾/▸, `thHintToggle`) like the Shelly. 27.84 (build 428) was built without the change by mistake (cherry-picked FETCH_HEAD after fetching two refs: FETCH_HEAD = the first ref). Fetch a pending branch on its own before cherry-picking.
- **App 27.86** (build 431, 9 Dec 2026): "This is home too" (`homeAddHere`) asks "Are you sure … is your home Wi-Fi?" No / Yes (`askConfirm`; WebView has no alert/confirm).
- **App 27.87** (build 433, 9 Dec 2026): Philips Hue "Add lamps and plugs" (`hueSearch`, `hueSearchEnd`): POST `/api/<key>/lights` (body `{}` or `{deviceid:[serials]}`), poll `/lights/new` every 5 s up to 45 s (`lastscan` = active → timestamp), then reload. Demo Bridge (`hueScan`) finds 'Hue smart plug 1'. Lubèrth's real Bridge: 10.10.100.119 (paired, no lamps yet on 9 Dec).
- **App 27.88** (build 437, 9 Dec 2026). Not tested on a real phone yet.
  - Hue lamps use the normal Schedules screen. Key `hue:<lamp id>` (`hueKey`; `urlFor` → `hueCmdUrl` → `huesched:` → `hueSched`, same commands as Tasmota: Timers, TimerN, Status 7, Power).
  - Clock times = Bridge `/schedules`; sunrise/sunset = Bridge `/rules` on the Daylight sensor (`hueBody`). The slot lives in the object name `SC <lamp> t<n> E|M|T|D|A`.
  - `hueFix` lowers the sensor's shared `sunriseoffset`/`sunsetoffset` for "before" offsets and keeps the `ddx` delays right. Location: `HUE.lat/lon` from the phone (`hueLocate`).
  - Hue cards: next time via `nextLabel('hue:…')`, 🕒 Schedules, ⏱️ Auto-off (`tas_hue_auto`, one-shot Bridge PT timer), drag (`tas_hue_order`). Copy schedules to/from Hue lamps (`hueCopyDevs`).
  - `del:` URL prefix = HTTP DELETE (Auth.java, HouseServer.allowed, demo, PC 1.11).
  - ☰ › 🔎 Network scan (`openSheet('net')`, `netRender`, `netScan`, `netAdd`, `netUseHue`; range list `netRanges`, last range in `tas_net_range`).
    - Java `Tasmota.netScan(range)`: port 80 / ping sweep (64 threads), `what()` (Tasmota, Shelly, Hue `/api/config`, page title), `names()` (reverse DNS + mDNS PTR sent straight to the device), `ssdp()` + `upnp()` (friendlyName).
    - Only 10.x / 172.16–31.x / 192.168.x; never sends a password.
    - `hueFind` uses it (phone's network, then the networks of saved switches). The PC version and house server have no netScan: menu item hidden, `hueFindOld`.
- **Done 10 Dec 2026 (early morning):** two videos made, put on the website and linked from the app:
  - `shelly-tasmota-philips-hue.mp4` (2:40, poster `img/poster-philips-hue.jpg`): first card in the video list (main page) and a card in the nerd item `#philips-hue` (under the red caution).
  - `shelly-tasmota-network-scan.mp4` (1:41, poster `img/poster-network-scan.jpg`): first card in the video list.
  - Both in `pages.yml`, both card titles translated (8 tools). Lubèrth wrote YouTube/Facebook posts from Claude's text.
  - **Player floating links** (`site/index.html` + `site/nerd.html`, same code): `data-guide="url"` + optional `data-gt="text"` on a `.vcard` = the `#pGuide` link text (default text kept in `g.dataset.def`); `data-app="1"` shows `#pApp` "📲 Back to the app" (`open.html`, class `.pguide.p2`, `#player.hasapp` moves the unmute button up). Both links close the player on tap. Hue card: guide → `nerd.html#philips-hue` "💡 Philips Hue section: pictures and info" + app link; Network scan card: app link only.
  - **APK note** `#apkJoke` (floating amber box at the top): after "Runs on …" a blank line, then "💡 New: Philips Hue · 🎬 Watch the Hue video · 🤓 Hue section" and "🔎 New: Network scan in Scan & Control · 🎬 Watch the video" (translated).
- **App 28.05** (versionCode 362, build 476, 10 Dec 2026): ☰ › Network scan (`netRender`) has a link "🎬 Video: Network scan (2 min)" under the intro text (website `#video-shelly-tasmota-network-scan`, `iplink` + `Tasmota.openUrl`).
- **App 28.04** (versionCode 361, build 474, 10 Dec 2026): ☰ › Philips Hue has "🎬 Video: Philips Hue in the app (3 min)" right under the red caution (inside `HUE_WARN`).
- **PC 1.12** (10 Dec 2026): ☰ › Network scan in the PC version (see PC version). Tested here with fake devices on 127.0.0.x, and by Lubèrth on his Linux Mint PC with his real network (10 Dec 06:22, works). Windows and Mac: not tested yet.
- **Fixed (10 Dec 06:20), in the app index.html on main, not yet in an APK release:** Lubèrth ran PC 1.9 and still saw ☰ › Network scan: CSS `.menu button{display:flex}` beat the `hidden` attribute, so hidden menu items (mNet, also mHouse on the PC) showed. Now `.menu button[hidden],.menu a[hidden]{display:none}`; `netScan()` shows "needs the Android app or the PC version 1.12 or newer" when the bridge has no netScan. PC users get it at the next start (index.html comes from main); the phone app with the next release.
- **App 28.06** (versionCode 363, 10 Dec 2026) = latest: linked-card modes. localStorage `tas_link_mode` = {key: 'opp'|'one'} (all members of a link get the same; none = same; in `HS_SHARE`); `LINK_MODES`, `linkMode`, `linkModeSet`, `linkFollow` (opp = inverse, one = on → others off, off → nothing), chip icon 🔗/⇄/☝️, mode buttons `.lk-modes` in `linkBoxAdd`. Also includes the hidden-menu-items fix. Lubèrth can delete `pending-28.06`.
- **Release flow used:** app change first on a branch `pending-28.0X` (pushing it runs Build APK but does NOT publish a release), ask Lubèrth, after "yes" cherry-pick to main + version bump. Lubèrth can delete `pending-28.04` and `pending-28.05`.
- **App 28.03** (versionCode 360, 10 Dec 2026): 🔗 linked cards: localStorage `tas_links` = [[key,…]] (key = ip or `hue:<id>`; in `HS_SHARE`, not yet in the PC bridge list); `linkSet`, `linkOf`, `linkChip` (`.kb.lk`), `linkFollow` (called by `quickToggle` and `hueToggle`; Power ON/OFF or hueSet on); `linkBoxAdd` adds the 'Switch together with' checkboxes to `editDev`/`hueEdit` (now wrappers around `editDevBase`/`hueEditBase`); ticks save at once. Widgets don't follow links.
- **App 28.02** (versionCode 359, 10 Dec 2026): `hueSet` calls `hueLtBig()` when the light screen of that lamp is open (big icon follows the sliders).
- **App 28.01** (versionCode 358, 10 Dec 2026): no `.detrow` in the list; `#detOpts` floating pill bottom centre (made in `detFabSet`, visible only while details are on, opens `openShowOpts`).
- **App 28.00** (versionCode 357, 10 Dec 2026): `.detrow` button back in `renderDevs` without the `.tgl` switch (opens `openShowOpts`); menu `.mn-head` sticky ✕ (`.mn-x`) + `.mn-close` kept last by `toggleMenu`; `.menu` aligned to the column on wide screens. Santa: 10 Hue lines + 4 IKEA lines on the website.
- **App 27.99** (versionCode 356, 10 Dec 2026): old `.detrow` in `renderDevs` removed (pencil only); `#detFab` bottom 3 px; `showToast` for Details on/off; `@media (min-width:600px)` puts `.burger`, `.fnav`, `.apptitle`, `#detFab` (and demo `.dm-btn`/`.dm-pan`) at `calc(50% - 260px)`. Santa on the website has 3 Philips Hue lines (8 languages).
- **App 27.98** (versionCode 355, 10 Dec 2026): `#detFab` 40 px, opacity .55 (1 while pressed).
- **App 27.97** (versionCode 354, 10 Dec 2026): floating pencil `#detFab` (`detFabSet`, made by `renderDevs` and at start; z-index 6 so screens/sheets cover it; tap = `toggleDetails` + `msg`, hold 1 s = `openShowOpts`).
- **App 27.96** (versionCode 353, 10 Dec 2026): Bridge data ☀ block `hueSunRows` (uses `sunRiseSet`, Daylight sensor state/config, `HUE.lat/lon`).
- **App 27.95** (versionCode 352, 9 Dec 2026): ☰ › Philips Hue › 📋 Show Bridge data (sheet `huedata`, `hueDataLoad` = GET `/api/<key>` full state, `hueDataRender`, `hueHideKeys` masks whitelist keys, `hueDataCopy`; CSS `.hd-kv`, `.hd-t`, `.hd-raw`). Demo answers `/api/demo-key` too. Note `hueMask` = day bits for schedules (name taken).
- **App 27.94** (versionCode 351, 9 Dec 2026): Hue light sheet (`hueLtHtml`, `hueLtBig`, `huePreset`) reuses the `.lt` light screen (`LT_PRESETS`, `LT_COLORS`, `lightCur`); meta `plain` = icon not in light colour (`hueOc`). Hue white sliders all Cool left → Warm right (ct direct). `schedDevs()` = switches + Hue lamps for `dayEvents`, `renderUpcoming`, `renderToday`.
- **App 27.93** (9 Dec 2026): Network scan folds nameless answers (`netOut`: `named`, `<details class="net-fold">`, `netFoldOpen`).
- **App 27.92** (build 447, 9 Dec 2026): no separate Hue list; Hue lamps not in a group go into the main (loose) zone via `hueMerge` at their saved `pos`; `hueTick()` (called by `renderDevs`) refreshes lamps (15 s) and next times (5 min); `hueCardsUpdate` = debounced `renderDevs`.
- **App 27.91** (build 445, 9 Dec 2026): Hue lamps in groups (`hueIn(gid)`, `hueMerge` puts Hue cards at their saved `pos` among the switch cards, `hueDropSave` after `startDrag` saves group + pos in `tas_hue_meta`; `#hueZone` is a `.zone` with data-group="" that switch cards skip). `groupPower` and the group count include Hue (`hueIsOn`); `hueCardsUpdate` redraws the whole list when a Hue lamp is in a group (`hueGrouped`). `renderDevs` waits while a finger is on a Hue card (`huePtrOn`). Hue-only phones show their Hue lamps. Red caution `HUE_WARN` only in ☰ › Philips Hue (and on the nerd page). Hue label = plain `.kb`.
- **App 27.90** (build 442, 9 Dec 2026): Hue drag = same feel as `startDrag` (fixed card + `.ph`, pointer capture, edge scroll; `hueDragAt` 30 s safety), sliders throttled 200 ms (`huePend`, `hueSend`; ct and hue/sat replace each other), `hueSig` (redraw only on change), `huePtr`/`hueUpd` (no redraw under a finger).
- **App 27.89** (build 440, 9 Dec 2026). Hue cards are built like `devCard` (`hueCard`: `.dev.hue-dev`, `.dpow` icon button with `hueToggle`, `.brow` brightness `hueBri`, `.sch` line, `.pls` auto-off line); `hueLightOpen` → sheet `huelight` (`hueRow`: on/off, brightness, colour `.hue-col`, white `.hue-ct`). White tone = `ct` (`hueCtSlider`, `hueWhite`, `hueColour`, warm left). Edit: `hueEdit` in the normal edit view (name via PUT `/lights/<id>`, icon, on colour, auto-off); icon/colour per phone in `tas_hue_meta` (not in the house store yet). Hold icon/name 2 s = edit. Tasmota drag ignores `.hue-dev`. Lubèrth's PC ran PC version 1.9 on 9 Dec: Hue needs 1.11 (put:/del:).
- **Nerd page (9 Dec 2026):** the whole brainstorm/nerd section moved from `site/index.html` to **`site/nerd.html`** (English only, its own page; edit it directly). The main page keeps a short teaser (`#brainstorm`, list of links + "Open the nerd page"). Old anchors (`#temp-history`, `#tasmota-thermostat`, `#pc-version`, `#raspberry-pi`, `#philips-hue`, …) on the main page redirect to `nerd.html#…` (small script in the teaser); share pages `chart.html`, `wiring.html`, `pi.html`, the PC guide and the demo menu link to `nerd.html` directly. `nerd.html` has hidden `#lamp`/`#lampState` because the main page's lamp script needs them. Its `#chg`/`#wchg` dialogs are a copy, but opening them fetches the main page and takes its lists first (9 Dec 2026), so only `site/index.html` needs the new lines. About 300 translation pairs for the moved text were removed from the 8 tools; the tools now skip the jscode/jslog protection when those boxes are not on the page.
- **IKEA nerd item** `#ikea` (9 Dec 2026): KAJPLATS (Matter over Thread) + DIRIGERA hub, ordered by Lubèrth (starter set: bulbs, hub, plugs). Explains Matter/Thread/border router with an inline SVG (vertical, 360 wide for phones). Plan: like Hue (button pairing, cards); hub API = undocumented https :8443, self-signed cert (pin it at pairing), PATCH. Linked in the main page nerd list and the top bar Nerd menu. Not in the app yet.
- **Top bar generator:** `tools/make_topbar.py` (menu list `M`; run `python3 tools/make_topbar.py site/index.html site/index.html` and the same for `site/nerd.html`, then the language tools). For nerd.html it makes links to main-page anchors absolute.
- **Philips Hue** (27.78/27.79, untested): Lubèrth bought a Hue starter kit + 3 Hue smart plugs. When they arrive: test pairing, the cards (plugs = on/off only), then next steps from TODO (rooms, scenes, Bridge schedules `/schedules`, Hue in Tiles/Scenes, `tas_hue` in the house store). Nerd item `#philips-hue` has a 5-picture swipe strip (`.hue-strip`, `img/hue-*.jpg`, swipe hints above/under), piggy-bank and "Philips is freaking expensive" lines.
- **IKEA (10 Dec 2026):** Lubèrth ordered an IKEA DIRIGERA hub + KAJPLATS bulbs + a wall socket. Plan: build like Hue (cards labelled "IKEA · test", demo hub): pair with the hub button, unofficial local https API on port 8443 (self-signed cert: trust only for that hub), on/off/brightness/colour. Start in a new chat. See TODO.md.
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

After **every** edit of `site/index.html`, run all nine (Swedish `sv` since 13 Dec 2026):
```
for l in nl de fr pl es uk ru bg sv; do python3 tools/make_$l.py 2>&1 | grep -i "not found"; done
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

- Portrait 1080×1920, 30 fps, about 1–3 minutes. Newest video = first card in the list.
- **Voice: Kokoro** (free, open-source text-to-speech, runs offline; Python `kokoro_onnx`, model `kokoro-q8.onnx` + `voices.npz`). Voice **`af_heart`** (American English, female), `speed` 0.88–0.92, `lang='en-us'`. Lubèrth likes this voice: keep it unless he asks. Other voices to offer: `am_michael` (male), `bf_emma` (British female).
- **Pipeline (10 Dec 2026), scripts kept in `tools/video/`** (paths inside point to `/home/claude/...`; adjust): `film_hue.py` / `film_network_scan.py` film the live demo, `render_hue.py` / `render_network_scan.py` make voice + frames + mp4.
  - Voice: `pip install --break-system-packages kokoro-onnx soundfile`; model files from the GitHub release `thewh1teagle/kokoro-onnx` tag `model-files-v1.0`: `kokoro-v1.0.int8.onnx` + `voices-v1.0.bin` (GitHub downloads work from the sandbox). `af_heart`, speed 0.9.
  - Filming: build the demo locally (see Testing locally), Playwright viewport 412×641 at device scale 1080/412 = 1080×1680 JPEG screenshots (q92), dark theme (`tas_theme`), `tas_tips_seen`; an amber tap ring is drawn where the next tap goes. Close sheets with `closeSheet()`, the schedules view with `closeSchedView()`, the edit view with `closeEditView()` (not `history.back()`).
  - Frame: 1080×1920, black band of 240 px on top with an amber title (Inter Bold 60) + grey subtitle, amber line, app screenshot under it. Title cards (intro, what you need/finds, outro) drawn with PIL in Inter. Each scene lasts its voice + 1 s; shots share that time by weight; one mp4 per scene, concat, then the voice wav.
  - Poster: top 1080×1350 of a frame (own title, no tap ring) → 432×540 `site/img/poster-*.jpg`.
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

- `pc/scan-control.py` (one file, Python standard library only, GPL-3.0 header with Lubèrth's name + "Written together with Claude"). `VERSION` at the top (now 1.12; 1.12 = ☰ › Network scan (`do_netscan`, `/api/netscan`, port 80 + system `ping`, `what`/`peek` (plain GET, never a password), reverse DNS + `mdns_name`, `ssdp` + `upnp`, MACs from `arp_table()` (`ip neigh` / `arp -a`), also adds devices only seen in that table; the bridge gets `netScan` only when `__PC.netscan` is set, so the phone's house server (same bridge via `make_house.py`) doesn't offer it yet); 1.11 = `del:` prefix for HTTP DELETE (Hue); 1.10 = `put:` prefix for HTTP PUT (Hue); 1.9 = `AUTH` saved in `~/.scan-control/auth.json` (0600), loaded at start; 1.7 = Shelly device passwords via `/api/auth` + `auth_header`; 1.8 = login sent straight away, `CHAL`). Since 1.6: `/manifest.json`, `/icon-{180,192,512}.png` (drawn by `icon_png`, no files), `/sw.js`, served without the PIN; Android Chrome installs only over https or with the `chrome://flags` insecure-origins flag. No `tailscale serve`: it would arrive as 127.0.0.1 and skip the PIN.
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
