"""LSC / Tuya camera viewer: shows the camera in your web browser.

Install once:   python -m pip install flask av pillow qrcode tuya-device-sharing-sdk
Start:          python camera_viewer.py
Open:           http://127.0.0.1:5000

The page only works on this computer. The Tuya login is kept in
tuya_login.json next to this file. Keep that file private.
"""
import io
import json
import os
import threading
import time
from pathlib import Path

import av
import qrcode
from flask import Flask, Response, jsonify, request
from tuya_sharing import LoginControl, Manager, SharingTokenListener

CAMERA_IP = "10.10.100.123"
PORT = 5000
MAX_WIDTH = 1280      # smaller = less work for the computer
MAX_FPS = 12
IDLE_SECONDS = 15     # stop the stream when nobody is watching

# Public ID that Home Assistant uses for the Tuya QR login.
CLIENT_ID = "HA_3y9q4ak7g4ephrvke"
SCHEMA = "haauthorize"
CAMERA_TYPES = {"sp", "dghsxj"}
LOGIN_FILE = Path(__file__).resolve().with_name("tuya_login.json")
TOKEN_KEYS = ("t", "uid", "expire_time", "access_token", "refresh_token")

app = Flask(__name__)


class Problem(Exception):
    """An error with a message that is meant for the page."""


# ---------- Tuya ----------
class Tuya(SharingTokenListener):
    def __init__(self):
        self.lock = threading.RLock()
        self.manager = None
        self.pending = None     # (user code, QR token)
        self.saved = None
        if LOGIN_FILE.exists():
            try:
                self.saved = json.loads(LOGIN_FILE.read_text())
                self._connect()
            except (ValueError, KeyError, TypeError):
                self.saved = self.manager = None

    def _connect(self):
        s = self.saved
        self.manager = Manager(CLIENT_ID, s["user_code"], s["terminal_id"],
                               s["endpoint"], s["token_info"], self)

    def _save(self):
        fd = os.open(LOGIN_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(self.saved, f)

    def update_token(self, token_info):
        """The Tuya library calls this after it renews the login."""
        self.saved["token_info"] = {k: token_info.get(k) for k in TOKEN_KEYS}
        self._save()

    def start_login(self, user_code):
        with self.lock:
            r = LoginControl().qr_code(CLIENT_ID, SCHEMA, user_code)
            if not r.get("success"):
                raise Problem("Tuya refused the User Code: " + str(r.get("msg", "unknown error")))
            token = r["result"]["qrcode"]
            self.pending = (user_code, token)
        q = qrcode.QRCode(border=3, box_size=8)
        q.add_data("tuyaSmart--qrLogin?token=" + token)
        buf = io.BytesIO()
        q.make_image().save(buf)
        return buf.getvalue()

    def finish_login(self):
        with self.lock:
            if not self.pending:
                raise Problem("Get a QR code first.")
            user_code, token = self.pending
            ok, info = LoginControl().login_result(token, CLIENT_ID, user_code)
            if not ok:
                return False
            self.saved = {"user_code": user_code,
                          "terminal_id": info["terminal_id"],
                          "endpoint": info["endpoint"],
                          "token_info": {k: info.get(k) for k in TOKEN_KEYS}}
            self.pending = None
            self._save()
            self._connect()
            return True

    def logout(self):
        with self.lock:
            if self.manager:
                try:
                    self.manager.unload()
                except Exception as e:
                    print("Tuya logout:", e)
            self.manager = self.saved = None
            LOGIN_FILE.unlink(missing_ok=True)

    def cameras(self):
        with self.lock:
            if not self.manager:
                raise Problem("Log in to Tuya first.")
            self.manager.update_device_cache()
            return [{"id": d.id, "name": d.name, "online": bool(d.online),
                     "camera": d.category in CAMERA_TYPES}
                    for d in self.manager.device_map.values()]

    def stream_url(self, device_id):
        with self.lock:
            if not self.manager:
                raise Problem("Log in to Tuya first.")
            url = self.manager.get_device_stream_allocate(device_id, "rtsp")
        if not url:
            raise Problem("Tuya gave no video address for this camera.")
        return url


# ---------- Video ----------
def explain(e):
    if isinstance(e, av.error.ConnectionRefusedError):
        return "Connection refused: the RTSP port is closed on the camera."
    if isinstance(e, av.error.HTTPUnauthorizedError):
        return "Wrong username or password (401)."
    if isinstance(e, av.error.HTTPNotFoundError):
        return "The camera answered, but this path does not exist (404)."
    if isinstance(e, (av.error.ExitError, av.error.TimeoutError)):
        return "No answer in time. Check the IP address and the network."
    return "Video error: " + (getattr(e, "strerror", None) or type(e).__name__)


class Player:
    """Reads one stream in the background and keeps the newest picture."""

    def __init__(self, url):
        self.url = url
        self.cond = threading.Condition()
        self.jpeg = None
        self.count = 0
        self.state = "connecting"
        self.message = "Connecting..."
        self.stopped = False
        self.last_view = time.monotonic()
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self.stopped = True

    def _run(self):
        state, message = "stopped", "The stream ended."
        try:
            with av.open(self.url, options={"rtsp_transport": "tcp"}, timeout=(12, 12)) as src:
                if not src.streams.video:
                    raise Problem("The stream has no video.")
                video = src.streams.video[0]
                video.thread_type = "AUTO"
                next_at = 0
                for frame in src.decode(video):
                    now = time.monotonic()
                    if self.stopped:
                        message = "Stopped."
                        break
                    if now - self.last_view > IDLE_SECONDS:
                        message = "Stopped because nobody was watching."
                        break
                    if now < next_at:
                        continue
                    next_at = now + 1 / MAX_FPS
                    w = min(frame.width, MAX_WIDTH) // 2 * 2
                    h = round(frame.height * w / frame.width) // 2 * 2
                    buf = io.BytesIO()
                    frame.to_image(width=w, height=h).save(buf, "JPEG", quality=80)
                    with self.cond:
                        self.jpeg = buf.getvalue()
                        self.count += 1
                        self.state = "playing"
                        self.message = f"Playing ({frame.width} x {frame.height})"
                        self.cond.notify_all()
        except Problem as e:
            state, message = "error", str(e)
        except Exception as e:
            state, message = "error", explain(e)
        with self.cond:
            self.stopped = True
            self.state, self.message = state, message
            self.cond.notify_all()

    def frames(self):
        seen = 0
        while True:
            with self.cond:
                self.cond.wait_for(lambda: self.count != seen or self.stopped, timeout=5)
                self.last_view = time.monotonic()
                if self.stopped:
                    return
                if self.count == seen:
                    continue
                seen, jpeg = self.count, self.jpeg
            yield (b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                   + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n")


tuya = Tuya()
player = None
player_lock = threading.Lock()


def play(url):
    global player
    with player_lock:
        if player:
            player.stop()
        player = Player(url)


# ---------- Web page ----------
@app.before_request
def only_this_page():
    """Keep other websites away from the camera."""
    if request.host not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
        return "Not allowed", 403
    if request.path != "/" and request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin":
        return "Not allowed", 403
    if request.method == "POST" and not request.is_json:
        return "Not allowed", 403


@app.errorhandler(Exception)
def on_error(e):
    code = getattr(e, "code", None)
    if isinstance(code, int) and 400 <= code < 600:
        return jsonify(error=str(e)), code
    if isinstance(e, Problem):
        return jsonify(error=str(e)), 400
    app.logger.exception("Request failed")
    return jsonify(error=f"{type(e).__name__}: {e}"), 500


def field(name):
    return str((request.get_json() or {}).get(name, "")).strip()


@app.get("/")
def index():
    return PAGE.replace("__IP__", CAMERA_IP)


@app.get("/api/state")
def state():
    p = player
    return jsonify(loggedIn=tuya.manager is not None,
                   state=p.state if p else "idle",
                   message=p.message if p else "Nothing playing yet.")


@app.post("/api/login")
def login():
    code = field("code")
    if not code.isalnum():
        raise Problem("Enter the User Code from the app.")
    return Response(tuya.start_login(code), mimetype="image/png")


@app.post("/api/login/check")
def login_check():
    return jsonify(ok=tuya.finish_login())


@app.post("/api/logout")
def logout():
    if player:
        player.stop()
    tuya.logout()
    return jsonify(ok=True)


@app.get("/api/cameras")
def cameras():
    return jsonify(tuya.cameras())


@app.post("/api/play/tuya")
def play_tuya():
    play(tuya.stream_url(field("id")))
    return jsonify(ok=True)


@app.post("/api/play/rtsp")
def play_rtsp():
    url = field("url")
    if not url.lower().startswith(("rtsp://", "rtsps://")):
        raise Problem("The address must start with rtsp://")
    play(url)
    return jsonify(ok=True)


@app.post("/api/stop")
def stop():
    if player:
        player.stop()
    return jsonify(ok=True)


@app.get("/video")
def video():
    if not player:
        return "Nothing playing", 404
    return Response(player.frames(), mimetype="multipart/x-mixed-replace; boundary=frame",
                    headers={"Cache-Control": "no-store"})


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Camera viewer</title>
<style>
:root{color-scheme:light dark}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{font:16px/1.5 system-ui,sans-serif;max-width:900px;margin:0 auto;padding:20px}
h1{font-size:1.5rem;margin:0 0 12px} h2{font-size:1.15rem;margin:28px 0 8px}
#screen{background:#000;aspect-ratio:16/9;width:100%}
#screen img{width:100%;height:100%;object-fit:contain;display:block}
input{font:inherit;padding:8px;width:100%;margin:4px 0 10px}
button{font:inherit;padding:8px 14px;cursor:pointer}
.cam{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:10px 0;border-top:1px solid #8886}
#qr{display:block;width:260px;max-width:100%;margin:12px 0}
#status{min-height:1.5em;margin:10px 0}
</style></head><body>
<h1>Camera viewer</h1>
<div id="screen"><img id="video" alt="Live camera picture" hidden></div>
<div id="status" role="status"></div>
<button id="stop">Stop</button>

<h2>Tuya camera</h2>
<div id="loggedOut">
  <p>In the Tuya Smart or Smart Life app, open Me, the gear icon, then Account and Security. The User Code is at the bottom.</p>
  <label>User Code<input id="code" autocomplete="off"></label>
  <button id="login">Show QR code</button>
  <div id="scan" hidden>
    <img id="qr" alt="QR code for the Tuya app">
    <p>In the app, tap +, then Scan, and confirm the login.</p>
  </div>
</div>
<div id="loggedIn" hidden>
  <div id="cams"></div>
  <p><button id="refresh">Refresh list</button> <button id="logout">Log out</button></p>
</div>

<h2>Direct RTSP address</h2>
<label>Address<input id="url" value="rtsp://__IP__:8554/main" autocomplete="off"></label>
<button id="direct">Play</button>

<script>
const $ = id => document.getElementById(id);
let polling = 0, watching = false;
const say = t => { $('status').textContent = t; };

async function api(path, body) {
  const r = await fetch(path, body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    throw new Error(e.error || 'Error ' + r.status);
  }
  return r;
}
const run = fn => async () => { try { await fn(); } catch (e) { say(e.message); } };

function showLogin(on) { $('loggedIn').hidden = !on; $('loggedOut').hidden = on; }

async function start(path, body) {
  say('Connecting...');
  watching = false;
  $('video').hidden = true;
  await api(path, body);
  $('video').src = '/video?t=' + Date.now();
  watching = true;
}

async function listCameras() {
  $('cams').textContent = 'Loading cameras...';
  let all;
  try { all = await (await api('/api/cameras')).json(); }
  catch (e) { $('cams').textContent = e.message; return; }
  const list = all.filter(d => d.camera);
  $('cams').textContent = list.length ? '' :
    'No camera found among ' + all.length + ' device(s). Pair it in the same app and account, then refresh.';
  for (const d of list) {
    const row = document.createElement('div'); row.className = 'cam';
    const name = document.createElement('span');
    name.textContent = d.name + (d.online ? '' : ' (offline)');
    const b = document.createElement('button'); b.textContent = 'Play';
    b.onclick = run(() => start('/api/play/tuya', {id: d.id}));
    row.append(name, b); $('cams').append(row);
  }
}

$('login').onclick = run(async () => {
  const mine = ++polling;
  $('scan').hidden = true;
  const blob = await (await api('/api/login', {code: $('code').value.trim()})).blob();
  $('qr').src = URL.createObjectURL(blob);
  $('scan').hidden = false;
  say('Waiting for the scan...');
  for (let i = 0; i < 60; i++) {
    await new Promise(r => setTimeout(r, 2000));
    if (mine !== polling) return;
    if ((await (await api('/api/login/check', {})).json()).ok) {
      $('scan').hidden = true; showLogin(true); say('Logged in.');
      return listCameras();
    }
  }
  $('scan').hidden = true;
  say('The QR code expired. Press Show QR code again.');
});
$('refresh').onclick = run(listCameras);
$('logout').onclick = run(async () => { await api('/api/logout', {}); watching = false; $('video').hidden = true; showLogin(false); say('Logged out.'); });
$('direct').onclick = run(() => start('/api/play/rtsp', {url: $('url').value.trim()}));
$('stop').onclick = run(() => api('/api/stop', {}));

setInterval(async () => {
  if (!watching) return;
  try {
    const s = await (await api('/api/state')).json();
    if (!watching) return;
    say(s.message);
    $('video').hidden = s.state !== 'playing';
    if (s.state === 'error' || s.state === 'stopped') { watching = false; $('video').removeAttribute('src'); }
  } catch (e) { say('The Python program is not running.'); }
}, 1000);

(async () => {
  const s = await (await api('/api/state')).json();
  showLogin(s.loggedIn);
  if (s.loggedIn) listCameras();
})().catch(e => say(e.message));
</script></body></html>"""

if __name__ == "__main__":
    print(f"\nOpen http://127.0.0.1:{PORT} in your browser. Press Ctrl+C to quit.\n")
    app.run("127.0.0.1", PORT, threaded=True)
