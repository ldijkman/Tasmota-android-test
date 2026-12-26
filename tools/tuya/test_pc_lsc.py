"""PC 1.35: the Tuya code in pc/scan-control.py against fake_plug.py (tinytuya) and fake_tuya.py (Tuya's own library).
   pip install tinytuya tuya-device-sharing-sdk ; python3 tools/tuya/test_pc_lsc.py"""
import datetime, importlib.util, json, os, subprocess, sys, tempfile, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = R + '/tools/tuya/'; T = tempfile.mkdtemp()
os.environ.update(HOME=T, SC_TUYA_LOGIN='http://127.0.0.1:8099'); sys.argv = ['scan-control.py']
PR = [subprocess.Popen([sys.executable, D + 'fake_plug.py'], stdout=open(T + '/plug.log', 'w')), subprocess.Popen([sys.executable, D + 'fake_tuya.py'], stdout=subprocess.DEVNULL)]
LP = subprocess.Popen([sys.executable, '-c', "import sys;sys.path.insert(0,%r);import fake_plug as f;f.plug('127.0.0.36','3.5L')" % D], stdout=open(T + '/lamp.log', 'w')); PR.append(LP); time.sleep(2.5)
sp = importlib.util.spec_from_file_location('sc', R + '/pc/scan-control.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
ok = bad = 0
def chk(n, c, x=''):
    global ok, bad
    ok += bool(c); bad += not c; print('OK  ' if c else 'FAIL', n, '' if c else str(x)[:300], flush=True)
def err(f):
    try: return 'no error: %r' % (f(),)
    except Exception as e: return str(e)
K = 'k3y#0123456789ab'
try:
    for ip, v in (('31', '3.1'), ('33', '3.3'), ('34', '3.4'), ('35', '3.5'), ('22', '3.3')):
        a = '127.0.0.' + ip; r = m.lsc_talk(a, 'dev', K, v, None, [19], '1,9,18,19,20'); chk('%s (%s) read' % (v, ip), '1' in r['dps'] and r['dps'].get('19', 0) >= 421, r)
        r = m.lsc_talk(a, 'dev', K, v, {'1': True}); chk('%s set' % v, r['dps'].get('1') is True, r); chk('%s is on' % v, m.lsc_talk(a, 'dev', K, v, None, None, '1')['dps']['1'] is True)
        r = m.lsc_talk(a, 'dev', K, '', None, None, '1'); chk('version found by itself', r['v'] == v, r)
        if v != '3.1': e = err(lambda: m.lsc_talk(a, 'dev', 'x' * 16, v)); chk('%s wrong key is said' % v, 'key' in e or 'closed' in e, e)
    e = err(lambda: m.lsc_talk('127.0.0.99', 'dev', K, '3.3')); chk('off: not reachable', 'not reachable' in e, e); chk('only home addresses', 'home network' in err(lambda: m.lsc_talk('8.8.8.8', 'dev', K, '3.3')))
    r = m.lsc_talk('127.0.0.36', 'l', K, '3.5', {'20': True, '21': 'white', '22': 500}); chk('lamp white 50 %', r['dps'].get('22') == 500 or r['dps'].get('20') is True, r)
    # the calls of the devices
    q = json.dumps({'gwId': 'abc', 'ip': '1.2.3.4', 'version': '3.5'}).encode(); chk('udp 3.5 heard', (m._lsc_heard(m._lsc_pack(m._L66, 0, 0x13, b'\0\0\0\0' + q, m._LSC_UDP)) or {}).get('gwId') == 'abc')
    chk('udp 3.3 heard', (m._lsc_heard(m._lsc_pack(m._L55, 0, 0x13, b'\0\0\0\0' + m.Aes(m._LSC_UDP).ecb(q), None)) or {}).get('gwId') == 'abc'); chk('udp rubbish', m._lsc_heard(b'hello') is None)
    # login, list, add
    A = lambda p, **q: m.lsc_api('/api/' + p, q); J = lambda r: json.loads(r['body'])
    chk('not logged in', J(A('tuyahas')) == {'ok': False}); chk('wrong User Code', 'refused' in A('tuyastart', code='WRONG1')['body']); chk('QR text', J(A('tuyastart', code='AbC123'))['qr'] == 'tuyaSmart--qrLogin?token=QRTOKEN42')
    chk('not scanned yet', [J(A('tuyacheck'))['ok'] for _ in range(3)] == [False, False, True]); chk('logged in', J(A('tuyahas'))['ok'])
    d = J(A('tuyacams'))['devs']; chk('devices (login renewed)', {x['n'] for x in d} >= {'LSC Power Plug', 'LSC smart GU10'} and m.TUYA['login']['acc'] == 'ACC2', d); chk('no key in the list', K not in json.dumps(d))
    m.lsc_find = lambda s, o=None: []   # nothing calls out here: look with the key
    r = A('lscadd', dev='bfplug00000000000001', prefix='127.0.0.'); a = J(r) if r['ok'] else {}; chk('add: found with its key', a.get('ip', '').startswith('127.0.0.') and a['codes']['19'] == {'c': 'cur_power', 's': 1} and '1' in a['dps'], r); chk('no key in the answer', K not in r['body'])
    r = A('lsc', dev='bfplug00000000000001', ip=a['ip'], ver=a['v'], set='{"1":false}'); chk('switch through the page question', r['ok'], r); r = A('lsc', dev='other', ip=a['ip'], ver='3.3'); chk('no key: says add again', 'add it again' in r['body'])
    st = os.stat(m.TUYAF); chk('key file only for you', os.name == 'nt' or oct(st.st_mode)[-3:] == '600', oct(st.st_mode)); m.TUYA.update(login={}, keys={}); m.tuya_load(); chk('still there after a restart', m.TUYA['keys'] == {'bfplug00000000000001': K} and m.TUYA['login'])
    # schedules of this program
    n = datetime.datetime.now(); hm = n.strftime('%H:%M'); A('lsccfg', devs=[{'m': 'bfplug00000000000001', 'ip': a['ip'], 'v': a['v'], 't': [{'n': 1, 'M': 0, 'T': hm, 'D': '1111111', 'A': 1, 'X': '1', 'S': {'1': True}}]}], loc=None)
    m.lsc_cycle(n); time.sleep(2); on = lambda: m.lsc_talk(a['ip'], 'x', K, a['v'], None, None, '1')['dps']['1']; chk('time switches it on', on() is True)
    m.lsc_talk(a['ip'], 'x', K, a['v'], {'1': False}); m.lsc_cycle(n); time.sleep(1); chk('only once', on() is False)
    m._WIZ_FIRED.clear(); m.WIZS['lsc']['devs'][0]['t'][0].update(A=2); m.lsc_cycle(n); time.sleep(2.5); chk('toggle', on() is True); m._WIZ_FIRED.clear(); m.WIZS['lsc']['devs'][0]['t'][0]['D'] = '0000000'; m.lsc_talk(a['ip'], 'x', K, a['v'], {'1': False}); m.lsc_cycle(n); time.sleep(1); chk('not on another day', on() is False)
    m._WIZ_FIRED.clear(); t = m.WIZS['lsc']['devs'][0]; t['t'][0].update(D='1111111', A=1); t['ip'] = '127.0.0.99'; m.lsc_find = lambda s, o=None: [{'id': o, 'ip': a['ip'], 'v': a['v']}]; m.lsc_cycle(n); time.sleep(3); chk('new address: found and switched', on() is True)
    A('lscforget', dev='bfplug00000000000001'); chk('forget', m.TUYA['keys'] == {}); A('tuyaout'); chk('logged out', not J(A('tuyahas'))['ok'] and json.load(open(m.TUYAF))['login'] == {})
finally:
    for p in PR: p.kill()
print(ok, 'ok', bad, 'bad'); sys.exit(bad > 0)
