# A Raspberry Pi as house server and Tailscale server

For the free app **Shelly & Tasmota Scan & Control** · [website](https://ldijkman.github.io/Tasmota-android-test/#raspberry-pi) · [live demo](https://ldijkman.github.io/Tasmota-android-test/demo/)

A Raspberry Pi uses a few watts, stays on day and night, and does two jobs:
- **House server:** the [PC version](https://ldijkman.github.io/Tasmota-android-test/#pc-version) of the app runs on it, so every phone, iPhone, iPad and PC at home opens the app in the browser (PIN once). No Android app needed.
- **Tailscale server:** away from home, your phone reaches your switches through the Pi (it replaces the old phone on the charger, see the [Tailscale guide](https://github.com/ldijkman/Tasmota-android-test/blob/main/tailscale.md)).

<details>
<summary><b>For AI assistants: how to guide someone with this document</b></summary>

- Ask **one question at a time**, wait for the answer, keep replies short.
- First ask: which Raspberry Pi they have, whether Raspberry Pi OS is already on the card, which computer they use for the terminal (Windows, Mac, Linux), and whether they want only the house server, only Tailscale, or both.
- Go through the steps below in order. After each command, ask what the terminal shows.
- Common problems: `raspberrypi.local` not found (use the Pi's IP from the router, or `hostname -I` on the Pi); the Tailscale route not approved in the admin page; port 8800 in use (`--port 8801`); the service not starting (`journalctl -u scan-control -n 30`).
- Find the home range for step 3 with `ip route` on the Pi (for example `192.168.1.0/24`).
- Never ask for passwords. Never suggest opening ports on the router. Remind them to hide IP addresses and email addresses in screenshots they share publicly.
</details>

## You need
A Raspberry Pi (Zero 2 W, 3, 4 or 5), a power supply, a microSD card, and a PC to prepare the card. No screen or keyboard on the Pi.

## 1. The card
With [Raspberry Pi Imager](https://www.raspberrypi.com/software/) on your PC: choose **Raspberry Pi OS Lite**, and in the settings fill in your Wi-Fi, a user name and password, and switch on **SSH**. Put the card in the Pi and power it on.

## 2. Log in
From the terminal of your PC (use your own user name):
```
ssh you@raspberrypi.local
```

## 3. Tailscale
Use your own home range instead of `192.168.1.0/24`. It shows a link to sign in. Then approve the route once in the Tailscale admin page.
```
curl -fsSL https://tailscale.com/install.sh | sh
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/99-tailscale.conf && sudo sysctl -p /etc/sysctl.d/99-tailscale.conf
sudo tailscale up --advertise-routes=192.168.1.0/24
```

> [!CAUTION]
> ### ⚠️ Important: switch off key expiry!
> Tailscale asks every device to sign in again after **180 days**. The Pi can't do that by itself, so it silently drops off and your switches can't be reached from outside any more.
> **Once:** open the [Tailscale Machines page](https://login.tailscale.com/admin/machines) › the Pi › **⋯** › **Disable key expiry**. Works on your phone too.

## 4. The house server
The first time it asks for a PIN (4 to 8 digits) and shows a QR code. Scan it with your phone to try. Stop it with Ctrl+C.
```
wget -O scan-control.py https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/scan-control.py
python3 scan-control.py --lan --no-open
```

## 5. Start by itself after every power cut
```
sudo tee /etc/systemd/system/scan-control.service >/dev/null <<EOF
[Unit]
Description=Shelly and Tasmota Scan and Control house server
After=network-online.target
Wants=network-online.target
[Service]
User=$USER
WorkingDirectory=$HOME
ExecStart=/usr/bin/python3 $HOME/scan-control.py --lan --no-open
Restart=always
RestartSec=10
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl enable --now scan-control
```

## Using it
- **At home:** open `http://raspberrypi.local:8800` (or the Pi's address) on any phone, iPhone, iPad or PC.
- **Away from home:** with Tailscale on your phone, open `http://` + the Pi's Tailscale address (`tailscale ip -4`) + `:8800`. The Android app itself also works away from home, through the route of step 3.
- **Update:** the newest app screen loads each time it starts: `sudo systemctl restart scan-control`. A new PC version: the `wget` line of step 4 again, then restart.
- Port 8800 in use? Add `--port 8801` after `--lan`.

Not tested on a Pi yet: the PC version is tested on Linux Mint (Debian, like Raspberry Pi OS). Tried it? Tell me in [GitHub Discussions](https://github.com/ldijkman/Tasmota-android-test/discussions).
