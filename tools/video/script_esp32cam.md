# Video: ESP32-S3 camera, from the box to a live picture in the app (no cloud)

Pictures: board photo `site/img/esp32-s3-cam-board.jpg`, the installer screenshots `site/img/camflash-*.jpg`
(Lubèrth, 19 Dec 2026), the app filmed by `film_esp32cam.py` (demo, 10.10.100.141 answers with Lubèrth's real
camera picture), Lubèrth's phone screenshot of the live picture. Rendered by `render_esp32cam.py`.

| # | scene | on screen | voice (Kokoro af_heart, speed 0.9) |
|---|-------|-----------|------------------------------------|
| 1 | intro | title card | This is a camera for about ten euro. In this video we flash it from the browser, connect it to your Wi-Fi, and watch it live in the Scan and Control app. No cloud, no account, and no app from the seller. |
| 2 | why | card "Why?" | Why build your own? The cheap cameras in the shop are closed. My indoor camera from Action only talks to the Tuya cloud. There is no local stream at all. So your pictures leave your house. |
| 3 | buy | board photo | What do you need? A camera board with an E S P thirty-two S three chip, the version called N sixteen R eight, with an O V twenty-six forty camera. Search for E S P thirty-two S three cam. And a U S B cable that carries data, not only power. Be gentle with the thin camera ribbon. Mine did not like my fat fingers. |
| 4 | page | card with the address | Open the camera flash page on our website. Use Chrome, Edge or Chromium, on a computer or a Raspberry Pi. A phone cannot flash. Plug in the board, pick your board in the list, and click Connect and install. |
| 5 | port | camflash-01-port | The browser asks for the port. Pick the U S B serial port, and click Connect. On Linux, does it say permission denied? Add yourself to the dialout group once, and log in again. No connection at all? Hold the boot button, tap reset, and try again. |
| 6 | menu | camflash-02-menu | The installer opens. For a new board, choose Install. Later, this same menu lets you visit the camera page, change the Wi-Fi, or read the logs. |
| 7 | erase | camflash-03-erase | Tick Erase device. The firmware from the factory is only a demo, so it goes. |
| 8 | confirm | camflash-04-confirm | Click Install. Flashing takes one to two minutes. Keep the cable in. |
| 9 | wifi | camflash-05-wifi | Right after flashing, the installer asks for your Wi-Fi. Pick your home network. It must be two point four gigahertz. Type its password. Then a camera setup password, of at least eight characters. That is the login for the camera page, with the user name admin. The eye button shows what you type. |
| 10 | logs | camflash-06, then 07 | Want to see what happens? Open Logs and console. The camera starts, finds its camera chip, and opens its own setup Wi-Fi for thirty seconds. Then it joins your home Wi-Fi. A few lines with auth expire are normal. And there is its address. |
| 11 | green | camflash-green-ip | The addresses are green. Click one, and the camera page opens. I always wanted that in E S P Web Tools, and Claude simply made it. |
| 12 | campage | camflash-08-campage | This is the camera's own page. It says connected to the access point. Change settings asks for admin and your camera setup password. There you can set the picture size and the quality. |
| 13 | urls | camflash-09-urls | At the bottom are the addresses. Slash stream is the live picture. Slash snapshot is one photo. The R T S P address is for V L C, or recorders like Motion. Browsers cannot play R T S P. In V L C, choose R T P over R T S P with T C P if the picture stays black. |
| 14 | find | app: menu, Cameras, search, Add, name | Now the app, version twenty-eight point ninety-four or newer. Open the menu and tap Cameras. With no camera yet, it looks on your network by itself. It finds the camera. Tap Add, and give it a name. There it is, live. |
| 15 | watch | app: card, live, tile; phone screenshot | The camera now has a card on your main list, with a fresh photo every fifteen seconds. Snapshot gives you a photo. Setup opens the camera page. Tap the card for the live picture, and tap again for full screen. In Tiles there is a big camera tile too. |
| 20 | two | Lubèrth's phone: a second camera found, both live, both cards | A second camera? Find cameras shows it right away, next to the one you already have. Tap Add, and give it a name. Now both cameras are live on one screen, and each has its own card with snapshot and setup. |
| 16 | away | card | Away from home? With Tailscale, and a house server at home, the camera works from anywhere. Still no cloud. |
| 17 | lesson | card | One lesson from my first try. After flashing, the board restarted again and again. Brownout detector was triggered. It was not the power, and not the camera. One line in the firmware is meant for the older chip, and on an S three it resets the board. Our build leaves that line out. |
| 18 | thanks | card | The firmware is open source, made by Rene Zeldenthuis. Thank you! And please, point a camera only at your own home. |
| 19 | outro | website, live demo, Claude | Free, no cloud, no account. All steps, with pictures, are on the camera flash page and on the nerd page. Made by Loo-bairt Dike-mun. Built together with Claude, by Anthropic. |
