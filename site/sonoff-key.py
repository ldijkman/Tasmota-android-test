#!/usr/bin/env python3
# Sonoff key for Scan & Control: gives the app on your phone the key of your Sonoffs, so it can
# switch them over your own Wi-Fi while they keep their original eWeLink firmware.
#
# Part of Scan & Control, (c) 2026 Dirk Luberth Dijkman, GPL-3.0. Written together with Claude, by Anthropic.
# https://ldijkman.github.io/Tasmota-android-test/projects.html#sonoff-ewelink
#
#   python3 sonoff-key.py          (Windows: double-click it, or  py sonoff-key.py)
#
# Needs only Python 3.8 or newer: nothing to install. Works on Windows, Mac, Linux and Raspberry Pi.
#
# What it does:
#  1. It asks your eWeLink email and password. They go only to eWeLink (https) and are not saved.
#     For that it uses two unchanged files of SonoffLAN, the Home Assistant integration by AlexxIT
#     (MIT licence, https://github.com/AlexxIT/SonoffLAN). They are downloaded, checked and not kept.
#  2. eWeLink gives the key of each Sonoff in your account.
#  3. It shows a number of 6 digits. You type that in the app: Menu > Sonoff. The app then gets the keys
#     from this PC over your own Wi-Fi, scrambled with that number. After 5 wrong numbers it stops.
# Nothing is saved on this PC and nothing goes to us.
import asyncio
import getpass
import hashlib
import hmac
import http.server
import json
import os
import secrets
import socket
import ssl
import sys
import threading
import time
import types
import urllib.error
import urllib.parse
import urllib.request

COMMIT = '5f376c25c89fcd7cd198d2e4b6fb5bb4a24a2a6c'
RAW = 'https://raw.githubusercontent.com/AlexxIT/SonoffLAN/' + COMMIT + '/custom_components/sonoff/core/ewelink/'
SHA = {
    'base': '658421e393c28c0898d8ad16c582502ae74a907aa55984bc140757ad37604657',
    'cloud': '291708a515c5fd25dd4f29eb79e97f06ac4de4712b2b8d8011b6ef77000502f8',
}
PORT = 8802
MINUTES = 10
OLD = os.path.join(os.path.expanduser('~'), '.scan-control', 'sonoff.json')  # from our test program


class Stop(Exception):
    pass


def fetch(url, data=None, headers=None, timeout=20):
    """One question on the internet -> bytes"""
    h = {'User-Agent': 'scan-control-sonoff-key'}
    h.update(headers or {})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        return e.read()
    except urllib.error.URLError as e:
        if isinstance(e.reason, ssl.SSLCertVerificationError):
            raise Stop('This Python does not know the internet certificates.\n'
                       'Mac: open Applications > Python 3.x and double-click "Install Certificates.command", then try again.')
        raise Stop('No connection to ' + urllib.parse.urlsplit(url).netloc + ' (%s). Is the internet on?' % e.reason)
    except (OSError, ValueError) as e:
        raise Stop('No connection to ' + urllib.parse.urlsplit(url).netloc + ' (%r).' % e)


class Answer:
    def __init__(self, raw):
        self.raw = raw

    async def json(self):
        try:
            return json.loads(self.raw.decode('utf-8'))
        except ValueError:
            raise Stop('eWeLink gave a strange answer. Try again in a minute.')


class Session:
    """The few things of aiohttp that SonoffLAN's login needs, with Python's own tools"""

    async def post(self, url, data=None, json=None, headers=None, timeout=10, params=None):
        return self.go(url, data, headers, params)

    async def get(self, url, headers=None, timeout=10, params=None):
        return self.go(url, None, headers, params)

    @staticmethod
    def go(url, data, headers, params):
        return Answer(fetch(url + ('?' + urllib.parse.urlencode(params) if params else ''), data, headers))


def parts():
    """SonoffLAN's login. A file that is not the one we checked is refused."""
    import __future__
    a = types.ModuleType('aiohttp')
    for n in ('ClientConnectorError', 'ServerTimeoutError'):
        setattr(a, n, type(n, (Exception,), {}))
    a.ClientSession = a.ClientWebSocketResponse = a.WSMessage = object
    sys.modules['aiohttp'] = a
    pack = types.ModuleType('sl_ewelink')
    pack.__path__ = []
    sys.modules['sl_ewelink'] = pack
    for name, want in SHA.items():
        src = fetch(RAW + name + '.py')
        if hashlib.sha256(src).hexdigest() != want:
            raise Stop('The SonoffLAN file ' + name + '.py is not the one we checked. Stopped.')
        m = types.ModuleType('sl_ewelink.' + name)
        m.__package__ = 'sl_ewelink'
        sys.modules[m.__name__] = m
        exec(compile(src, name + '.py', 'exec', __future__.annotations.compiler_flag, True), m.__dict__)
    return sys.modules['sl_ewelink.cloud']


def clean(s, n=40):
    return ''.join(c for c in str(s or '') if c.isprintable() and c not in '<>"\\')[:n]


async def login(cloud):
    print('\nLog in with your eWeLink account (the one of the eWeLink app).')
    print('Your password goes only to eWeLink and is not saved. You do not see it while you type.\n')
    user = input('  Email (or phone number with +): ').strip()
    pw = getpass.getpass('  Password: ')
    while True:
        cc = '+' + input('  Country code, for example 31 or 1: ').strip().lstrip('+0')
        if cc in cloud.REGIONS:
            break
        print('  That country code is not known.')
    c = cloud.XRegistryCloud(Session())
    try:
        await c.login(user, pw, cc)
        devs = await c.get_devices()
    except cloud.AuthError as e:
        raise Stop('eWeLink says: %s' % e)
    except KeyError as e:
        raise Stop('eWeLink gave a strange answer (%s).' % e)
    out = []
    for d in devs:
        if d.get('devicekey') and d.get('deviceid'):
            out.append({'id': d['deviceid'], 'k': d['devicekey'], 'n': clean(d.get('name')), 'mod': clean(d.get('productModel')),
                        'u': int((d.get('extra') or {}).get('uiid') or 0)})
    return out


def saved():
    try:
        with open(OLD) as f:
            k = json.load(f)
        return [{'id': i, 'k': d['key'], 'n': clean(d.get('name')), 'mod': clean(d.get('model')), 'u': 0} for i, d in k.items()]
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return []


# ---------- giving the keys to the app ----------
def mac(key, s):
    return hmac.new(key, s.encode(), hashlib.sha256)


def pack(dk, n, devs):
    """The keys, scrambled with the 6 digits and the app's own random number"""
    iv, x = secrets.token_hex(8), json.dumps({'devs': devs}).encode()
    d = bytearray(x)
    for i in range(0, len(x), 32):
        for j, v in enumerate(mac(dk, 'k:%s:%s:%d' % (n, iv, i // 32)).digest()):
            if i + j < len(d):
                d[i + j] ^= v
    d = bytes(d).hex()
    return {'app': 'scan-control-sonoff', 'iv': iv, 'd': d, 'm': mac(dk, 'm:%s:%s:%s' % (n, iv, d)).hexdigest()}


def serve(devs, code):
    dk = hashlib.pbkdf2_hmac('sha1', code.encode(), b'scan-control-sonoff', 60000, 32)
    st = {'wrong': 0, 'sent': 0}
    lock = threading.Lock()

    class H(http.server.BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, *a):
            pass

        def answer(self, status, o):
            b = json.dumps(o).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(b)))
            self.send_header('Connection', 'close')
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            q = dict(urllib.parse.parse_qsl(u.query))
            n = q.get('n', '')
            if u.path != '/sonoff' or not 16 <= len(n) <= 64 or not n.isalnum():
                return self.answer(404, {'error': 'nothing here'})
            with lock:
                if st['wrong'] >= 5:
                    return self.answer(410, {'error': 'stopped after 5 wrong numbers'})
                ok = hmac.compare_digest(q.get('p', ''), mac(dk, 'ask:' + n).hexdigest())
                if not ok:
                    st['wrong'] += 1
                    print('  A wrong number came in from %s (%d of 5).' % (self.client_address[0], st['wrong']))
                    if st['wrong'] >= 5:
                        print('  Stopped. Start this program again for a new number.')
            if not ok:
                return self.answer(403, {'error': 'wrong number'})
            self.answer(200, pack(dk, n, devs))
            st['sent'] += 1
            print('  \u2713 The app at %s has the keys now. In the app: find your Sonoffs.' % self.client_address[0])
            print('    Another phone? The same number works there too. Ready: press Enter here.')

    class S(http.server.ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = os.name != 'nt'

    s = S(('0.0.0.0', PORT), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, st


def my_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('10.255.255.255', 1))
            return s.getsockname()[0]
        except OSError:
            return '?'


def main():
    for f in (sys.stdout, sys.stderr):
        try:
            f.reconfigure(errors='replace')
        except AttributeError:
            pass
    print('Sonoff key for Scan & Control')
    devs = saved()
    if devs and input('\nThis PC still has the keys of %d Sonoff%s (from our test program). Use those? [Y/n] ' % (len(devs), '' if len(devs) == 1 else 's')).strip().lower() in ('n', 'no', 'nee'):
        devs = []
    if not devs:
        devs = asyncio.run(login(parts()))
    if not devs:
        raise Stop('No Sonoff with a key in this eWeLink account.')
    print('\n\u2713 Keys of %d Sonoff%s:' % (len(devs), '' if len(devs) == 1 else 's'))
    for d in devs:
        print('  %s  %s%s' % (d['id'], d['n'], ' (' + d['mod'] + ')' if d['mod'] and d['mod'] != d['n'] else ''))
    code = '%06d' % secrets.randbelow(1000000)
    try:
        s, st = serve(devs, code)
    except OSError:
        raise Stop('Port %d is in use. Is this program running twice?' % PORT)
    print('\nOn your phone, on the same network: open Scan & Control > Menu > Sonoff, and type this number:\n')
    print('        %s %s\n' % (code[:3], code[3:]))
    print('  The app cannot find this PC? Its address is %s' % my_ip())
    print('  Does Windows ask about the firewall? Allow it on private networks.')
    print('  Stops by itself after %d minutes. Press Enter to stop now, or type  text  to show the keys here.\n' % MINUTES)
    end = threading.Timer(MINUTES * 60, lambda: (print('  %d minutes are over. Stopped.' % MINUTES), s.shutdown(), os._exit(0)))
    end.daemon = True
    end.start()
    while input().strip().lower() == 'text':
        print('  Anybody on your Wi-Fi who has these lines can switch your Sonoffs. In the app: Menu > Sonoff > paste the keys.')
        for d in devs:
            print('%s %s %s' % (d['id'], d['k'], d['n']))
    s.shutdown()


if __name__ == '__main__':
    try:
        main()
    except Stop as e:
        print('\n' + str(e))
    except (KeyboardInterrupt, EOFError):
        print()
    if os.name == 'nt':
        try:
            input('\nPress Enter to close.')
        except (KeyboardInterrupt, EOFError):
            pass
