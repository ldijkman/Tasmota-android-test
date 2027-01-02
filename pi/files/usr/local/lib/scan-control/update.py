"""Gets a newer scan-control.py from the release on GitHub. Does it not start? Then the old one comes back."""
import os, re, shutil, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PROG, run, setting, version
URL = 'https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/scan-control.py'
num = lambda v: tuple(int(x) for x in re.findall(r'\d+', v))


def answers():
    for i in range(45):
        time.sleep(2)
        try:
            with urllib.request.urlopen('http://127.0.0.1:8800/manifest.json', timeout=3) as r:
                if b'Scan & Control' in r.read(9000): return True
        except Exception: pass
    return False


def main():
    night = '--night' in sys.argv
    if night and setting('AUTO_UPDATE', 'yes').lower() in ('no', 'nee', 'off', '0', 'false'): print('Switched off in scan-control.txt'); return 0
    old = version()
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'scan-control-pi/' + old}), timeout=60) as r: b = r.read(8 << 20)
        src = b.decode('utf-8'); new = re.search(r"(?m)^VERSION = '([0-9.]+)'", src).group(1)
        compile(src, 'scan-control.py', 'exec')
        if 'def main():' not in src or 'Scan & Control' not in src: raise ValueError('not the program')
    except Exception as e: print('Could not get it: %s %s' % (type(e).__name__, e)); return 0 if night else 1
    if num(new) <= num(old): print('You have the newest version: PC', old); return 0
    print('PC %s -> PC %s' % (old, new))
    shutil.copy2(PROG, PROG + '.old')
    with open(PROG + '.new', 'wb') as f: f.write(b); f.flush(); os.fsync(f.fileno())
    os.chmod(PROG + '.new', 0o644); os.replace(PROG + '.new', PROG)
    run('systemctl', 'restart', 'scan-control.service', timeout=90)
    if answers(): print('Done: PC', new); return 0
    os.replace(PROG + '.old', PROG); run('systemctl', 'restart', 'scan-control.service', timeout=90)
    print('PC %s did not start here. PC %s is back.' % (new, old)); return 1


if __name__ == '__main__': sys.exit(main())
