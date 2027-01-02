# Raspberry Pi image: Scan & Control house server

An SD card image: put it in the Pi, switch it on, open the page, choose a PIN. It starts by itself after every power cut.
Download: https://github.com/ldijkman/Tasmota-android-test/releases/tag/pi · how to, with pictures: https://ldijkman.github.io/Tasmota-android-test/works.html#pi

Based on Raspberry Pi OS Lite. Not made by or connected to Raspberry Pi Ltd.

| File | For |
|---|---|
| `scan-control-pi-64bit.img.xz` | Pi 3, 4, 5, 400, 500, Zero 2 W |
| `scan-control-pi-32bit.img.xz` | older ones: Pi 1, 2, Zero, Zero W |

## Put it on a card

1. Open **Raspberry Pi Imager**, choose **Use custom** (the last one in the list of systems) and pick the `.img.xz` file. 4 GB is the smallest card. Everything on the card is erased.
2. **Network cable?** Done. **Wi-Fi?** Take the card out, put it in again and open `scan-control.txt` on the small part of the card (`bootfs`). Fill in `WIFI_NAME` and `WIFI_PASSWORD`, save.
3. Card in the Pi, power on. The first start takes a few minutes.
4. Open `http://scan-control.local:8800` on your phone or PC (or the address on the Pi's screen) and choose a PIN.

## Login in the terminal

With a screen on the Pi: the login is on that screen. Every Pi makes its own password.
Without a screen: fill in `LOGIN_PASSWORD` in `scan-control.txt` (8 characters or more). Then `ssh pi@scan-control.local`.

After login, type `scan-control`: status, restart, stop, start, pin, update, log, wifi, system, reboot, poweroff.

## What is in it

- `files/opt/scan-control/start.py`: the welcome page; after that `pc/scan-control.py --lan`, under its own user without rights on the rest of the Pi.
- `files/usr/local/lib/scan-control/`: `setup.py` (reads `scan-control.txt` and takes the passwords out of it), `screen.py` (logo, addresses, QR code), `update.py` (at night; the old version comes back when the new one does not start), `menu.py` (the menu of `scan-control` and `?`: arrow keys, numbers, mouse; Python curses), `timezone.py` (from the browser at the first visit).
- More tools (`m` in the menu): scenes, a health check, `scan-control.txt` in micro, Tailscale, mc. `build.sh` puts `mc` and `micro` on the card. The tools live in `menu.py` (`--tool NAME`); what needs more rights asks the login password, only running a scene does not.
- `build.sh` makes the image, `boot.py` starts it in an emulator and tries everything, `.github/workflows/pi-image.yml` runs both.
