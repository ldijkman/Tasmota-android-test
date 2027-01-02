"""Shared by the small helpers of the Raspberry Pi image."""
import os, re, socket, subprocess
TXT = '/boot/firmware/scan-control.txt'
ROOTDIR = '/var/lib/scan-control-root'      # only root: the login made at the first start
NOTES = '/run/scan-control-notes'             # what was not right in scan-control.txt, for the screen; empty again at every start
HOME = '/var/lib/scan-control'
PROG = '/opt/scan-control/scan-control.py'
# amber as a real colour for ssh windows; the Pi's own screen takes its nearest one, bright yellow, which screen.py makes amber
AMBER, WHITE, GREEN, GREY, RED, OFF = '\033[1;38;2;240;166;48m', '\033[1;37m', '\033[1;32m', '\033[0;37m', '\033[1;31m', '\033[0m'
LAMP = [
    '   ▄▄████▄▄   ',
    '  ██████████  ',
    ' ████████████ ',
    ' ████████████ ',
    '  ██████████  ',
    '   ▀██████▀   ',
    '    ██████    ',
    '              ',
    '    ▀▀▀▀▀▀    ',
]
NAME = [
    '▄▀▀▀▄  ▄▀▀▀▄  ▄▀▀▀▄  █▄  █    ▄▀▀▄ ',
    '▀▄▄▄   █      █▄▄▄█  █ ▀▄█    ▀▄▀  ',
    '▄   █  █   ▄  █   █  █   █    █ ▀▄▀',
    ' ▀▀▀    ▀▀▀   ▀   ▀  ▀   ▀     ▀▀ ▀',
    '',
    '▄▀▀▀▄  ▄▀▀▀▄  █▄  █  ▀▀█▀▀  █▀▀▀▄  ▄▀▀▀▄  █    ',
    '█      █   █  █ ▀▄█    █    █▄▄▄▀  █   █  █    ',
    '█   ▄  █   █  █   █    █    █  ▀▄  █   █  █    ',
    ' ▀▀▀    ▀▀▀   ▀   ▀    ▀    ▀   ▀   ▀▀▀   ▀▀▀▀▀',
]


def logo():
    return '\n'.join('  ' + AMBER + a + '   ' + WHITE + b + OFF for a, b in zip(LAMP, NAME))


def run(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, timeout=k.pop('timeout', 60), **k)


def version(path=PROG):
    try: return re.search(r"^VERSION = '([0-9.]+)'", open(path, encoding='utf-8').read(6000), re.M).group(1)
    except Exception: return '?'


def addresses():
    """home addresses of this Pi (no docker, tunnels or loopback)"""
    out = []
    try:
        for line in run('ip', '-4', '-o', 'addr', 'show', 'scope', 'global').stdout.splitlines():
            p = line.split(); dev, ip = p[1], p[3].split('/')[0]
            if re.match(r'(docker|br-|veth|virbr)', dev) or ip.startswith('169.254.'): continue      # 169.254 = nobody gave it an address
            out.append((dev, ip))
    except Exception: pass
    return out


def host(): return socket.gethostname().split('.')[0]


def setting(name, default=''):
    try:
        for line in open(TXT, encoding='utf-8', errors='replace'):
            m = re.match(r'\s*%s\s*=(.*)$' % name, line.rstrip('\r\n'))
            if m: return m.group(1).strip()
    except OSError: pass
    return default


def first_password():
    """the login this Pi made for itself, as long as it is still the login"""
    try:
        pw, h = open(ROOTDIR + '/login').read().split('\n')[:2]
        for line in open('/etc/shadow'):
            f = line.split(':')
            if f[0] == 'pi': return pw if f[1] == h else ''
    except Exception: pass
    return ''
