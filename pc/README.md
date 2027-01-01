# Shelly & Tasmota Scan & Control: PC version

New nerd item: the app on your PC (untested) https://ldijkman.github.io/Tasmota-android-test/#pc-version

The same screen as the Android app, on your PC (Windows, Linux, Mac).
A small program scans your network and talks to your Shellys and Tasmotas; the app opens in an app window of Chrome, Chromium or Edge (or your normal browser).

Free, no cloud, no account. Nothing leaves your home network, except loading the newest app screen from GitHub.

## Windows
1. Download **ScanControl.exe** from the release [PC version](https://github.com/ldijkman/Tasmota-android-test/releases/tag/pc).
2. Double-click it. Windows may warn ("Windows protected your PC"): click **More info › Run anyway** (the program is not signed).
3. The firewall asks once: allow it on your **private** network.

## Windows with Python (also possible)
Have Python 3.7+ from python.org (tick "Add python.exe to PATH")? Then `scan-control.py` should work too: double-click it, or run `py scan-control.py`. No SmartScreen warning this way. Not tested yet.

## Linux (Mint, Ubuntu, Raspberry Pi OS) and Mac
Python 3 is already there. In the terminal (the same two lines also update it to the newest version):
```
wget -O scan-control.py https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/scan-control.py
python3 scan-control.py
```
Mac without wget: `curl -L -o scan-control.py https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/scan-control.py`
Options: `--browser` (normal browser tab), `--no-open`, `--port 8801`.

## LSC Smart Connect (Action) and Tuya plugs and lamps (PC 1.35, new)
☰ › LSC / Tuya: paste your User Code, scan the QR code with the LSC Smart Connect, Tuya Smart or Smart Life app, then Add. After that it works over your own Wi-Fi, without the cloud. Your login and the keys stay on this PC (`~/.scan-control/tuya.json`). Cameras: Android app only. Tested with pretend devices so far: please tell us how it goes with real ones.

## House server: every device at home, iPhone and iPad too
**In the app window (since PC 1.41):** click **🏠 Turn on house server** and choose a PIN. It is remembered: at the next start the house server is on again, also on Windows with a double-click. Change the PIN or turn it off: ☰ › House server on this PC.

**Or in the terminal**, as before:
```
python3 scan-control.py --lan
```
With `--lan` it is on for this start only.

### Start by itself after a restart (PC 1.43)

Tick **Start by itself after a restart** in ☰ › House server. It starts when you log in, without a window. Or in a terminal:

```
python3 scan-control.py --autostart on
python3 scan-control.py --autostart window   # the same, with its terminal window (Linux, Windows; from PC 1.46)
python3 scan-control.py --autostart        # is it on, and what was written
python3 scan-control.py --stop             # stop the one that runs without a window
python3 scan-control.py --autostart off
```

Linux: `~/.config/autostart/scan-control.desktop` · Windows: `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` · Mac: `~/Library/LaunchAgents/nl.dijkman.scancontrol.plist` · Raspberry Pi: a systemd service. The text goes to `~/.scan-control/log.txt`. Everything explained: https://ldijkman.github.io/Tasmota-android-test/works.html#autostart
- The first time it asks for a **PIN** (4 to 8 digits). Change it later with `--pin 1234` (every device then asks again).
- Phone can't reach it on Linux? The firewall may block it: `sudo ufw allow 8800/tcp`
- It shows a **QR code** in the terminal, and the app window on the PC gets a **📱 Open on phone** button with the same code: scan it with the phone camera, no typing.
- It shows the address for the other devices, e.g. `http://192.168.1.20:8800`. Open it on a phone, tablet or other PC at home (iPhone and iPad too), enter the PIN once. On an iPhone: Share › Add to Home Screen.
- **As an app with its own icon** (since PC 1.6):
  - iPhone and iPad (Safari): Share › Add to Home Screen. Opens full screen.
  - Android (Chrome): ⋮ › Add to Home screen gives a shortcut. Chrome installs it as a real app (full screen) only over https, or after this: `chrome://flags` › "Insecure origins treated as secure" › add `http://192.168.1.20:8800` (your address) › Relaunch. Then ⋮ › Install app.
- Switches, groups, scenes and icons are **shared** by every device (kept in `~/.scan-control/shared-setup.json`). View settings (dark mode, details, tips) stay per device.
- On Windows the firewall asks once: allow it on your **private** network.
- Plain http on your home network: browsers on other devices don't allow location or "keep the screen on" there.

### Rules: When / Then (since PC 1.38)
As house server this program also runs your rules, with no app open: the **Rules** screen after Scenes. For example: 15 minutes after sunset run the scene Evening; washing machine below 5 W for 3 minutes: a lamp on. Sensors and power are read twice a minute. While the house server is off the rules are paused (red bar). What each rule did is kept in `~/.scan-control/rules-state.json`. Not for heating or frost protection.

### Run a scene without a screen (since PC 1.37)
```
python3 scan-control.py --scene
python3 scan-control.py --scene "Evening"
```
The first line shows your scenes, the second runs one and stops. It uses the setup that the house server (`--lan`) keeps on this PC, so use that first. All brands except Govee and Sonoff with eWeLink firmware (Android app only). Handy with cron on a Raspberry Pi, for example every day at 23:30:
```
30 23 * * * python3 /home/pi/scan-control.py --scene "All off"
```

## Away from home (Tailscale)
The PC must reach your switches: at home that works by itself. Away from home it works through [Tailscale](https://tailscale.com), with a phone or tablet at home as subnet router (see the [Tailscale guide](../tailscale.md)).

Linux Mint / Ubuntu, in the terminal:
```
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --accept-routes
```
Open the link it shows and log in with the same account as on your phone. `--accept-routes` is needed on Linux to reach your home network **from away** (Windows and Mac do this by themselves). Test: `ping` one of your switches.

⚠️ **Not on a PC that stays at home** (like a house server): with `--accept-routes` Linux sends your own switches into Tailscale and nothing is reachable any more. Check: `ip route get <a switch IP>` shows `dev tailscale0`. Fix: `sudo tailscale set --accept-routes=false`. A PC at home does not need it: your phone still reaches it on its Tailscale address (100.x). PC 1.22 and newer warn about this at start.

The app shows a **Tailscale card** with its address and an on/off switch. On Linux, allow that switch once with `sudo tailscale set --operator=$USER` (otherwise only `sudo tailscale up` / `down` in the terminal works).

In the app: saved switches just work. For **Scan network**, set the range by hand to your home network (for example `192.168.1.x`), because "automatic" scans the network the PC is on right now.

## Good to know
- The app runs at http://127.0.0.1:8800 : only on this PC. Your switches, groups and scenes are kept in that browser.
- Phone-only things (vibration, widgets) are not there. The thermostat beep works while the page is open (browsers play sound only after a first tap on the page).
- Port 8800: fine next to Home Assistant (port 8123). If another program already uses 8800, start with `--port 8801`.
- Close the terminal window (or press Ctrl+C) to stop it.
