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
            g.click('#vdS'); chk(f'{N} share', ev('__c')[-1:] == [U + 'videos.html#video-' + f] and 'Link copied' in g.inner_text('#vdS'), ev('__c'))
            end = "(()=>{const v=document.getElementById('vdV');v.pause();v.dispatchEvent(new Event('ended'))})()"; t1 = g.inner_text('#vdT'); ev(end); w8(); n2 = cur(); chk(f'{N} the next one starts by itself', n2 != f + '.mp4' and runs() and g.inner_text('#vdT') not in (t1, 'Video'), n2); print('       then', n2, '·', g.inner_text('#vdT'))
            g.click('#vdA'); ev(end); w8(); chk(f'{N} autoplay off: it stops', cur() == n2 and not runs()); g.click('#vdA'); g.click('#vdN'); w8(); n3 = cur(); chk(f'{N} Next', n3 not in (n2, f + '.mp4') and runs(), n3)
            if doc:
                with x.expect_page() as pi: g.click('#vdP')
                m = pi.value; w8(); mv = "(()=>{const v=document.querySelector('video');return [v.getAttribute('src'),v.paused]})()"; chk(f'{N} mini window plays, page is free', not g.is_visible('#vd') and m.evaluate(mv) == [n3, False] and g.url == hash0, (m.evaluate(mv), g.url))
                m.evaluate("document.getElementById('b').click()"); w8(); n4 = m.evaluate(mv); chk(f'{N} mini window ›', n4[0] != n3 and not n4[1], n4)
                m.evaluate("setTimeout(()=>document.getElementById('k').click(),50)"); w8(); chk(f'{N} back to the player', g.is_visible('#vd') and cur() == n4[0] and runs(), cur())
                with x.expect_page() as pi: g.click('#vdP')
                w8(500); a.click(); w8(); chk(f'{N} another video while the mini window is open', g.is_visible('#vd') and cur() == f + '.mp4' and runs(), cur())
                with x.expect_page() as pi: g.click('#vdP')
                w8(500); pi.value.close(run_before_unload=False); w8(600); chk(f'{N} mini window closed = stop', not cur() and not g.is_visible('#vd'), cur())
            else:
                g.click('#vdP'); w8(500); chk(f'{N} mini window of the browser', not g.is_visible('#vd') and cur() == n3 and runs(), cur()); ev("window.__pv=null;document.getElementById('vdV').dispatchEvent(new Event('leavepictureinpicture'))"); w8(300); chk(f'{N} back to the page', g.is_visible('#vd') and runs()); g.click('#vdX'); w8(400); chk(f'{N} closed', not g.is_visible('#vd') and not cur() and g.url == hash0, g.url)
            a.click(); w8(500); g.go_back(); w8(400); chk(f'{N} Back closes the video, page stays', not g.is_visible('#vd') and not cur() and g.url == hash0, g.url); chk(f'{N} no page errors', not er, er); x.close()
    b.close()
print(bad, 'wrong'); sys.exit(bad > 0)
