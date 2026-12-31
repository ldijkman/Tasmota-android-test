"""29.66: no red "Cannot reach the switch" for a switch that is gone, no false "Different wifi network".   python3 tools/test_red_line.py [folder with another index.html]"""
import json, os, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = sys.argv[1] if len(sys.argv) > 1 else R + '/plafond-led-app/app/src/main/assets'; bad = 0
p = subprocess.Popen([sys.executable, '-B', R + '/pc/scan-control.py', '--no-open', '--port', '8847', '--local', A], env=dict(os.environ, HOME=tempfile.mkdtemp()), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL); time.sleep(3)
D = lambda *a: json.dumps([{'ip': i, 'friendly': n, 'name': n, 'icon': 'bulb'} for i, n in a]); X = ('127.0.0.9', 'Lamp'); G = 'unknown-DC4F22935AE7'


def chk(n, c, x=''):
    global bad
    bad += not c; print('OK  ' if c else 'FAIL', n, '' if c else str(x)[:200], flush=True)


try:
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox'])

        def page(devs, ip):
            x = b.new_context(viewport={'width': 400, 'height': 740}); x.add_init_script("if(!localStorage.t){localStorage.t=1;localStorage.tas_tips_seen='1';localStorage.tas_first='{\"off\":1}';" + ('localStorage.tas_devs=%s;' % json.dumps(devs) if devs else '') + ('localStorage.tas_ip=%s;' % json.dumps(ip) if ip else '') + '}')
            g = x.new_page(); g.er = []; g.on('pageerror', lambda e: g.er.append(str(e))); g.goto('http://127.0.0.1:8847/'); g.wait_for_timeout(9000); return g
        t = lambda g: g.inner_text('#msgMain') if g.is_visible('#msgMain') else ''
        g = page(D(X), G); chk('the last switch was removed: no red line', not t(g), t(g)); chk('no false "Different wifi network"', 'Different wifi' not in g.inner_text('body')); chk('no page errors', not g.er, g.er)
        g = page(D(X, (G, 'Keuken Raam')), G); chk('card with an unknown address: no red line', not t(g), t(g))
        g = page('', ''); chk('new user, nothing saved: no red line', not t(g), t(g))
        g = page(D(X), X[0]); chk('a saved switch that does not answer: red line stays', 'Cannot reach the switch at 127.0.0.9' in t(g), t(g))
        g.evaluate("removeDev('127.0.0.9')"); g.click('#confirmYes'); g.wait_for_timeout(300); chk('card removed: red line gone at once', not t(g), t(g))
        g = page(D(X), G); g.evaluate("openSchedView('127.0.0.9')"); g.wait_for_timeout(3000); chk('Schedules of a silent switch still says so', 'annot reach' in g.inner_text('#msg'), g.inner_text('#msg')); g.evaluate("closeSchedView()"); g.wait_for_timeout(3000); chk('after closing Schedules: no red line', not t(g), t(g)); b.close()
finally: p.terminate()
print(bad, 'wrong'); sys.exit(bad > 0)
