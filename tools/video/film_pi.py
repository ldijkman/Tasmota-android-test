import functools, http.server, importlib.util, json, re, sys, threading
from playwright.sync_api import sync_playwright
# The real pages for the Raspberry Pi video (render_pi.py): works.html#pi, works.html#linux and the welcome page of the image (pi/files/opt/scan-control/start.py).
R = '/home/claude/tasmota-android-test'; O = '/home/claude/film_pi/shots/'; BOX = {}
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, p): return super().translate_path(p.replace('/Tasmota-android-test/', '/', 1))
v = http.server.ThreadingHTTPServer(('127.0.0.1', 8783), functools.partial(Q, directory=R + '/site')); threading.Thread(target=v.serve_forever, daemon=True).start()
sp = importlib.util.spec_from_file_location('sc', R + '/pc/scan-control.py'); sc = importlib.util.module_from_spec(sp); sys.argv = ['x']; sp.loader.exec_module(sc)
PAGE = re.search(r'PAGE = """(.*?)"""', open(R + '/pi/files/opt/scan-control/start.py', encoding='utf-8').read(), re.S).group(1).replace('\\\\', '\\')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); g = b.new_page(viewport={'width': 540, 'height': 840}, device_scale_factor=2)
    g.route(re.compile(r'^https?://(?!127)'), lambda r: r.abort()); U = 'http://127.0.0.1:8783/Tasmota-android-test/works.html'
    def at(s, n=0): r = g.locator(s).nth(n).bounding_box(); return [r['x'] * 2, r['y'] * 2, r['width'] * 2, r['height'] * 2]
    g.goto(U + '#pi'); g.wait_for_timeout(900); g.evaluate("[...document.querySelectorAll('#p-pi .aul .st.p')].forEach(x=>x.closest('li').remove())"); g.screenshot(path=O + 'p1.png')
    g.evaluate("[...document.querySelectorAll('#p-pi h2')].find(h=>/1. Download/.test(h.textContent)).scrollIntoView();scrollBy(0,-180)"); g.wait_for_timeout(300); g.screenshot(path=O + 'p2.png'); BOX['dl'] = at('#p-pi .btns a')
    g.goto(U + '#linux'); g.reload(); g.wait_for_timeout(700); g.screenshot(path=O + 'l1.png')
    for i, h in enumerate(('memory', 'wifi')): g.evaluate(f"location.hash='linux-{h}'"); g.wait_for_timeout(300); g.screenshot(path=O + f'l{i + 2}.png')
    g.evaluate("location.hash='linux-memory'"); g.wait_for_timeout(300); BOX['copy'] = at('#linux-memory ~ ul .cpb')
    b2 = b.new_page(viewport={'width': 412, 'height': 642}, device_scale_factor=2.4)
    b2.route('**/*', lambda r: r.fulfill(body=sc.icon_png(180), content_type='image/png') if 'icon' in r.request.url else r.fulfill(body=PAGE, content_type='text/html; charset=utf-8'))
    b2.goto('http://scan-control.local:8800/'); b2.wait_for_timeout(500); b2.evaluate("document.getElementById('tz').textContent='Time zone: Europe/Amsterdam (from this device)'"); b2.screenshot(path=O + 'pin0.png')
    b2.fill('#a', '4826'); b2.screenshot(path=O + 'pin1.png'); b2.fill('#b', '4826'); b2.screenshot(path=O + 'pin2.png'); r = b2.locator('#go').bounding_box(); BOX['go'] = [r['x'] + r['width'] / 2, r['y'] + r['height'] / 2]; b.close()
json.dump(BOX, open('/home/claude/film_pi/box.json', 'w')); print(BOX)
