"""Films the pages for the baby camera video (render_babycam.py).
1. Camera Stream's download page (camerastream repo docs/index.html), as on a phone.
2. The baby page '/' exactly as the app makes it (2.21, Sound on): the HTML comes from MjpegSocket.page()
   (compiled with a stub, see BABYPAGE), served by a small fake camera: /stream = the drawn baby room,
   /status = a loudness we set per shot, /audio.wav = an endless quiet WAV, so Listen really plays.
Phone size 412 x 641 at scale 1080/412 = 1080 x 1680 JPEG (q92). Tap spots saved in manifest.json."""
import io, json, os, socket, struct, subprocess, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from babycam_art import nursery

BASE = '/home/claude/film_baby'
OUT = BASE + '/shots'; os.makedirs(OUT, exist_ok=True)
DOCS = '/home/claude/camerastream/docs'
BABYPAGE = BASE + '/page/page.html'
SC = 1080 / 412
S = {'level': 12, 'cry': 0.0, 'clock': '21/12/2026 23:41:07'}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        p = self.path.split('?')[0]
        if p in ('/', '/index.html'):
            b = open(BABYPAGE, 'rb').read(); self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        elif p == '/status':
            b = json.dumps({'sound': True, 'audio': '/audio.wav', 'level': S['level'], 'listeners': 1}).encode()
            self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b)
        elif p == '/audio.wav':
            self.send_response(200); self.send_header('Content-Type', 'audio/wav'); self.end_headers()
            hdr = b'RIFF' + struct.pack('<I', 0xFFFFFFFF) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 16000, 32000, 2, 16) + b'data' + struct.pack('<I', 0xFFFFFFFF)
            try:
                self.wfile.write(hdr)
                while True: self.wfile.write(b'\0' * 640); self.wfile.flush(); time.sleep(0.02)
            except Exception: pass
        elif p == '/stream':
            buf = io.BytesIO(); nursery(640, 480, t=1.2, cry=S['cry'], clock=S['clock']).save(buf, 'JPEG', quality=90); b = buf.getvalue()
            self.send_response(200); self.send_header('Content-Type', 'image/jpeg'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        else:
            self.send_response(404); self.end_headers()


def serve(port, handler):
    srv = ThreadingHTTPServer(('127.0.0.1', port), handler); threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv


def docs_server(port):
    return subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=DOCS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def tap_of(page, sel):
    b = page.locator(sel).first.bounding_box()
    return [round((b['x'] + b['width'] / 2) * SC), round((b['y'] + b['height'] / 2) * SC)]


R = '/home/claude/tasmota-android-test'
WWW = BASE + '/www'


def film_app(br, man):
    """Our app (the live demo) with the old phone as camera 'Baby room': its card and its tile."""
    import shutil
    os.makedirs(WWW + '/demo', exist_ok=True)
    app = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read()
    open(WWW + '/demo/index.html', 'w', encoding='utf-8').write(app.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1))
    shutil.copy(R + '/demo/demo-bridge.js', WWW + '/demo/'); shutil.copy(R + '/plafond-led-app/app/src/main/assets/thermostat-script.js', WWW + '/demo/')
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8783', '--bind', '127.0.0.1'], cwd=WWW, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    buf = io.BytesIO(); nursery(640, 480, t=1.2, clock='21/12/2026 23:41:12').save(buf, 'JPEG', quality=90); CAM = buf.getvalue()
    ctx = br.new_context(viewport={'width': 412, 'height': 641}, device_scale_factor=SC, is_mobile=True, has_touch=True, timezone_id='Europe/Berlin')
    ctx.route('http://10.10.100.124:8080/**', lambda route: route.fulfill(status=200, content_type='image/jpeg', body=CAM))
    ctx.add_init_script("""try{if(!sessionStorage.getItem('x')){localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');
        localStorage.setItem('tas_details','0');
        const g=JSON.parse(localStorage.getItem('tas_groups')||'null');
        localStorage.setItem('tas_cams',JSON.stringify([{n:'Baby room',u:'http://10.10.100.124:8080/stream',g:'baby',pos:0}]));
        sessionStorage.setItem('x','1')}}catch(e){}""")
    pg = ctx.new_page()
    pg.goto('http://127.0.0.1:8783/demo/')
    pg.wait_for_function("!document.documentElement.classList.contains('ld')", timeout=20000); pg.wait_for_timeout(1500)
    pg.evaluate("const st=document.createElement('style');st.textContent='.dm-btn,.dm-pan,#demoQrBtn{display:none!important}';document.head.appendChild(st)")
    pg.evaluate("""(()=>{const g=JSON.parse(localStorage.getItem('tas_groups')||'[]');
        if(!g.find(x=>x.id==='baby'))g.unshift({id:'baby',name:'Baby room',color:'#7fb2f0'});localStorage.setItem('tas_groups',JSON.stringify(g));
        const t=JSON.parse(localStorage.getItem('tas_devs')||'[]');})()""")
    pg.evaluate("renderDevs()"); pg.wait_for_timeout(1800)
    pg.evaluate("document.querySelector('#scanList .cam-dev').scrollIntoView({block:'center'})"); pg.wait_for_timeout(900)
    pg.screenshot(path=OUT + '/app_card.jpg', type='jpeg', quality=92)
    pg.evaluate('openTiles()'); pg.wait_for_timeout(1000)
    pg.evaluate("document.querySelector('.cam-tile').scrollIntoView({block:'center'})"); pg.wait_for_timeout(900)
    pg.screenshot(path=OUT + '/app_tile.jpg', type='jpeg', quality=92)
    ctx.close(); srv.terminate()


def main():
    man = {}
    d = docs_server(8781); serve(8782, H); time.sleep(1.0)
    with sync_playwright() as p:
        br = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        ctx = br.new_context(viewport={'width': 412, 'height': 641}, device_scale_factor=SC, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        # 1. download page
        pg.goto('http://127.0.0.1:8781/', wait_until='networkidle')
        pg.screenshot(path=OUT + '/dl_top.jpg', type='jpeg', quality=92)
        man['dl_tap'] = tap_of(pg, 'a.btn')
        # 2. baby page
        pg.goto('http://127.0.0.1:8782/', wait_until='load'); pg.wait_for_timeout(1500)
        pg.screenshot(path=OUT + '/pg_listen.jpg', type='jpeg', quality=92)
        man['pg_listen'] = tap_of(pg, '#lsn')
        pg.click('#lsn'); pg.wait_for_timeout(1800)
        print('played', pg.evaluate('window.__played||0'))
        shots = [('pg_quiet', 14, 0.0, '21/12/2026 23:41:15'), ('pg_some', 52, 0.0, '21/12/2026 23:41:21'), ('pg_loud', 88, 1.0, '21/12/2026 23:41:24')]
        for name, lv, cry, clk in shots:
            S.update(level=lv, cry=cry, clock=clk)
            pg.evaluate("document.querySelector('img').src='/stream?'+Date.now()")
            pg.wait_for_timeout(1600)
            pg.screenshot(path=OUT + f'/{name}.jpg', type='jpeg', quality=92)
        man['pg_stop'] = tap_of(pg, '#lsn')
        S.update(level=10, cry=0.0, clock='21/12/2026 23:41:31')
        pg.evaluate("document.querySelector('img').src='/stream?'+Date.now()"); pg.wait_for_timeout(1500)
        pg.screenshot(path=OUT + '/pg_stopq.jpg', type='jpeg', quality=92)
        pg.click('#lsn'); pg.wait_for_timeout(1300)
        pg.screenshot(path=OUT + '/pg_after.jpg', type='jpeg', quality=92)
        # the page alone (no phone chrome) for the drawn second phone, taller
        ctx2 = br.new_context(viewport={'width': 412, 'height': 860}, device_scale_factor=2, is_mobile=True, has_touch=True)
        p2 = ctx2.new_page(); S.update(level=12, cry=0.0, clock='21/12/2026 23:41:09')
        p2.goto('http://127.0.0.1:8782/', wait_until='load'); p2.wait_for_timeout(1500)
        p2.screenshot(path=OUT + '/pg_phone.jpg', type='jpeg', quality=92)
        film_app(br, man)
        br.close()
    d.terminate()
    json.dump(man, open(OUT + '/manifest.json', 'w'), indent=1)
    print(man)


if __name__ == '__main__':
    main()
