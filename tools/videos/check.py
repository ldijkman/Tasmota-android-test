"""site/videos.html: width, pictures, search, player, Back, links.   python3 tools/videos/check.py [folder for screenshots]"""
import http.server, os, re, sys, threading
from functools import partial
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); O = sys.argv[1] if len(sys.argv) > 1 else ''; bad = 0
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, p):
        p = p.replace('/Tasmota-android-test/', '/', 1); q = p.split('?')[0]
        return R + '/demo' + q if q.endswith('.mp4') else super().translate_path(p)
v = http.server.ThreadingHTTPServer(('127.0.0.1', 8769), partial(Q, directory=R + '/site')); threading.Thread(target=v.serve_forever, daemon=True).start(); U = 'http://127.0.0.1:8769/Tasmota-android-test/videos.html'
def chk(t, c, x=''):
    global bad
    bad += not c; print('OK  ' if c else 'FAIL', t, '' if c else str(x)[:600], flush=True)
with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    for th, W, H in (('', 360, 780), ('', 412, 915), ('light', 412, 915), ('', 768, 1000), ('', 1280, 900), ('light', 1280, 900)):
        x = b.new_context(viewport={'width': W, 'height': H}); x.add_init_script(f"localStorage.sc_theme='{th}'"); g = x.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e)))
        g.route(re.compile(r'^https?://(?!127)'), lambda r: r.abort()); g.goto(U); g.wait_for_timeout(500); N = f'{th or "dark"} {W}'
        g.evaluate("document.querySelectorAll('.tiles img').forEach(i=>i.loading='eager')"); g.wait_for_timeout(600)
        chk(f'{N} width', g.evaluate('document.documentElement.scrollWidth') <= W, g.evaluate('document.documentElement.scrollWidth')); im = g.evaluate("[...document.querySelectorAll('.tiles img')].filter(i=>!i.naturalWidth).map(i=>i.src)"); chk(f'{N} pictures', not im, im)
        tb = g.evaluate("(()=>{const r=[...document.querySelectorAll('header a')].map(a=>a.getBoundingClientRect()).filter(r=>r.width);return r.some((a,i)=>r.some((b,j)=>j>i&&a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1))||r.some(a=>a.right>innerWidth+1)})()"); chk(f'{N} header does not overlap', not tb)
        if O: g.screenshot(path=f'{O}/v-{th or "dark"}-{W}.png')
        g.fill('#q', 'power cut'); g.wait_for_timeout(200)
        if O: g.screenshot(path=f'{O}/q-{th or "dark"}-{W}.png')
        g.click('#hits li:first-child a'); g.wait_for_timeout(900); r = g.evaluate("(()=>{const r=document.getElementById('vd').getBoundingClientRect();return [r.left,r.top,r.right,r.bottom,document.getElementById('vd').scrollHeight-document.getElementById('vd').clientHeight]})()"); chk(f'{N} player fits', r[0] >= 0 and r[1] >= 0 and r[2] <= W and r[3] <= H and r[4] <= 1, r)
        if O: g.screenshot(path=f'{O}/p-{th or "dark"}-{W}.png')
        chk(f'{N} no page errors', not er, er); x.close()
    x = b.new_context(viewport={'width': 1280, 'height': 900}); g = x.new_page(); g.route(re.compile(r'^https?://(?!127)'), lambda r: r.abort()); g.goto(U); ev = g.evaluate
    hits = lambda: ev("[...document.querySelectorAll('#hits li')].map(l=>l.dataset.v)")
    for q, want, mx in (('action', 'shelly-tasmota-lsc-action', 12), ('baby', 'shelly-tasmota-baby-camera', 4), ('alexa button', 'shelly-tasmota-ikea-buttons', 12), ('power cut', 'shelly-tasmota-house-server-autostart', 8), ('ipad', 'shelly-tasmota-iphone-ipad-explained', 12), ('How do I make a scene?', 'tasmota-scenes', 15), ('Wi-Fi scan', 'shelly-tasmota-network-scan', 20), ('kerstboom', 'shelly-christmas-tree', 2), ('tapo', 'shelly-tasmota-tapo', 5), ('thermostat', 'shelly-thermostat-26-7', 15), ('away', 'tasmota-tailscale', 12), ('laundry', 'shelly-tasmota-rules', 5)):
        g.fill('#q', q); h = hits(); chk(f'search "{q}": {len(h)}', want in h[:4] and len(h) <= mx, h)
    g.fill('#q', 'power cut'); chk('OpenBeken is found by "power cut"', 'shelly-tasmota-openbeken-schedules' in hits(), hits())
    g.fill('#q', 'zzzz'); chk('nothing found says so', g.is_visible('#none')); g.click('#reset'); chk('all back', ev("[...document.querySelectorAll('.sec li')].filter(l=>l.offsetParent).length") == ev("document.querySelectorAll('.sec li').length"))
    g.click('#kinds [data-k=cam]'); chk('group Cameras', ev("[...document.querySelectorAll('.sec')].filter(l=>!l.hidden).length") == 1)
    for k, n in (('ikea', 5), ('hue', 3), ('tapo', 1), ('tailscale', 5)): g.click(f'#kinds [data-k="t:{k}"]'); chk(f'sub-item {k}', len(hits()) == n and ev("[...document.querySelectorAll('.sec')].every(l=>l.hidden)") and g.url.endswith('?k=' + k), (hits(), g.url))
    g.goto('about:blank'); g.goto(U + '?k=ikea'); g.wait_for_timeout(200); chk('a link to one brand', len(hits()) == 5); g.click('#kinds [data-k=""]'); chk('All again', g.is_hidden('#hits') and '?' not in g.url, g.url)
    g.goto('about:blank'); g.goto(U + '?q=ikea'); g.wait_for_timeout(300); chk('a shared search opens', len(hits()) > 2 and g.input_value('#q') == 'ikea'); g.click('#hits li a'); g.wait_for_timeout(1500)
    chk('it plays', ev("(()=>{const v=document.getElementById('vdV');return v.currentTime>0&&!v.paused})()") or ev("document.getElementById('vdV').readyState") > 1, ev("[document.getElementById('vdV').readyState,String(document.getElementById('vdV').error&&document.getElementById('vdV').error.message)]"))
    g.go_back(); g.wait_for_timeout(300); chk('Back closes the video and keeps the search', not g.is_visible('#vd') and g.input_value('#q') == 'ikea' and g.url.endswith('?q=ikea'), g.url)
    g.click('#hits li a'); g.wait_for_timeout(300); g.click('#vdX'); g.wait_for_timeout(400); chk('so does the cross', not g.is_visible('#vd') and '#' not in g.url and len(hits()) > 2, g.url)
    g.goto('about:blank'); g.goto(U + '#video-shelly-tasmota-tapo'); g.wait_for_timeout(500); chk('a link to one video opens it', g.is_visible('#vd') and 'Tapo' in g.inner_text('#vdT')); n = ev("document.querySelectorAll('#vdF a').length"); g.keyboard.press('Escape'); g.wait_for_timeout(300); chk('links under it, Escape closes', n == 3 and 'videos.html' in g.url and not g.is_visible('#vd'), (n, g.url)); b.close()
print(bad, 'wrong'); sys.exit(bad > 0)
