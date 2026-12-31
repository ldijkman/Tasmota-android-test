"""Scenes run by the house server (pc/scan-control.py, scene_run) must send the same as the app page (runScene).
The phone's house server (Scenes.java) too, when there is a JDK. All run here against the same pretend switches, hub, Bridge and lamps; the commands of each are compared per device.
   python3 tools/test_scenes.py        (needs Playwright + Chrome; nothing leaves this PC)"""
import datetime, importlib.util, json, os, re, shutil, sys, tempfile, threading, time, urllib.parse
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ['HOME'] = tempfile.mkdtemp(); sys.argv = ['scan-control.py']
sp = importlib.util.spec_from_file_location('sc', R + '/pc/scan-control.py'); m = importlib.util.module_from_spec(sp); sys.dont_write_bytecode = True; sp.loader.exec_module(m)
A = R + '/plafond-led-app/app/src/main/assets'; LOG = []; ok = bad = 0; DOWN = set()


def chk(n, c, x=''):
    global ok, bad
    ok += bool(c); bad += not c; print('OK  ' if c else 'FAIL', n, '' if c else str(x)[:1500], flush=True)


HUE = {'1': {'name': 'Hue colour', 'type': 'Extended color light', 'state': {'on': False, 'bri': 100, 'hue': 5, 'sat': 5, 'ct': 300, 'reachable': True}, 'capabilities': {'control': {'ct': {'min': 153, 'max': 454}}}},
       '2': {'name': 'Hue white', 'type': 'Color temperature light', 'state': {'on': False, 'bri': 100, 'ct': 300, 'reachable': True}},
       '3': {'name': 'Hue plug', 'type': 'On/Off plug-in unit', 'state': {'on': False, 'reachable': True}},
       '4': {'name': 'Hue gone', 'type': 'Dimmable light', 'state': {'on': False, 'bri': 9, 'reachable': False}}}
IK = [{'id': 'hub_1', 'type': 'gateway', 'deviceType': 'gateway', 'attributes': {}},
      {'id': 'aa-1_1', 'type': 'light', 'deviceType': 'light', 'isReachable': True, 'capabilities': {'canReceive': ['isOn', 'lightLevel', 'colorHue', 'colorTemperature']}, 'attributes': {'customName': 'IKEA colour', 'isOn': False, 'lightLevel': 50, 'colorHue': 3, 'colorSaturation': 1, 'colorTemperature': 2700}},
      {'id': 'aa-2_1', 'type': 'light', 'deviceType': 'light', 'isReachable': True, 'capabilities': {'canReceive': ['isOn', 'lightLevel', 'colorTemperature']}, 'attributes': {'customName': 'IKEA white', 'isOn': False, 'lightLevel': 50, 'colorTemperature': 2700}},
      {'id': 'aa-3_1', 'type': 'outlet', 'deviceType': 'outlet', 'isReachable': True, 'capabilities': {'canReceive': ['isOn']}, 'attributes': {'customName': 'IKEA plug', 'isOn': False}},
      {'id': 'aa-4_1', 'type': 'sensor', 'deviceType': 'environmentSensor', 'isReachable': True, 'attributes': {'customName': 'IKEA sensor', 'currentTemperature': 20}}]
KVS = {'tsc_on': '1', 'tsc_t1': '1|0|07:00|1111111|1|5', 'tsc_t2': '0|0|08:00|1111111|0|6', 'tsc_t3': '1|0|09:00|0000000|1|'}
SH = {'10.0.0.6': 'rgbcct', '10.0.0.8': 'cct', '10.0.0.4': 'switch', '10.0.0.9': 'light'}


def fake_http(url, body=None, *a, **k):
    raw = url; put = url.startswith('put:'); url = url[4:] if url.startswith(('put:', 'del:')) else url; u = urllib.parse.urlsplit(url); h = u.hostname; q = urllib.parse.parse_qs(u.query)
    if h in DOWN: raise OSError('no route to host')
    J = lambda o: (200, json.dumps(o))
    if h == '10.0.0.50':
        if put: LOG.append((h + u.path, json.loads(body))); return J([{'success': {}}])
        if u.path.endswith('/lights'): return J(HUE)
        return J({'bridgeid': 'X', 'name': 'b'} if u.path == '/api/config' else {})
    if u.path == '/cm':
        c = q['cmnd'][0]
        if re.match(r'(Power\d? O|Dimmer |CT |HSB|Timers \d)', c): LOG.append((h, c, q.get('password', [''])[0]))
        L = {'POWER': 'OFF', 'Dimmer': 40, 'CT': 300, 'HSBColor': '10,10,40', 'Color': 'FF0000'} if h == '10.0.0.2' else {'POWER1': 'OFF', 'POWER2': 'OFF'} if h == '10.0.0.3' else {'POWER': 'OFF'}
        return J({'StatusSTS': L} if c.startswith('Status 11') else L if c.startswith(('State', 'Power', 'Dimmer', 'CT', 'HSB')) else {'Timers': 'ON'})
    if '/rpc/' in u.path:
        meth = u.path.split('/rpc/')[1]; P = {a: json.loads(b[0]) if re.match(r'^[\[{"\dtf-]', b[0]) else b[0] for a, b in q.items()}; c = SH.get(h, 'switch'); st = {'id': 0, 'output': False, 'brightness': 50, 'ct': 3000, 'rgb': [255, 0, 0], 'mode': 'cct'}
        if meth.endswith('.Set') or meth == 'Schedule.Update': LOG.append((h, meth, P))
        if meth == 'KVS.GetMany': return J({'items': {a: {'value': b} for a, b in KVS.items()}})
        if meth == 'Schedule.List': return J({'jobs': [{'id': 5, 'enable': True, 'timespec': 'a', 'calls': []}, {'id': 6, 'enable': False, 'timespec': 'b', 'calls': []}]})
        return J({c + ':0': st, 'sys': {}, 'wifi': {}} if meth == 'Shelly.GetStatus' else st)
    if re.match(r'/(relay|light)/0', u.path):
        if u.query: LOG.append((h, u.path, sorted(q.items())))
        return J({'ison': False, 'brightness': 50, 'temp': 3000})
    return J({'lights': [{'ison': False, 'brightness': 50, 'temp': 3000}], 'relays': [{'ison': False}], 'mac': 'AABBCC'})


def fake_ikea(ip, method, path, body=None, *a, **k):
    if method == 'PATCH': LOG.append(('ikea ' + urllib.parse.unquote(path), json.loads(body)[0]['attributes']))
    return 200, json.dumps(IK if path == '/v1/devices' else [] if path == '/v1/scenes' else {}), 'pin'


def fake_wiz(ip, text, port=0):
    o = json.loads(text)
    if ip in DOWN: raise RuntimeError('no answer')
    if o['method'] == 'setPilot': LOG.append(('wiz ' + ip, o['params'])); return '{"result":{"success":true}}'
    return '{"result":{"state":false,"dimming":50,"temp":2700}}'


def fake_tapo(ip, proto, js):
    o = json.loads(js); s = json.dumps(o)
    if 'set_' in s or 'transition' in s: LOG.append(('tapo ' + ip + ' ' + proto, o))
    if o.get('method') == 'get_device_info': return {'ok': True, 'body': json.dumps({'error_code': 0, 'result': {'device_on': False, 'brightness': 50, 'model': 'L530', 'color_temp': 2700, 'hue': 0, 'saturation': 0}})}
    if 'get_sysinfo' in s: return {'ok': True, 'body': json.dumps({'system': {'get_sysinfo': {'relay_state': 0, 'light_state': {'on_off': 0}, 'model': 'KL130', 'err_code': 0}}})}
    return {'ok': True, 'body': '{"error_code":0}'}


LST = {'10.0.0.71': {'20': False, '21': 'white', '22': 500, '23': 300, '24': '007803e803e8', '26': 0}, '10.0.0.72': {'1': False, '9': 0}}


def fake_lsc(ip, i, key, ver='', want_set=None, fresh=None, want=''):
    if ip in DOWN: raise RuntimeError('not reachable')
    if want_set: LOG.append(('lsc ' + ip, dict(want_set))); LST[ip].update(want_set); return {'dps': dict(want_set), 'v': '3.5'}
    return {'dps': dict(LST[ip]), 'v': '3.5'}


m.http, m.ikea_raw, m.wiz_send, m.tapo_request, m.lsc_talk = fake_http, fake_ikea, fake_wiz, fake_tapo, fake_lsc
m.wiz_find = lambda ms=0: {'ok': True, 'body': '{"lamps":[]}'}; m.lsc_locate = lambda i, k, p, sec=9: (_ for _ in ()).throw(RuntimeError('not found')); m.newer_pc = lambda: ''
m.IKEA['10.0.0.60'] = {'tok': 't', 'pin': 'pin'}; m.TAPO.update(u='a', p='b'); m.TUYA['keys'] = {'lamp1': 'k' * 16, 'plug1': 'k' * 16}
S = lambda ip, n, **k: dict({'ip': ip, 'friendly': n, 'name': n, 'icon': 'bulb', 'mac': 'AABBCCDDEE%02d' % int(re.sub(r'\D.*', '', ip.split('.')[3]))}, **k)
DEVS = [S('10.0.0.1', 'Tas'), S('10.0.0.2', 'Tas lamp'), S('10.0.0.3', 'Two 1', pw='a&b'), S('10.0.0.3#2', 'Two 2', pw='a&b'), S('10.0.0.4', 'Sh2', kind='shelly', gen=2, comp='switch'), S('10.0.0.5', 'Sh1', kind='shelly', gen=1),
        S('10.0.0.6', 'Sh rgbcct', kind='shelly', gen=3, comp='rgbcct'), S('10.0.0.7', 'Sh duo', kind='shelly', gen=1, comp='g1light'), S('10.0.0.8', 'Sh cct', kind='shelly', gen=3, comp='cct'), S('10.0.0.9', 'Sh dimmer', kind='shelly', gen=3, comp='light')]
LC = lambda **k: {a[1:]: {'c': b} for a, b in k.items()}
LAMP = {'m': 'lamp1', 'ip': '10.0.0.71', 'v': '3.5', 'cat': 'dj', 'n': 'LSC lamp', 'sw': ['20'], 'c': LC(_20='switch_led', _21='work_mode', _22='bright_value_v2', _23='temp_value_v2', _24='colour_data_v2', _26='countdown_1')}
W = [{'m': 'a1b2c3d4e5f6', 'ip': '10.0.0.81', 'mod': 'ESP01_SHRGB1C_31', 'n': 'WiZ colour'}]
T = [{'m': 'aabbcc000001', 'ip': '10.0.0.91', 'p': 'klap', 'f': 'tapo', 'k': 'rgb', 'mod': 'L530', 'n': 'Tapo bulb'}, {'m': 'aabbcc000002', 'ip': '10.0.0.92', 'p': 'klap', 'f': 'tapo', 'k': 'plug', 'mod': 'P115', 'n': 'Tapo plug'},
     {'m': 'aabbcc000003', 'ip': '10.0.0.93', 'p': 'xor', 'f': 'kasa', 'k': 'rgb', 'mod': 'KL130', 'n': 'Kasa bulb'}, {'m': 'aabbcc000004', 'ip': '10.0.0.94', 'p': 'xor', 'f': 'kasa', 'k': 'plug', 'mod': 'HS110', 'n': 'Kasa plug'}]
ALL = [d['ip'] for d in DEVS] + ['hue:1', 'hue:2', 'hue:3', 'ikea:aa-1_1', 'ikea:aa-2_1', 'ikea:aa-3_1', 'wiz:a1b2c3d4e5f6'] + ['tapo:' + x['m'] for x in T] + ['lsc:lamp1', 'lsc:plug1']
COL = ['10.0.0.2', '10.0.0.6', 'hue:1', 'ikea:aa-1_1', 'wiz:a1b2c3d4e5f6', 'tapo:aabbcc000001', 'tapo:aabbcc000003', 'lsc:lamp1']; WH = COL + ['10.0.0.7', '10.0.0.8', 'hue:2', 'ikea:aa-2_1']; DIM = WH + ['10.0.0.9']
sc = lambda i, acts, lv=None, **k: dict({'id': i, 'name': i, 'icon': 'house', 'acts': acts, 'lv': lv or {}, 'others': False, 'timers': ''}, **k); on = lambda L: {k: 'on' for k in L}
SCENES = [sc('all on', on(ALL)), sc('all off', {}, others=True), sc('mixed', {'10.0.0.1': 'on', '10.0.0.3#2': 'off', 'hue:3': 'on', 'ikea:aa-3_1': 'off', 'lsc:plug1': 'on', 'tapo:aabbcc000002': 'off'}),
          sc('dim 7', on(DIM), {k: {'b': 7} for k in DIM}), sc('dim 45', on(DIM), {k: {'b': 45} for k in DIM}), sc('orange 30', on(COL), {k: {'b': 30, 'c': '#ff8800'} for k in COL}), sc('blue', on(COL), {k: {'c': '#3355cc'} for k in COL}),
          sc('warm 40', on(WH), {k: {'b': 40, 'w': 85} for k in WH}), sc('cool 100', on(WH), {k: {'b': 100, 'w': 0} for k in WH}), sc('off keeps no mood', {'hue:1': 'off', '10.0.0.2': 'off'}, {'hue:1': {'b': 5}, '10.0.0.2': {'c': '#ff0000'}}),
          sc('one lamp, rest off', {'hue:1': 'on'}, {'hue:1': {'b': 20}}, others=True), sc('holiday', {'10.0.0.1': 'off', '10.0.0.3': 'off', '10.0.0.4': 'off'}, timers='pause'), sc('back', {'10.0.0.1': 'on', '10.0.0.4': 'on'}, timers='resume')]
SETUP = {'tas_devs': DEVS, 'tas_scenes': SCENES, 'tas_groups': [], 'tas_hue': {'ip': '10.0.0.50', 'key': 'abcdefghijklmnopqrstuvwxyz'}, 'tas_ikea': {'ip': '10.0.0.60'}, 'tas_wiz': W, 'tas_tapo': T,
         'tas_lsc': [LAMP, {'m': 'plug1', 'ip': '10.0.0.72', 'v': '3.5', 'cat': 'cz', 'n': 'LSC plug', 'sw': ['1'], 'c': LC(_1='switch_1', _9='countdown_1')}], 'tas_share_v': '2'}


def setup(**k):
    with m._slock: m._store.clear(); m._store.update({a: b if isinstance(b, str) else json.dumps(b) for a, b in dict(SETUP, **k).items()})


def norm(L):   # per device, in the order sent; same command sent twice counts as twice
    o = {}
    for x in L:
        g = o.setdefault(str(x[0]), []); v = [x[1], dict((a, b[0]) if isinstance(b, list) else (a, b) for a, b in (x[2].items() if isinstance(x[2], dict) else x[2]))] if len(x) == 3 and not isinstance(x[2], str) else list(x[1:])
        if g and len(v) == 2 and g[-1][0] == v[0] and (str(v[0]).endswith('.Set') and v[0] != 'KVS.Set' or str(v[0]).startswith('/light')): g[-1][1].update(v[1])   # Shelly lamp: the page sends brightness and white one after the other, the server in one go
        else: g.append(v)
    two = lambda g: sorted(g) if g and all(re.match(r'\["Power', x) for x in g) else g   # the page switches both relays of one box at the same moment: any order
    return {k: two([json.dumps(v, sort_keys=True) for v in g]) for k, g in o.items()}


def same(n, a, b):
    a, b = norm(a), norm(b); d = {k: (a.get(k), b.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}
    chk('%s: app page and house server send the same (%d devices)' % (n, len(a)), a and not d, d)


setup(); m.LAN = True; m.LOCAL = A; m.load_app(); srv = m.ThreadingHTTPServer(('127.0.0.1', 8833), m.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox']); pg = b.new_page(viewport={'width': 412, 'height': 900}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://127.0.0.1:8833/'); t0 = time.time(); ready = 0
    while time.time() - t0 < 60 and not ready:
        time.sleep(1); ready = pg.evaluate("""() => { try { return !!(hueLights && ikeaDevs && Object.keys(ikeaDevs).length && ['10.0.0.2','10.0.0.6','10.0.0.7','10.0.0.8','10.0.0.9'].every(i => devLight[i]) && tapoUp('aabbcc000001') && tapoUp('aabbcc000003') && lscUp('lamp1') && lscUp('plug1')) } catch (e) { return false } }""")
    chk('the page knows every device', ready, pg.evaluate("() => JSON.stringify({h: !!hueLights, i: !!ikeaDevs, d: Object.keys(devLight), l: [lscUp('lamp1'), lscUp('plug1')], t: tapoUp('aabbcc000001')})"))
    n = pg.evaluate('() => sceneDevs().map(d => d.ip).sort()'); chk('the page has the devices of this test', set(ALL) <= set(n), n)
    for s in SCENES:
        setup(); l0 = json.dumps(LST); LOG.clear(); pg.evaluate("i => runScene(i)", s['id']); time.sleep(1.2); a = list(LOG); LST.clear(); LST.update(json.loads(l0)); setup(); LOG.clear(); r = m.scene_run(s['id']); same(s['name'], a, list(LOG))
        if s['id'] == 'all off': chk('all off: only the lamp that is unplugged is named', r['bad'] == ['Hue gone'] and r['n'] - r['done'] == 1, r)
        elif s['id'] not in ('one lamp, rest off',): chk(s['name'] + ': all done', not r['bad'] and r['done'] == r['n'] == len(s['acts']), r)
    # over http, like a page would ask it
    tok = pg.evaluate("async () => { const f = (h, b) => fetch('/api/scene', {method: 'POST', headers: h, body: JSON.stringify(b)}).then(async r => [r.status, await r.json()]), T = {'X-PC-Token': __PC.token}; return [await f(T, {id: 'mixed'}), await f({}, {id: 'mixed'}), await f(T, {id: 'nope'})]; }")
    chk('/api/scene works', tok[0][0] == 200 and tok[0][1]['ok'] and json.loads(tok[0][1]['body'])['done'] == 6, tok[0]); chk('/api/scene without the token: refused', tok[1][0] == 403, tok[1]); chk('unknown scene is said', not tok[2][1]['ok'] and 'no such scene' in tok[2][1]['body'], tok[2])
    chk('no errors on the page', not errs, errs); b.close()

# ---- the phone's house server (Scenes.java) must send the same as the PC version ----
JV = None
if shutil.which('javac'):
    sys.path.insert(0, R + '/tools/java'); import bench
    UN = lambda i: {'lamp1': 1, 'plug1': 1}[i]
    JV = bench.start({'http': lambda u, b: fake_http(u, b)[1], 'ikea': lambda ip, me, pa, b: fake_ikea(ip, me, pa, b)[1], 'wiz': fake_wiz, 'tapo': lambda ip, pr, j: fake_tapo(ip, pr, j)['body'], 'lsc': lambda ip, i, v, s, w: json.dumps(fake_lsc(ip, i, '', v, s))})
    def jstore():
        with m._slock: JV('store', v=dict(m._store))
    EX = [sc('white only', on(WH), {k: {'w': 60} for k in WH}), sc('odd', {'hue:4': 'on', 'govee:1': 'on', '10.0.0.99': 'on'})]
    for s in SCENES + EX:
        setup(tas_scenes=SCENES + EX); l0 = json.dumps(LST); LOG.clear(); r = m.scene_run(s['id']); a = list(LOG); LST.clear(); LST.update(json.loads(l0)); jstore(); LOG.clear(); q = JV('scene', id=s['id']); b1 = list(LOG)
        A1, B1 = norm(a), norm(b1); d = {k: (A1.get(k), B1.get(k)) for k in set(A1) | set(B1) if A1.get(k) != B1.get(k)}; chk('phone = PC: ' + s['name'], not d and (q.get('n'), q.get('done'), sorted(q.get('bad') or [])) == (r['n'], r['done'], sorted(r['bad'])), (d, q, r))
    for nm, x in (('auto-off', dict(LAMP, ao=10)), ('asleep at 1 %', dict(LAMP, t={'2': {'E': 1, 'M': 0, 'T': '00:00', 'D': '0000000', 'A': 0}}, lk={'c': 0, 'b': 60, 't': 30})), ('asleep, colour', dict(LAMP, t={'2': {'E': 1, 'M': 0, 'T': '00:00', 'D': '0000000', 'A': 0}}, lk={'c': 1, 'b': 60, 'h': 120, 's': 80}))):
        res = []
        for go in (lambda: m.scene_run('x'), lambda: (jstore(), JV('scene', id='x'))):
            setup(tas_lsc=[x], tas_scenes=[sc('x', on(['lsc:lamp1']))]); LST['10.0.0.71'].update({'21': 'white', '22': 10}); LOG.clear(); go(); res.append(list(LOG))
        LST['10.0.0.71'].update({'21': 'white', '22': 500}); chk('phone = PC: LSC lamp ' + nm, res[0] and res[0] == res[1], res)
    DOWN.update({'10.0.0.1', '10.0.0.50', '10.0.0.81', '10.0.0.71'}); setup(); r = m.scene_run('all on'); jstore(); q = JV('scene', id='all on'); DOWN.clear(); chk('phone = PC: switched off things are named', sorted(q['bad']) == sorted(r['bad']) and q['done'] == r['done'], (q, r))
    now = datetime.datetime(2026, 12, 29, 22, 0, 0); chk('phone: Off time 22:30 = 1808 s', JV('offin', t=int(now.timestamp() * 1000), x={'t': {'2': {'E': 1, 'M': 0, 'T': '22:30', 'D': '1111111', 'A': 0}}})['s'] == 1808)
    chk('phone: never a password in a message', 'geheim' not in JV('why', s='HTTP 401 http://x/cm?user=admin&password=geheim&cmnd=x')['s'] and JV('why', s='java.net.SocketTimeoutException: failed to connect to /10.0.0.1')['s'] == 'not reachable')

# ---- only the house server ----
setup(tas_scenes=SCENES + [sc('white only', on(WH), {k: {'w': 60} for k in WH})]); LOG.clear(); r = m.scene_run('white only'); L = norm(LOG)
chk('white only: every lamp gets its white', all(any(w in x for x in sum(L.values(), [])) for w in ('"ct": 255', 'CT 255', '"temp": 3920', '"colorTemperature": 3920', '"color_temp": 3920', '"23": 400')) and not r['bad'], L)
chk('by name, any case', m.scene_run('ALL ON')['name'] == 'all on')
DOWN.update({'10.0.0.1', '10.0.0.50', '10.0.0.81', '10.0.0.71'}); setup(); r = m.scene_run('all on'); DOWN.clear()
chk('switched off things are named, the rest goes on', set(r['bad']) == {'Tas', 'Philips Hue Bridge', 'WiZ colour', 'LSC lamp'} and r['done'] == len(ALL) - 3 - 3, r); chk('no key or password in the terminal line', 'abcdefghijkl' not in m.scene_text(r) and 'a%26b' not in m.scene_text(r), m.scene_text(r))
setup(tas_devs=[S('10.0.0.1', 'Same'), S('10.0.0.2', 'Same')], tas_scenes=[sc('x', on(['10.0.0.1', '10.0.0.2']))]); DOWN.update({'10.0.0.1', '10.0.0.2'}); r = m.scene_run('x'); DOWN.clear(); chk('two switches with one name count as two', r['done'] == 0 and r['n'] == 2, r)
setup(tas_devs=[S('8.8.8.8', 'Out'), S('10.0.0.1/x?', 'Odd')], tas_scenes=[sc('x', {'8.8.8.8': 'on', '10.0.0.1/x?': 'on'})]); LOG.clear(); r = m.scene_run('x'); chk('only home addresses', r['bad'] == ['Out'] and not LOG, (r, LOG))
setup(tas_scenes=[sc('x', {'govee:1': 'on', 'snf:2': 'off', '10.0.0.99': 'on'})]); r = m.scene_run('x'); chk('Govee and eWeLink are named, a removed switch is not', len(r['skipped']) == 2 and r['n'] == 0, r)
for v in ('', '{', '[1, null, {"id": "a"}]', '[{"id": "a", "acts": 5, "lv": [], "others": 1}]'):
    setup(tas_scenes=v)
    try: m.scene_list(); r = m.scene_run('a') if '"a"' in v else 1; chk('odd scenes don\'t crash %r' % v[:20], r)
    except Exception as e: chk('odd scenes don\'t crash %r' % v[:20], 0, repr(e))
# LSC / Tuya lamp: auto-off and its own Off time go along; WiZ auto-off
now = datetime.datetime(2026, 12, 29, 22, 0, 0); chk('Off time 22:30 = 1808 s', m._lsc_off_in({'t': {'2': {'E': 1, 'M': 0, 'T': '22:30', 'D': '1111111', 'A': 0}}}, now) == 1808); chk('Off time only on Sunday: none', m._lsc_off_in({'t': {'2': {'E': 1, 'M': 0, 'T': '22:30', 'D': '1000000', 'A': 0}}}, now) == 0)
setup(tas_lsc=[dict(LAMP, ao=10)], tas_wiz=[dict(W[0], ao=5)], tas_scenes=[sc('x', on(['lsc:lamp1', 'wiz:a1b2c3d4e5f6'])), sc('y', {'lsc:lamp1': 'off', 'wiz:a1b2c3d4e5f6': 'off'})]); LOG.clear(); m.scene_run('x')
chk('LSC auto-off 10 min goes along', ('lsc 10.0.0.71', {'20': True, '26': 600}) in LOG, LOG); e = m.WIZS['auto'].get('a1b2c3d4e5f6'); chk('WiZ auto-off 5 min starts', e and 295 < e[1] / 1000 - time.time() < 301, e); m.scene_run('y'); chk('WiZ auto-off stops with off', not m.WIZS['auto'], m.WIZS)
setup(tas_lsc=[dict(LAMP, t={'2': {'E': 1, 'M': 0, 'T': '00:00', 'D': '0000000', 'A': 0}}, lk={'c': 0, 'b': 60, 't': 30})], tas_scenes=[sc('x', on(['lsc:lamp1']))]); LST['10.0.0.71']['22'] = 10; LOG.clear(); m.scene_run('x'); chk('LSC lamp asleep at 1 %: comes back at its own brightness', LOG and LOG[0][1].get('22') == 600 and LOG[0][1].get('23') == 300, LOG)
print('\n%d OK, %d wrong' % (ok, bad)); os._exit(bool(bad))
