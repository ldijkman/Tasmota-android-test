"""PC 1.41: "Turn on house server" in the app window, on the real program without --lan.   python3 tools/test_house_button.py   (Playwright + Chrome); pictures in /tmp/hs/"""
import json, os, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = tempfile.mkdtemp(); C = H + '/.scan-control'; os.makedirs('/tmp/hs', exist_ok=True); U = 'http://127.0.0.1:8836/'; ok = bad = 0


def chk(n, c, x=''):
    global ok, bad
    ok += bool(c); bad += not c; print('OK  ' if c else 'FAIL', n, '' if c else str(x)[:500], flush=True)


def run(*a):
    p = subprocess.Popen([sys.executable, '-B', R + '/pc/scan-control.py', '--no-open', '--port', '8836', '--local', R + '/plafond-led-app/app/src/main/assets', *a], env=dict(os.environ, HOME=H), stdout=open(H + '/log', 'a'), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL); time.sleep(3); return p


DV = json.dumps([{'ip': '10.0.0.%d' % i, 'friendly': 'Lamp %d' % i, 'name': 'l%d' % i, 'icon': 'bulb'} for i in (1, 2, 3)]); p = run()
with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox']); x = b.new_context(viewport={'width': 1000, 'height': 800}); g = x.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e)))
    x.add_init_script("if(!localStorage.getItem('t')){localStorage.setItem('t','1');localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_first','{\"off\":1}');localStorage.setItem('tas_devs',%s)}" % json.dumps(DV))
    g.goto(U); g.wait_for_timeout(2500); g.screenshot(path='/tmp/hs/1.png'); g.click('#burger'); chk('29.64: off: no house, menu says off', '○ off' in g.inner_text('#mHouse') and not g.is_visible('#hsBdg'), g.inner_text('#mHouse')); g.screenshot(path='/tmp/hs/1b.png'); g.click('#menu .mn-x'); chk('the button is there', g.inner_text('#pcHsBtn').startswith('🏠 Turn on house server'))
    g.click('[aria-label="Open Rules"]'); g.wait_for_timeout(900); chk('red bar on Rules has Turn on', 'Turn on' in g.inner_text('.rl-bar') and '--lan' not in g.inner_text('.rl-bar'), g.inner_text('.rl-bar')); g.click('.rl-bar button'); g.wait_for_selector('#pcHs[open]')
    chk('asks a PIN, no question about an older setup', 'Choose a PIN' in g.inner_text('#pcHs') and not g.query_selector('#pcHs fieldset')); g.screenshot(path='/tmp/hs/2.png'); g.wait_for_timeout(400); chk('PIN field has the focus', g.evaluate("document.activeElement.id") == 'pcHsP', g.evaluate("document.activeElement.outerHTML"))
    g.fill('#pcHsP', '12a'); g.click('#pcHs [type=submit]'); chk('bad PIN: says why', '4 to 8 digits' in g.inner_text('#pcHs [role=alert]')); g.fill('#pcHsP', '1357'); g.click('#pcHs [type=submit]')
    g.wait_for_selector('#pcQrBtn', timeout=20000); g.wait_for_selector('#pcQr', timeout=5000); g.wait_for_timeout(500); g.screenshot(path='/tmp/hs/3.png'); chk('page came back, QR code for the phone shows', '8836' in g.inner_text('#pcQr')); g.click('#pcQr button')
    chk('the switches are still there and shared', g.evaluate("JSON.parse(localStorage.tas_devs).length") == 3 and json.loads(json.load(open(C + '/shared-setup.json'))['tas_devs'])[2]['friendly'] == 'Lamp 3'); chk('no Turn on button now', not g.query_selector('#pcHsBtn'))
    g.click('#burger'); g.wait_for_timeout(300); chk('menu item', g.is_visible('#mHouse') and 'this PC' in g.inner_text('#mHouse')); chk('29.64: first item, ON, green house on the menu button', g.evaluate("document.querySelector('#menu .mn-head').nextElementSibling.id") == 'mHouse' and '● ON' in g.inner_text('#mHouse') and 'server on' not in g.inner_text('#mHouse') and g.is_visible('#hsBdg'), g.inner_text('#mHouse')); g.screenshot(path='/tmp/hs/3b.png'); g.click('#mHouse'); g.wait_for_selector('#pcHs[open]'); chk('menu closed, window says on', 'House server is on' in g.inner_text('#pcHs') and not g.is_visible('#menu')); g.screenshot(path='/tmp/hs/4.png')
    g.fill('#pcHsP', '9876'); g.click('#pcHs [type=submit]'); g.wait_for_timeout(800); chk('new PIN saved', 'PIN saved' in g.inner_text('#pcHs [role=alert]')); g.click('#pcHs [data-off]'); g.wait_for_selector('#pcHsBtn', timeout=20000); chk('off again', json.load(open(C + '/lan.json'))['on'] is False)
    # other setup on this screen now: which one?
    g.evaluate("localStorage.setItem('tas_devs', JSON.stringify(JSON.parse(localStorage.tas_devs).slice(0,1)))"); g.set_viewport_size({'width': 360, 'height': 740}); g.reload(); g.wait_for_timeout(2500); g.click('#pcHsBtn button'); g.wait_for_selector('#pcHs[open]'); t = g.inner_text('#pcHs'); chk('two setups: asks which one', 'this screen (1 switch)' in t and '(3 switches)' in t, t); g.screenshot(path='/tmp/hs/5.png'); chk('old PIN can stay', 'keep the old one' in t)
    g.check('#pcHs [value=old]'); g.click('#pcHs [type=submit]'); g.wait_for_selector('#pcQrBtn', timeout=20000); g.wait_for_timeout(2500); chk('the shared one came back', g.evaluate("JSON.parse(localStorage.tas_devs).length") == 3)
    g.evaluate("fetch('/api/house',{method:'POST',headers:{'X-PC-Token':__PC.token},body:'{\"on\":false}'}).then(r=>r.text())"); g.wait_for_timeout(1500); g.evaluate("localStorage.setItem('tas_devs', JSON.stringify(JSON.parse(localStorage.tas_devs).slice(0,1)))"); g.reload(); g.wait_for_timeout(2500); g.click('#pcHsBtn button'); g.wait_for_selector('#pcHs[open]'); g.click('#pcHs [type=submit]'); g.wait_for_selector('#pcQrBtn', timeout=20000); g.wait_for_timeout(2000)
    chk('this screen wins, the older one is kept as a copy', g.evaluate("JSON.parse(localStorage.tas_devs).length") == 1 and len(json.loads(json.load(open(C + '/shared-setup.json.old'))['tas_devs'])) == 3)
    p.terminate(); p.wait(); p = run(); g.reload(); g.wait_for_timeout(2500); chk('after a restart: still on', bool(g.query_selector('#pcQrBtn')) and not g.query_selector('#pcHsBtn'))
    g.evaluate("fetch('/api/house',{method:'POST',headers:{'X-PC-Token':__PC.token},body:'{\"on\":false}'}).then(r=>r.text())"); g.wait_for_timeout(1500); p.terminate(); p.wait(); p = run('--lan'); g.reload(); g.wait_for_timeout(2500); chk('--lan still works', bool(g.query_selector('#pcQrBtn'))); g.evaluate("pcHouse()"); g.wait_for_selector('#pcHs[open]'); chk('and says so', 'with --lan' in g.inner_text('#pcHs')); g.click('#pcHs [data-x]')
    p.terminate(); p.wait(); p = run(); g.reload(); g.wait_for_timeout(2500); chk('--lan is not remembered', bool(g.query_selector('#pcHsBtn'))); g.click('#pcHsBtn button + button'); g.reload(); g.wait_for_timeout(2000); chk('hidden with x, menu keeps it', not g.query_selector('#pcHsBtn') and not g.evaluate("document.getElementById('mHouse').hidden")); chk('no errors on the page', not er, er); b.close()
p.terminate(); print(ok, 'OK,', bad, 'wrong'); sys.exit(bad > 0)
