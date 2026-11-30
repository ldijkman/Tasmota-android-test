# CLAUDE.md: how we work on this repo

Read this first in every new chat. It is the handover from earlier chats with Claude.

## Who and what

- Owner: **Dirk Lubèrth Dijkman**. Call him **Lubèrth**. GitHub: `ldijkman`.
- Android app **"Shelly & Tasmota Scan & Control"** (package `nl.dijkman.plafondled`): finds and controls Tasmota and Shelly devices on the local Wi-Fi. Free, no cloud, no ads, no account.
- Website (GitHub Pages): https://ldijkman.github.io/Tasmota-android-test/
- Live demo (the app running in a browser with simulated devices): https://ldijkman.github.io/Tasmota-android-test/demo/
- Lubèrth is on a Samsung S21 (often), an A40, and a Linux Mint PC with Chromium.
- More background: `Lubèrth.md` (links he shares), `TODO.md` (open ideas), `site/llms.txt` (every app version and feature).

## Lubèrth's rules (always)

- **Ask before changing the website or the app.** An explicit request ("add…", "change…") counts as the go-ahead.
- **Ask before every app release.** He answers "Yes".
- **Short answers.** He dislikes long text. English only (he prefers it, also for all software).
- **Blur private data in published screenshots**: IP addresses, Wi-Fi names, MACs, hostnames, email addresses, the middle of Google form and sheet links, and "storage used" bars.
- **Never commit secrets.** The signing key and password were shredded; never bring them back.
- No GitHub traffic stats. No YouTube embeds: videos play from the website itself.
- Don't draw other companies' logos. The Facebook icon in the menus is the official one Lubèrth supplied (`site/img/facebook.png`).

## Repo layout

- `plafond-led-app/app/src/main/assets/index.html`: the whole app UI (a WebView). Bridge to Android: `window.Tasmota`, plus `appCall` and `appGetText`.
- `plafond-led-app/app/src/main/java/.../MainActivity.java`: Android side (`openBrowser`, deep links `tasmotascan://…`).
- `plafond-led-app/app/build.gradle`: `versionCode` / `versionName`.
- `site/index.html`: the website (English). Language pages `site/{nl,de,fr,pl,es}/index.html` are **generated**: never edit them by hand.
- `site/chart-setup.html`: the PC guide for the Google Sheet links (screenshots `site/img/setup-*.jpg`, its own menu, Why free? pop-up, link checker, video).
- `site/open.html`: opens the app (`open.html#thermostat`, `#tiles`, `#scenes`, `#history`).
- `site/llms.txt`: feature and version history for AI readers.
- `demo/demo-bridge.js`: simulates the devices for the live demo (subnet `10.10.100.`, living-room thermostat at `.153`). Hash routes: `#thermostat`, `#tiles`, `#scenes`, `#history`, `#schedules`. Share pages: `demo/thermostat.html`, `chart.html`, `schedules.html`, `live.html`.
- `demo/*.mp4`: the videos (copied to the site root on deploy).
- `site/shelly-temperature-log.js`: the Shelly log script (sends a row to Google every 10 minutes on round times). `site/shelly-thermostat-example.js`: the thermostat script.
- `tools/`:
  - `make_{nl,de,fr,pl,es}.py` build the language pages from `site/index.html`.
  - `make_thermo.py` builds `assets/thermostat-script.js` (`window.SH_THERMO_CODE`, `window.SH_LOG_CODE`).
  - `make_jscode.py` colours the code boxes on the website.

## Translations

After **every** edit of `site/index.html`, run all five:
```
for l in nl de fr pl es; do python3 tools/make_$l.py 2>&1 | grep -i "not found"; done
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
- CSV link: **File › Share › Publish to web** › Form Responses 1 + CSV (ends in `output=csv`).
- Stored on the Shelly in KVS: `th_glog` (form link), `th_gcsv` (CSV link), `th_glogv` (log script version, `LOG_VER` in the app).
- The device column is "name + last 6 characters of the MAC" (e.g. `Garage 1ae708`). The app matches rows on the MAC, so renaming a Shelly keeps its chart.
- Lubèrth's own published CSV (the website's live chart filters on "Living room"): see `site/index.html` (`tlog`).
- Shelly limits: about 25 KB of script RAM, KVS values up to 256 bytes, scripts can't reach the 4 MB flash.

## Videos

- Portrait 1080×1920, 30 fps, about 1–2 minutes, voice: kokoro `af_heart`.
- Pipeline from earlier chats lived in `/tmp` (gone in a new session): draw a frame per scene with PIL, make the voice with `kokoro_onnx` (`/home/claude/work/tts/`, if still there), one mp4 per scene, then concat.
- Emoji don't render in the frame text: write plain words.
- End every video with the website, the live demo, and "Built together with Claude, by Anthropic".
- Add new videos to the website video list (`<button class="vcard" data-v="…mp4">`) and to `pages.yml`.

## Hardware Lubèrth uses

- Shelly 1 Gen3 + Shelly Plus Add-on + DS18B20 (the "30 euro thermostat"); a wood stove often makes the readings odd.
- Two thermostats: "Living room" and "Garage".
- New Shellys can come with old firmware (1.4): update to 2.x first.
