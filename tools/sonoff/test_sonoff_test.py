#!/usr/bin/env python3
# Checks sonoff_test.py against a made-up eWeLink cloud and a made-up BASIC R4 (no real account or device).
import asyncio, base64, contextlib, datetime, hashlib, io, json, os, stat, sys, tempfile, time
from aiohttp import web, ClientSession
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

os.environ['HOME'] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sonoff_test as S

KEY, ID, PW = '01234567-89ab-cdef-0123-456789abcdef', '1000000001', 'not-a-real-password'
OLD = [{'outlet': 0, 'pulse': 'off', 'switch': 'off', 'width': 500}]
CL = [{'at': '0 22 * * *', 'do': {'switch': 'on'}}]
dev = {'timers': None, 'fires': True, 'takesT': 'timers', 'way': [], 'clBad': 0, 'cw': 0, 'reset': 0, 'tw': 0, 'on': False, 'seq': 1, 'hits': 0, 'pulses': OLD, 'since': 0, 'takes': True}
logins = []
ok = bad = 0


def t(name, c):
    global ok, bad
    ok, bad = ok + bool(c), bad + (not c)
    print(('OK   ' if c else 'BAD  ') + name)


def aes(data, iv, enc):
    c = Cipher(algorithms.AES(hashlib.md5(KEY.encode()).digest()), modes.CBC(iv))
    c = c.encryptor() if enc else c.decryptor()
    return c.update(data) + c.finalize()


def avahi():
    for q in (dev['timers'] or []) if dev['fires'] else []:
        if q.get('type') == 'once' and not q.get('done') and datetime.datetime.strptime(q['at'], '%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=datetime.timezone.utc).timestamp() <= time.time():
            q['done'], dev['on'] = True, q['do']['switches'][0]['switch'] == 'on'
    x = dev['pulses'][0]
    if dev.get('timer', True) and dev['on'] and x['pulse'] == 'on' and time.time() - dev['since'] > x['width'] / 1000:
        dev['on'] = False
    st = json.dumps({'switches': [{'outlet': 0, 'switch': 'on' if dev['on'] else 'off'}], 'pulses': dev['pulses'], 'ssid': 'HomeNet', 'fwVersion': '1.1.0', 'rssi': -50}).encode()
    n = 16 - len(st) % 16
    iv = b'0123456789abcdef'
    d = base64.b64encode(aes(st + bytes([n]) * n, iv, True)).decode()
    txt = ' '.join('"%s"' % x for x in ('id=' + ID, 'type=plug', 'txtvers=1', 'apivers=1', 'encrypt=true',
                   'iv=' + base64.b64encode(iv).decode(), 'data1=' + d[:100], 'data2=' + d[100:], 'seq=%d' % dev['seq']))
    return ('+;wlp2s0;IPv4;eWeLink_%s;_ewelink._tcp;local\n=;wlp2s0;IPv4;eWeLink_%s;_ewelink._tcp;local;eWeLink_%s.local;127.0.0.1;8081;%s\n'
            % (ID, ID, ID, txt))


async def r4(req):
    b = await req.json()
    dev['hits'] += 1
    d = aes(base64.b64decode(b['data']), base64.b64decode(b['iv']), False)
    p = json.loads(d[:-d[-1]])
    if req.match_info['cmd'] == 'getState':
        return web.json_response({'error': 0, 'seq': dev['seq']})
    dev['way'].append(req.match_info['cmd'])
    if dev['reset'] and req.match_info['cmd'] == 'timers':  # like the real one: busy, hangs up
        dev['reset'] -= 1
        req.transport.abort()
        return web.Response()
    if 'timers' in p and dev['takesT'] == req.match_info['cmd']:
        dev['timers'], dev['tw'] = p['timers'], dev['tw'] + 1
        if req.match_info['cmd'] == 'timers':
            return web.json_response({'error': 0, 'seq': dev['seq']})
    if req.match_info['cmd'] in ('timers', 'nonsense'):
        return web.Response(text='')
    if req.match_info['cmd'] == 'pulses' and dev['takes']:
        dev['pulses'] = p['pulses']
        return web.json_response({'error': 0, 'seq': dev['seq']})
    if req.match_info['cmd'] != 'switches' or b['deviceid'] != ID or not b['encrypt']:
        return web.json_response({'error': 400})
    dev['on'] = p['switches'][0]['switch'] == 'on'
    dev['since'] = time.time()
    dev['seq'] += 1
    return web.json_response({'error': 0, 'seq': dev['seq'], 'sequence': b['sequence']})


async def cl_login(req):
    b = await req.json()
    logins.append(b)
    if b['password'] != PW:
        return web.json_response({'error': 10001, 'msg': 'wrong password'})
    return web.json_response({'error': 0, 'data': {'at': 'tok', 'region': 'eu', 'user': {'countryCode': '+31'}}})


async def cl_things(req):
    return web.json_response({'error': 0, 'data': {'thingList': [
        {'itemType': 1, 'itemData': {'deviceid': ID, 'name': 'BASICR4', 'productModel': 'BASICR4', 'devicekey': KEY,
         'params': {'timers': CL, 'timeZone': 1, 'ssid': 'HomeNet'}}},
        {'itemType': 3, 'itemData': {'id': 'group'}}]}})


async def cl_status(req):
    b = await req.json()
    if dev['clBad']:
        dev['clBad'] -= 1
        return web.json_response({'error': 500, 'msg': 'busy'})
    dev['timers'], dev['cw'] = b['params']['timers'], dev['cw'] + (b['id'] == ID and b['type'] == 1)
    return web.json_response({'error': 0, 'data': {}})


async def run(typed, pw=PW, argv=()):
    it = iter(typed)
    def inp(p=''):
        try:
            return next(it)
        except StopIteration:
            raise EOFError
    import builtins
    old, builtins.input = builtins.input, inp
    S.getpass.getpass = lambda p='': pw
    sys.argv = ['sonoff_test.py', *argv]
    out = io.StringIO()
    end = None
    try:
        with contextlib.redirect_stdout(out):
            await S.main()
    except SystemExit as e:
        end = str(e)
    finally:
        builtins.input = old
    return out.getvalue(), end


async def main():
    a = web.Application()
    a.router.add_post('/zeroconf/{cmd}', r4)
    a.router.add_post('/v2/user/login', cl_login)
    a.router.add_get('/v2/device/thing', cl_things)
    a.router.add_post('/v2/device/thing/status', cl_status)
    run_ = web.AppRunner(a)
    await run_.setup()
    await web.TCPSite(run_, '127.0.0.1', 8081).start()
    cloud, local = S.parts()
    cloud.API['eu'] = 'http://127.0.0.1:8081'
    S.find = lambda: S.parse_avahi(avahi())

    o, e = await run(['me@example.com', ''], pw='wrong')
    t('wrong password: clear message', e and 'wrong password' in e)
    t('wrong password: nothing saved', not os.path.exists(S.KEYS))
    o, e = await run(['me@example.com', '', '1', '0', 'i', 'q'])
    t('first run logs in and finds the key', 'with a key: 1' in o and 'The key works' in o)
    t('on, confirmed', '✓ ON' in o and o.count('confirmed by the Sonoff') == 2)
    t('off, confirmed', '✓ OFF' in o and not dev['on'])
    t('info hides the Wi-Fi name', '(hidden)' in o and 'HomeNet' not in o)
    t('key and password never on screen', KEY not in o and PW not in o)
    t('key file only for the user', stat.S_IMODE(os.stat(S.KEYS).st_mode) == 0o600)
    t('password not saved', PW not in open(S.KEYS).read())
    n = len(logins)
    o, e = await run(['on', 'q'])
    t('second run: no login, still switches', len(logins) == n and dev['on'])
    t('info: asked directly, no state = said so', 'no state in the answer' in (await run(['i', 'q']))[0])
    dev['on'] = False
    o, e = await run(['p', 'q'])
    t('auto-off test: goes off by itself', 'switched itself OFF' in o and not dev['on'])
    t('auto-off test: old setting back', dev['pulses'] == OLD and 'put back: ✓' in o)
    dev['timer'] = False
    o, e = await run(['p', 'q'])
    t('auto-off taken but not done: switched off by us, old setting back', 'Still on' in o and not dev['on'] and dev['pulses'] == OLD)
    dev['takes'] = False
    o, e = await run(['p', 'q'])
    t('auto-off refused: said so, not switched on', 'did not take' in o and not dev['on'])
    o, e = await run(['t', 'me@example.com', '', 'q'])
    t('schedules of the eWeLink app shown, nothing private', '0 22 * * *' in o and 'timeZone' in o and 'HomeNet' not in o and KEY not in o)
    o, e = await run(['t', 'me@example.com', '', 'on', 'q'], pw='wrong')
    t('schedules: wrong password does not stop the program', 'wrong password' in o and '✓ ON' in o)
    S.soon = lambda: datetime.datetime.now().astimezone() + datetime.timedelta(seconds=5)
    S.WAIT = 3
    dev['on'], dev['reset'] = True, 2
    o, e = await run(['w', 'me@example.com', '', 'q'])
    t('way 1: Sonoff goes on by itself, also when it hangs up first', 'way 1: error 0 = accepted' in o and '✓ The Sonoff switched itself ON' in o)
    t('unknown command: empty answer shown', 'does not exist:   HTTP 200, empty' in o)
    t('old list back, switch off again', dev['timers'] == CL and dev['tw'] == 2 and not dev['on'])
    dev['takesT'] = 'switches'
    o, e = await run(['w', 'me@example.com', '', 'q'])
    t('only way 2 works: seen too', 'way 1: HTTP 200, empty' in o and '✓ The Sonoff switched itself ON' in o and dev['timers'] == CL and not dev['on'])
    dev['takesT'] = None
    o, e = await run(['w', 'me@example.com', '', 'q'])
    t('refused both ways: said so', 'Still off' in o and not dev['on'])
    real, S.GAP, S.TRIES = S.daily, 4, 3
    def quick(t, on):  # the fake runs one-time schedules, to the second
        x = S.once_on(t); x['do']['switches'][0]['switch'] = 'on' if on else 'off'
        return x
    S.daily, dev['fires'] = quick, True
    async def later():  # the server is away when the old list goes back
        await asyncio.sleep(7); dev['clBad'] = 2
    S.asyncio.create_task(later()); nap, S.asyncio.sleep = S.asyncio.sleep, lambda x: nap(min(x, 1))
    o, e = await run(['c', 'me@example.com', '', 'q'])
    t('through eWeLink: on and off by itself', '✓ The Sonoff switched itself ON' in o and '✓ The Sonoff switched itself OFF' in o)
    t('through eWeLink: keeps trying, old list back', 'not back yet' in o and 'put back: ✓' in o and dev['timers'] == CL and dev['cw'] == 2)
    dev['fires'] = False
    o, e = await run(['c', 'me@example.com', '', 'q'])
    t('through eWeLink, nothing happens: said so, old list back', 'Still off' in o and dev['timers'] == CL and not dev['on'])
    dev['clBad'] = 1
    o, e = await run(['c', 'me@example.com', '', 'q'])
    t('eWeLink refuses: said so', 'error 500 busy' in o)
    S.asyncio.sleep, S.daily = nap, real
    x = S.daily(datetime.datetime(2026, 12, 26, 0, 30, tzinfo=datetime.timezone(datetime.timedelta(hours=1))), True)
    t('daily shape like the documentation, in UTC', x['at'] == '30 23 * * 0,1,2,3,4,5,6' and x['atLocal'] == '30 0 * * 0,1,2,3,4,5,6' and x['type'] == 'repeat')
    m = datetime.datetime(2026, 12, 26, 18, 41, tzinfo=datetime.timezone(datetime.timedelta(hours=1)))
    x = S.once_on(m)
    t('same shape as the real one', x['at'] == '2026-12-26T17:41:00.000Z' and x['atLocal'] == '2026-12-26T18:41:00')
    k = json.load(open(S.KEYS)); k[ID]['key'] = 'x' * 36; S.save(k)
    o, e = await run(['1'])
    t('wrong key: clear message', e and 'does not fit' in e)
    S.find = lambda: {}
    o, e = await run([])
    t('nothing on the network: clear message', e and 'None found' in e)
    await run_.cleanup()
    print('%d OK, %d BAD' % (ok, bad))
    sys.exit(bool(bad))

asyncio.run(main())
