# Security policy

Shelly & Tasmota Scan & Control is a free hobby project by Lubèrth Dijkman, written together with Claude (Anthropic).
It has no cloud, no account and no tracking: the app only talks to the switches on your own network.

## Supported versions

Only the newest versions get fixes:

| Part | Supported |
|---|---|
| Android app: the newest [release](https://github.com/ldijkman/Tasmota-android-test/releases/latest) | ✅ |
| PC version (`scan-control.py` / `ScanControl.exe`): the newest [pc release](https://github.com/ldijkman/Tasmota-android-test/releases/tag/pc) | ✅ |
| Older versions | ❌ please update first (the app has "Check for update") |

## Reporting a security problem

Please **do not** put details of a security problem in a public Issue.

1. Use GitHub's private report: **Security › Report a vulnerability** on this repository.
2. If that button is not there: open an Issue with only the title "Security: please contact me" (no details), and I will contact you.

Please tell what you found, which version, and how to repeat it. I will answer as soon as I can; this is a hobby project, so it can take a few days.

## What is already done

- The APK is a release build (not debuggable); updates only come from this repository's releases.
- The house server (PC and phone) asks for a PIN and only talks to private and Tailscale addresses.
- Home Wi-Fi check (Android 27.81): on another Wi-Fi or mobile data without Tailscale, the app, widgets and phone house server send nothing to your switches, so no passwords leave the phone.
- Read more, with the review by a Tasmota-DE group member and the MobSF scan explained: [App safety](https://ldijkman.github.io/Tasmota-android-test/safety.html).
