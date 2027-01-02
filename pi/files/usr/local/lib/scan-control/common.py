"""Shared by the small helpers of the Raspberry Pi image."""
import os, re, socket, subprocess
TXT = '/boot/firmware/scan-control.txt'
ROOTDIR = '/var/lib/scan-control-root'      # only root: the login made at the first start
HOME = '/var/lib/scan-control'
PROG = '/opt/scan-control/scan-control.py'
AMBER, WHITE, GREEN, GREY, RED, OFF = '\033[1;33m', '\033[1;37m', '\033[1;32m', '\033[0;37m', '\033[1;31m', '\033[0m'
LOGO = [
    r"      ___      ",
    r"    /     \    ",
    r"   |  \|/  |   ",
    r"   |   |   |   ",
    r"    \  |  /    ",
    r"     |___|     ",
    r"     [===]     ",
    r"      '='      "]
NAME = [
    r" ____                         ___      ____            _             _ ",
    r"/ ___|  ___ __ _ _ __        ( _ )    / ___|___  _ __ | |_ _ __ ___ | |",
    r"\___ \ / __/ _` | '_ \       / _ \/\ | |   / _ \| '_ \| __| '__/ _ \| |",
    r" ___) | (_| (_| | | | |     | (_>  < | |__| (_) | | | | |_| | | (_) | |",
    r"|____/ \___\__,_|_| |_|      \___/\/  \____\___/|_| |_|\__|_|  \___/|_|"]


def logo():
    rows = [''] * 2 + NAME + ['']
    rows[7] = '%sHouse server for the Raspberry Pi%s' % (GREY, AMBER)
    return '\n'.join(AMBER + a + b + OFF for a, b in zip(LOGO, rows))


def run(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, timeout=k.pop('timeout', 30), **k)


def version(path=PROG):
    try: return re.search(r"^VERSION = '([0-9.]+)'", open(path, encoding='utf-8').read(6000), re.M).group(1)
    except Exception: return '?'


def addresses():
    """home addresses of this Pi (no docker, tunnels or loopback)"""
    out = []
    try:
        for line in run('ip', '-4', '-o', 'addr', 'show', 'scope', 'global').stdout.splitlines():
            p = line.split(); dev, ip = p[1], p[3].split('/')[0]
            if re.match(r'(docker|br-|veth|virbr)', dev): continue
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
