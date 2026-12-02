#!/usr/bin/env python3
# Shelly & Tasmota Scan & Control, PC version
# Copyright (C) 2026 Dirk Lubèrth Dijkman (https://github.com/ldijkman/Tasmota-android-test)
# Written together with Claude, by Anthropic.
# New nerd item: the app on your PC (untested) https://ldijkman.github.io/Tasmota-android-test/#pc-version
#
# This program is free software: you can redistribute it and/or modify it under the terms of the
# GNU General Public License version 3, as published by the Free Software Foundation (see LICENSE).
# It is distributed WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
# FITNESS FOR A PARTICULAR PURPOSE. See https://www.gnu.org/licenses/gpl-3.0.html
"""
Shelly & Tasmota Scan & Control, for the PC (Windows, Linux, Mac).

The same screen as the Android app, in your browser. This small program does what a
browser may not do by itself: scan your network for Shellys and Tasmotas, and pass
the commands to them. Only the Python standard library is used: nothing to install.

    python3 scan-control.py            opens the app in your browser
    python3 scan-control.py --no-open  only starts it (open http://127.0.0.1:8800 yourself)
    python3 scan-control.py --port 8801

The app itself (index.html) comes from GitHub and is kept in a cache folder, so you
always get the newest version; without internet the cached copy is used.
Free, no cloud, no account. https://ldijkman.github.io/Tasmota-android-test/
"""
import argparse, concurrent.futures as cf, hashlib, hmac, ipaddress, json, os, platform, re, secrets, shutil, socket
import urllib.parse
import subprocess, sys, threading, time, urllib.error, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = '1.4'
RAW = 'https://raw.githubusercontent.com/ldijkman/Tasmota-android-test/main/plafond-led-app/app/src/main/assets/'
APP_FILES = ['index.html', 'thermostat-script.js']
UA = 'TasmotaScanControl/PC-' + VERSION
TOKEN = secrets.token_urlsafe(24)          # only the page we serve knows it: other web pages can't use this program
HERE = os.path.dirname(os.path.abspath(sys.argv[0]))
CACHE = os.path.join(os.path.expanduser('~'), '.scan-control')
FILES = {}                                  # name -> bytes
LOCAL = ''                                  # --local DIR
LAN = False                                 # --lan: the house server
APP_DATE = ''


# ---------- the app files ----------
def load_app():
    """Newest index.html from GitHub (cached); a copy next to this program wins (handy for testing)."""
    global APP_DATE
    os.makedirs(CACHE, exist_ok=True)
    for name in APP_FILES:
        if LOCAL:   # --local DIR: use the app files from that folder (for testing)
            local = os.path.join(LOCAL, name)
            if os.path.isfile(local):
                FILES[name] = open(local, 'rb').read(); APP_DATE = 'local copy'; continue
        cached = os.path.join(CACHE, name)
        try:
            req = urllib.request.Request(RAW + name + '?t=' + str(int(time.time())), headers={'User-Agent': UA})
            data = urllib.request.urlopen(req, timeout=15).read()
            open(cached, 'wb').write(data); FILES[name] = data; APP_DATE = APP_DATE or time.strftime('%Y-%m-%d')
        except Exception as e:
            if os.path.isfile(cached):
                FILES[name] = open(cached, 'rb').read()
                APP_DATE = APP_DATE or time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(cached))) + ' (offline copy)'
            elif name == 'index.html':
                sys.exit('Could not download the app (%s) and there is no copy yet. Check the internet connection.' % e)
    html = FILES['index.html'].decode('utf-8', 'replace')
    if 'window.Tasmota' not in html or 'Scan' not in html:
        sys.exit('The app file is not the Scan & Control app. Delete the folder %s and start again.' % CACHE)
    # served over http://, the app would think it runs on the Termux mini-server: use the bridge instead
    html = html.replace("if (location.protocol === 'http:') return `/cm?", "if (!APP && location.protocol === 'http:') return `/cm?")
    boot = ('<script>window.__PC=%s</script><script src="/pc-bridge.js"></script>\n<script>'
            % json.dumps({'token': TOKEN, 'version': 'PC ' + VERSION, 'date': APP_DATE or '?', 'lan': LAN}))
    html = html.replace('<script>', boot, 1)
    html = html.replace('<title>', '<title>PC · ', 1)
    FILES['index.html'] = html.encode('utf-8')


BRIDGE_JS = r"""
// PC bridge: stands in for the Android app (window.Tasmota) and asks the Python program to talk to the switches
(function () {
  const PC = window.__PC || {}, T = PC.token;
  const reply = (id, ok, txt) => { const b = new TextEncoder().encode(String(txt)); let s = ''; b.forEach(c => s += String.fromCharCode(c));
    if (window.__tasCb) window.__tasCb(id, ok, btoa(s)); };
  async function api(path, obj, id) {
    try {
      const r = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify(obj) });
      const j = await r.json(); reply(id, !!j.ok, j.body == null ? '' : j.body);
    } catch (e) { reply(id, false, 'PC program not reachable: ' + e); }
  }
  let hints = '', wifi = null, wifiT = 0, lock = null, ts = null, tsT = 0;
  if (PC.lan) {
    // House server: switches, groups, scenes and icons are shared by every device; view settings stay per device
    const SHARE = k => /^(tas_(devs|devs_ordered|groups|my_icons|pw|scenes|kwh_price|range|name|ip|show_off|thlock)|hv_devs_(?!open$).+)$/.test(k);
    const ls = window.localStorage, P = Storage.prototype, oSet = P.setItem, oRem = P.removeItem;
    let pend = {}, tmr = 0;
    const push = (o, all) => fetch('/api/store', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify({ set: o, all: !!all }) }).catch(() => {});
    const getStore = () => { try { const x = new XMLHttpRequest(); x.open('GET', '/api/store', false); x.setRequestHeader('X-PC-Token', T); x.send(); return x.status === 200 ? JSON.parse(x.responseText || '{}') : null; } catch (e) { return null; } };
    const mine = () => { const o = {}; for (let i = 0; i < ls.length; i++) { const k = ls.key(i); if (SHARE(k)) o[k] = ls.getItem(k); } return o; };
    const st = getStore();
    if (st) {
      if (!Object.keys(st).length) push(mine(), true);                    // first device: its setup becomes the shared one
      else {
        Object.keys(mine()).forEach(k => { if (!(k in st)) oRem.call(ls, k); });
        Object.keys(st).forEach(k => { if (SHARE(k)) oSet.call(ls, k, st[k]); });
      }
    }
    const q = (k, v) => { pend[k] = v; clearTimeout(tmr); tmr = setTimeout(() => { const o = pend; pend = {}; push(o); }, 400); };
    P.setItem = function (k, v) { oSet.call(this, k, v); if (this === ls && SHARE(k)) q(k, String(v)); };
    P.removeItem = function (k) { oRem.call(this, k); if (this === ls && SHARE(k)) q(k, null); };
    // back to this tab: changed on another device? then reload
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState !== 'visible' || Object.keys(pend).length) return;
      const s2 = getStore(), m = mine(); if (!s2) return;
      const ks = new Set([...Object.keys(s2), ...Object.keys(m)]);
      for (const k of ks) if (SHARE(k) && s2[k] !== m[k]) { location.reload(); return; }
    });
  }
  window.Tasmota = {
    get(url, id) { api('/api/get', { url }, id); },
    post(url, body, id) { api('/api/post', { url, body }, id); },
    scan(id) { this.scanRange('', id); },
    scanRange(range, id) { api('/api/scan', { range, hints }, id); },
    scanHints(csv) { hints = csv || ''; },
    wifiInfo() {
      if (!wifi || Date.now() - wifiT > 4000) {
        try { const x = new XMLHttpRequest(); x.open('GET', '/api/wifi', false); x.setRequestHeader('X-PC-Token', T); x.send(); wifi = x.responseText; } catch (e) { wifi = wifi || '{}'; }
        wifiT = Date.now();
      }
      return wifi;
    },
    appInfo() { return JSON.stringify({ version: PC.version, code: 0, date: PC.date }); },
    location(id) {
      if (!navigator.geolocation) return reply(id, false, 'off');
      navigator.geolocation.getCurrentPosition(p => reply(id, true, JSON.stringify({ lat: p.coords.latitude, lon: p.coords.longitude, acc: Math.round(p.coords.accuracy) })),
        e => reply(id, false, e && e.code === 1 ? 'noperm' : 'off'), { timeout: 20000, maximumAge: 1800000 });
    },
    openUrl(url) { window.open(url, '_blank', 'noopener'); },
    openWifi() {}, fixName() {},
    pendingLink() {
      const h = (location.hash || '').slice(1).toLowerCase();
      if (!['thermostat', 'tiles', 'scenes', 'history'].includes(h)) return '';
      try { history.replaceState(null, '', location.pathname); } catch (e) {}
      return h;
    },
    keepScreenOn(on) {
      try { if (on && navigator.wakeLock) navigator.wakeLock.request('screen').then(l => lock = l).catch(() => {}); else if (lock) { lock.release(); lock = null; } } catch (e) {}
    },
    fullscreen(on) { try { if (on) document.documentElement.requestFullscreen().catch(() => {}); else if (document.fullscreenElement) document.exitFullscreen(); } catch (e) {} },
    tailscaleInfo() {
      if (!ts || Date.now() - tsT > 2500) {
        try { const x = new XMLHttpRequest(); x.open('GET', '/api/ts', false); x.setRequestHeader('X-PC-Token', T); x.send(); ts = x.responseText; } catch (e) { ts = ts || '{}'; }
        tsT = Date.now();
      }
      return ts;
    },
    tailscale(on) { tsT = 0; fetch('/api/tsset', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify({ on: !!on }) }).then(() => tsT = 0).catch(() => {}); },
    openTailscale() { window.open('https://login.tailscale.com/admin/machines', '_blank', 'noopener'); },
    isHomeApp() { return false; }
  };
})();
"""


# ---------- talking to the switches ----------
def allowed(url):
    """http only to addresses in the home network (and Tailscale); https anywhere (Google Sheets, GitHub, icons)."""
    m = re.match(r'^(https?)://(\[[^\]]+\]|[^/:?#]+)', url or '', re.I)
    if not m: return False
    if m.group(1).lower() == 'https': return True
    host = m.group(2).strip('[]')
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host.endswith('.local') or '.' not in host          # mDNS or a plain hostname on the LAN
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip in ipaddress.ip_network('100.64.0.0/10')


def http(url, body=None, connect=4.0, read=6.0):
    """Returns (status, text). Errors are raised, like the Android app reports them."""
    data = None if body is None else body.encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'User-Agent': UA, **({'Content-Type': 'application/json'} if data else {})})
    try:
        with urllib.request.urlopen(req, timeout=max(connect, read)) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')


def do_get(url, body=None):
    if not allowed(url): return {'ok': False, 'body': 'Blocked: only addresses in your own network (or https)'}
    try:
        web = url.lower().startswith('https://')
        code, txt = http(url, body, *( (10, 30) if web else (4, 15 if body is not None else 6) ))
        return {'ok': code < 400, 'body': txt if code < 400 else 'HTTP %d %s' % (code, txt)}
    except Exception as e:
        return {'ok': False, 'body': exc_text(e)}


def exc_text(e):
    r = getattr(e, 'reason', None)
    if isinstance(r, socket.timeout) or isinstance(e, socket.timeout): return 'java.net.SocketTimeoutException: ' + str(e)
    return '%s: %s' % (type(r or e).__name__, r or e)


# ---------- scanning ----------
def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('10.255.255.255', 1)); ip = s.getsockname()[0]; s.close(); return ip
    except Exception:
        return '127.0.0.1'


def parse_range(r):
    r = (r or '').strip().lower()
    if not r or r == 'auto':
        ip = local_ip(); return ip[:ip.rfind('.') + 1], 1, 254
    m = re.match(r'^(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?:\.(?:x|\*|0/24|(\d{1,3})(?:\s*-\s*(\d{1,3}))?))?(?:/24)?$', r)
    if not m or any(int(m.group(g)) > 255 for g in (1, 2, 3)): return None
    a, b = 1, 254
    if m.group(4):
        a = int(m.group(4)); b = int(m.group(5)) if m.group(5) else a
        if a < 1 or b > 254 or a > b: return None
    return '%s.%s.%s.' % m.group(1, 2, 3), a, b


SLOW = object()


def port_open(ip, t):
    try:
        with socket.create_connection((ip, 80), timeout=t): return True
    except socket.timeout:
        return None                      # no answer in time
    except OSError:
        return False                     # refused / unreachable: nothing there


def probe(ip, connect, read, hints):
    po = port_open(ip, connect)
    if not po: return SLOW if (po is None and ip in hints) else None
    try:
        code, txt = http('http://%s/cm?cmnd=Status' % ip, None, connect, read)
    except Exception as e:
        return SLOW if 'timed out' in str(e).lower() else None
    o = {'ip': ip, 'kind': 'tasmota'}
    if code == 401:
        if 'password' not in txt: return None
        o['protected'] = True; return o
    st = None
    try: st = json.loads(txt).get('Status')
    except Exception: pass
    if not isinstance(st, dict): return shelly_probe(ip, connect, read)
    fn = st.get('FriendlyName') or []
    o.update(name=st.get('DeviceName', ''), topic=st.get('Topic', ''), friendly=fn[0] if fn else '',
             power='' if st.get('Power') is None else str(st.get('Power')))
    return o


def shelly_probe(ip, connect, read):
    try:
        code, txt = http('http://%s/shelly' % ip, None, connect, read)
        if code != 200: return None
        j = json.loads(txt)
        if 'mac' not in j or not ('type' in j or 'gen' in j): return None
        gen = int(j.get('gen', 1) or 1)
        model = (j.get('app') or j.get('model') or 'Shelly') if gen >= 2 else j.get('type', 'Shelly')
        mac = re.sub(r'[^0-9A-Fa-f]', '', str(j.get('mac', ''))).upper()
        o = {'ip': ip, 'kind': 'shelly', 'gen': gen, 'model': model, 'name': j.get('id', model) if gen >= 2 else model,
             'friendly': '' if j.get('name') in (None, 'null') else j.get('name'),
             'protected': bool(j.get('auth') or j.get('auth_en')), 'comp': shelly_comp(ip, gen, model, connect, read)}
        if len(mac) == 12: o['mac'] = ':'.join(mac[i:i + 2] for i in range(0, 12, 2))
        return o
    except Exception:
        return None


def shelly_comp(ip, gen, model, connect, read):
    if gen < 2:
        t = model.upper(); return 'g1light' if t.startswith(('SHBDUO', 'SHVIN')) else 'switch'
    try:
        code, txt = http('http://%s/rpc/Shelly.GetStatus' % ip, None, connect, max(read, 1.5))
        s = json.loads(txt) if code == 200 else {}
        for c in ('switch', 'rgbcct', 'cct', 'rgbw', 'rgb', 'light'):
            if c + ':0' in s: return c
    except Exception:
        pass
    return 'switch'


def do_scan(rng, hints):
    p = parse_range(rng)
    if not p: return {'ok': False, 'body': 'Invalid range: ' + str(rng)}
    prefix, a, b = p
    hints = set(h.strip() for h in (hints or '').split(',') if h.strip())
    found, ips = [], [prefix + str(i) for i in range(a, b + 1)]
    for rnd in (1, 2):
        if not ips: break
        connect, read = (1.5, 3) if rnd == 1 else (3, 5)
        with cf.ThreadPoolExecutor(64 if rnd == 1 else 24) as pool:
            res = list(pool.map(lambda ip: probe(ip, connect, read, hints), ips))
        slow = []
        for ip, r in zip(ips, res):
            if isinstance(r, dict): found.append(r)
            elif r is SLOW: slow.append(ip)
        ips = slow
    label = prefix + '0/24' if (a, b) == (1, 254) else prefix + str(a) if a == b else '%s%d–%d' % (prefix, a, b)
    return {'ok': True, 'body': json.dumps({'subnet': label, 'devices': found})}


# ---------- Wi-Fi name (best effort) ----------
_wifi = {'t': 0, 'ssid': ''}


def ssid():
    if time.time() - _wifi['t'] < 30: return _wifi['ssid']
    s = ''
    try:
        sysname = platform.system()
        if sysname == 'Windows':
            out = subprocess.run(['netsh', 'wlan', 'show', 'interfaces'], capture_output=True, text=True, timeout=5,
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout
            m = re.search(r'^\s*SSID\s*:\s*(.+)$', out, re.M); s = m.group(1).strip() if m else ''
        elif sysname == 'Darwin':
            out = subprocess.run(['networksetup', '-getairportnetwork', 'en0'], capture_output=True, text=True, timeout=5).stdout
            s = out.split(':', 1)[1].strip() if 'Network:' in out else ''
        elif shutil.which('nmcli'):
            out = subprocess.run(['nmcli', '-t', '-f', 'active,ssid', 'dev', 'wifi'], capture_output=True, text=True, timeout=5).stdout
            s = next((l.split(':', 1)[1] for l in out.splitlines() if l.startswith('yes:')), '')
        elif shutil.which('iwgetid'):
            s = subprocess.run(['iwgetid', '-r'], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        pass
    _wifi.update(t=time.time(), ssid=s)
    return s


def wifi_info():
    s = ssid()
    return json.dumps({'ssid': s or 'Network of this PC', 'ip': local_ip(), 'status': 'ok', 'perm': True, 'loc': True})


# ---------- Tailscale (optional): status for the app's Tailscale card, and on/off ----------
def ts_exe():
    exe = shutil.which('tailscale')
    if not exe and platform.system() == 'Windows':
        for base in (os.environ.get('PROGRAMFILES', ''), os.environ.get('PROGRAMFILES(X86)', '')):
            c = os.path.join(base, 'Tailscale', 'tailscale.exe')
            if os.path.isfile(c): exe = c; break
    if not exe and platform.system() == 'Darwin' and os.path.isfile('/Applications/Tailscale.app/Contents/MacOS/Tailscale'):
        exe = '/Applications/Tailscale.app/Contents/MacOS/Tailscale'
    return exe


_ts = {'t': 0, 'v': '{"installed":false}'}


def ts_info():
    if time.time() - _ts['t'] < 2.5: return _ts['v']
    exe, o = ts_exe(), {'installed': False, 'on': False, 'ip': ''}
    if exe:
        o['installed'] = True
        try:
            out = subprocess.run([exe, 'status', '--json'], capture_output=True, text=True, timeout=4,
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout
            j = json.loads(out or '{}')
            ips = [i for i in ((j.get('Self') or {}).get('TailscaleIPs') or []) if '.' in i]
            o['on'] = j.get('BackendState') == 'Running'
            o['ip'] = ips[0] if (o['on'] and ips) else ''
        except Exception:
            pass
    _ts.update(t=time.time(), v=json.dumps(o))
    return _ts['v']


def ts_set(on):
    exe = ts_exe()
    if not exe: return {'ok': False, 'body': 'Tailscale is not installed'}
    try:
        r = subprocess.run([exe, 'up' if on else 'down'], capture_output=True, text=True, timeout=20,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        _ts['t'] = 0
        return {'ok': r.returncode == 0, 'body': (r.stderr or r.stdout or '').strip()}
    except Exception as e:
        return {'ok': False, 'body': str(e)}


# ---------- house server (--lan): PIN, remembered devices, one shared setup ----------
LANF = os.path.join(CACHE, 'lan.json')          # PIN (salted hash) and the devices that entered it
STOREF = os.path.join(CACHE, 'shared-setup.json')
_lan = {'salt': '', 'pin': '', 'sessions': []}
_store, _slock, _fails = {}, threading.Lock(), {}


def _h(x): return hashlib.sha256(x.encode('utf-8')).hexdigest()


def lan_load(pin_arg):
    global _lan, _store
    os.makedirs(CACHE, exist_ok=True)
    try: _lan.update(json.load(open(LANF)))
    except Exception: pass
    try: _store = json.load(open(STOREF))
    except Exception: _store = {}
    pin = pin_arg
    while not pin and not _lan['pin']:
        try: pin = input('Choose a PIN (4 to 8 digits) for the other devices at home: ').strip()
        except EOFError: sys.exit('Start it with --pin 1234 to choose a PIN.')
        if not re.fullmatch(r'\d{4,8}', pin): print('  4 to 8 digits, please.'); pin = ''
    if pin:
        if not re.fullmatch(r'\d{4,8}', pin): sys.exit('The PIN must be 4 to 8 digits.')
        _lan['salt'] = secrets.token_hex(16); _lan['pin'] = _h(_lan['salt'] + pin); _lan['sessions'] = []   # new PIN: every device asks again
    lan_save()


def lan_save():
    try:
        with open(LANF, 'w') as f: json.dump(_lan, f)
        if os.name != 'nt': os.chmod(LANF, 0o600)
    except Exception as e: print('Could not save', LANF, e)


def store_save():
    try:
        tmp = STOREF + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f: json.dump(_store, f)
        os.replace(tmp, STOREF)
        if os.name != 'nt': os.chmod(STOREF, 0o600)
    except Exception as e: print('Could not save', STOREF, e)


def pin_ok(pin): return bool(_lan['pin']) and hmac.compare_digest(_h(_lan['salt'] + pin), _lan['pin'])


def new_session():
    t = secrets.token_urlsafe(32); _lan['sessions'] = (_lan['sessions'] + [_h(t)])[-50:]; lan_save(); return t


def session_ok(cookie):
    m = re.search(r'(?:^|;\s*)sc_lan=([A-Za-z0-9_\-]+)', cookie or '')
    return bool(m) and _h(m.group(1)) in _lan['sessions']


def lan_addresses(port):
    out = ['http://%s:%d/' % (local_ip(), port)]
    try:
        t = json.loads(ts_info())
        if t.get('ip'): out.append('http://%s:%d/  (Tailscale)' % (t['ip'], port))
    except Exception: pass
    return out


PIN_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Scan & Control · PIN</title><meta name="theme-color" content="#0e1525"><style>
body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0e1525;color:#e8e4da;font:17px/1.5 system-ui,sans-serif}
form{width:min(340px,90vw);text-align:center}h1{font-size:1.35rem;margin:0 0 4px}p{color:#a3abbd;margin:0 0 18px}
input{width:100%;box-sizing:border-box;font:700 2rem system-ui;letter-spacing:.4em;text-align:center;padding:12px;border-radius:14px;border:2px solid #f0a630;background:#16203a;color:#fff}
button{margin-top:14px;width:100%;padding:13px;border:0;border-radius:14px;background:#f0a630;color:#111;font:800 1.05rem system-ui;cursor:pointer}
.err{color:#ff8a8a;font-weight:700;min-height:1.5em;margin-top:10px}</style></head><body>
<form method="post" action="/login"><h1>Shelly &amp; Tasmota Scan &amp; Control</h1><p>Enter the PIN of the house server (the PC that runs it).</p>
<input name="pin" type="password" inputmode="numeric" pattern="[0-9]*" autocomplete="one-time-code" maxlength="8" autofocus required>
<button>Open the app</button><div class="err">%ERR%</div></form></body></html>"""


# ---------- the little web server ----------
class Handler(BaseHTTPRequestHandler):
    server_version = 'ScanControlPC/' + VERSION

    def log_message(self, *a): pass

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def send(self, code, body, ctype='application/json; charset=utf-8'):
        if isinstance(body, str): body = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff')
        try:
            self.end_headers(); self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass   # the browser closed the request early (reload, closed window): nothing to do

    def local(self): return self.client_address[0] in ('127.0.0.1', '::1', '::ffff:127.0.0.1')

    def okhost(self):
        """This PC: only by its own name (guards against DNS tricks). Other devices (--lan): only with the PIN cookie."""
        if self.local(): return self.headers.get('Host', '').split(':')[0] in ('127.0.0.1', 'localhost')
        return LAN and session_ok(self.headers.get('Cookie'))

    def pin_page(self, err=''):
        self.send(200, PIN_PAGE.replace('%ERR%', err), 'text/html; charset=utf-8')

    def do_GET(self):
        path = self.path.split('?')[0].split('#')[0]
        if not self.okhost():
            if LAN and not self.local() and path in ('/', '/index.html'): return self.pin_page()
            return self.send(403, 'Forbidden', 'text/plain')
        if path == '/api/store':
            if not LAN or self.headers.get('X-PC-Token') != TOKEN: return self.send(403, '{}')
            with _slock: return self.send(200, json.dumps(_store))
        if path in ('/', '/index.html'): return self.send(200, FILES['index.html'], 'text/html; charset=utf-8')
        if path == '/pc-bridge.js': return self.send(200, BRIDGE_JS, 'text/javascript; charset=utf-8')
        if path == '/thermostat-script.js' and 'thermostat-script.js' in FILES:
            return self.send(200, FILES['thermostat-script.js'], 'text/javascript; charset=utf-8')
        if path == '/api/ts':
            if self.headers.get('X-PC-Token') != TOKEN: return self.send(403, '{}')
            return self.send(200, ts_info())
        if path == '/api/wifi':
            if self.headers.get('X-PC-Token') != TOKEN: return self.send(403, '{}')
            return self.send(200, wifi_info())
        if path.startswith('/img/'):   # pictures the app links to: from the website
            return self.redirect('https://ldijkman.github.io/Tasmota-android-test' + path)
        self.send(404, 'Not found', 'text/plain')

    def login(self):
        ip = self.client_address[0]; f = _fails.get(ip, [0, 0])
        if time.time() < f[1]: return self.pin_page('Too many tries. Wait a minute.')
        try:
            n = min(int(self.headers.get('Content-Length') or 0), 200)
            pin = (urllib.parse.parse_qs(self.rfile.read(n).decode('utf-8', 'replace')).get('pin') or [''])[0].strip()
        except Exception:
            pin = ''
        if not pin_ok(pin):
            f[0] += 1
            if f[0] >= 5: f[:] = [0, time.time() + 60]
            _fails[ip] = f
            return self.pin_page('Wrong PIN.')
        _fails.pop(ip, None)
        self.send_response(303)
        self.send_header('Set-Cookie', 'sc_lan=%s; Max-Age=31536000; Path=/; HttpOnly; SameSite=Strict' % new_session())
        self.send_header('Location', '/'); self.send_header('Content-Length', '0'); self.end_headers()
        print('A new device entered the PIN:', ip)

    def redirect(self, url):
        self.send_response(302); self.send_header('Location', url); self.send_header('Content-Length', '0'); self.end_headers()

    def do_POST(self):
        if self.path == '/login' and LAN and not self.local(): return self.login()
        if not self.okhost() or self.headers.get('X-PC-Token') != TOKEN: return self.send(403, '{"ok":false,"body":"forbidden"}')
        try:
            n = int(self.headers.get('Content-Length') or 0)
            q = json.loads(self.rfile.read(n) or b'{}')
        except Exception:
            return self.send(400, '{"ok":false,"body":"bad request"}')
        if self.path == '/api/get': r = do_get(str(q.get('url', '')))
        elif self.path == '/api/post': r = do_get(str(q.get('url', '')), str(q.get('body') or '{}'))
        elif self.path == '/api/scan': r = do_scan(q.get('range', ''), q.get('hints', ''))
        elif self.path == '/api/tsset': r = ts_set(bool(q.get('on')))
        elif self.path == '/api/store' and LAN:
            with _slock:
                if q.get('all'): _store.clear()
                for k, v in (q.get('set') or {}).items():
                    if v is None: _store.pop(str(k), None)
                    else: _store[str(k)] = str(v)
                store_save()
            r = {'ok': True, 'body': ''}
        else: return self.send(404, '{"ok":false,"body":"unknown"}')
        self.send(200, json.dumps(r))


def open_window(url):
    """An app-like window (Chrome/Chromium/Edge --app) if available, else the normal browser."""
    cands = ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'msedge', 'brave-browser']
    if platform.system() == 'Windows':
        for base in (os.environ.get('PROGRAMFILES(X86)', ''), os.environ.get('PROGRAMFILES', ''), os.environ.get('LOCALAPPDATA', '')):
            cands += [os.path.join(base, 'Microsoft', 'Edge', 'Application', 'msedge.exe'), os.path.join(base, 'Google', 'Chrome', 'Application', 'chrome.exe')]
    for c in cands:
        exe = shutil.which(c) or (c if os.path.isfile(c) else None)
        if exe:
            try:
                subprocess.Popen([exe, '--app=' + url, '--window-size=460,900'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except Exception:
                pass
    webbrowser.open(url)


def main():
    ap = argparse.ArgumentParser(description='Shelly & Tasmota Scan & Control for the PC')
    ap.add_argument('--port', type=int, default=8800)
    ap.add_argument('--no-open', action='store_true', help='do not open a browser window')
    ap.add_argument('--browser', action='store_true', help='open in the normal browser, not as an app window')
    ap.add_argument('--local', metavar='DIR', help='use index.html from this folder instead of GitHub (testing)')
    ap.add_argument('--lan', action='store_true', help='house server: every phone, tablet or PC at home can open the app (with a PIN)')
    ap.add_argument('--pin', metavar='PIN', help='with --lan: set a new PIN (4 to 8 digits)')
    a = ap.parse_args()
    global LOCAL, LAN
    LOCAL = a.local or ''
    LAN = a.lan
    if LAN: lan_load((a.pin or '').strip())
    url = 'http://127.0.0.1:%d/' % a.port
    print('Shelly & Tasmota Scan & Control · PC %s · GPL-3.0 · Dirk Lubèrth Dijkman, with Claude' % VERSION)
    try:
        srv = ThreadingHTTPServer(('0.0.0.0' if LAN else '127.0.0.1', a.port), Handler)
    except OSError:
        print('Already running (port %d is in use): opening it.' % a.port)
        if not a.no_open: (webbrowser.open if a.browser else open_window)(url)
        return
    load_app()
    print('App: %s · open %s · stop with Ctrl+C or by closing this window' % (APP_DATE, url))
    if LAN:
        print('House server is on. On a phone, tablet or other PC at home, open:')
        for u in lan_addresses(a.port): print('   ', u)
        print('  and enter the PIN once. Change the PIN: --pin 1234 (every device then asks again).')
    if not a.no_open: threading.Timer(0.6, lambda: (webbrowser.open if a.browser else open_window)(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print('Stopped.')


if __name__ == '__main__':
    main()
