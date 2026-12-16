# Control your Tasmota switches from outside your home with Tailscale

> [!NOTE]
> ### 🤖 Let an AI guide you
> Open your AI chat with the question already in it: **[Claude](https://claude.ai/new?q=Please%20read%20https%3A%2F%2Fraw.githubusercontent.com%2Fldijkman%2FTasmota-android-test%2Fmain%2Ftailscale.md%20and%20guide%20me%20step%20by%20step%20to%20set%20up%20Tailscale%20for%20the%20Shelly%20%26%20Tasmota%20Scan%20%26%20Control%20app%2C%20so%20I%20can%20control%20my%20switches%20from%20outside%20my%20home.%20Ask%20me%20one%20question%20at%20a%20time%20and%20wait%20for%20my%20answer.)** · **[ChatGPT](https://chatgpt.com/?q=Please%20read%20https%3A%2F%2Fraw.githubusercontent.com%2Fldijkman%2FTasmota-android-test%2Fmain%2Ftailscale.md%20and%20guide%20me%20step%20by%20step%20to%20set%20up%20Tailscale%20for%20the%20Shelly%20%26%20Tasmota%20Scan%20%26%20Control%20app%2C%20so%20I%20can%20control%20my%20switches%20from%20outside%20my%20home.%20Ask%20me%20one%20question%20at%20a%20time%20and%20wait%20for%20my%20answer.)** · **[Grok](https://grok.com/?q=Please%20read%20https%3A%2F%2Fraw.githubusercontent.com%2Fldijkman%2FTasmota-android-test%2Fmain%2Ftailscale.md%20and%20guide%20me%20step%20by%20step%20to%20set%20up%20Tailscale%20for%20the%20Shelly%20%26%20Tasmota%20Scan%20%26%20Control%20app%2C%20so%20I%20can%20control%20my%20switches%20from%20outside%20my%20home.%20Ask%20me%20one%20question%20at%20a%20time%20and%20wait%20for%20my%20answer.)**
>
> Or copy this into any AI chat (Gemini, Copilot…):
>
> ```
> Please read https://raw.githubusercontent.com/ldijkman/Tasmota-android-test/main/tailscale.md and guide me step by step to set up Tailscale for the Shelly & Tasmota Scan & Control app, so I can control my switches from outside my home. Ask me one question at a time and wait for my answer.
> ```

<details>
<summary><b>For AI assistants: how to guide someone with this document</b></summary>

You are helping someone set up remote control for the free Android app **Shelly & Tasmota Scan & Control** (website: https://ldijkman.github.io/Tasmota-android-test/, live demo: https://ldijkman.github.io/Tasmota-android-test/demo/).
The app talks directly to Shelly and Tasmota switches on the home Wi-Fi. Tailscale makes the phone away from home act as if it is at home. No cloud, no port forwarding.

How to guide:
- Ask **one question at a time** and wait for the answer. Keep every reply short.
- First ask: which device stays at home (spare Android phone or tablet, PC with Linux / Windows / Mac, Raspberry Pi, NAS), and which phone they carry (Android or iPhone).
  - Android phone away from home: the app itself. iPhone: the app does not exist for iPhone; use the PC version as a house server (see "PC version" below) and open it in Safari through Tailscale.
- Then follow the steps below in order: find the home network range (Step 1), set up the home device as **subnet router** (Step 2, or the PC section), **approve the route** in the Tailscale admin console (Step 3: people forget this most), set up the phone (Step 4), test (Step 5).
- Ask for a screenshot when something is unclear. Remind them to hide IP addresses, Wi-Fi names and email addresses before sharing it publicly.
- If it does not work, go through "If it does not work" below. The most common causes: route not approved, the home device asleep or battery saving on, "Use Tailscale subnets" off on the phone (Android: on by default; Linux: `--accept-routes`).
- Never ask for passwords. Never suggest opening ports on the router.
</details>

---

old android/tablet home on charger act as tailscale vpn server

for android phone elsewhere dat acts like it is in your own home

so can find control the tasmota switches from anywhere

---

Tasmota Scan & Control talks directly to the switches on your own Wi-Fi.
Away from home that normally does not work, because your phone cannot reach your home network.

[Tailscale](https://tailscale.com) solves this. It makes a private, encrypted connection between your phone and your home network.
The app then works outside exactly as it does at home.

<a href="https://ldijkman.github.io/Tasmota-android-test/tasmota-tailscale.mp4"><img src="demo/tasmota-tailscale-poster.jpg" width="260" alt="Watch the video: remote control with Tailscale, 2 minutes with sound"></a>

**Watch:** [video: how it works and how to set it up, 2 minutes with sound](https://ldijkman.github.io/Tasmota-android-test/tasmota-tailscale.mp4)

Tested with app versions 14.6 and 14.7 on my internet provider's modem (a Ziggo cable connection): it works.

> [!TIP]
> ### 📲 [Install Tailscale from Google Play](https://play.google.com/store/apps/details?id=com.tailscale.ipn)
> Install it on **both** phones: the one that stays at home, and the one you carry with you.
>
> [![Get Tailscale on Google Play](https://img.shields.io/badge/Google_Play-Install_Tailscale-34A853?style=for-the-badge&logo=googleplay&logoColor=white)](https://play.google.com/store/apps/details?id=com.tailscale.ipn)

## Why this way

- **Nothing changes on the modem or router.** No port forwarding, and it does not matter if your provider's modem has no VPN server (a Ziggo modem, for example, has none).
- **Nothing is opened to the internet.** Only devices signed in to your own Tailscale account can reach your switches.
- **Nothing changes in the app or in Tasmota.** Same addresses, same schedules, same widgets.
- **Free for home use** on Tailscale's personal plan.

### Compared with a remote-screen app

Before this I tried AnyDesk, taking over the screen of a phone at home. That gave me connection problems, and you work on a small copy of another phone's screen.
With Tailscale the app runs on your own phone and has worked reliably for me.

## What you need

- A spare Android phone or tablet that **stays at home**, on Wi-Fi and on the charger. It passes the traffic on to your switches. This guide calls it the *home phone*.
- The phone you carry with you. This guide calls it *your phone*.
- A Tailscale account. You can sign in with a Google account.

An Android TV box, a Raspberry Pi, a NAS or a PC that is always on can do the job of the home phone too.

### Idea: a wall-mounted control panel that is also the home phone

A phone or tablet mounted on the wall, always on the charger, is a perfect *home phone*. Run **Tasmota Scan & Control** on it as a control panel for the whole house, for example on the **Tiles** screen, and let the same device run Tailscale in the background. It then does two jobs at once:

- a wall panel to switch everything at home, and
- the connection that lets your own phone reach the switches from outside.

> [!TIP]
> Tasmota Scan & Control is **not needed** on the home phone for Tailscale to work. Only the Tailscale app is. The wall panel is just a nice way to make use of a device that has to stay on anyway.

## Step 1: find your home network range

You need the address range of your home network, written like `192.168.1.0/24`.

1. Open Tasmota Scan & Control at home.
2. Look at the Wi-Fi card at the top. It shows your phone's address, for example `192.168.1.57`.
3. Replace the last number with `0` and add `/24`. In this example: `192.168.1.0/24`.

Your switches have addresses that start with the same three numbers.

## Step 2: set up the home phone

1. Install **Tailscale** from [Google Play](https://play.google.com/store/apps/details?id=com.tailscale.ipn) and sign in.
2. Tap your avatar (top right) and open **Settings**.
3. Choose **Subnet routing**, then **Add route**.
4. Enter the range from step 1, for example `192.168.1.0/24`, and tap **OK**.
5. In the **Exit Node** section, leave **Allow LAN access** off.
6. Leave Tailscale switched on.

Then make sure Android does not put it to sleep:

- Keep the home phone on the charger and on Wi-Fi.
- In Android's settings, set battery use for Tailscale to **Unrestricted** (Samsung: Settings → Apps → Tailscale → Battery).

Tailscale's own note: running a subnet router uses a lot of battery, so it is meant for devices that stay on power.

If you do not see **Subnet routing** in the settings, update the Tailscale app. On an old Android version the option may be missing.

## Step 3: approve the route (once, in a browser)

The route does not work until you approve it.

1. Open <https://login.tailscale.com/admin/machines> and sign in with the same account.
2. Find the home phone in the **Machines** list. It has a small **Subnets** label.
3. Tap the **⋯** menu on that row and choose **Edit route settings**.
4. Tick the box for your range, for example `192.168.1.0/24`, and tap **Save**.
5. Tap the **⋯** menu on the same row again and choose **Disable key expiry**. Otherwise the home phone has to sign in again after some months, and remote control stops until it does.

On a phone the page is cramped. If you cannot find the ⋯ menu, turn the phone sideways or choose **Desktop site** in the browser menu.

> [!CAUTION]
> ### ⚠️ Important: switch off key expiry!
> Tailscale asks every device to sign in again after **180 days**. The home device (Pi, PC, old phone) can't do that by itself, so it silently drops off and your switches can't be reached from outside any more.
> **Once:** open the [Tailscale Machines page](https://login.tailscale.com/admin/machines) › the home device › **⋯** › **Disable key expiry**. Works on your phone too.

## Step 4: set up your phone

1. Install **Tailscale** from [Google Play](https://play.google.com/store/apps/details?id=com.tailscale.ipn) and sign in with the **same account**.
2. That is all. Switch Tailscale on when you are away from home.

## Step 5: test it

1. On your phone, turn Wi-Fi off so it uses mobile data.
2. Switch Tailscale on.
3. Open Tasmota Scan & Control and tap a switch.

If the switch reacts, everything works.

## Switch Tailscale on and off from the app

From version 14.7 the app has a **Tailscale card** under the Wi-Fi card.
**The card only appears when the Tailscale app is installed on the phone.**

![Tailscale card in the app: off, on, and when Tailscale does not react](Screenshots/tasmota-tailscale-card.png)

On a real phone, away from home on another Wi-Fi network, with Tailscale on and the scan range set to the home network:

<img src="Screenshots/tasmota-tailscale-away-from-home.jpg" width="300" alt="The app away from home: Tailscale card switched on, scan range set to the home range 10.10.100.x">

- **Status:** shows **Off**, or **On** with your Tailscale address (100.x.x.x).
- **Switch:** turns Tailscale on or off without leaving the app. After switching, the app refreshes your switches.
- **Tap the card** to open the Tailscale app itself.
- **If Tailscale does not react,** the card says so. Tap the card and switch Tailscale on there.

So away from home it is two taps: open the app, switch Tailscale on.

## Using it

- **Away from home:** switch Tailscale on, then use the app as usual. Switches, tiles, scenes, schedules and widgets all work.
- **At home:** you can leave Tailscale on or switch it off.
- **Scan network** away from home works only with the right range, see the warning below. Your saved switches work without scanning.

> [!CAUTION]
> **Scanning away from home:** the app scans the network your phone is on, not your home network.
> Before you tap **Scan network**, tap the range next to *Tasmota switches* and set it to **your home range**, for example **10.10.100.x**.
> Otherwise the scan searches the wrong network and finds nothing.
- **Speed:** switching takes a little longer than at home, because the traffic goes through the home phone.

## What if my internet provider gives my modem a new IP address?

Nothing changes. Tailscale does not use your home address on the internet.

- Both phones connect *out* to Tailscale's servers, and those servers tell them how to reach each other.
- When your internet provider gives your modem a new public IP address, the home phone briefly loses its connection, reconnects by itself and reports its route again. That usually takes seconds to a minute.
- If the phones cannot connect directly, Tailscale passes the traffic through its own relay servers. A bit slower, but it still works.

So there is no dynamic DNS, no fixed IP address and no setting to update. That is one of the advantages over port forwarding or a VPN in the router, where a new public IP address can break the connection.

### When you do have to change something

Only when the address range *inside* your home changes. That is a different thing, for example after the modem is reset to factory settings and your network changes from `10.10.100.x` to `192.168.178.x`. Then:

1. Update the **subnet route** in Tailscale on the home phone, and approve it again in the [admin page](https://login.tailscale.com/admin/machines).
2. Set the scan range in the app to the new range and scan once. The app recognises your switches by their MAC address, so names, groups and schedules stay.

### After a power cut or modem restart

The home phone has to get back on Wi-Fi and Tailscale has to start again. That normally happens by itself, as long as battery use for Tailscale on the home phone is set to **Unrestricted**.

## A PC or Raspberry Pi as the home device

Any computer that is always on and on the home network can be the *home device* instead of a phone.

**Linux (also Raspberry Pi):**
```
curl -fsSL https://tailscale.com/install.sh | sh
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/99-tailscale.conf && sudo sysctl -p /etc/sysctl.d/99-tailscale.conf
sudo tailscale up --advertise-routes=192.168.1.0/24
```
Use your own range from Step 1 instead of `192.168.1.0/24`. Then approve the route (Step 3).

**Windows:** install Tailscale from https://tailscale.com/download, then in a Command Prompt as administrator: `tailscale up --advertise-routes=192.168.1.0/24`, and approve the route (Step 3).

### PC version of the app (and iPhone / iPad)

The [PC version](https://ldijkman.github.io/Tasmota-android-test/#pc-version) shows the same app on a PC. Started with `--lan` it is a **house server**: phones, iPhones and iPads open it in the browser (PIN once).
- On a Linux PC that should **use** the routes of another home device (only a laptop that goes away from home): `sudo tailscale up --accept-routes`, and once `sudo tailscale set --operator=$USER` so the app's Tailscale on/off switch works.
- A PC **at home** (house server): just `sudo tailscale up`, **without** `--accept-routes`. ⚠️ **Not on a PC that stays at home** (like a house server): with `--accept-routes` Linux sends your own switches into Tailscale and nothing is reachable any more. Check: `ip route get <a switch IP>` shows `dev tailscale0`. Fix: `sudo tailscale set --accept-routes=false`. A PC at home does not need it: your phone still reaches it on its Tailscale address (100.x).
- An iPhone away from home: install Tailscale on the iPhone, then open the house server's address (shown by the PC version, with a QR code) in Safari.

## A PC away from home (Windows, Mac, Linux)

Your laptop or PC with the [PC version](https://ldijkman.github.io/Tasmota-android-test/#pc-version) of the app, away from home. A phone, tablet, PC or Pi **at home** must be the subnet router (Steps 1–3 or the section above).

**Windows:** install Tailscale from https://tailscale.com/download and log in with the same account as at home. Tailscale icon by the clock ▸ check that **Use Tailscale subnets** is on.

**Mac:** install Tailscale from the Mac App Store or https://tailscale.com/download and log in. Tailscale icon in the menu bar ▸ check that **Use Tailscale subnets** is on.

**Linux:**
```
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --accept-routes
sudo tailscale set --operator=$USER
```
`--accept-routes` is needed on Linux for a laptop **away from home**; the last line (once) lets the app's Tailscale on/off switch work.

⚠️ **Not on a PC that stays at home** (like a house server): with `--accept-routes` Linux sends your own switches into Tailscale and nothing is reachable any more. Check: `ip route get <a switch IP>` shows `dev tailscale0`. Fix: `sudo tailscale set --accept-routes=false`. A PC at home does not need it: your phone still reaches it on its Tailscale address (100.x).

**Then, on every PC:**
1. Test: open `http://` + the address of one of your switches in the browser (or `ping` it).
2. Start the PC version. Saved switches just work.
3. For **Scan network**, set the range by hand to your home network (for example `192.168.1.x`): "automatic" scans the network the PC is on right now.

More: [PC version README](pc/README.md#away-from-home-tailscale).

## If it does not work

| What you see | What to check |
| --- | --- |
| Switches show "not reachable" | Is Tailscale on, on both phones? Is the home phone on Wi-Fi? |
| Tailscale says On, but no switches are found | The home phone is asleep or off the charger. See the warning below. |
| It worked, then stopped after a while | Android put Tailscale to sleep on the home phone. Set its battery use to Unrestricted and keep it on the charger. |
| It never worked | Was the route approved in step 3? Does the range match your home network from step 1? |
| It works on mobile data but not on someone else's Wi-Fi | That network may use the same address range as your home. Try mobile data there. |
| It stopped after some months | Tailscale asks devices to sign in again from time to time. Open Tailscale on the home phone and sign in. In the admin page you can switch off key expiry for the home phone. |

> [!WARNING]
> **Keep the home phone on the charger.** Off the charger, with the screen off, Android puts the phone into a deep power-saving sleep. Tailscale on your own phone still says **On** and seems to connect, but the home phone no longer passes traffic on, so the app finds **no switches**.
>
> - Keep the home phone on the charger. This is the real fix: Tailscale says running a subnet router on a phone uses a lot of battery and is meant for devices on power.
> - Set battery use for Tailscale to **Unrestricted**: Settings → Apps → Tailscale → Battery.
> - On Samsung, also add Tailscale to **Never sleeping apps**: Settings → Battery → Background usage limits.
> - The [admin page](https://login.tailscale.com/admin/machines) shows whether the home phone is connected, or when it was last seen.
>
> These settings help, but on battery Android may still pause Tailscale after a while.
>
> **Worried about the battery of a phone that is always charging?** Let the phone limit the charge instead of unplugging it. Most recent phones can stop at about 80–85% while staying on the charger:
>
> - **Samsung:** Settings → Battery → **Battery protection** (on older versions: *Protect battery*). *Maximum* stops at 80%.
> - **Pixel and others:** look for *Charging optimization* or *Limit to 80%* under Battery.
>
> The names differ per brand and Android version. Putting the charger on a Tasmota switch with charging periods is not a good alternative: between the periods the home phone falls asleep and remote control stops.

> [!WARNING]
> **Sign-in expires after some months.** Tailscale asks devices to sign in again from time to time. When that happens on the home phone, remote control stops until you open Tailscale on the home phone and sign in.
> To avoid this, switch off key expiry for the home phone: in the [admin page](https://login.tailscale.com/admin/machines), tap the **⋯** menu on the home phone's row and choose **Disable key expiry**.

## Good to know

- **Who can reach your switches:** only devices signed in to your Tailscale account. Family members can get access by signing in with that account, or by being invited to your Tailscale network.
- **The home phone must stay on.** If it is off, loses Wi-Fi or runs out of battery, remote control stops until it is back.
- **Privacy:** the traffic between your phones is encrypted. Tailscale's servers help the devices find each other, but they cannot read the traffic.

## More information

- [Tailscale: Configure a subnet router](https://tailscale.com/kb/1406/quick-guide-subnets?tab=android)
- [Tailscale: Subnet routers](https://tailscale.com/docs/features/subnet-routers?tab=android)
