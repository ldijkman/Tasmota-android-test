"""Sets the time zone that the browser gave at the first visit (only names that exist)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HOME, run
with open(os.open(HOME + '/timezone', os.O_RDONLY | os.O_NOFOLLOW)) as f: z = f.read(80).strip()
if re.fullmatch(r'[A-Za-z]+(?:/[A-Za-z0-9_+\-]+){0,2}', z) and os.path.isfile('/usr/share/zoneinfo/' + z):
    if os.path.realpath('/etc/localtime') != '/usr/share/zoneinfo/' + z:
        r = run('timedatectl', 'set-timezone', z); print('Time zone:', z, r.stderr.strip())
        run('systemctl', '--no-block', 'try-restart', 'scan-control.service')   # so rules and schedules use it at once
