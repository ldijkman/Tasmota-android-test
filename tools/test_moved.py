"""29.74: a switch with a new address is found by itself (MAC), and IKEA buttons, scenes, links and rules follow it.
Pretend Tasmotas and a Shelly on 127.0.0.x:80, through the real PC program.   python3 tools/test_moved.py [folder with another index.html]"""
import http.server, json, os, subprocess, sys, tempfile, threading, time, urllib.parse
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = sys.argv[1] if len(sys.argv) > 1 else R + '/plafond-led-app/app/src/main/assets'; bad = n = 0


def chk(t, c, x=''):
    global bad, n
    n += 1; bad += not c; print('OK  ' if c else 'FAIL', t, '' if c else str(x)[:400], flush=True)


class Dev:
    def __init__(s, name, mac, shelly=0, relays=1, pw=''): s.name, s.mac, s.sh, s.rl, s.pw = name, mac, shelly, relays, pw; s.on = [False] * relays; s.seen = []; s.srv = None
    def up(s, ip):
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def out(self, o, c=200): b = json.dumps(o).encode(); self.send_response(c); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
            def do_GET(self):
                u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query)); s.seen.append(self.path); M = s.mac.replace(':', '')
                if s.sh:
                    if u.path == '/shelly': return self.out({'name': s.name, 'id': 'shelly1g3-' + M.lower(), 'mac': M, 'gen': 3, 'app': 'S1G3', 'auth_en': False})
                    if u.path == '/rpc/Switch.Toggle': s.on[0] = not s.on[0]; return self.out({'was_on': not s.on[0]})
                    if u.path == '/rpc/Switch.Set': s.on[0] = q.get('on') == 'true'; return self.out({'was_on': False})
                    if u.path == '/rpc/Switch.GetStatus': return self.out({'id': 0, 'output': s.on[0]})
                    return self.out({'code': 404, 'message': 'no'}, 404)
                if u.path != '/cm': return self.out({}, 404)
                if s.pw and q.get('password') != s.pw: return self.out({'WARNING': 'Need user=<username>&password=<password>'}, 401)
                c = q.get('cmnd', ''); w = c.split()
                if c == 'Status': return self.out({'Status': {'DeviceName': s.name, 'FriendlyName': [s.name] * s.rl, 'Topic': 't', 'Power': '1' if s.on[0] else '0'}})
                if c == 'Status 5': return self.out({'StatusNET': {'Mac': s.mac, 'IPAddress': ip}})
                if w and w[0].lower().startswith('power'):
                    i = int(w[0][5:] or 1) - 1
                    if len(w) > 1: s.on[i] = {'on': True, '1': True, 'off': False, '0': False}.get(w[1].lower(), not s.on[i])
                    return self.out({('POWER%d' % (i + 1)) if s.rl > 1 else 'POWER': 'ON' if s.on[i] else 'OFF'})
                self.out({'Command': 'Unknown'})
        class S(http.server.ThreadingHTTPServer):
            daemon_threads = True; allow_reuse_address = True
        s.srv = S((ip, 80), H); threading.Thread(target=s.srv.serve_forever, daemon=True).start(); return s
    def down(s): s.srv.shutdown(); s.srv.server_close()


I = '127.0.0.%d'; a, two, sh, c, odd = Dev('Window', 'AA:00:00:00:00:01'), Dev('Double', 'AA:00:00:00:00:02', relays=2), Dev('Heater fan', 'AA:00:00:00:00:03', 1), Dev('Hall', 'AA:00:00:00:00:04'), Dev('Window', 'AA:00:00:00:00:99', pw='x')
for d, i in ((a, 21), (two, 22), (sh, 23), (c, 24)): d.up(I % i)
p = subprocess.Popen([sys.executable, '-B', R + '/pc/scan-control.py', '--no-open', '--port', '8848', '--local', A], env=dict(os.environ, HOME=tempfile.mkdtemp()), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL); time.sleep(3)
D = [{'ip': I % 21, 'friendly': 'Window', 'name': 'Window', 'icon': 'bulb', 'mac': a.mac, 'group': 'g1'}, {'ip': I % 22, 'friendly': 'Double', 'name': 'Double', 'mac': two.mac}, {'ip': I % 22 + '#2', 'friendly': 'Double 2', 'name': 'Double 2', 'parent': I % 22},
     {'ip': I % 23, 'friendly': 'Heater fan', 'name': 'Heater fan', 'kind': 'shelly', 'gen': 3, 'comp': 'switch', 'mac': sh.mac}, {'ip': I % 24, 'friendly': 'Hall', 'name': 'Hall', 'mac': c.mac}]
PX = {'b1': {'b1_1|singlePress': {'a': 't', 'k': [I % 21, 'hue:3', 'scene:s1']}, 'b1_2|singlePress': {'a': 't', 'k': [I % 22 + '#2', I % 23]}, 'swap': 1}}
SET = {'tas_tips_seen': '1', 'tas_first': '{"off":1}', 'tas_range': '127.0.0.21-60', 'tas_devs': json.dumps(D), 'tas_groups': '[{"id":"g1","name":"Front"}]', 'tas_ikea_px': json.dumps(PX), 'tas_links': json.dumps([[I % 21, I % 24]]),
       'tas_scenes': json.dumps([{'id': 's1', 'name': 'S', 'acts': {I % 21: 'on'}}]), 'tas_rules': json.dumps([{'id': 'r1', 'on': 1, 'w': {'k': 'time', 'T': '03:00', 'D': '1111111'}, 'c': [], 't': [{'d': I % 21, 'a': 'on'}]}]), 'tas_ttstuck': json.dumps({I % 21: 30})}
try:
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox']); x = b.new_context(viewport={'width': 400, 'height': 800})
        x.add_init_script('if(!localStorage.t){localStorage.t=1;const S=%s;for(const k in S)localStorage.setItem(k,S[k]);}' % json.dumps(SET)); g = x.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e))); g.goto('http://127.0.0.1:8848/'); g.wait_for_timeout(6000)
        ev = g.evaluate; ls = lambda k: ev("k => JSON.parse(localStorage.getItem(k) || 'null')", k); ips = lambda: {d.get('friendly') or d.get('name') or '?': d['ip'] for d in ev('loadDevs()')}
        ev('''() => { window.__sc = []; const o = window.appCall; window.appCall = function(f, a, t){ if (f === 'scanRange') __sc.push(a[0]); return o.apply(this, arguments); }; }''')
        rf = lambda: (ev('refreshAllDevs()'), g.wait_for_timeout(700)); older = lambda m: ev('''m => { const G = JSON.parse(localStorage.tas_gone); for (const k in G.s) G.s[k] -= m * 6e4; if (G.at) G.at -= m * 6e4; localStorage.tas_gone = JSON.stringify(G); }''', m)
        def settle():
            for _ in range(60):
                g.wait_for_timeout(300)
                if not ev('scanning || refreshingAll'): break
            g.wait_for_timeout(800)
        rf(); chk('everything answers: no search', ev('__sc.length') == 0 and not (ls('tas_gone') or {}).get('s'), ls('tas_gone')); chk('MACs of the button switches remembered', ls('tas_px_mac') == {I % 21: a.mac, I % 22 + '#2': two.mac, I % 23: sh.mac}, ls('tas_px_mac'))
        # Window gets .41; a stranger with the same name and a password is at .42
        a.down(); a.up(I % 41); odd.up(I % 42); rf(); rf(); rf(); chk('silent for a moment: no search yet', ev('__sc.length') == 0, ev('__sc')); chk('card still at the old address', ips()['Window'] == I % 21)
        older(4); rf(); settle(); chk('after 3 minutes: one search in its own network', ev('__sc') == ['127.0.0.0/24'], ev('__sc')); chk('the card followed', ips()['Window'] == I % 41, ips()); chk('nothing else added or moved', len(ev('loadDevs()')) == 5 and ips()['Hall'] == I % 24, ips())
        d = [d for d in ev('loadDevs()') if d['ip'] == I % 41][0]; chk('group and name kept, not missing', d.get('group') == 'g1' and not d.get('missing'), d)
        chk('the button follows, the rest of it stays', ls('tas_ikea_px')['b1']['b1_1|singlePress'] == {'a': 't', 'k': [I % 41, 'hue:3', 'scene:s1']} and ls('tas_ikea_px')['b1']['swap'] == 1, ls('tas_ikea_px'))
        chk('scene, link, rule, thermostat warning follow', list(ls('tas_scenes')[0]['acts']) == [I % 41] and I % 41 in ls('tas_links')[0] and ls('tas_rules')[0]['t'][0]['d'] == I % 41 and ls('tas_ttstuck') == {I % 41: 30}, [ls(k) for k in ('tas_scenes', 'tas_links', 'tas_rules', 'tas_ttstuck')])
        chk('the stranger never got a password', not any('password' in s for s in odd.seen), odd.seen); chk('says so on the page', 'New address followed' in g.inner_text('body') and 'Window' in g.inner_text('body'))
        a.on[0] = False; ev("k => keyPower(k, true)", ls('tas_ikea_px')['b1']['b1_1|singlePress']['k'][0]); g.wait_for_timeout(1200); chk('pressing the button switches the real switch', a.on[0]); rf(); chk('search list empty again', not ls('tas_gone')['s'], ls('tas_gone'))
        # Shelly and the double one change places
        sh.down(); two.down(); sh.up(I % 22); two.up(I % 23); rf(); rf(); older(4); rf(); settle(); rf(); settle(); P = ips(); chk('two switches that changed places', P['Heater fan'] == I % 22 and P['Double'] == I % 23 and P['Double 2'] == I % 23 + '#2', P)
        k = ls('tas_ikea_px')['b1']['b1_2|singlePress']['k']; chk('their buttons too, relay 2 stays relay 2', k == [I % 23 + '#2', I % 22], k)
        # unplugged: rarer and rarer
        c.down(); ev('__sc.length = 0'); rf(); rf(); older(4); rf(); settle(); chk('unplugged: searched once', ev('__sc.length') == 1, ev('__sc')); rf(); rf(); chk('not again at once', ev('__sc.length') == 1); older(5); rf(); settle(); chk('not after 5 minutes', ev('__sc.length') == 1); older(6); rf(); settle(); chk('again after 10 minutes', ev('__sc.length') == 2, ls('tas_gone')); older(11); rf(); settle(); chk('then not after 11', ev('__sc.length') == 2); older(20); rf(); settle(); chk('but after 30', ev('__sc.length') == 3)
        chk('the card of the unplugged one stays', ips()['Hall'] == I % 24, ips()); older(15 * 1440); rf(); settle(); chk('stops after 2 weeks', ev('__sc.length') == 3, ev('__sc'))
        c.up(I % 24); rf(); rf(); chk('back: answers again', ev("devLive['127.0.0.24'].state") == 'off'); c.down(); c.up(I % 44); rf(); rf(); older(4); rf(); settle(); chk('gone again later: found after 3 minutes', ips()['Hall'] == I % 44, ips())
        # another device did the scan (house server): the new list arrives, the button still has the old address
        ev('''() => { const P = JSON.parse(localStorage.tas_ikea_px); const D = loadDevs(); D.find(d => d.friendly === 'Window').ip = '127.0.0.51'; saveDevs(D); }'''); a.down(); a.up(I % 51); rf(); chk('the scan was done by another device: button follows too', ls('tas_ikea_px')['b1']['b1_1|singlePress']['k'][0] == I % 51, ls('tas_ikea_px'))
        # no network: nothing answers
        for d in (a, two, sh, c): d.down()
        ev('__sc.length = 0'); rf(); rf(); rf(); older(400); rf(); settle(); chk('nothing answers at all: no search', ev('__sc.length') == 0, ev('__sc'))
        for d, i in ((a, 51), (two, 23), (sh, 22), (c, 54)): d.up(I % i)
        rf(); ev('scanNet()'); settle(); settle(); chk('the Scan network button still works', ips()['Hall'] == I % 54, ips()); chk('and adds the stranger as before', len(ev('loadDevs()')) == 6, ips())
        t = ev("netTs({devices: [{dns: 'gw2-abc.tail12ab.ts.net', mdns: 'x.lan', name: 'pi.tail12ab.ts.net.'}]}).devices[0]"); chk('scan names without the Tailscale ending', t == {'dns': 'gw2-abc', 'mdns': 'x.lan', 'name': 'pi'}, t); chk('no page errors', not er, er); b.close()
finally: p.terminate()
print(n - bad, 'OK', bad, 'wrong'); sys.exit(bad > 0)
