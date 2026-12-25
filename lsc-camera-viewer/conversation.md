# Conversation: LSC camera in the browser

Lubèrth and Claude, 25 December 2026. Lubèrth's messages are as he typed them, except the long first one. Claude's answers are shortened. The camera invite link is left out because this repo is public.

**Lubèrth (19:57):** *(pasted a text about RTSP on the LSC Smart Connect 1080p: try ports 8554 / 554, else go2rtc with Tuya, else an SD card patch)* Can we test it in html page 10.10.100.123

**Claude:** Browsers can't play RTSP directly, something has to convert it. Made `lsc-camera-test.html`, which plays the stream through go2rtc.

**Lubèrth (20:41):** l.dijkman invites you to use LSC Smart Connect 1080P IP Indoor Mini. *(invite link removed)*

**Claude:** Did not open the invite, because it gives access to the camera. For the Indoor Mini, the Tuya route is the most likely to work. Custom firmware exists for item 3215672.3 (Anyka AK3918AV130), but it is not known if the Mini has the same hardware, so don't flash it yet.

**Lubèrth (20:46):** rtsp in browser?

**Claude:** Not directly. Camera → go2rtc → browser works.

**Lubèrth (20:47):** html with rtsp:// ?

**Claude:** `<video src="rtsp://…">` does not work. `<a href="rtsp://…">` can open VLC. An `<iframe>` with go2rtc's `stream.html` plays inside the page.

**Lubèrth (20:48):** yes but your example html page

**Claude:** That page hands the address to go2rtc. Added the `/main` address and an "Open in VLC" link.

**Lubèrth (21:07):** home assitan tuya integration

**Claude:** Home Assistant's official Tuya integration logs in with a User Code and a QR code from the Tuya Smart or Smart Life app. Other LSC cameras gave mixed results: some had live video, one did not.

**Lubèrth (21:08):** can you make html python to do the same

**Claude:** Made `camera_viewer.py`: the same Tuya QR login, plus a box for a direct RTSP address, with the video shown in a web page. Tested with a simulated 1080p RTSP camera and a stand-in for the Tuya login, not with a real Tuya account.

**Lubèrth (21:11):** pythn3

**Claude:** Gave the `python3` commands, and the `venv` way for newer Linux.

**Lubèrth (21:14):** dld@dld-Think:~$ cd ../download
bash: cd: ../download: No such file or directory

**Claude:** The folder is `~/Downloads`.

**Lubèrth (21:18):** it is ammazing

**Claude:** Great! Explained how to start it again, and offered phone viewing with a password, a snapshot button, recording and automatic start.

**Lubèrth (21:19):** i want to add this to my repo

**Lubèrth (21:19):** make a new dir and store tis conversation and files there

**Claude:** Made this folder.
