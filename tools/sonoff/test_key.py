#!/usr/bin/env python3
# Checks site/sonoff-key.py on any computer (no packages): login at a pretend eWeLink, the 6 digits, giving the keys to an "app"
import hashlib, hmac, json, os, re, secrets, subprocess, sys, tempfile, time, urllib.error, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); ok = bad = 0
def t(n, c, x=''):
    global ok, bad
    ok, bad = ok + bool(c), bad + (not c); print(('OK   ' if c else 'BAD  ') + n, '' if c else x, flush=True)
def get(code):
    dk = hashlib.pbkdf2_hmac('sha1', code.encode(), b'scan-control-sonoff', 60000, 32); M = lambda s: hmac.new(dk, s.encode(), hashlib.sha256); n = secrets.token_hex(16)
    try: r = json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:8802/sonoff?n=%s&p=%s' % (n, M('ask:' + n).hexdigest()), timeout=10).read())
    except urllib.error.HTTPError as e: return e.code
    if M('m:%s:%s:%s' % (n, r['iv'], r['d'])).hexdigest() != r['m']: return 'bad seal'
    d = bytearray(bytes.fromhex(r['d']))
    for i in range(0, len(d), 32):
        for j, v in enumerate(M('k:%s:%s:%d' % (n, r['iv'], i // 32)).digest()):
            if i + j < len(d): d[i + j] ^= v
    return json.loads(bytes(d))
env = dict(os.environ, PYTHONIOENCODING='utf-8')
o = subprocess.run([sys.executable, os.path.join(H, 'fake_key.py'), 'wrong'], stdout=subprocess.PIPE, env=env).stdout.decode('utf-8'); t('wrong password: says what eWeLink says', 'eWeLink says: wrong password' in o, o)
f = tempfile.NamedTemporaryFile(delete=False); p = subprocess.Popen([sys.executable, '-u', os.path.join(H, 'fake_key.py')], stdout=f, stderr=subprocess.STDOUT, env=env)
said = lambda: open(f.name, encoding='utf-8').read(); m = None
for _ in range(60):
    time.sleep(.5); m = re.search(r'(?m)^ +(\d{3}) (\d{3})\s*$', said())
    if m: break
t('shows 6 digits', m, said())
if m:
    c = m.group(1) + m.group(2); w = '000000' if c != '000000' else '111111'; r = get(c); t('right number: 2 keys, names clean', isinstance(r, dict) and [d['id'] for d in r['devs']] == ['1000000001', '1000000002'] and r['devs'][0]['n'] == 'Kamer R4 b' and r['devs'][0]['u'] == 138, r)
    t('no key and no password on the screen', '89ab-cdef' not in said() and 'pw' not in said().split()); t('wrong number: 403', get(w) == 403); t('another phone, same number', isinstance(get(c), dict)); [get(w) for _ in range(4)]; t('after 5 wrong numbers: stopped, also for the right one', get(c) == 410 and 'Stopped' in said())
p.kill(); print(ok, 'OK,', bad, 'BAD'); sys.exit(bad)
