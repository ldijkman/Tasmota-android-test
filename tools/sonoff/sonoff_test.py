#!/usr/bin/env python3
# Test: switch a Sonoff that still has its original eWeLink firmware, over your own Wi-Fi.
# Part of Scan & Control (GPL-3.0), Dirk Luberth Dijkman, written together with Claude.
#
# It uses three unchanged files of SonoffLAN by AlexxIT (MIT licence), downloaded once:
#   https://github.com/AlexxIT/SonoffLAN
#
# 1. The first time it asks your eWeLink email and password (typed here, sent only to eWeLink,
#    not saved) and gets the key of your Sonoffs. The keys stay on this PC in
#    ~/.scan-control/sonoff.json (only you can read that file).
# 2. After that it needs no login and no internet: on and off go straight to the Sonoff.
#
#   sudo apt install python3-aiohttp python3-cryptography avahi-utils
#   python3 sonoff_test.py
import asyncio, base64, datetime, getpass, hashlib, importlib, json, os, re, subprocess, sys, time, types, urllib.request, uuid

COMMIT = '5f376c25c89fcd7cd198d2e4b6fb5bb4a24a2a6c'
RAW = 'https://raw.githubusercontent.com/AlexxIT/SonoffLAN/' + COMMIT + '/custom_components/sonoff/core/ewelink/'
SHA = {
    'base.py': '658421e393c28c0898d8ad16c582502ae74a907aa55984bc140757ad37604657',
    'cloud.py': '291708a515c5fd25dd4f29eb79e97f06ac4de4712b2b8d8011b6ef77000502f8',
    'local.py': 'be12f4a0da85f40c1366274b127b3c406beead30c9661004e5b8f5b06ab37f76',
}
HOME = os.path.join(os.path.expanduser('~'), '.scan-control')
KEYS = os.path.join(HOME, 'sonoff.json')
WAIT = 45  # seconds after the time of the test schedule
GAP = 60  # seconds between the on and the off time
TRIES = 120  # to put the old list back, every 5 seconds
PRIVATE = ('bssid', 'ssid', 'mac', 'staMac', 'p2pinfo', 'bindInfos', 'devicekey', 'apikey', 'selfApikey')


def parts():
    """Download (once) and load the SonoffLAN files. A changed file is refused."""
    d = os.path.join(HOME, 'sonofflan-' + COMMIT[:8], 'sl_ewelink')
    os.makedirs(d, exist_ok=True)
    for name, want in SHA.items():
        p = os.path.join(d, name)
        data = open(p, 'rb').read() if os.path.exists(p) else b''
        if hashlib.sha256(data).hexdigest() != want:
            data = urllib.request.urlopen(RAW + name, timeout=20).read()
            if hashlib.sha256(data).hexdigest() != want:
                sys.exit('The SonoffLAN file ' + name + ' is not the one we checked. Stopped.')
            with open(p, 'wb') as f:
                f.write(data)
    open(os.path.join(d, '__init__.py'), 'w').close()
    try:
        import zeroconf.asyncio  # noqa: F401
    except ImportError:  # only needed for its own search; we ask avahi
        z, a = types.ModuleType('zeroconf'), types.ModuleType('zeroconf.asyncio')
        z.ServiceStateChange = z.Zeroconf = a.AsyncServiceBrowser = a.AsyncServiceInfo = object
        z.asyncio = a
        sys.modules['zeroconf'], sys.modules['zeroconf.asyncio'] = z, a
    sys.path.insert(0, os.path.dirname(d))
    return importlib.import_module('sl_ewelink.cloud'), importlib.import_module('sl_ewelink.local')


def parse_avahi(text):
    """avahi-browse -rpt lines -> {device id: {ip, port, txt}}"""
    out = {}
    for line in text.splitlines():
        f = line.split(';', 9)
        if len(f) < 10 or f[0] != '=' or f[2] != 'IPv4':
            continue
        txt = dict(x.split('=', 1) for x in re.findall(r'"([^"]*)"', f[9]) if '=' in x)
        if txt.get('id'):
            out[txt['id']] = {'ip': f[7], 'port': int(f[8]), 'txt': txt}
    return out


def find():
    try:
        r = subprocess.run(['avahi-browse', '-rpt', '_ewelink._tcp'], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=20)
    except FileNotFoundError:
        sys.exit('avahi-browse is missing. Install it with:  sudo apt install avahi-utils')
    except subprocess.TimeoutExpired:
        return {}
    return parse_avahi(r.stdout.decode('utf-8', 'replace'))


def state(local, f, key):
    """What the Sonoff itself tells the network, unscrambled with its key."""
    t = f['txt']
    data = ''.join(t.get('data%d' % i, '') for i in range(1, 5))
    return local.XRegistryLocal.decrypt_msg({'data': data, 'iv': t.get('iv', '')}, key)


def hide(x):
    if isinstance(x, dict):
        return {k: '(hidden)' if k in PRIVATE else hide(v) for k, v in x.items()}
    return [hide(v) for v in x] if isinstance(x, list) else x


def is_on(st):
    if 'switches' in st:
        return st['switches'][0].get('switch') == 'on'
    return st.get('switch') == 'on'


def load():
    try:
        with open(KEYS) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(k):
    os.makedirs(HOME, exist_ok=True)
    fd = os.open(KEYS + '.new', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(k, f, indent=1)
    os.replace(KEYS + '.new', KEYS)


async def login(cloud, session, seen=None, why=' Only to read, nothing is changed.'):
    print('\nLog in with your eWeLink account.' + (' This is only needed once.' if seen is None else why))
    print('Your password goes only to eWeLink and is not saved. You do not see it while you type.\n')
    user = input('  eWeLink email: ').strip()
    pw = getpass.getpass('  Password:      ')
    cc = input('  Country code [+31]: ').strip() or '+31'
    if not cc.startswith('+'):
        cc = '+' + cc
    if cc not in cloud.REGIONS:
        sys.exit('Country code ' + cc + ' is not known.')
    c = cloud.XRegistryCloud(session)
    try:
        await c.login(user, pw, cc)
    except cloud.AuthError as e:
        sys.exit('\neWeLink says: %s' % e)
    except (KeyError, OSError, asyncio.TimeoutError) as e:
        sys.exit('\nNo good answer from eWeLink: %r' % e)
    devs = await c.get_devices()
    got = {d['deviceid']: {'name': d.get('name', ''), 'model': d.get('productModel', ''), 'key': d['devicekey']}
           for d in devs if d.get('devicekey')}
    if seen is not None:
        seen.update({d['deviceid']: d.get('params') or {} for d in devs})
        seen['cloud'] = c
    print('\n✓ Logged in. Sonoffs in your account: %d, with a key: %d' % (len(devs), len(got)))
    return got


async def switch(local, session, did, f, key, on):
    """New kinds (like the BASIC R4) want 'switches', older ones 'switch'."""
    many = 'switches' in state(local, f, key)
    params = {'switches': [{'outlet': 0, 'switch': 'on' if on else 'off'}]} if many else {'switch': 'on' if on else 'off'}
    reg = local.XRegistryLocal(session)
    t = time.time()
    r = await reg.send({'deviceid': did, 'host': '%s:%d' % (f['ip'], f['port']), 'devicekey': key}, params)
    return r, (time.time() - t) * 1000


async def check(local, did, key, on):
    """Ask the network again until the Sonoff itself says it switched."""
    for _ in range(4):
        await asyncio.sleep(.7)
        f = find().get(did)
        if f and is_on(state(local, f, key)) == on:
            return True
    return False


async def ask(local, session, did, f, key):
    """Ask the Sonoff directly for its state: maybe it tells more than it shouts on the network."""
    reg, got = local.XRegistryLocal(session), []
    reg.dispatcher_connect(local.SIGNAL_UPDATE, got.append)
    r = await reg.send({'deviceid': did, 'host': '%s:%d' % (f['ip'], f['port']), 'devicekey': key}, None, 'getState')
    for m in got:
        try:
            return local.XRegistryLocal.decrypt_msg(m, key)
        except Exception as e:
            return 'answer not readable: %r' % e
    return 'no state in the answer (' + r + ')'


async def pulse_test(local, session, did, key):
    """Auto-off kept in the Sonoff itself: set 10 seconds, switch on, only listen, put the old setting back."""
    f = find().get(did)
    if not f or 'pulses' not in state(local, f, key):
        print('  This Sonoff shows no auto-off setting.')
        return
    old = state(local, f, key)['pulses']
    dev = {'deviceid': did, 'host': '%s:%d' % (f['ip'], f['port']), 'devicekey': key}
    reg = local.XRegistryLocal(session)
    new = [dict(x, pulse='on', switch='off', width=10000) if x.get('outlet') == 0 else x for x in old]
    try:
        r = await reg.send(dev, {'pulses': new})
        await asyncio.sleep(1.5)
        f = find().get(did) or f
        now = state(local, f, key).get('pulses')
        print('  auto-off 10 s: answer %s, the Sonoff now says %s' % (r, json.dumps(now)))
        if now != new:
            print('  ✗ It did not take the setting.')
            return
        r, _ = await switch(local, session, did, f, key, True)
        t = time.time()
        if r != 'online' or not await check(local, did, key, True):
            print('  ✗ It did not switch on: ' + r)
            return
        print('  ON. Now wait, this program sends nothing …')
        while time.time() - t < 25:
            await asyncio.sleep(1)
            f = find().get(did) or f
            if not is_on(state(local, f, key)):
                print('  ✓ The Sonoff switched itself OFF after about %d s' % (time.time() - t))
                return
        print('  ✗ Still on after 25 s. Switching it off now.')
        await switch(local, session, did, f, key, False)
    finally:
        r = await reg.send(dev, {'pulses': old})
        await asyncio.sleep(1.5)
        f = find().get(did)
        back = bool(f) and state(local, f, key).get('pulses') == old
        print('  old setting put back: %s' % ('✓' if back else 'not confirmed (' + r + '), look in the eWeLink app: Inching must be off'))


async def cloud_times(cloud, session, did):
    """Read only: what a schedule of the eWeLink app looks like, and does the Sonoff's own list have a place for it."""
    seen = {}
    await login(cloud, session, seen)
    p = seen.get(did)
    if not p:
        print('  This Sonoff is not in the list.')
        return
    print(json.dumps(hide({k: v for k, v in p.items() if 'time' in k.lower()}), indent=1, sort_keys=True))
    print('all names: ' + ', '.join(sorted(p)))


def soon():
    """A whole minute, at least 90 seconds from now (time for the login and the writing)."""
    t = datetime.datetime.now().astimezone() + datetime.timedelta(seconds=150)
    return t.replace(second=0, microsecond=0)


def once_on(t):
    """The same shape as a schedule out of the eWeLink app: on, only once."""
    u = t.astimezone(datetime.timezone.utc)
    return {'at': u.strftime('%Y-%m-%dT%H:%M:%S.') + '%03dZ' % (u.microsecond // 1000), 'atLocal': t.strftime('%Y-%m-%dT%H:%M:%S'),
            'coolkit_timer_type': 'once', 'do': {'switches': [{'outlet': 0, 'switch': 'on'}]}, 'enabled': 1,
            'mId': str(uuid.uuid4()), 'type': 'once'}


async def write(local, session, dev, cmd, params):
    """Like SonoffLAN's send, but gives the Sonoff's own answer: (its number, 0 = accepted; or None; the text to show)"""
    r = None
    for _ in range(6):
        msg = {'sequence': str(int(time.time() * 1000)), 'deviceid': dev['deviceid'], 'selfApikey': '123', 'data': params}
        try:
            async with session.post('http://%s/zeroconf/%s' % (dev['host'], cmd), json=local.encrypt(msg, dev['devicekey']),
                                    headers={'Connection': 'close'}, timeout=8) as a:
                raw = await a.text()
                try:
                    e = json.loads(raw).get('error')
                    return e, 'error %s%s' % (e, ' = accepted' if e == 0 else '')
                except (ValueError, AttributeError):
                    return None, 'HTTP %d, %s' % (a.status, 'empty' if not raw.strip() else repr(raw[:80]))
        except Exception as x:  # busy with the question before: it hangs up, so ask again
            r = 'no answer (%s)' % type(x).__name__
            await asyncio.sleep(1)
    return None, r


async def timer_test(cloud, local, session, did, key):
    """Write a schedule straight into the Sonoff in 2 ways, then only listen. The old list is put back at the end."""
    seen = {}
    await login(cloud, session, seen, ' It reads your list of schedules, to put it back after the test.')
    old = (seen.get(did) or {}).get('timers')
    f = find().get(did)
    if old is None or not f:
        print('  No list of schedules, or the Sonoff is not on the network. Nothing changed.')
        return
    dev = {'deviceid': did, 'host': '%s:%d' % (f['ip'], f['port']), 'devicekey': key}
    if is_on(state(local, f, key)):
        await switch(local, session, did, f, key, False)
    off = [{'outlet': 0, 'switch': 'off'}]
    t = soon()
    new = once_on(t)
    print('  a command that does not exist:   ' + (await write(local, session, dev, 'nonsense', {'nonsense': 1}))[1])
    print('  schedule "on at %s", way 1: ' % t.strftime('%H:%M:%S') + (await write(local, session, dev, 'timers', {'timers': [new]}))[1])
    print('  the same schedule, way 2:        ' + (await write(local, session, dev, 'switches', {'switches': off, 'timers': [new]}))[1])
    try:
        await asyncio.sleep(2)
        now = {d['deviceid']: d.get('params') or {} for d in await seen['cloud'].get_devices()}.get(did, {}).get('timers') or []
        print('  is it in the eWeLink app now too: %s' % ('yes' if any(x.get('mId') == new['mId'] for x in now) else 'no'))
        print('  Now wait, this program sends nothing. Watch the bulb at %s …' % t.strftime('%H:%M:%S'))
        end = t.timestamp() + WAIT
        while time.time() < end:
            await asyncio.sleep(1)
            f = find().get(did) or f
            if is_on(state(local, f, key)):
                early = time.time() < t.timestamp() - 3
                print('  %s The Sonoff switched itself ON at %s%s' % ('?' if early else '✓', time.strftime('%H:%M:%S'),
                                                                     ', too early: not by our schedule' if early else ''))
                return
        print('  ✗ Still off %d seconds after the time: it does not take schedules this way.' % WAIT)
    finally:
        print('  old list (%d) back, way 1: ' % len(old) + (await write(local, session, dev, 'timers', {'timers': old}))[1])
        print('  old list back + off, way 2: ' + (await write(local, session, dev, 'switches', {'switches': off, 'timers': old}))[1])


def daily(t, on):
    """Every day, in the shape of eWeLink's own documentation: a cron line in UTC (minute hour * * weekdays, 0 = Sunday)."""
    u = t.astimezone(datetime.timezone.utc)
    line = '%d %d * * 0,1,2,3,4,5,6'
    return {'at': line % (u.minute, u.hour), 'atLocal': line % (t.minute, t.hour), 'coolkit_timer_type': 'repeat',
            'do': {'switches': [{'outlet': 0, 'switch': 'on' if on else 'off'}]}, 'enabled': 1, 'mId': str(uuid.uuid4()), 'type': 'repeat'}


async def cloud_write(c, did, timers):
    """eWeLink's official way (POST /v2/device/thing/status): the server hands the list to the Sonoff."""
    try:
        async with c.session.post(c.host + '/v2/device/thing/status', headers=c.headers, timeout=10,
                                  json={'type': 1, 'id': did, 'params': {'timers': timers}}) as r:
            a = await r.json()
            return a.get('error') == 0, 'accepted' if a.get('error') == 0 else 'error %s %s' % (a.get('error'), a.get('msg', ''))
    except Exception as x:
        return False, 'no answer (%s)' % type(x).__name__


async def wait_for(local, did, key, f, on, t):
    """Only listen until the Sonoff itself is on / off. True = it did, at its time."""
    while time.time() < t.timestamp() + WAIT:
        await asyncio.sleep(1)
        f = find().get(did) or f
        if is_on(state(local, f, key)) == on:
            early = time.time() < t.timestamp() - 3
            print('  %s The Sonoff switched itself %s at %s%s' % ('?' if early else '✓', 'ON' if on else 'OFF', time.strftime('%H:%M:%S'),
                                                                 ', too early: not by our schedule' if early else ''))
            return not early
    print('  ✗ Still %s, %d seconds after the time.' % ('off' if on else 'on', WAIT))
    return False


async def cloud_timer_test(cloud, local, session, did, key):
    """Give the Sonoff an on and an off time through eWeLink's server, then only listen. The old list is put back."""
    seen = {}
    await login(cloud, session, seen, ' It reads your list of schedules, to put it back after the test.')
    old = (seen.get(did) or {}).get('timers', [])
    f = find().get(did)
    if did not in seen or not f:
        print('  The Sonoff is not in your account or not on the network. Nothing changed.')
        return
    c = seen['cloud']
    if is_on(state(local, f, key)):
        await switch(local, session, did, f, key, False)
    t = soon()
    t2 = t + datetime.timedelta(seconds=GAP)
    ok, txt = await cloud_write(c, did, [daily(t, True), daily(t2, False)])
    print('  every day "on at %s, off at %s", given to eWeLink: %s' % (t.strftime('%H:%M:%S'), t2.strftime('%H:%M:%S'), txt))
    if not ok:
        return
    try:
        print('  Now wait, this program sends nothing. Watch the bulb …')
        if await wait_for(local, did, key, f, True, t):
            await wait_for(local, did, key, f, False, t2)
    finally:
        for n in range(TRIES):
            ok, txt = await cloud_write(c, did, old)
            if ok:
                break
            if not n:
                print('  Old list not back yet: %s. Internet off? Switch it on again, I keep trying …' % txt)
            await asyncio.sleep(5)
        print('  old list (%d) put back: %s' % (len(old), '✓' if ok else '✗ ' + txt + '. Delete the test times in the eWeLink app.'))
        f = find().get(did) or f
        if is_on(state(local, f, key)):
            await switch(local, session, did, f, key, False)


async def main():
    import aiohttp
    cloud, local = parts()
    print('Looking for Sonoffs on your Wi-Fi …')
    seen = find()
    if not seen:
        sys.exit('None found. Is this PC on the same network as the Sonoff?')
    keys = load()
    async with aiohttp.ClientSession() as session:
        if '--login' in sys.argv or not any(i in keys for i in seen):
            keys.update(await login(cloud, session))
            save(keys)
        mine = [i for i in seen if i in keys]
        for i in seen:
            print('  %s  %s:%d  %s' % (i, seen[i]['ip'], seen[i]['port'],
                                       keys[i]['name'] + ' (' + keys[i]['model'] + ')' if i in keys else 'no key'))
        if not mine:
            sys.exit('\neWeLink gave no key for the Sonoff on your Wi-Fi.')
        did = mine[0]
        if len(mine) > 1:
            did = input('\nWhich one? Type its number [%s]: ' % did).strip() or did
            if did not in mine:
                sys.exit('Not in the list.')
        key = keys[did]['key']
        try:
            st = state(local, seen[did], key)
        except Exception as e:
            sys.exit('\nThe key does not fit (%r). Try again with:  python3 sonoff_test.py --login' % e)
        print('\n✓ The key works. %s is %s now.' % (keys[did]['name'], 'ON' if is_on(st) else 'OFF'))
        print('\n  1 = on    0 = off    i = info to send to Claude\n  p = test auto-off (switches on for 10 seconds)\n  t = show the schedules of the eWeLink app (asks your login)\n  w = write a schedule straight into the Sonoff (asks your login, 3 minutes): does not work\n  c = give the Sonoff an on and off time through eWeLink (asks your login, 4 minutes)    q = stop')
        while True:
            try:
                c = input('> ').strip().lower()
            except EOFError:
                return
            if c in ('q', 'quit', 'exit'):
                return
            f = find().get(did) or seen[did]
            if c == 'i':
                print(json.dumps(hide(state(local, f, key)), indent=1, sort_keys=True))
                print('asked directly:')
                print(json.dumps(hide(await ask(local, session, did, f, key)), indent=1, sort_keys=True))
            elif c == 'p':
                await pulse_test(local, session, did, key)
            elif c in ('t', 'w', 'c'):
                try:
                    if c == 't':
                        await cloud_times(cloud, session, did)
                    elif c == 'c':
                        await cloud_timer_test(cloud, local, session, did, key)
                    else:
                        await timer_test(cloud, local, session, did, key)
                except SystemExit as e:
                    print(e)
            elif c in ('1', '0', 'on', 'off'):
                on = c in ('1', 'on')
                r, ms = await switch(local, session, did, f, key, on)
                if r != 'online':
                    print('  ✗ no: ' + r)
                    continue
                ok = await check(local, did, key, on)
                print('  ✓ %s, %d ms%s' % ('ON' if on else 'OFF', ms,
                                           ', confirmed by the Sonoff' if ok else ' (sent, but the Sonoff did not confirm it yet)'))


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print()
    except ImportError as e:
        sys.exit('Missing: %s\nInstall it with:  sudo apt install python3-aiohttp python3-cryptography avahi-utils' % e.name)
