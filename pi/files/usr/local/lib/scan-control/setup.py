"""Runs as root at every start: reads scan-control.txt on the SD card (Wi-Fi, PIN, login), uses it once and takes the secrets out."""
import glob, hashlib, json, os, pwd, re, secrets, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TXT, ROOTDIR, HOME, NOTES, run, setting
NM = '/etc/NetworkManager/system-connections/scan-control-wifi.nmconnection'
say = lambda *a: print(*a, flush=True)


def note(s):
    """something in scan-control.txt was not right: also on the screen"""
    say(s)
    try:
        with open(NOTES, 'a') as f: f.write(s + '\n')
    except OSError: pass


def key(v):
    """a value for a NetworkManager file"""
    v = v.replace('\\', '\\\\')
    return ('\\s' + v[1:]) if v[:1] == ' ' else v


def wifi():
    name, pw = setting('WIFI_NAME'), setting('WIFI_PASSWORD')
    cc = setting('WIFI_COUNTRY').upper()
    if not name: return []
    if pw and not (8 <= len(pw) <= 63 or re.fullmatch(r'[0-9A-Fa-f]{64}', pw)):
        note('WIFI_PASSWORD has 8 to 63 characters, yours has %d: not used.' % len(pw)); return []
    if not pw and os.path.exists(NM) and ('ssid=' + ssid(name)) in open(NM).read(): return []   # already done, password taken out
    if re.fullmatch(r'[A-Z]{2}', cc): say('Wi-Fi country', cc, run('raspi-config', 'nonint', 'do_wifi_country', cc).returncode)
    t = '[connection]\nid=scan-control-wifi\ntype=wifi\nautoconnect=true\nautoconnect-priority=50\n\n[wifi]\nmode=infrastructure\nssid=%s\n' % ssid(name)
    if pw: t += '\n[wifi-security]\nkey-mgmt=wpa-psk\npsk=%s\n' % key(pw)
    t += '\n[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\n'
    fd = os.open(NM, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f: f.write(t)
    os.chmod(NM, 0o600)
    for d in glob.glob('/sys/class/rfkill/rfkill*'):      # Raspberry Pi OS keeps Wi-Fi off until there is a country
        try:
            if open(d + '/type').read().strip() == 'wlan': open(d + '/soft', 'w').write('0')
        except OSError: pass
    run('nmcli', 'radio', 'wifi', 'on')
    r = run('nmcli', 'connection', 'load', NM)
    say('Wi-Fi: set', '' if r.returncode == 0 else r.stderr.strip())
    run('nmcli', '--wait', '0', 'connection', 'up', 'scan-control-wifi')    # it keeps trying by itself
    return ['WIFI_PASSWORD']


def ssid(name): return ''.join('%d;' % b for b in name.encode('utf-8'))   # as numbers: every character works


def shadow():
    for line in open('/etc/shadow'):
        f = line.split(':')
        if f[0] == 'pi': return f[1]
    return ''


def login():
    pw = setting('LOGIN_PASSWORD'); mark = ROOTDIR + '/login-done'
    try: pwd.getpwnam('pi')
    except KeyError: return []
    if pw and len(pw) < 8: note('LOGIN_PASSWORD needs 8 characters or more, yours has %d: not used.' % len(pw)); pw = ''
    made = False
    if not pw:
        if os.path.exists(mark): return []
        abc = 'abcdefghjkmnpqrstuvwxyz23456789'     # no l 1 o 0 i: easy to read from a screen
        pw = '-'.join(''.join(secrets.choice(abc) for _ in range(4)) for _ in range(3)); made = True
    run('usermod', '-s', '/bin/bash', '-aG', 'sudo', 'pi')
    r = run('chpasswd', input='pi:%s\n' % pw)
    if r.returncode: say('Login:', r.stderr.strip()); return []
    f = ROOTDIR + '/login'
    if made:
        fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as o: o.write(pw + '\n' + shadow() + '\n')
    elif os.path.exists(f): os.remove(f)
    open(mark, 'w').close(); say('Login: user pi is ready')
    try:
        run('ssh-keygen', '-A')
        if run('systemctl', 'is-enabled', 'ssh').returncode: run('systemctl', 'enable', 'ssh')
        run('systemctl', '--no-block', 'start', 'ssh')
    except Exception as e: say('ssh:', type(e).__name__, e)
    return ['LOGIN_PASSWORD'] if not made else []


def pin():
    p = setting('PIN')
    if not p: return []
    if not re.fullmatch(r'[0-9]{4,8}', p): note('PIN is 4 to 8 digits: yours is not used.'); return []
    set_pin(p); say('PIN: set'); return ['PIN']


def set_pin(p):
    """the same file as the program itself makes (salted hash); every device asks again"""
    u = pwd.getpwnam('scan-control'); d = HOME + '/.scan-control'; f = d + '/lan.json'
    for x in (HOME, d):
        os.makedirs(x, mode=0o700, exist_ok=True); os.chown(x, u.pw_uid, u.pw_gid)
    try: j = json.load(open(f))
    except Exception: j = {}
    salt = secrets.token_hex(16)
    j.update(salt=salt, pin=hashlib.sha256((salt + p).encode()).hexdigest(), sessions=[])
    fd = os.open(f + '.new', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as o: json.dump(j, o)
    os.chown(f + '.new', u.pw_uid, u.pw_gid); os.replace(f + '.new', f)


ZONES = '/usr/share/zoneinfo/'
MAIN = {'DE': 'Europe/Berlin', 'ES': 'Europe/Madrid', 'PT': 'Europe/Lisbon', 'UA': 'Europe/Kyiv', 'NZ': 'Pacific/Auckland', 'CN': 'Asia/Shanghai', 'MY': 'Asia/Kuala_Lumpur', 'CY': 'Asia/Nicosia'}
def zone_of(cc):
    """the time zone of a country; '' when it has several and none is the obvious one"""
    if cc in MAIN: return MAIN[cc] if os.path.isfile(ZONES + MAIN[cc]) else ''
    try: L = [x.split('\t')[2].strip() for x in open(ZONES + 'zone.tab', encoding='utf-8') if x.startswith(cc + '\t')]
    except OSError: return ''
    return L[0] if len(L) == 1 else ''


def clock():
    """Raspberry Pi OS starts in London. TIME_ZONE in the file wins; then the browser where the PIN was chosen; then the country"""
    z = setting('TIME_ZONE'); now = os.path.realpath('/etc/localtime')
    if z and not (re.fullmatch(r'[A-Za-z0-9_+\-]+(/[A-Za-z0-9_+\-]+)*', z) and os.path.isfile(ZONES + z)): note('TIME_ZONE is not known: write it like Europe/Amsterdam.'); z = ''
    if not z:
        if os.path.exists(HOME + '/timezone') or now != ZONES + 'Europe/London': return []
        cc = setting('WIFI_COUNTRY').upper(); cc = 'GB' if cc == 'UK' else cc; z = zone_of(cc)
        if not z and re.fullmatch('[A-Z]{2}', cc) and setting('PIN'): note('The clock is on London time. Fill in TIME_ZONE, like America/New_York.')
    if z and now != ZONES + z:      # not with timedatectl: that program may not be ready this early
        os.path.lexists('/etc/localtime.new') and os.remove('/etc/localtime.new'); os.symlink(ZONES + z, '/etc/localtime.new'); os.replace('/etc/localtime.new', '/etc/localtime')
        with open('/etc/timezone', 'w') as f: f.write(z + '\n')
        say('Time zone:', z)
    return []


def clean(names):
    """take the used secrets out of the file on the SD card"""
    if not names: return
    try:
        rows = open(TXT, encoding='utf-8', errors='replace').read().splitlines()
        rows = [re.sub(r'^(\s*(?:%s)\s*=).*' % '|'.join(names), r'\1', x) for x in rows]
        with open(TXT, 'r+b') as f:     # write over the same place, so the old text does not stay behind on the card
            n = os.fstat(f.fileno()).st_size; b = '\r\n'.join(rows).encode() + b'\r\n'
            f.write(b + b' ' * max(0, n - len(b))); f.flush(); os.fsync(f.fileno()); f.truncate(len(b))
        say('Taken out of scan-control.txt:', ', '.join(names))
    except OSError as e: say('Could not change scan-control.txt:', e)


if __name__ == '__main__':
    os.makedirs(ROOTDIR, mode=0o700, exist_ok=True)
    if os.path.exists(NOTES): os.remove(NOTES)
    used = []
    for step in (login, clock, pin, wifi):
        try: used += step()
        except Exception as e: say(step.__name__, 'went wrong:', type(e).__name__, e)
    clean(used)
