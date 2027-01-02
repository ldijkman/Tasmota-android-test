"""The video pop-up of works.html, manual.html and projects.html (site/player.js).   python3 tools/videos/check_player.py [folder for screenshots]"""
import http.server, os, re, sys, threading
from functools import partial
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); O = sys.argv[1] if len(sys.argv) > 1 else ''; bad = 0
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, p):
        p = p.replace('/Tasmota-android-test/', '/', 1); q = p.split('?')[0]
        return R + '/demo' + q if q.endswith('.mp4') else super().translate_path(p)
    def do_GET(self):   # parts of a video: without them a browser cannot jump in it
        m = re.match(r'bytes=(\d+)-(\d*)', self.headers.get('Range') or ''); f = self.translate_path(self.path)
        try:
            if not m or not f.endswith('.mp4'): return super().do_GET()
            n = os.path.getsize(f); a = int(m[1]); b = min(int(m[2] or n - 1), n - 1, a + 2 ** 20); self.send_response(206)
            for k, x in (('Content-Type', 'video/mp4'), ('Accept-Ranges', 'bytes'), ('Content-Range', f'bytes {a}-{b}/{n}'), ('Content-Length', str(b - a + 1))): self.send_header(k, x)
            self.end_headers(); h = open(f, 'rb'); h.seek(a); self.wfile.write(h.read(b - a + 1))
        except (ConnectionError, BrokenPipeError): pass
v = http.server.ThreadingHTTPServer(('127.0.0.1', 8768), partial(Q, directory=R + '/site')); threading.Thread(target=v.serve_forever, daemon=True).start(); U = 'http://127.0.0.1:8768/Tasmota-android-test/'
def chk(t, c, x=''):
    global bad
    bad += not c; print('OK  ' if c else 'FAIL', t, '' if c else str(x)[:500], flush=True)
MOCK = "window.__c=[];Object.defineProperty(navigator,'share',{value:undefined});Object.defineProperty(navigator,'clipboard',{value:{writeText:t=>(__c.push(t),Promise.resolve())}});"
DOC = "window.documentPictureInPicture={requestWindow:o=>Promise.resolve(window.open('about:blank','_blank','width='+o.width+',height='+o.height))}"
OWN = "delete window.documentPictureInPicture;HTMLVideoElement.prototype.requestPictureInPicture=function(){window.__pv=this;Object.defineProperty(document,'pictureInPictureElement',{configurable:true,get:()=>window.__pv});return Promise.resolve()}"
PAGES = (('works.html#pi', '#piV a'), ('works.html#shelly', '.vc'), ('works.html#versions', '.vc'), ('manual.html#rules', 'main a[href*="#video-"]'), ('projects.html#tapo', 'main a[href*="#video-"]'))
with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    for path, sel in PAGES:
        for W, H, th in ((360, 740, ''), (1280, 800, 'light')):
            doc = W > 900; x = b.new_context(viewport={'width': W, 'height': H}); x.add_init_script(MOCK + (DOC if doc else OWN) + f";try{{localStorage.sc_theme='{th}'}}catch(e){{}}"); g = x.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e)))
            g.route(re.compile(r'^https?://(?!127)'), lambda r: r.abort()); g.goto(U + path); g.wait_for_timeout(900); ev = g.evaluate; w8 = lambda n=900: g.wait_for_timeout(n); N = f'{path} {W}:'
            cur = lambda: ev("document.getElementById('vdV').getAttribute('src')"); runs = lambda: ev("!document.getElementById('vdV').paused"); hash0 = g.url
            a = g.locator(sel + ' >> visible=true').first; f = a.get_attribute('href').split('#video-')[1]; a.click(); w8()
            r = ev("(()=>{const r=document.getElementById('vd').getBoundingClientRect(),d=document.getElementById('vd');return [r.left,r.top,r.right,r.bottom,d.scrollHeight-d.clientHeight,d.scrollWidth-d.clientWidth]})()"); chk(f'{N} opens, plays and fits', cur() == f + '.mp4' and runs() and r[0] >= 0 and r[1] >= 0 and r[2] <= W and r[3] <= H and max(r[4:]) <= 1, (cur(), r))
            if O: g.screenshot(path=f"{O}/{re.sub('[^a-z]+', '-', path)}{W}.png")
            ev("new Promise(r=>{const v=document.getElementById('vdV');v.addEventListener('seeked',r,{once:true});v.currentTime=30})"); T = lambda: round(ev("document.getElementById('vdV').currentTime"))
            if doc:
                seen = lambda: ev("[...document.querySelectorAll('#vd .sk')].map(b=>getComputedStyle(b).pointerEvents)"); s0 = seen(); q = g.locator('#vdV').bounding_box(); g.mouse.move(q['x'] + q['width'] / 2, q['y'] + 90); g.mouse.move(q['x'] + q['width'] / 2, q['y'] + 100); w8(300); s1 = seen(); t0 = T()
                if O: g.screenshot(path=f"{O}/skip-{re.sub('[^a-z]+', '-', path)}.png")
                g.click('#vd .skf'); w8(300); tf = T(); g.click('#vd .skb'); g.click('#vd .skb'); w8(300); tb = T(); chk(f'{N} 10 seconds forward and back, with the mouse', s0 == ['none'] * 2 and s1 == ['auto'] * 2 and 9 <= tf - t0 <= 12 and 18 <= tf - tb <= 21, (s0, s1, t0, tf, tb))
                g.mouse.move(5, 5); w8(300); s2 = seen(); g.focus('#vdN'); t0 = T(); g.keyboard.press('ArrowRight'); w8(300); chk(f'{N} mouse gone = buttons gone, arrow key works', s2 == ['none'] * 2 and 9 <= T() - t0 <= 12, (s2, t0, T()))
            g.click('#vdS'); chk(f'{N} share', ev('__c')[-1:] == [U + 'videos.html#video-' + f] and 'Link copied' in g.inner_text('#vdS'), ev('__c'))
            end = "(()=>{const v=document.getElementById('vdV');v.pause();v.dispatchEvent(new Event('ended'))})()"; t1 = g.inner_text('#vdT'); ev(end); w8(); n2 = cur(); chk(f'{N} the next one starts by itself', n2 != f + '.mp4' and runs() and g.inner_text('#vdT') not in (t1, 'Video'), n2); print('       then', n2, '·', g.inner_text('#vdT'))
            g.click('#vdA'); ev(end); w8(); chk(f'{N} autoplay off: it stops', cur() == n2 and not runs()); g.click('#vdA'); g.click('#vdN'); w8(); n3 = cur(); chk(f'{N} Next', n3 not in (n2, f + '.mp4') and runs(), n3)
            if doc:
                with x.expect_page() as pi: g.click('#vdP')
                m = pi.value; w8(); mv = "(()=>{const v=document.querySelector('video');return [v.getAttribute('src'),v.paused]})()"; chk(f'{N} mini window plays, page is free', not g.is_visible('#vd') and m.evaluate(mv) == [n3, False] and g.url == hash0, (m.evaluate(mv), g.url))
                m.evaluate("document.getElementById('b').click()"); w8(); n4 = m.evaluate(mv); chk(f'{N} mini window ›', n4[0] != n3 and not n4[1], n4); m.evaluate("document.querySelector('video').currentTime=30"); w8(300); m.evaluate("document.querySelector('.skf').click()"); w8(300); tt = m.evaluate("document.querySelector('video').currentTime"); chk(f'{N} 10 seconds in the mini window', 39 <= tt <= 43, tt)
                if O: m.evaluate("document.body.classList.add('on')"); w8(300); m.set_viewport_size({'width': 300, 'height': 480}); m.screenshot(path=f'{O}/mini.png')
                m.evaluate("setTimeout(()=>document.getElementById('k').click(),50)"); w8(); chk(f'{N} back to the player', g.is_visible('#vd') and cur() == n4[0] and runs(), cur())
                with x.expect_page() as pi: g.click('#vdP')
                w8(500); a.click(); w8(); chk(f'{N} another video while the mini window is open', g.is_visible('#vd') and cur() == f + '.mp4' and runs(), cur())
                with x.expect_page() as pi: g.click('#vdP')
                w8(500); pi.value.close(run_before_unload=False); w8(600); chk(f'{N} mini window closed = stop', not cur() and not g.is_visible('#vd'), cur())
            else:
                g.click('#vdP'); w8(500); chk(f'{N} mini window of the browser', not g.is_visible('#vd') and cur() == n3 and runs(), cur()); ev("window.__pv=null;document.getElementById('vdV').dispatchEvent(new Event('leavepictureinpicture'))"); w8(300); chk(f'{N} back to the page', g.is_visible('#vd') and runs()); g.click('#vdX'); w8(400); chk(f'{N} closed', not g.is_visible('#vd') and not cur() and g.url == hash0, g.url)
            a.click(); w8(500); g.go_back(); w8(400); chk(f'{N} Back closes the video, page stays', not g.is_visible('#vd') and not cur() and g.url == hash0, g.url); chk(f'{N} no page errors', not er, er); x.close()
    for path in ('', 'de/'):   # the main page has its own player; the 10 seconds come out of site/player.js
        for W, H in ((360, 740), (1280, 800)):
            pc = W > 900; x = b.new_context(viewport={'width': W, 'height': H}, has_touch=not pc, reduced_motion='reduce'); x.add_init_script(MOCK + DOC); g = x.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e)))
            g.route(re.compile(r'^https?://(?!127)'), lambda r: r.abort()); g.goto(U + path + '#video-shelly-tasmota-raspberry-pi-card'); g.wait_for_timeout(2500); ev = g.evaluate; w8 = lambda n=300: g.wait_for_timeout(n); N = f'main page {path} {W}:'
            T = lambda: round(ev("document.getElementById('pv').currentTime")); ev("new Promise(r=>{const v=document.getElementById('pv');v.addEventListener('seeked',r,{once:true});v.currentTime=30})"); seen = lambda: ev("[...document.querySelectorAll('#player .sk')].map(b=>getComputedStyle(b).pointerEvents)")
            r = ev("(()=>{const d=document.getElementById('player');return [d.open,d.scrollHeight-d.clientHeight,d.scrollWidth-d.clientWidth]})()"); chk(f'{N} the link of the news line opens the video', r[0] and ev("document.getElementById('pv').getAttribute('src')").endswith('raspberry-pi-card.mp4'), r); print('       scroll', r[1:])
            if pc:
                q = g.locator('#pv').bounding_box(); s0 = seen(); g.mouse.move(q['x'] + q['width'] / 2, q['y'] + 90); g.mouse.move(q['x'] + q['width'] / 2, q['y'] + 100); w8(); s1 = seen(); k = g.locator('#player .skf').bounding_box(); t0 = T()
                if O: g.screenshot(path=f"{O}/main{path.strip('/')}.png")
                g.click('#player .skf'); w8(); tf = T(); g.click('#player .skb'); g.click('#player .skb'); w8(); tb = T(); chk(f'{N} 10 seconds forward and back', s0 == ['none'] * 2 and s1 == ['auto'] * 2 and 9 <= tf - t0 <= 12 and 18 <= tf - tb <= 21 and abs(k['y'] + k['height'] / 2 - q['y'] - q['height'] / 2) < 4 and k['width'] == k['height'], (s0, s1, t0, tf, tb, k, q))
                g.focus('#pNext'); src = ev("document.getElementById('pv').src"); t0 = T(); g.keyboard.press('ArrowRight'); w8(); chk(f'{N} arrow key = 10 seconds', 9 <= T() - t0 <= 12 and ev("document.getElementById('pv').src") == src, (t0, T()))
                with x.expect_page() as pi: g.click('#pPip')
                m = pi.value; w8(900); m.evaluate("document.querySelector('video').currentTime=30"); w8(); m.evaluate("document.querySelector('.skf').click()"); w8(); tt = m.evaluate("document.querySelector('video').currentTime"); chk(f'{N} 10 seconds in the mini window', 39 <= tt <= 43, tt)
                if O: m.evaluate("document.body.classList.add('on')"); w8(); m.set_viewport_size({'width': 300, 'height': 480}); m.screenshot(path=f'{O}/mainmini.png')
                m.evaluate("setTimeout(()=>document.getElementById('bk').click(),50)"); w8(900); chk(f'{N} back to the player', g.is_visible('#player') and g.locator('#player .sk').count() == 2)
            else: chk(f'{N} no buttons on a phone', seen() == ['none'] * 2, seen())
            g.evaluate("document.getElementById('player').close()"); w8(); n = ev("(()=>{const a=document.getElementById('aiOut'),l=[...a.querySelectorAll('a')].find(x=>x.hash==='#pi');return [!!l,document.querySelector('#stLine .sl-t').textContent,document.documentElement.scrollWidth-innerWidth]})()"); chk(f'{N} news line and status line', n[0] and n[1].startswith('🍓') and 'Raspberry Pi' in n[1], n); print('      ', n[1:])
            if O: g.screenshot(path=f"{O}/news{path.strip('/')}{W}.png")
            chk(f'{N} no page errors', not er, er); x.close()
    b.close()
print(bad, 'wrong'); sys.exit(bad > 0)
