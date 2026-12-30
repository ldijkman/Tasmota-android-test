"""Motion sensors with the real loops of the PC version against a pretend hub + Bridge (fake_box.py), own ports, real time (~1 minute).   python3 tools/motion/test_live.py"""
import importlib.util, json, os, sys, tempfile, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R + '/tools/motion'); sys.dont_write_bytecode = True; os.environ['HOME'] = tempfile.mkdtemp(); sys.argv = ['scan-control.py']
import fake_box
sp = importlib.util.spec_from_file_location('sc', R + '/pc/scan-control.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); ok = bad = 0


def chk(n, c, x=''):
    global ok, bad
    ok += bool(c); bad += not c; print('OK  ' if c else 'FAIL', n, '' if c else str(x)[:500], flush=True)


def wait(f, s=6):
    t = time.time()
    while time.time() - t < s and not f(): time.sleep(.02)
    return time.time() - t if f() else None


B = fake_box.start(8183); IP = '127.0.0.1'; m.ikea_ip_ok = lambda ip: True
chk('pair with the hub', m.ikea_pair_start(IP)['ok'] and 'true' in m.ikea_pair_finish(IP)['body'])
RU = lambda i, key, **k: {'id': i, 'on': True, 'ts': 1, 'w': dict({'k': 'sw', 'key': key, 's': 'on', 'm': 0}, **k), 'c': [], 't': [{'d': 'hue:1', 'a': 'on', 'm': 5}]}
S = lambda rules: m._store.update({'tas_rules': json.dumps(rules)})
m._store.update({'tas_devs': '[]', 'tas_hue': json.dumps({'ip': IP + ':8183', 'key': 'k', 'lat': 52, 'lon': 5}), 'tas_ikea': json.dumps({'ip': IP}), 'tas_scenes': '[]'}); m.LAN = True; m._H['cfg'] = {'devs': [], 'ikea': IP}
S([]); __import__('threading').Thread(target=m.rules_loop, daemon=True).start(); time.sleep(7); chk('no motion rule: no websocket, no questions', not B.socks and not B.asked, B.asked)
S([RU('a', 'ikea:oc_2|motion')]); chk('a rule: the websocket opens', wait(lambda: B.socks, 9) is not None); time.sleep(4); n = len(B.asked); time.sleep(8); chk('with the websocket the hub is left alone', len(B.asked) - n <= 1, len(B.asked) - n)
B.ikea('oc_2', isDetected=True); t = wait(lambda: B.lamps); chk('IKEA motion -> lamp on in %d ms' % ((t or 0) * 1000), t is not None and t < 1, (t, m._R['st']))
B.ikea('oc_2', isDetected=False); B.lamps.clear(); B.push = False;
S([RU('b', 'hue:s5|motion')]); time.sleep(8); chk('the hub is let go when no rule needs it', not B.socks, B.socks)
B.hue(True); t = wait(lambda: B.lamps); chk('Hue motion -> lamp on in %d ms' % ((t or 0) * 1000), t is not None and t < 1.6, (t, m._R['st'])); a = m._R['off'].get('hue:1'); time.sleep(3); b = m._R['off'].get('hue:1'); chk('its 5 minutes start again while there is motion', a and b > a, (a, b)); B.hue(False); time.sleep(2); b = m._R['off']['hue:1']; time.sleep(2); chk('and run when the motion stops', m._R['off']['hue:1'] == b)
m._R['off']['hue:1'] = 1; t = wait(lambda: B.lamps[-1][0] is False, 17); chk('lamp off again', t is not None, B.lamps); n = len([1 for x in B.asked if x[0] == 'hue']); time.sleep(5); chk('the Bridge gets one question a second', 4 <= len([1 for x in B.asked if x[0] == 'hue']) - n <= 6)
m.LAN = False; time.sleep(6); n = len(B.asked); time.sleep(4); chk('house server off: nothing more', len(B.asked) == n)
print('\n%d OK, %d wrong' % (ok, bad)); os._exit(bool(bad))
