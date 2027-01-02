"""The ← button of works.html goes back to the page that you came from, at the same place.   python3 tools/works/check_back.py"""
import http.server, os, sys, threading
from functools import partial
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); bad = 0
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, p): return super().translate_path(p.replace('/Tasmota-android-test/', '/', 1))
v = http.server.ThreadingHTTPServer(('127.0.0.1', 8769), partial(Q, directory=R + '/site')); threading.Thread(target=v.serve_forever, daemon=True).start(); U = 'http://127.0.0.1:8769/works.html'
def chk(t, c, x=''):
    global bad
    bad += not c; print('OK  ' if c else 'FAIL', t, '' if c else x, flush=True)
with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox'])
    for W, H in ((360, 740), (1000, 590)):
        g = b.new_context(viewport={'width': W, 'height': H}).new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e))); g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url else r.abort())
        def new(h): g.goto('about:blank'); g.goto(U + h); g.wait_for_timeout(700)
        H_ = lambda: g.evaluate("location.hash"); Y = lambda: g.evaluate("Math.round(scrollY)"); L = lambda: g.evaluate("[...document.querySelectorAll('.back')].filter(a=>a.offsetParent).map(a=>a.textContent+a.getAttribute('href'))")
        def tap(sel): g.evaluate("s=>{const a=[...document.querySelectorAll(s)].find(x=>x.offsetParent);a.scrollIntoView({block:'center'});window.__y=Math.round(scrollY);a.click()}", sel); g.wait_for_timeout(250); return g.evaluate('window.__y')
        N = f'{W}:'
        new('#pi'); chk(f'{N} opened straight away: App versions', L() == ['← App versions#versions'] * 2, L())
        y = tap('a[href="#linux"]'); chk(f'{N} Pi → Linux: back says Raspberry Pi, page at the top', L() == ['← Raspberry Pi#pi'] * 2 and Y() == 0, (L(), Y()))
        g.reload(); g.wait_for_timeout(700); chk(f'{N} the same after a reload', L() == ['← Raspberry Pi#pi'] * 2, L())
        tap('a[href^="#linux-"]'); chk(f'{N} jump inside the page: still Raspberry Pi', L() == ['← Raspberry Pi#pi'] * 2, (H_(), L()))
        tap('.back'); chk(f'{N} back on the Pi page, its own button is App versions again', H_() == '#pi' and L() == ['← App versions#versions'] * 2, (H_(), L()))
        y = tap('a[href="#linux"]'); tap('.back.end'); chk(f'{N} the lower button, at the same place', H_() == '#pi' and abs(Y() - y) < 3 and y > 50, (H_(), Y(), y))
        y = tap('a[href="#linux"]'); g.go_back(); g.wait_for_timeout(300); chk(f'{N} Back of the browser, at the same place', H_() == '#pi' and abs(Y() - y) < 3 and L() == ['← App versions#versions'] * 2, (H_(), Y(), y, L()))
        g.go_forward(); g.wait_for_timeout(300); chk(f'{N} Forward of the browser', H_() == '#linux' and L() == ['← Raspberry Pi#pi'] * 2, (H_(), L()))
        new('#versions'); y = tap('a[href="#pi"]'); chk(f'{N} App versions → Pi', L() == ['← App versions#versions'] * 2, L()); tap('a[href="#linux"]'); tap('.back'); tap('.back'); chk(f'{N} two steps back, at the same place', H_() == '#versions' and abs(Y() - y) < 3, (H_(), Y(), y))
        new(''); y = tap('#cards a[href="#ikea"]'); chk(f'{N} list → IKEA', L() == ['← All devices#brands'] * 2, L()); tap('a[href="#wheel"]'); chk(f'{N} IKEA → wheel', L() == ['← IKEA Home smart#ikea'] * 2, L()); tap('.back'); tap('.back'); chk(f'{N} back in the list, at the same place', H_() == '#brands' and abs(Y() - y) < 3, (H_(), Y(), y))
        new('#ikea'); chk(f'{N} a brand opened straight away', L() == ['← All devices#brands'] * 2, L()); new('#wheel'); chk(f'{N} the wheel opened straight away', L() == ['← IKEA Home smart#ikea'] * 2, L())
        new('#pi'); tap('a[href="#linux"]'); y = tap('a[href="#pi"]:not(.back)') if g.evaluate("[...document.querySelectorAll('a[href=\"#pi\"]:not(.back)')].some(a=>a.offsetParent)") else None; print('       link to the Pi page on the Linux page:', y, Y())
        new('#pi'); g.evaluate("document.querySelector('#piV a').click()"); g.wait_for_timeout(300); g.evaluate("document.getElementById('vd').close()"); g.wait_for_timeout(300); tap('a[href="#linux"]'); chk(f'{N} after a video too', L() == ['← Raspberry Pi#pi'] * 2, L())
        chk(f'{N} no page errors', not er, er)
    b.close()
print(bad, 'wrong'); sys.exit(bad > 0)
