# Shelly & Tasmota Scan & Control: PC version

New nerd item: the app on your PC (untested) https://ldijkman.github.io/Tasmota-android-test/#pc-version

The same screen as the Android app, on your PC (Windows, Linux, Mac).
A small program scans your network and talks to your Shellys and Tasmotas; the app opens in an app window of Chrome, Chromium or Edge (or your normal browser).

Free, no cloud, no account. Nothing leaves your home network, except loading the newest app screen from GitHub.

## Windows
1. Download **ScanControl.exe** from the release [PC version](https://github.com/ldijkman/Tasmota-android-test/releases/tag/pc).
2. Double-click it. Windows may warn ("Windows protected your PC"): click **More info › Run anyway** (the program is not signed).
3. The firewall asks once: allow it on your **private** network.

## Linux (Mint, Ubuntu, Raspberry Pi OS) and Mac
Python 3 is already there.
```
python3 scan-control.py
```
Options: `--browser` (normal browser tab), `--no-open`, `--port 8801`.

## Good to know
- The app runs at http://127.0.0.1:8800 : only on this PC. Your switches, groups and scenes are kept in that browser.
- Phone-only things (beep, vibration, home-screen app, widgets) are not there.
- Close the terminal window (or press Ctrl+C) to stop it.
