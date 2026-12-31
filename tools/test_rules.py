"""Rules (When / Then) of the house server: pc/scan-control.py. Pretend switches, own clock; nothing leaves this PC.
   python3 tools/test_rules.py          the PC version
   python3 tools/test_rules.py java     the same tests for the phone's house server (Rules.java), needs a JDK"""
import datetime, importlib.util, json, os, sys, tempfile, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ['HOME'] = tempfile.mkdtemp(); JAVA = 'java' in sys.argv; sys.argv = ['scan-control.py']; sys.dont_write_bytecode = True
sp = importlib.util.spec_from_file_location('sc', R + '/pc/scan-control.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); ok = bad = 0; LOG = []; m.print = lambda *a, **k: None


def chk(n, c, x=''):
    global ok, bad
    ok += bool(c); bad += not c; print('OK  ' if c else 'FAIL', n, '' if c else str(x)[:900], flush=True)


ON = {'10.0.0.1': False, '10.0.0.2': False}; W = {'10.0.0.1': 0.0}; HUM = [50.0]; DOWN = set()


def http(url, body=None, *a, **k):
    u = m.urllib.parse.urlsplit(url); h = u.hostname; c = m.urllib.parse.parse_qs(u.query).get('cmnd', [''])[0]
    if h in DOWN or h not in ON: raise OSError(113, 'No route to host')
    if c.startswith('Power'): ON[h] = c.endswith('ON'); LOG.append((h, c))
    return 200, json.dumps({'StatusSNS': {'ENERGY': {'Power': W.get(h, 0), 'Total': 1}, 'AM2301': {'Temperature': 21, 'Humidity': HUM[0]}, 'TempUnit': 'C'}} if c.startswith('Status 8') else {'POWER': 'ON' if ON[h] else 'OFF'})


m.http = http; m.LAN = True
m._rule_go = lambda r, rows=None: m.rule_fire(r, rows); ST = lambda: m._R['st']; OFF = lambda: m._R['off']; OFFNOW = lambda: m._R['off'].update({k: 1 for k in m._R['off']})
m._H['cfg'] = {'devs': [{'k': 'aa', 'h': '10.0.0.1', 't': 't', 'g': 1, 'n': 'Washer', 'th': 0, 'rl': []}, {'k': 'bb', 'h': '10.0.0.2', 't': 't', 'g': 1, 'n': 'Lamp', 'th': 0, 'rl': []}], 'ikea': ''}
if JAVA:
    sys.path.insert(0, R + '/tools/java'); import bench
    J = bench.start({'http': lambda u, b: m.http(u, b)[1], 'ikea': lambda ip, me, p, b=None: m.ikea_request(ip, me, p, b)['body'], 'dev': lambda d: json.dumps(m.hist_read_dev(json.loads(d))), 'tapo': lambda ip, p, j: m.tapo_request(ip, p, j)['body'], 'wiz': lambda ip, j: m.wiz_send(ip, j), 'lsc': lambda ip, i, v, s, w: json.dumps(m.lsc_talk(ip, i, ''))})
    J('cfg', v=m._H['cfg']); KEEP = {}
    def jst(do, **k):
        with m._slock: J('store', v=dict(m._store))
        r = J(do, **k); KEEP.update(r if do == 'tick' else {}); return r
    m.rules_clock = lambda now: jst('tick', t=int(now.timestamp() * 1000)) and None; m.rules_watch = lambda t: jst('look', t=t) and None; m.rules_api = lambda read=False: jst('api', read=read); m.rules_load = lambda: J('reload')
    ST = lambda: m.rules_api()['st']; OFF = lambda: jst('tick', t=1) and KEEP['off']; OFFNOW = lambda: KEEP['off'] and J('offnow', k=list(KEEP['off'])); m.rule_read = None
DV = [{'ip': '10.0.0.1', 'friendly': 'Washer'}, {'ip': '10.0.0.2', 'friendly': 'Lamp'}]


def setup(rules, **k):
    LOG.clear(); DOWN.clear(); ON.update({'10.0.0.1': False, '10.0.0.2': False})
    if JAVA: J('reset')
    for x in ('st', 'fired', 'off', 'edge', 'runs', 'stop', 'again'): m._R[x].clear()
    with m._slock:
        m._store.clear(); m._store.update({a: json.dumps(b) for a, b in dict({'tas_devs': DV, 'tas_scenes': [{'id': 's1', 'name': 'Evening', 'acts': {'10.0.0.2': 'on'}}], 'tas_rules': rules, 'tas_wiz_loc': {'lat': 52.37, 'lon': 4.89}}, **k).items()})


RU = lambda w, t=None, **k: dict({'id': 'r1', 'on': True, 'ts': 1000, 'w': w, 't': t or [{'s': 's1'}]}, **k)
D = lambda h, mi, s=0, d=29: datetime.datetime(2026, 12, d, h, mi, s)
T = {'k': 'time', 'T': '18:30', 'D': '1111111'}
setup([RU(T)]); m.rules_clock(D(18, 29, 45)); chk('not before its time', not LOG); m.rules_clock(D(18, 30)); chk('at its time: the scene runs', LOG == [('10.0.0.2', 'Power ON')], LOG); m.rules_clock(D(18, 30, 15)); m.rules_clock(D(18, 32)); chk('only once', len(LOG) == 1); m.rules_clock(D(18, 30, 0, 30)); chk('and again the next day', len(LOG) == 2, LOG)
chk('what it did is kept', m.rules_api()['st']['r1']['ok'] and 'Evening: 1 of 1' in m.rules_api()['st']['r1']['x'], m.rules_api())
m._R['fired'].clear(); m._R['st'].clear(); m.rules_load(); LOG.clear(); m.rules_clock(D(18, 31, 0, 30)); chk('a restart in that minute does not run it twice', not LOG, LOG)
setup([RU(T, on=False)]); m.rules_clock(D(18, 30)); chk('switched off: does nothing', not LOG)
setup([RU(dict(T, D='1000001'))]); m.rules_clock(D(18, 30)); chk('Tuesday not chosen', not LOG); m.rules_clock(D(18, 30, 0, 27)); chk('Sunday chosen', len(LOG) == 1)
setup([RU(T, ts=D(18, 31, 5).timestamp() * 1000)]); m.rules_clock(D(18, 31, 15)); chk('made a minute after its time: waits for tomorrow', not LOG)
sun = m.sun_minutes(D(1, 1).date(), 52.37, 4.89); s1 = sun[1] + 15; setup([RU({'k': 'sun', 'M': 2, 'T': '+00:15', 'D': '1111111'})]); m.rules_clock(D(s1 // 60, s1 % 60 - 1)); a = len(LOG); m.rules_clock(D(s1 // 60, s1 % 60)); chk('15 min after sunset (%02d:%02d)' % divmod(s1, 60), a == 0 and len(LOG) == 1, LOG)
setup([RU({'k': 'sun', 'M': 2, 'T': '+00:15', 'D': '1111111'})], tas_wiz_loc={}); m.rules_clock(D(16, 45)); chk('no location: nothing, no crash', not LOG and not m.rules_api()['loc']); setup([], tas_wiz_loc={}, tas_hue={'lat': 52, 'lon': 5}); chk('location of the Hue Bridge', m.rules_api()['loc'])
# only if
for n, c, h, want in (('between, inside', {'k': 'btw', 'a': '07:00', 'b': '23:00'}, 18, 1), ('between, outside', {'k': 'btw', 'a': '07:00', 'b': '18:00'}, 18, 0), ('over midnight', {'k': 'btw', 'a': '17:00', 'b': '02:00'}, 18, 1), ('dark', {'k': 'dark'}, 18, 1), ('not light', {'k': 'light'}, 18, 0),
                      ('lamp is off', {'k': 'dev', 'key': 'bb|on:1', 's': 'off', 'n': 'Lamp'}, 18, 1), ('lamp is on', {'k': 'dev', 'key': 'bb|on:1', 's': 'on', 'n': 'Lamp'}, 18, 0)):
    setup([RU(T, c=[c])]); real = datetime.datetime

    class DT(real):
        @classmethod
        def now(cls, tz=None): return D(h, 30)
    m.datetime.datetime = DT
    try: m.rules_clock(D(h, 30))
    finally: m.datetime.datetime = real
    chk('only if: ' + n, len(LOG) == want, (LOG, ST()))
chk('says why it did not run', 'Lamp is off' in ST()['r1']['x'] and ST()['r1']['ok'] is None, ST())
# washing machine: below 5 W for 3 min
setup([RU({'k': 'val', 'key': 'aa|w', 'op': 'lt', 'v': 5, 'u': 'W', 'm': 3})]); W['10.0.0.1'] = .5
for i in range(20): m.rules_watch(1e6 + i * 30)
chk('idle since the start: does nothing', not LOG); W['10.0.0.1'] = 400; m.rules_watch(1e6 + 700); W['10.0.0.1'] = 2; t = 1e6 + 730
for i in range(6): m.rules_watch(t + i * 30)
chk('ready, but not 3 minutes yet', not LOG, LOG); chk('the page can show that it is counting', m.rules_api()['since'].get('r1')); m.rules_watch(t + 180); chk('3 minutes below 5 W: runs', len(LOG) == 1, LOG)
for i in range(10): m.rules_watch(t + 210 + i * 30)
W['10.0.0.1'] = 5.5; m.rules_watch(t + 600); W['10.0.0.1'] = 2; [m.rules_watch(t + 630 + i * 30) for i in range(9)]; chk('not again, also not after wobbling round 5 W', len(LOG) == 1, LOG)
W['10.0.0.1'] = 300; m.rules_watch(t + 1000); W['10.0.0.1'] = 1; m.rules_watch(t + 1030); W['10.0.0.1'] = 300; m.rules_watch(t + 1060); W['10.0.0.1'] = 1; m.rules_watch(t + 1090); m.rules_watch(t + 1240); a = len(LOG); m.rules_watch(t + 1270); chk('a short dip does not count, the next wash does', a == 1 and len(LOG) == 2, LOG)
# humidity, single switch with off again
setup([RU({'k': 'val', 'key': 'aa|h:AM2301', 'op': 'gt', 'v': 70, 'u': '%', 'm': 0}, [{'d': '10.0.0.2', 'a': 'on', 'm': 20}])]); HUM[0] = 60; m.rules_watch(1); HUM[0] = 75; m.rules_watch(31); chk('humidity above 70 %: fan on', LOG == [('10.0.0.2', 'Power ON')], LOG)
o = OFF().get('10.0.0.2'); chk('off again in 20 min', o and 1190 < o - time.time() < 1202, o); m.rules_load(); chk('and still after a restart', OFF().get('10.0.0.2') == o); OFFNOW(); m.rules_clock(D(3, 3)); chk('switched off again', LOG[-1] == ('10.0.0.2', 'Power OFF') and not OFF(), LOG)
HUM[0] = 69; m.rules_watch(61); HUM[0] = 72; m.rules_watch(91); chk('69 → 72 %: no flapping', len(LOG) == 2, LOG); HUM[0] = 60; m.rules_watch(121); HUM[0] = 72; m.rules_watch(151); chk('really dry in between: runs again', len(LOG) == 3, LOG)
OFF(); OFFNOW(); DOWN.add('10.0.0.2'); [m.rules_clock(D(3, 3)) or OFFNOW() for i in range(8)]; chk('lamp does not answer: tried a few times, then it stops', not OFF(), OFF())
# switch on too long / goes on
setup([RU({'k': 'sw', 'key': 'aa|on:1', 's': 'on', 'm': 0}, [{'d': '10.0.0.2', 'a': 'on'}])]); m.rules_watch(1); ON['10.0.0.1'] = True; m.rules_watch(31); m.rules_watch(61); chk('switch goes on: once', LOG == [('10.0.0.2', 'Power ON')], LOG)
setup([RU({'k': 'sw', 'key': 'aa|on:1', 's': 'on', 'm': 60}, [{'d': '10.0.0.1', 'a': 'off'}])]); m.rules_watch(1e6); ON['10.0.0.1'] = True; m.rules_watch(1e6 + 30); m.rules_watch(1e6 + 3000); a = len(LOG); m.rules_watch(1e6 + 3640); chk('on for an hour: off', a == 0 and LOG == [('10.0.0.1', 'Power OFF')], LOG)
# gone
setup([RU({'k': 'gone', 'key': 'aa|', 'm': 10})]); m.rules_watch(1e6); DOWN.add('10.0.0.1'); m.rules_watch(1e6 + 30); m.rules_watch(1e6 + 500); a = len(LOG); m.rules_watch(1e6 + 640); m.rules_watch(1e6 + 700); chk('10 minutes gone: once', a == 0 and len(LOG) == 1, LOG)
setup([RU({'k': 'gone', 'key': 'aa|', 'm': 1})]); m.rules_watch(1e6); DOWN.update(ON); m.rules_watch(1e6 + 30); m.rules_watch(1e6 + 500); chk('nothing answers (no network here): not a device that is gone', not LOG and not ST(), ST())
# two rules that chase each other, deleted things, odd input
setup([RU({'k': 'sw', 'key': 'aa|on:1', 's': 'on', 'm': 0}, [{'d': '10.0.0.1', 'a': 'off'}]), dict(RU({'k': 'sw', 'key': 'aa|on:1', 's': 'off', 'm': 0}, [{'d': '10.0.0.1', 'a': 'on'}]), id='r2')]); m.rules_watch(0); ON['10.0.0.1'] = True; [m.rules_watch(i * 30) for i in range(1, 80)]; chk('a loop is stopped', len(LOG) <= 21 and 'Stopped' in json.dumps(ST()), (len(LOG), ST()))
setup([RU(T, [{'s': 'nope'}])]); m.rules_clock(D(18, 30)); chk('deleted scene is said', 'deleted' in ST()['r1']['x'], ST())
with m._slock: m._store['tas_rules'] = '[]'
m.rules_clock(D(1, 1)); chk('status of a deleted rule goes away', not ST())
setup([RU(T)]); DOWN.add('10.0.0.2'); m.rules_clock(D(18, 30)); chk('a lamp that is off is named', ST()['r1']['ok'] is False and 'not reachable: Lamp' in ST()['r1']['x'], ST())
odd = [None, 5, {}, {'id': 'a'}, {'id': 'b', 'on': 1, 'w': {}}, {'id': 'c', 'on': 1, 'w': {'k': 'time', 'T': 'x'}, 't': 5}, {'id': 'd', 'on': 1, 'w': {'k': 'val', 'key': 'aa|w', 'v': 'x', 'op': 'gt'}}, {'id': 'e', 'on': 1, 'w': {'k': 'val', 'key': 5}}, {'id': 'f', 'on': 1, 'w': dict(T), 'c': [{'k': 'btw'}], 't': [{}]}, dict(RU(T), id='good')]
setup(odd)
try: m.rules_clock(D(18, 30)); m.rules_watch(1); chk('odd rules do no harm, the good one runs', len(LOG) == 1, LOG)
except Exception as e: chk('odd rules do no harm', 0, repr(e))
setup([]); v = m.rules_api(True)['vals']; chk('values for the page', ['aa|w', 'Washer', 'w', 'W', '', 1] in [x[:5] + [round(x[5])] for x in v] or any(x[0] == 'aa|w' for x in v), v)
# 1.44: motion, door and water sensors: pretend IKEA hub + Hue Bridge
SEN = {'mo': False, 'open': False, 'leak': False, 'hue': False}; ASKED = []; XBAD = set()
IKD = lambda: [{'id': 'oc_1', 'type': 'sensor', 'deviceType': 'lightSensor', 'relationId': 'oc', 'isReachable': True, 'attributes': {'customName': 'Hall', 'illuminance': 40}}, {'id': 'oc_2', 'type': 'sensor', 'deviceType': 'occupancySensor', 'relationId': 'oc', 'isReachable': True, 'attributes': {'customName': 'Hall', 'isDetected': SEN['mo'], 'batteryPercentage': 90}},
               {'id': 'd1', 'type': 'sensor', 'deviceType': 'openCloseSensor', 'isReachable': True, 'attributes': {'customName': 'Front door', 'isOpen': SEN['open']}}, {'id': 'w1', 'type': 'sensor', 'deviceType': 'waterSensor', 'isReachable': True, 'attributes': {'model': 'KLIPPBOK', 'waterLeakDetected': SEN['leak']}},
               {'id': 'gone', 'type': 'sensor', 'deviceType': 'motionSensor', 'isReachable': False, 'attributes': {'customName': 'Shed', 'isDetected': True}}, {'id': 'l1', 'type': 'light', 'deviceType': 'light', 'attributes': {'isOn': True}}]
U = '00:17:88:01:02:03:04:05'
HUS = lambda: {'1': {'name': 'Daylight', 'type': 'Daylight', 'state': {'daylight': False}}, '5': {'name': 'Stairs', 'type': 'ZLLPresence', 'uniqueid': U + '-02-0406', 'state': {'presence': SEN['hue']}, 'config': {'reachable': True, 'battery': 80}}, '6': {'name': 'x', 'type': 'ZLLLightLevel', 'uniqueid': U + '-02-0400', 'state': {'lightlevel': 10001}}, '7': {'name': 'y', 'type': 'ZLLTemperature', 'uniqueid': U + '-02-0402', 'state': {'temperature': 2150}}, '9': {'name': 'CLIP', 'type': 'CLIPPresence', 'state': {'presence': True}}}
_http, _ik = m.http, getattr(m, 'ikea_request')


def http2(url, body=None, *a, **k):
    if '/api/k/' in url:
        ASKED.append(url)
        if 'hue' in XBAD: raise OSError(113, 'No route to host')
        i = url.split('/sensors')[1][1:] if '/sensors' in url else ''; return 200, json.dumps(HUS()[i] if i else HUS() if '/sensors' in url else {})
    return _http(url, body, *a, **k)


def ik2(ip, method, path, body=None, *a, **k):
    if 'ikea' in XBAD: raise OSError(113, 'No route to host')
    return {'ok': True, 'body': json.dumps(IKD())}


m.http, m.ikea_request = http2, ik2; m.IKEA['10.0.0.50'] = {'tok': 'x', 'pin': 'y'}; BOX = dict(tas_ikea={'ip': '10.0.0.50'}, tas_hue={'ip': '10.0.0.51', 'key': 'k'})
if JAVA: SENSE = lambda t: KEEP.update(off=jst('sense', t=t)['off']); EVENT = lambda t: jst('event', v=t); OFFS = lambda: KEEP['off']
else: SENSE = lambda t: m.sense_tick(t, False); EVENT = m.sense_event; OFFS = OFF


def sset(rules):
    setup(rules, **BOX); SEN.update({k: False for k in SEN}); XBAD.clear(); ASKED.clear()
    if not JAVA: m._F.update(rows={}, ev={}, ikea=0.0, n=0, hue=0)


t0 = time.time(); EV = lambda i, **a: EVENT(json.dumps({'type': 'deviceStateChanged', 'data': {'id': i, 'attributes': a}}))
setup([], **BOX); v = {x[0]: x for x in m.rules_api(True)['vals']}
chk('values: IKEA motion, light, door, water', v['ikea:oc_2|motion'][1:] == ['Hall', 'motion', 'motion', '', 0] and v['ikea:oc_2|lux'][5] == 40 and v['ikea:d1|open'][5] == 0 and v['ikea:w1|leak'][1] == 'KLIPPBOK' and not any(k.startswith(('ikea:gone', 'ikea:oc_1')) for k in v), v)
chk('values: Hue motion, temperature, light; no made-up sensors', v['hue:s5|motion'][1:] == ['Stairs', 'motion', 'motion', '', 0] and v['hue:s5|t'][5] == 21.5 and v['hue:s5|lux'][5] == 10 and 'hue:s9|motion' not in v, v)
LAMP = [{'d': '10.0.0.2', 'a': 'on', 'm': 5}]; MO = lambda key, **k: RU(dict({'k': 'sw', 'key': key, 's': 'on', 'm': 0}, **k), LAMP)
sset([]); SENSE(t0); chk('no motion rule: asks nothing', not ASKED)
sset([MO('hue:s5|motion')]); SENSE(t0); SEN['hue'] = True; SENSE(t0 + 1); SENSE(t0 + 2); chk('Hue motion: the lamp goes on once', LOG == [('10.0.0.2', 'Power ON')], (LOG, ST())); chk('only this one sensor is asked', ASKED and all(u.endswith('/sensors/5') for u in ASKED), ASKED)
a = OFFS()['10.0.0.2']; SENSE(t0 + 200); b = OFFS()['10.0.0.2']; SEN['hue'] = False; SENSE(t0 + 260); c = OFFS()['10.0.0.2']; chk('still motion: its 5 minutes start again; no motion: they run', abs(b - (t0 + 500)) < 3 and c == b and b > a, (a - t0, b - t0, c - t0))
SEN['hue'] = True; SENSE(t0 + 300); chk('motion again: on again, new 5 minutes', len(LOG) == 2 and OFFS()['10.0.0.2'] >= t0 + 598, (LOG, OFFS()))
n = len(LOG); m.rules_watch(t0 + 330); chk('the slow loop leaves it alone', len(LOG) == n)
sset([MO('hue:s5|motion')]); SEN['hue'] = True; [SENSE(t0 + i) for i in range(5)]; chk('motion at the start: waits for the next time', not LOG, LOG)
sset([MO('ikea:oc_2|motion')]); SENSE(t0); EV('oc_2', isDetected=True); chk('IKEA event: on at once', LOG == [('10.0.0.2', 'Power ON')], (LOG, ST())); EV('oc_2', batteryPercentage=80); EV('l1', isOn=False); EV('oc_2', isDetected=False); EV('oc_2', isDetected=True); chk('every event counts, also a short one', len(LOG) == 2, LOG)
sset([MO('ikea:oc_2|motion')]); SENSE(t0); SEN['mo'] = True; SENSE(t0 + 1); a = len(LOG); SENSE(t0 + 4); chk('without events: read again within seconds', a == 0 and len(LOG) == 1, (a, LOG))
sset([MO('ikea:d1|open', m=10)]); SENSE(t0); SEN['open'] = True; [SENSE(t0 + i) for i in range(5, 600, 5)]; a = len(LOG); SENSE(t0 + 610); chk('door open for 10 minutes', a == 0 and len(LOG) == 1, (a, LOG))
sset([MO('ikea:oc_2|motion', s='off', m=5)]); SENSE(t0); SEN['mo'] = True; SENSE(t0 + 10); SEN['mo'] = False; SENSE(t0 + 20); [SENSE(t0 + i) for i in range(30, 300, 30)]; a = len(LOG); SENSE(t0 + 325); chk('no motion for 5 minutes', a == 0 and len(LOG) == 1, (a, LOG))
sset([MO('ikea:w1|leak')]); SENSE(t0); SEN['leak'] = True; SENSE(t0 + 4); chk('water', len(LOG) == 1, LOG)
sset([MO('hue:s5|motion')]); SENSE(t0); XBAD.update(('hue', 'ikea'))
try: [SENSE(t0 + i) for i in range(1, 30)]; XBAD.clear(); SENSE(t0 + 40); SEN['hue'] = True; SENSE(t0 + 41); chk('Bridge gone and back: works again', len(LOG) == 1, LOG)
except Exception as e: chk('Bridge gone and back', 0, repr(e))
sset([dict(MO('hue:s5|motion'), c=[{'k': 'dev', 'key': 'bb|on:1', 's': 'off', 'n': 'Lamp'}])]); ON['10.0.0.2'] = True; SENSE(t0); SEN['hue'] = True; SENSE(t0 + 1); chk('only if the lamp is off: not run, says why', not LOG and 'Lamp is on' in ST()['r1']['x'], ST())
sset([MO('hue:s5|motion')])
for i in range(12): SEN['hue'] = i % 2 == 1; SENSE(t0 + i)
for i in range(30): SEN['hue'] = i % 2 == 1; SENSE(t0 + 12 + i)
chk('people walk by 21 times: it keeps going', len(LOG) == 21 and 'Stopped' not in json.dumps(ST()), (len(LOG), ST()))
setup([RU({'k': 'val', 'key': 'hue:s5|lux', 'op': 'gt', 'v': 5, 'u': 'lx', 'm': 0})], **BOX); m.rules_watch(1); chk('light level as a value: no crash', not LOG)
m.http, m.ikea_request = _http, _ik
# Tapo, Kasa, WiZ, Hue, LSC values
m.TAPO.update(u='a', p='b'); m.TUYA['keys'] = {'p1': 'k' * 16}
m.tapo_request = lambda ip, p, js: {'ok': True, 'body': json.dumps({'system': {'get_sysinfo': {'relay_state': 1}}, 'emeter': {'get_realtime': {'err_code': 0, 'power_mw': 7300}}} if 'sysinfo' in js else {'error_code': 0, 'result': {'current_power': 4700}} if 'energy' in js else {'error_code': 0, 'result': {'device_on': True}})}
m.wiz_send = lambda ip, t, port=0: '{"result":{"state":true}}'; m.lsc_talk = lambda ip, i, key, ver='', want_set=None, fresh=None, want='': {'dps': {'1': True, '19': 123}, 'v': '3.5'}
setup([], tas_tapo=[{'m': 't1', 'ip': '10.0.0.9', 'k': 'plug', 'n': 'P115'}, {'m': 'k1', 'ip': '10.0.0.8', 'k': 'plug', 'f': 'kasa', 'p': 'xor'}], tas_wiz=[{'m': 'w1', 'ip': '10.0.0.7'}], tas_lsc=[{'m': 'p1', 'ip': '10.0.0.6', 'v': '3.5', 'sw': ['1'], 'c': {'1': {'c': 'switch_1'}, '19': {'c': 'cur_power', 's': 1}}}])
v = {x[0]: x[5] for x in m.rules_api(True)['vals']}; chk('Tapo, Kasa, WiZ and LSC: watts and on/off', v.get('tapo:t1|w') == 4.7 and v.get('tapo:k1|w') == 7.3 and v.get('wiz:w1|on') == 1 and v.get('lsc:p1|w') == 12.3 and v.get('lsc:p1|on') == 1, v)
JAVA or chk('only the asked device', set(m.rule_read({'lsc:p1'})) == {'lsc:p1|on', 'lsc:p1|w'})
for a, b in (('[Errno 113] No route to host', 1), ('<urlopen error [Errno 111] Connection refused>', 1), ('timed out', 1), ('[Errno -2] Name or service not known', 1), ('HTTP 401 http://x/cm?user=admin&password=geheim', 0)): chk('plain words: ' + a[:30], (m.why_text(a) == 'not reachable') == bool(b) and 'geheim' not in m.why_text(a), m.why_text(a))
print('\n%d OK, %d wrong' % (ok, bad)); os._exit(bool(bad))
