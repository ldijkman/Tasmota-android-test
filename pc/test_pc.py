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

print('\n%d of %d checks passed' % (sum(OK), len(OK)))
sys.exit(0 if OK and all(OK) else 1)
