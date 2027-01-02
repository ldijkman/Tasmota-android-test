"""The screen (HDMI) of the Pi: logo, addresses and how to log in. Drawn again when something changes."""
import os, sys, time, urllib.request, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
OUT = '/run/issue.d/scan-control.issue'
esc = lambda s: s.replace('\\', '\\\\')    # agetty reads \ itself


def state():
    try:
        with urllib.request.urlopen('http://127.0.0.1:8800/manifest.json', timeout=4) as r: j = json.loads(r.read(9000))
        return 'new' if (j.get('house') or {}).get('setup') else 'on'
    except Exception: return 'off'


def text():
    a, s, pw = addresses(), state(), first_password()
    t = ['', logo(), '']
    if not a:
        t += ['  %sNo network yet.%s Put in a network cable, or switch the Pi off and fill in your' % (RED, OFF),
              '  Wi-Fi in the file %sscan-control.txt%s on the SD card (open the card on a PC).' % (WHITE, OFF)]
    else:
        t += ['  ' + {'on': GREEN + 'The house server is running.', 'new': GREEN + 'Ready! Open it once and choose your PIN.',
                      'off': AMBER + 'Starting ...'}[s] + OFF, '',
              '  Open on phone or PC:   %shttp://%s.local:8800%s' % (WHITE, host(), OFF)]
        t += ['                         %shttp://%s:8800%s   (%s)' % (WHITE, ip, OFF, 'Wi-Fi' if d.startswith('wl') else 'Tailscale' if d.startswith('tailscale') else 'cable' if d[:1] == 'e' else d) for d, ip in a]
    t += ['', '  Log in here, or from your PC:   %sssh pi@%s.local%s' % (WHITE, host(), OFF)]
    if pw: t += ['  User: %spi%s    Password: %s%s%s    (change it with: passwd)' % (WHITE, OFF, WHITE, pw, OFF)]
    t += ['  After login, type %sscan-control%s for all commands.' % (WHITE, OFF), '', '  %sScan & Control PC %s%s' % (GREY, version(), OFF), '']
    return '\n'.join(t) + '\n'


if __name__ == '__main__':
    old = ''
    while True:
        new = text()
        if new != old:
            os.makedirs(os.path.dirname(OUT), exist_ok=True)
            fd = os.open(OUT + '.new', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)     # the password in it is only for the screen
            with os.fdopen(fd, 'w', encoding='utf-8') as f: f.write(esc(new))
            os.replace(OUT + '.new', OUT); old = new
            run('agetty', '--reload')
        time.sleep(10)
