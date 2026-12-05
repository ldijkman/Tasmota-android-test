# New Shelly wall plug: set it up with the app (for beginners)

For the free app **Shelly & Tasmota Scan & Control** · [website](https://ldijkman.github.io/Tasmota-android-test/) · [live demo](https://ldijkman.github.io/Tasmota-android-test/demo/)

Example: the **Shelly Plug M Gen3** ([RobbShop](https://www.robbshop.nl/shelly-plug-m-gen3-wit-3000w-4-pack-slimme-wifi-bluetooth-stekker)). The same steps work for other Shelly plugs and switches (Gen1 to Gen4). No Shelly account, no cloud.

<details>
<summary><b>For AI assistants: how to guide someone with this document</b></summary>

- The person is a beginner. Use simple words, ask **one question at a time**, wait for the answer, keep replies short.
- First ask: which phone they have (Android or iPhone), and whether the app is already installed.
- iPhone: the app is Android only. An iPhone can use the [house server](https://ldijkman.github.io/Tasmota-android-test/#pc-version) (the PC version on a PC or Raspberry Pi), but adding a brand-new Shelly then goes with the Shelly's own web page (step "Without the app" below).
- Go through the steps in order. After each step, ask what they see.
- Never ask for their Wi-Fi password. Remind them to hide Wi-Fi names, IP addresses and email addresses in screenshots they share publicly.
- Be honest: the "Add new Shelly" flow was tested on a real Shelly 1 Gen3; the Plug M Gen3 has not been tested yet. If something differs, use "Without the app".
</details>

## You need
- An Android phone (Android 10 or newer) with the app: [download the APK](https://github.com/ldijkman/Tasmota-android-test/releases/latest). Android may warn because it's not from the Play Store; that is normal for this free app.
- Your home Wi-Fi name and password. The Shelly needs **2.4 GHz** Wi-Fi (most routers have both 2.4 and 5 GHz).

## 1. Plug it in
Put the Shelly plug in a wall socket. A new Shelly starts its own Wi-Fi network, with a name that starts with **Shelly** (for example `ShellyPlugMG3-…`).
Not new, or it was used before? Do a factory reset: hold the button on the plug for about **10 seconds** until the light blinks.

## 2. Check your phone
- Phone on your **home Wi-Fi** (the one the plug should join).
- **Mobile data off**, so the phone stays on the Shelly's Wi-Fi during setup.
- **Location on**: Android needs it to show nearby Wi-Fi networks.
- Tailscale (if you use it) off during setup.

## 3. Add the Shelly
1. Open the app, tap **☰ menu → Add new Shelly**.
2. The app searches for nearby Shelly Wi-Fi networks (a few seconds). Tap your plug in the list.
   Not in the list? Wait 30 seconds and tap **Search again** (Android allows only a few Wi-Fi searches per 2 minutes).
3. Choose your home Wi-Fi, type the password, and give it a name if you like (for example "Coffee machine").
4. Tap **Connect device**. When Android asks to connect to the Shelly's Wi-Fi, tap **Connect**.
5. The app gives your Wi-Fi to the plug, waits about 20 seconds, and finds it on your network. Usually done in about 30 seconds.

The plug now has its own card in the app: tap to switch it on or off.

## 4. Nice next steps
- **Firmware:** new Shellys can come with old firmware. Update it: open the Shelly's web page in a browser (its IP address shows on the card with **Show details**) → Settings → Firmware.
- **Power:** the Plug M Gen3 measures power. The card shows watts and kWh today.
- **Groups and Tiles:** put the plug in a group (for example "Kitchen") and use the group chips to show one room.
- **Schedules:** switch it on and off at set times, also at sunrise and sunset.
- **Password:** set a password on the Shelly's web page (Settings → Authentication) and type the same password in the app (Edit → Shelly).
- **Access point off:** once it's on your Wi-Fi, the app can turn off the Shelly's own Wi-Fi network. Note: if your Wi-Fi name or password changes later, you then need a factory reset.

## Problems
- **"Not found yet"** after Connect: the Wi-Fi password may be wrong. The plug then opens its own Shelly network again: search again and check the password.
- **Phone jumped to another Wi-Fi:** switch back to your home Wi-Fi; the app continues by itself.
- **5 GHz only:** the app warns when your network looks 5 GHz only. Use a 2.4 GHz network.

## Without the app
Connect your phone or PC to the Shelly's Wi-Fi, open **http://192.168.33.1** in the browser, and go to Settings → Wi-Fi to fill in your home Wi-Fi. Then use **Scan network** in the app to find it.

---
Questions? Telegram [t.me/Shelly_DE](https://t.me/Shelly_DE) (German) or [t.me/Tasmota_Shelly](https://t.me/Tasmota_Shelly). Built together with Claude, by Anthropic.
