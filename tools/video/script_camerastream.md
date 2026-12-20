# Video: Camera Stream, an old phone as a live camera (no cloud)

Pictures: drawn phone + diagrams (render_camerastream.py), the app filmed by `film_camerastream.py`
(demo; 10.10.100.118:8080 answers with the old phone's real night picture), Lubèrth's screenshots
`site/img/cam-oldphone-screen.jpg` and `cam-oldphone-tile.jpg` (20 Dec 2026).

| # | scene | on screen | voice (Kokoro af_heart, speed 0.9) |
|---|-------|-----------|------------------------------------|
| 1 | intro | title card + drawn phone | Got an old phone in a drawer? Turn it into a live camera for your home. Free, no cloud, no account, and no ads. This is Camera Stream. |
| 2 | drawer | card | Almost everybody has one. Too slow for today's apps, and the battery is tired. But it still has a good camera, Wi-Fi, and a charger. That is all a camera needs. |
| 3 | how | animated: phone, Wi-Fi, viewers | How does it work? The phone films with its camera, and turns each picture into a small photo. A tiny web server inside the app sends those photos, one after the other, over your own Wi-Fi. That is called M J P E G. A stream of photos, like a flip book. Nothing goes to the internet. |
| 4 | screen | drawn phone with the green address box | Open Camera Stream on the old phone. The screen shows its addresses. Slash stream is the live picture. Slash snapshot dot J P G is one photo. The port is eight thousand eighty. |
| 5 | browser | drawn browser with the camera page | Type that address in a browser on your home network, and there is the camera page. V L C, Home Assistant, Frigate and Motion can use the stream too. |
| 6 | add | app filmed: Cameras, Add by address | Now our app, Shelly and Tasmota Scan and Control. Open the menu, and tap Cameras. Open Add a camera by its address. Type a name, and the stream address. Tap Add. And there it is, live. |
| 7 | cards | app filmed: card in Garden, live, tile | The old phone now has a card next to your switches, with a fresh photo every fifteen seconds. Put it in a group, like Garden. Tap the picture for live video. And in Tiles, it gets a big tile. |
| 8 | real | Lubèrth's screenshots | This is real. Two E S P thirty-two cameras, and the old phone at the bottom, live on one screen. And the old phone as a tile, between the lamps. |
| 9 | smart | animated: watchers 0 and 1 | Old phones are slow, so Camera Stream is careful. It only makes photos while somebody watches, or just asked for a snapshot. Nobody watching? Then it rests. And the screen dims after thirty seconds. Tap it to wake it up. |
| 10 | old | timeline 2010 to 2026 | It runs on Android two point three and newer. That is phones from twenty ten! And it still runs on Android fourteen. The whole app is only fifty-four kilobytes. |
| 11 | safe | card | Only devices on your home network can watch. Away from home, use Tailscale, still no cloud. There is no password, so never open the port on your router. |
| 12 | tips | card | Some tips. The camera works while the app is open on the screen. Keep the phone on the charger, out of the sun, and check the battery now and then. Old batteries can swell. In the settings, pick the camera, the resolution, the picture quality and the rotation. |
| 13 | build | card | Camera Stream is open source, on GitHub. Every change is built by GitHub Actions, signed with our own key, and the A P K appears under Releases. |
| 14 | thanks | card | It is a fork of Camera Serve, made by Sasha Kotlyar in twenty sixteen. Thank you, Sasha! We gave it a new build, new addresses, screen dimming, and made it fit our app. |
| 15 | outro | download, website, Claude | Download it on GitHub, at el dike-mun, slash camera stream. Made by Loo-bairt Dike-mun. Built together with Claude, by Anthropic. |
