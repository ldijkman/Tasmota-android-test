# Claude Usage Badge

A small browser extension (Chrome / Chromium / Edge) that shows your **Claude.ai usage** on the toolbar.

- Badge with your current session usage, e.g. `45%`: green, orange from 70 %, red from 90 %.
- Click it to see the bars for the 5-hour session and the weekly limits, with the time until they reset.
- Refreshes every 2 minutes while a claude.ai tab is open, and when you switch back to that tab. **Refresh now** button in the pop-up.

## Privacy

- Runs only on `https://claude.ai`.
- It asks claude.ai for the same numbers the **Settings › Usage** page shows, with your own login.
- The numbers stay in your browser (`chrome.storage.local`). Nothing is sent to any other site. No tracking.
- Permissions: only `storage`.

It reads an internal claude.ai address (`/api/organizations/<id>/usage`), so it can stop working if Anthropic changes their website.

## Install

### Option 1: Load unpacked (works everywhere)

1. Download this folder. The easiest way is the repo ZIP: **Code › Download ZIP** on GitHub, then unzip it.
2. Open `chrome://extensions` (Edge: `edge://extensions`).
3. Turn on **Developer mode** (top right).
4. Click **Load unpacked** and pick the `claude-usage-badge` folder.
5. Pin the extension (puzzle icon › pin), then open claude.ai in a tab.

### Option 2: the .crx file (Chromium on Linux)

1. Download `claude-usage-badge.crx`.
2. Open `chrome://extensions` and turn on **Developer mode**.
3. Drag the `.crx` file onto that page and click **Add extension**.

Chrome on Windows and Mac turns off extensions that are not from the Chrome Web Store, so use option 1 there.

## Use

- Keep a claude.ai tab open (it may be in the background).
- The badge shows the current session percentage. `!` = it could not read the usage (hover for the reason, often "not logged in"). `?` = no session number found.
- Click the badge for all limits and reset times.

## Files

| File | What it does |
|---|---|
| `manifest.json` | Extension settings (Manifest V3) |
| `content.js` | Runs on claude.ai, reads your usage every 2 minutes |
| `background.js` | Stores the numbers and sets the toolbar badge |
| `popup.html`, `popup.js` | The pop-up with the bars |
| `icon*.png` | Icons |
| `claude-usage-badge.crx` | Packed extension for drag-and-drop install |

Made by Lubèrth Dijkman, written together with Claude by Anthropic. Not made or endorsed by Anthropic.
