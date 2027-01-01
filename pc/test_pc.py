#!/usr/bin/env python3
"""
Smoke test for the PC version, run by GitHub Actions on Windows, macOS and Linux.
Usage: python pc/test_pc.py <command to start the program...>
   e.g. python pc/test_pc.py python pc/scan-control.py
        python pc/test_pc.py dist/ScanControl.exe
Checks: the app page, the bridge, the token-protected API, a scan, the Host check,
and the house server (--lan): PIN page, wrong PIN, right PIN, cookie.
"""
import json, os, re, socket, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

for _st in (sys.stdout, sys.stderr):   # Windows runners print in cp1252: the program's log may hold other characters
    try: _st.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
CMD = sys.argv[1:]
OK = []


def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else '  ' + str(info)[:300]), flush=True)
    OK.append(bool(cond))


def start(args, port):
    log = tempfile.NamedTemporaryFile('w+', delete=False, suffix='.log')
    p = subprocess.Popen(CMD + args + ['--no-open', '--port', str(port)], stdout=log, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL)
    for _ in range(90):
        if p.poll() is not None: break
        try:
            urllib.request.urlopen('http://127.0.0.1:%d/' % port, timeout=2); break
        except Exception:
            time.sleep(1)
    log.flush(); log.seek(0); out = open(log.name, encoding='utf-8', errors='replace').read()
    print('--- program output ---\n' + out + '----------------------', flush=True)
    return p


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None


def req(url, data=None, headers=None, method=None, follow=True):
    r = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(r, timeout=30) as f: return f.status, f.read().decode('utf-8', 'replace'), dict(f.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace'), dict(e.headers)


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(('10.255.255.255', 1)); return s.getsockname()[0]
    except Exception: return '127.0.0.1'
    finally: s.close()


# ---------- 1. normal mode (only this PC) ----------
P = 8811
p = start([], P)
try:
    base = 'http://127.0.0.1:%d' % P
    code, page, _ = req(base + '/')
    check('app page loads', code == 200 and 'window.Tasmota' in page and 'pc-bridge.js' in page, code)
    m = re.search(r'"token":\s*"([^"]+)"', page); tok = m.group(1) if m else ''
    check('token in the page', bool(tok))
    code, js, _ = req(base + '/pc-bridge.js')
    check('bridge script', code == 200 and 'window.Tasmota' in js, code)
    code, body, _ = req(base + '/api/wifi', headers={'X-PC-Token': tok})
    wi = json.loads(body) if code == 200 else {}
    check('wifi info (with token)', code == 200 and 'ip' in wi, body)
    code, _, _ = req(base + '/api/wifi')
    check('API refused without token', code == 403, code)
    code, _, _ = req(base + '/', headers={'Host': 'evil.example'})
    check('other Host name refused', code == 403, code)
    code, body, _ = req(base + '/api/scan', data=json.dumps({'range': '127.0.0.1-3'}).encode(),
                        headers={'X-PC-Token': tok, 'Content-Type': 'application/json'})
    r = json.loads(body) if code == 200 else {}
    check('scan runs', code == 200 and r.get('ok') and 'subnet' in json.loads(r.get('body') or '{}'), body)
    code, body, _ = req(base + '/api/get', data=json.dumps({'url': 'http://example.com/'}).encode(),
                        headers={'X-PC-Token': tok, 'Content-Type': 'application/json'})
    r = json.loads(body) if code == 200 else {}
    check('http outside the home network blocked', code == 200 and not r.get('ok') and 'Blocked' in r.get('body', ''), body)
    H = {'X-PC-Token': tok, 'Content-Type': 'application/json'}   # 1.35: LSC / Tuya
    code, body, _ = req(base + '/api/tuyahas', data=b'{}', headers=H)
    check('LSC / Tuya: not logged in', code == 200 and json.loads(json.loads(body)['body']) == {'ok': False}, body)
    code, body, _ = req(base + '/api/lsc', data=json.dumps({'dev': 'x', 'ip': '127.0.0.1', 'ver': '3.3'}).encode(), headers=H)
    check('LSC / Tuya: no key, no question', 'add the device again' in body or 'add it again' in body, body)
    code, _, _ = req(base + '/api/lsc', data=b'{}')
    check('LSC / Tuya: token needed', code == 403, code)

    code, body, _ = req(base + '/api/get', data=json.dumps({'url': 'http://127.0.0.1:%d/pc-bridge.js' % P}).encode(),
                        headers={'X-PC-Token': tok, 'Content-Type': 'application/json'})
    r = json.loads(body) if code == 200 else {}
    check('passes a request to a local device', code == 200 and r.get('ok') and 'window.Tasmota' in r.get('body', ''), body)
finally:
    p.terminate()
    try: p.wait(10)
    except Exception: p.kill()

# ---------- 2. house server (--lan) ----------
P = 8812
p = start(['--lan', '--pin', '4321'], P)
try:
    ip = local_ip()
    other = 'http://%s:%d' % (ip, P)
    print('house server test address:', other, flush=True)
    if ip.startswith('127.'):
        print('SKIP house server: no network address on this machine', flush=True)
    else:
        code, body, _ = req(other + '/manifest.json')
        h = json.loads(body).get('house') or {}
        print('house server card:', h, flush=True)
        check('says it is a PC, with its name and cable / Wi-Fi', code == 200 and h.get('kind') == 'pc' and len(h.get('id', '')) == 12 and h.get('name') and h.get('net') in ('lan', 'wifi'), h)
        code, page, _ = req(other + '/')
        check('other device gets the PIN page', code == 200 and 'Enter the PIN' in page, code)
        code, _, _ = req(other + '/api/wifi')
        check('other device: API closed without PIN', code == 403, code)
        code, page, _ = req(other + '/login', data=b'pin=0000', headers={'Content-Type': 'application/x-www-form-urlencoded'}, method='POST', follow=False)
        check('wrong PIN refused', 'Wrong PIN' in page, code)
        code, _, hd = req(other + '/login', data=b'pin=4321', headers={'Content-Type': 'application/x-www-form-urlencoded'}, method='POST', follow=False)
        ck = (hd.get('Set-Cookie') or hd.get('set-cookie') or '').split(';')[0]
        check('right PIN gives a cookie', code == 303 and ck.startswith('sc_lan='), (code, hd))
        code, page, _ = req(other + '/', headers={'Cookie': ck})
        check('with the cookie: the app opens', code == 200 and 'window.Tasmota' in page and '"lan": true' in page, code)
        m = re.search(r'"token":\s*"([^"]+)"', page); tok = m.group(1) if m else ''
        code, body, _ = req(other + '/api/store', data=json.dumps({'set': {'tas_name': 'test'}}).encode(),
                            headers={'X-PC-Token': tok, 'Cookie': ck, 'Content-Type': 'application/json'})
        code2, body2, _ = req(other + '/api/store', headers={'X-PC-Token': tok, 'Cookie': ck})
        check('shared setup saves and reads back', code == 200 and json.loads(body2 or '{}').get('tas_name') == 'test', (code, body2))
    code, page, _ = req('http://127.0.0.1:%d/' % P)
    check('this PC itself needs no PIN', code == 200 and 'window.Tasmota' in page, code)
finally:
    p.terminate()
    try: p.wait(10)
    except Exception: p.kill()

# ---------- 3. house server switched on in the app window (1.41), no --lan ----------
P = 8813


def page_token():
    page = req('http://127.0.0.1:%d/' % P)[1]; m = re.search(r'"token":\s*"([^"]+)"', page)
    return (m.group(1) if m else ''), '"lan": true' in page


def house(q, tok, base=None, **h):
    code, body, _ = req((base or 'http://127.0.0.1:%d' % P) + '/api/house', data=json.dumps(q).encode(), headers=dict({'X-PC-Token': tok, 'Content-Type': 'application/json'}, **h))
    return code, json.loads(body or '{}')


def other_page():   # what another device sees: '' = no connection
    try: return req('http://%s:%d/' % (local_ip(), P))[1]
    except Exception: return ''


def wait(f, n=40):
    for _ in range(n):
        try:
            if f(): return True
        except Exception: pass
        time.sleep(0.5)
    return False


p = start([], P)
try:
    tok, lan = page_token()
    check('started without --lan: only this PC', not lan and other_page() == '')
    check('a bad PIN is refused', house({'on': True, 'pin': '12'}, tok)[1].get('ok') is False)
    check('no token: refused', house({'on': True, 'pin': '2468'}, 'x')[0] == 403 and other_page() == '')
    code, j = house({'on': True, 'pin': '2468', 'set': {'tas_name': 'from the button'}}, tok)
    check('Turn on is accepted', j.get('ok') is True, j)
    if not local_ip().startswith('127.'):
        check('another device now gets the PIN page', wait(lambda: 'Enter the PIN' in other_page()))
        check('the page on this PC knows it', wait(lambda: page_token()[1]))
        code, _, hd = req('http://%s:%d/login' % (local_ip(), P), data=b'pin=2468', headers={'Content-Type': 'application/x-www-form-urlencoded'}, method='POST', follow=False)
        ck = (hd.get('Set-Cookie') or hd.get('set-cookie') or '').split(';')[0]; check('the new PIN works', code == 303 and ck.startswith('sc_lan='), code)
        check('another device cannot switch it off', house({'on': False}, tok, 'http://%s:%d' % (local_ip(), P), Cookie=ck)[0] == 403)
        check('the setup of this PC is shared', json.loads(req('http://%s:%d/api/store' % (local_ip(), P), headers={'X-PC-Token': tok, 'Cookie': ck})[1]).get('tas_name') == 'from the button')
finally:
    p.terminate()
    try: p.wait(10)
    except Exception: p.kill()
p = start([], P)
try:
    tok, lan = page_token()
    check('next start without --lan: still on', lan)
    if not local_ip().startswith('127.'): check('and other devices get in', 'Enter the PIN' in other_page())
    check('Turn off is accepted', house({'on': False}, tok)[1].get('ok') is True)
    check('other devices cannot connect any more', wait(lambda: not page_token()[1] and other_page() == ''))
finally:
    p.terminate()
    try: p.wait(10)
    except Exception: p.kill()
p = start([], P)
try: check('next start: still off', not page_token()[1] and other_page() == '')
finally:
    p.terminate()
    try: p.wait(10)
    except Exception: p.kill()

# ---------- 4. start by itself after a restart (1.43) ----------
P = 8814
AUTO = {'win32': None, 'darwin': '~/Library/LaunchAgents/nl.dijkman.scancontrol.plist'}.get(sys.platform, '~/.config/autostart/scan-control.desktop')
RUNKEY = r'Software\Microsoft\Windows\CurrentVersion\Run'


def cli(*a):
    with tempfile.TemporaryFile() as f:   # a file, not a pipe: a program that goes on would keep the pipe open
        r = subprocess.Popen(CMD + list(a) + ['--port', str(P)], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=dict(os.environ, DISPLAY=os.environ.get('DISPLAY', ':0')))
        try: code = r.wait(90)
        except subprocess.TimeoutExpired: code = 'still running'; r.kill()
        f.seek(0); out = f.read().decode('utf-8', 'replace')
    print('$', ' '.join(a), '->', code, '\n' + out, flush=True); return code, out


def entry():
    """what the system starts: the command as the system itself reads it"""
    if AUTO is None:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUNKEY) as k: return winreg.QueryValueEx(k, 'Scan & Control house server')[0]
        except OSError: return None
    f = os.path.expanduser(AUTO)
    if not os.path.exists(f): return None
    if sys.platform == 'darwin':
        import plistlib
        with open(f, 'rb') as h: return plistlib.load(h)['ProgramArguments']
    import shlex
    ex = re.search(r'^Exec=(.*)$', open(f, encoding='utf-8').read(), re.M).group(1)
    return [x.replace('\\$', '$').replace('\\`', '`') for x in shlex.split(ex.replace('\\\\', '\\').replace('%%', '%'))]


def like_login():
    """start it the way the system does after a login"""
    if sys.platform == 'darwin':
        r = subprocess.run(['launchctl', 'bootstrap', 'gui/%d' % os.getuid(), os.path.expanduser(AUTO)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT); print('launchctl', r.returncode, r.stdout.decode(), flush=True)
        if r.returncode == 0: return
    e = entry(); print('start:', e, flush=True)
    subprocess.Popen(e, cwd=tempfile.gettempdir(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def up():
    try: return req('http://127.0.0.1:%d/' % P)[0] == 200
    except Exception: return False


p = start(['--lan', '--pin', '1357'], P)
try:
    tok, lan = page_token()
    st = json.loads(house({}, tok)[1]['body'])['auto']; check('starts by itself: off at first', st['on'] is False and entry() is None, st)
    j = house({'auto': True}, tok)[1]; st = json.loads(j['body'])['auto'] if j.get('ok') else j
    check('tick box on: the system knows it', st.get('on') is True and entry() is not None, st)
    check('the page says so again', json.loads(house({}, tok)[1]['body'])['auto']['on'] is True)
    check('stop needs a key', req('http://127.0.0.1:%d/api/quit' % P, data=b'{}')[0] == 403 and up())
    code, out = cli('--stop'); check('--stop stops the running one', 'Stopped' in out and wait(lambda: p.poll() is not None, 40) and not up(), out)
finally:
    p.terminate()
    try: p.wait(10)
    except Exception: p.kill()
like_login()
check('after a login it runs by itself', wait(up, 120))
if up():
    tok, lan = page_token(); check('as house server, with the PIN of before', lan and (local_ip().startswith('127.') or 'Enter the PIN' in other_page()))
    h = json.loads(house({}, tok)[1]['body']); check('and it knows it has no window', h.get('back') is True, h)
    logf = os.path.expanduser('~/.scan-control/log.txt'); check('its text goes to log.txt', os.path.exists(logf) and 'started by itself' in open(logf, encoding='utf-8').read())
    code, out = cli('--no-open'); check('a second start sees the first one', 'Already running' in out and up(), out)
    code, out = cli('--autostart'); check('--autostart shows it', 'ON' in out, out)
    check('Turn off, house server', house({'on': False}, tok)[1].get('ok') is True and wait(lambda: not page_token()[1]))
    cli('--stop'); check('stopped', not up())
    like_login(); time.sleep(15); check('house server is off: nothing starts at the next login', not up())
code, out = cli('--autostart', 'on'); check('--autostart on', 'ON' in out and entry() is not None, out)
like_login(); check('runs by itself again', wait(up, 120))
if CMD[0].lower().startswith('python') and up():   # a newer version takes the place of the one that runs
    new = os.path.join(tempfile.mkdtemp(), "it's 100% new & $ome.py"); t = open(CMD[-1], encoding='utf-8').read()
    open(new, 'w', encoding='utf-8').write(re.sub(r"^VERSION = '[\d.]+'", "VERSION = '99.1'", t, flags=re.M)); old, CMD[-1] = CMD[-1], new
    q = start([], P); card = lambda: json.loads(req('http://127.0.0.1:%d/manifest.json' % P)[1])['house']['version']
    check('a newer version takes over', wait(lambda: card() == '99.1'))
    check('and starts by itself from now on', new in str(entry()) or os.path.basename(new) in str(entry()) or sys.platform == 'darwin', entry())
    cli('--stop'); like_login(); check('also with odd characters in its name', wait(lambda: card() == '99.1', 120)); CMD[-1] = old
cli('--stop')
# 1.46: the second tick, with the terminal window
if sys.platform == 'darwin': check('Mac: no terminal window to choose', '--window' not in str(entry()) and 'No terminal' in cli('--autostart', 'window')[1])
else:
    if sys.platform.startswith('linux'):   # the test computer has no terminal: a stand-in that runs the command and remembers it was asked
        d = tempfile.mkdtemp(); fake = os.path.join(d, 'gnome-terminal'); open(fake, 'w').write('#!/bin/sh\nshift\necho "$@" > "%s/asked"\nexec "$@"\n' % d); os.chmod(fake, 0o755); os.environ['PATH'] = d + os.pathsep + os.environ['PATH']
        hand = os.path.expanduser('~/.config/autostart/scan-control-window.desktop'); open(hand, 'w').write('[Desktop Entry]\n')
    code, out = cli('--autostart', 'window'); check('--autostart window', 'with its terminal window' in out and '--window' in str(entry()) and 'pythonw' not in str(entry()), out)
    if sys.platform.startswith('linux'): check('the hand-made file is gone', not os.path.exists(hand))
    like_login(); check('runs by itself, in a window', wait(up, 120))
    if up():
        tok, lan = page_token(); h = json.loads(house({}, tok)[1]['body']); check('and it knows that', lan and h['back'] is False and h['auto']['on'] and h['auto']['win'] and h['auto']['canwin'], h)
        if sys.platform.startswith('linux'): check('the terminal got the command', '--auto --window' in open(os.path.join(d, 'asked')).read())
        h = json.loads(house({'auto': True, 'win': False}, tok)[1]['body']); check('second tick off: hidden again', h['auto']['on'] and not h['auto']['win'] and '--window' not in str(entry()), entry())
        h = json.loads(house({'auto': True, 'win': True}, tok)[1]['body']); check('second tick on', h['auto']['win'] and '--window' in str(entry()), entry())
        h = json.loads(house({'auto': True}, tok)[1]['body']); check('without saying anything it stays', h['auto']['win'], entry())
    cli('--stop'); cli('--no-open', '--stop')
code, out = cli('--autostart', 'off'); check('--autostart off', 'off' in out and entry() is None, out)

print('\n%d of %d checks passed' % (sum(OK), len(OK)))
sys.exit(0 if OK and all(OK) else 1)
