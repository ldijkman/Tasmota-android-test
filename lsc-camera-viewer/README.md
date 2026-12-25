# LSC camera viewer

Shows an LSC Smart Connect / Tuya camera (Action) in the web browser of your PC. One Python file, no Home Assistant, go2rtc or VLC needed.

## Start (Linux)

```
python3 -m venv camenv
camenv/bin/python -m pip install flask av pillow qrcode tuya-device-sharing-sdk
camenv/bin/python camera_viewer.py
```

Then open http://127.0.0.1:5000 on the same PC. If the `venv` line fails: `sudo apt install python3-venv`.

## Show the camera

1. Pair the camera in the **Tuya Smart** or **Smart Life** app.
2. In the app: **Me › gear icon › Account and Security**, copy the **User Code**.
3. Enter it on the page, press **Show QR code**, scan it with the app (**+ › Scan**).
4. Press **Play**.

If the camera has RTSP open, you can also use the **Direct RTSP address** box.

## Good to know

- No sound. The Tuya way needs internet.
- It uses Home Assistant's public Tuya ID, so it can stop working if Tuya or Home Assistant changes that.
- `tuya_login.json` is your Tuya login. Never share or commit it (it is in `.gitignore`).
- The page only opens on the PC that runs it.

## Files

- `camera_viewer.py`: the program, with the web page inside
- `lsc-camera-test.html`: the earlier test page (needs go2rtc or VLC)
- `conversation.md`: the chat with Claude that made this
