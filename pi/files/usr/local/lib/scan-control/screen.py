"""The screen (HDMI) of the Pi: logo, addresses and how to log in. Drawn again when something changes."""
import os, sys, time, urllib.request, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from menu import board
OUT = '/run/issue.d/scan-control.issue'
esc = lambda s: s.replace('\\', '\\\\')    # agetty reads \ itself


def state():
    try:
        with urllib.request.urlopen('http://127.0.0.1:8800/manifest.json', timeout=4) as r: j = json.loads(r.read(9000))
        return 'new' if (j.get('house') or {}).get('setup') else 'on'
    except Exception: return 'off'


def weak_power():
    """the Pi itself measures it: bit 0 = too little power now, bit 16 = it happened since the start"""
    try: return bool(int(run('vcgencmd', 'get_throttled', timeout=10).stdout.strip().split('=')[1], 16) & 0x10001)
    except Exception: return False


def notes():
    try: return open(NOTES).read().split('\n')[:3]
    except OSError: return []


BEGIN = time.monotonic()
def columns():
    try:
        with open('/dev/tty1') as f: return os.get_terminal_size(f.fileno()).columns
    except OSError: return 80


_qr = {}
def qr(url):
    """the address as a QR code for the phone camera (the encoder of the program itself)"""
    if url not in _qr:
        try:
            if 'f' not in _qr:
                import importlib.util
                spec = importlib.util.spec_from_file_location('scan_control', PROG); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); _qr['f'] = m.qr_matrix
            m = _qr['f'](url); n = len(m) + 4
            g = [[False] * n, [False] * n] + [[False] * 2 + [bool(x) for x in r] + [False] * 2 for r in m] + [[False] * n, [False] * n]
            if len(g) % 2: g.append([False] * n)
            # light = white blocks, so it is right on a black screen
            _qr[url] = [WHITE + ''.join({(0, 0): '█', (1, 0): '▄', (0, 1): '▀', (1, 1): ' '}[int(a), int(b)] for a, b in zip(g[i], g[i + 1])) + OFF for i in range(0, len(g), 2)]
        except Exception: _qr[url] = []
    return _qr[url]


def text():
    a, s, pw = addresses(), state(), first_password()
    t = ['', logo(), '']
    if not a and time.monotonic() - BEGIN < 75: t += ['  %sLooking for the network ...%s' % (AMBER, OFF)]
    elif not a:
        t += ['  %sNo network yet.%s Put in a network cable, or switch the Pi off and fill in your' % (RED, OFF),
              '  Wi-Fi in the file %sscan-control.txt%s on the SD card (open the card on a PC).' % (WHITE, OFF)]
    else:
        t += ['  ' + {'on': GREEN + 'The house server is running.', 'new': GREEN + 'Ready! Open it once and choose your PIN.',
                      'off': AMBER + 'Starting ...'}[s] + OFF, '',
              '  Open on phone or PC:   %shttp://%s.local:8800%s' % (WHITE, host(), OFF)]
        t += ['                         %shttp://%s:8800%s   (%s)' % (WHITE, ip, OFF, 'Wi-Fi' if d.startswith('wl') else 'Tailscale' if d.startswith('tailscale') else 'cable' if d[:1] == 'e' else d) for d, ip in a]
    if weak_power(): t += ['', '  %sThe power supply is too weak:%s use the official one for this Pi.' % (RED, OFF)]
    n = [x for x in notes() if x]
    if n: t += ['', '  In scan-control.txt on the SD card:'] + ['  %s%s%s' % (AMBER, x, OFF) for x in n]
    t += ['', '  Log in here, or from your PC:   %sssh pi@%s.local%s' % (WHITE, host(), OFF)]
    if pw: t += ['  User: %spi%s    Password: %s%s%s    (change it with: passwd)' % (WHITE, OFF, WHITE, pw, OFF)]
    t += ['  After login, type %sscan-control%s for all commands.' % (WHITE, OFF), '', '  %sScan & Control PC %s · %s%s' % (GREY, version(), ' · '.join(board()), OFF), '']
    t = '\n'.join(t).split('\n')
    q = qr('http://%s:8800/' % a[0][1]) if a and s != 'off' and columns() >= 104 else []
    if q:       # wide screen: the QR code to the right
        q = q + ['   Scan it with your phone']
        wide = lambda x: len(re.sub(r'\033\[[0-9;]*m', '', x))
        for i, x in enumerate(q):
            if i + 1 < len(t): t[i + 1] += ' ' * max(2, 74 - wide(t[i + 1])) + x
    return '\n'.join(t) + '\n'


if __name__ == '__main__':
    old = ''
    try:        # messages of the system go to the log, not over this screen
        with open('/proc/sys/kernel/printk', 'w') as f: f.write('1')
    except OSError: pass
    try:
        with open('/dev/tty1', 'w') as f: f.write('\033]PBF0A630')      # bright yellow = the amber of our lamp
    except OSError: pass
    while True:
        new = text()
        if new != old:
            os.makedirs(os.path.dirname(OUT), exist_ok=True)
            fd = os.open(OUT + '.new', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)     # the password in it is only for the screen
            with os.fdopen(fd, 'w', encoding='utf-8') as f: f.write('\033[H\033[2J' + esc(new))
            os.replace(OUT + '.new', OUT); old = new
            run('agetty', '--reload')
        time.sleep(10)
