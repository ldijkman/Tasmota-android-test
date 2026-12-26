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
import asyncio, base64, getpass, hashlib, importlib, json, os, re, subprocess, sys, time, types, urllib.request

COMMIT = '5f376c25c89fcd7cd198d2e4b6fb5bb4a24a2a6c'
RAW = 'https://raw.githubusercontent.com/AlexxIT/SonoffLAN/' + COMMIT + '/custom_components/sonoff/core/ewelink/'
SHA = {
    'base.py': '658421e393c28c0898d8ad16c582502ae74a907aa55984bc140757ad37604657',
    'cloud.py': '291708a515c5fd25dd4f29eb79e97f06ac4de4712b2b8d8011b6ef77000502f8',
    'local.py': 'be12f4a0da85f40c1366274b127b3c406beead30c9661004e5b8f5b06ab37f76',
}
HOME = os.path.join(os.path.expanduser('~'), '.scan-control')
KEYS = os.path.join(HOME, 'sonoff.json')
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


async def login(cloud, session, seen=None):
    print('\nLog in with your eWeLink account.' + (' This is only needed once.' if seen is None else ' Only to read, nothing is changed.'))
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
        print('\n  1 = on    0 = off    i = info to send to Claude\n  p = test auto-off (switches on for 10 seconds)\n  t = show the schedules of the eWeLink app (asks your login)    q = stop')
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
            elif c == 't':
                try:
                    await cloud_times(cloud, session, did)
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
