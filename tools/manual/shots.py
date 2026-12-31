#!/usr/bin/env python3
"""Takes all pictures for site/manual.html from the live demo (own copy, fixed clock), so they can be made new after a release.
   python3 tools/manual/shots.py            all pictures -> site/img/man/*.webp
   python3 tools/manual/shots.py rules hue  only the pictures whose name starts with one of these words
Needs Playwright + Chrome. Then: python3 tools/make_manual.py"""
import functools, http.server, io, json, os, sys, threading
from playwright.sync_api import sync_playwright
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = R + '/site/img/man'; T = '/tmp/manual/demo'
os.makedirs(OUT, exist_ok=True); os.makedirs(T, exist_ok=True); only = sys.argv[1:]
br = open(R + '/demo/demo-bridge.js', encoding='utf-8').read(); open(T + '/demo-bridge.js', 'w', encoding='utf-8').write(br)
page = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read()
open(T + '/index.html', 'w', encoding='utf-8').write(page.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1))
for x in ('thermostat-script.js',):
    open(T + '/' + x, 'w', encoding='utf-8').write(open(R + '/plafond-led-app/app/src/main/assets/' + x, encoding='utf-8').read())
W, H = 390, 720
INIT = """try{if(!localStorage.getItem('mm')){localStorage.setItem('mm','1');localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_demo_first','1');localStorage.setItem('tas_first','{"off":1}');
localStorage.setItem('tas_theme','blue');localStorage.setItem('tas_demo_thm','1');localStorage.setItem('tas_clock','0');localStorage.setItem('tas_mtips','0');localStorage.setItem('tas_thlock','0');localStorage.setItem('tas_cams',JSON.stringify([{n:'Garage',u:'http://10.10.100.118:8080/stream'}]));}
document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.dm-btn,.dm-pan,.dmApk,#demoQrBtn,#pcQrBtn,#modeTag,#mTip,.dm-share,.dm-sh,.schedshare,#swDots,#demoInfoBtn,#demoInfo,[aria-label="Share this demo"],#logFab,.dm-top,.dm-reset,.toast,#toast{display:none!important}*{animation-duration:0s!important;transition-duration:0s!important}';document.head.appendChild(s)})}catch(e){}"""
S = []   # (name, what to do first (JS), what to show: '' = screen, or a selector = that part, wait ms, scroll to selector)


MARKS = {}   # name -> parts of that picture that get a number (the texts are in topics.py)


def shot(name, js='', sel='', wait=500, to='', marks=()):
    S.append((name, js, sel, wait, to))
    if marks: MARKS[name] = marks


MENU = "[...document.querySelectorAll('.menu button')].forEach(b=>b.hidden=false);"
exec(open(R + '/tools/manual/shots_list.py', encoding='utf-8').read())


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


http.server.ThreadingHTTPServer.allow_reuse_address = True
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8772), functools.partial(Q, directory='/tmp/manual')); threading.Thread(target=srv.serve_forever, daemon=True).start()
CLOSE = """()=>{for(const f of ['closeRuleView','closeSceneView','closeRules','closeScenes','closeTiles','closeThermo','closeHist','closeHl','closeToday','closeEnergyView','closeSchedView','closeEditView','closeSheet','camClose','ikeaInfoClose']){try{window.eval(f+'()')}catch(e){}}
 try{toggleMenu(false)}catch(e){} document.querySelectorAll('.modal').forEach(m=>{m.hidden=true}); scrollTo(0,0)}"""
bad = 0; MF = R + '/tools/manual/marks.json'; pos = json.load(open(MF)) if os.path.exists(MF) else {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--lang=en-GB'], env={**os.environ, 'LANG': 'en_GB.UTF-8', 'LANGUAGE': 'en_GB', 'LC_ALL': 'en_GB.UTF-8'})
    c = b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='en-GB', timezone_id='Europe/Amsterdam'); c.clock.install(time='2026-12-29T18:20:00+01:00'); c.add_init_script(INIT)
    cam = open(R + '/site/img/cam-stamp-garden.jpg', 'rb').read(); c.route('http://10.10.100.118:8080/**', lambda r: r.fulfill(body=cam, content_type='image/jpeg'))
    g = c.new_page(); err = []; g.on('pageerror', lambda e: err.append(str(e))); g.goto('http://127.0.0.1:8772/demo/'); g.wait_for_timeout(6500)
    for name, js, sel, wait, to in S:
        if only and not any(name.startswith(o) for o in only): continue
        try:
            g.evaluate(CLOSE); g.wait_for_timeout(250)
            if js: g.evaluate('async()=>{' + js + '}')
            g.wait_for_timeout(wait)
            if to: g.evaluate("([t])=>{const e=document.querySelector(t);e.scrollIntoView({block:'start'});let q=e.parentElement;while(q&&!(q.scrollHeight>q.clientHeight+5&&/(auto|scroll)/.test(getComputedStyle(q).overflowY)))q=q.parentElement;(q||window).scrollBy(0,q?-14:-120)}", [to]); g.wait_for_timeout(300)
            if sel:
                for k in range(4):
                    try:
                        el = g.locator(sel).first; el.scroll_into_view_if_needed(timeout=4000); g.wait_for_timeout(200); data = el.screenshot(timeout=4000); break
                    except Exception:
                        if k == 3: raise
            else: data = g.screenshot()
            if name in MARKS:   # where each part is, in % of the picture (the number sits at its left side)
                pos[name] = g.evaluate('''([sel, ms]) => { const B = sel ? document.querySelector(sel).getBoundingClientRect() : {left: 0, top: 0, width: innerWidth, height: innerHeight};
                  return ms.map(m => { const [q, at] = m.split('@'), e = [...document.querySelectorAll(q)].find(e => { const r = e.getBoundingClientRect(); return r.width && r.top >= B.top - 2 && r.bottom <= B.top + B.height + 2; });
                    if (!e) return null; const r = e.getBoundingClientRect(), x = at === 'r' ? r.right : at === 'c' ? r.left + r.width / 2 : r.left, y = at === 'c' ? r.bottom : r.top + r.height / 2;
                    return [Math.round((x - B.left) / B.width * 1000) / 10, Math.round((y - B.top) / B.height * 1000) / 10]; }); }''', [sel, list(MARKS[name])])
                if None in pos[name]: bad += 1; print('no place for', name, [m for m, v in zip(MARKS[name], pos[name]) if v is None])
            im = Image.open(io.BytesIO(data)).convert('RGB'); w = min(im.width, 620); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS); im.save(f'{OUT}/{name}.webp', quality=80, method=6)
        except Exception as e: bad += 1; print('FAIL', name, str(e).split('\n')[0][:200])
    json.dump(pos, open(MF, 'w'), indent=1, sort_keys=True)
    print('pictures', len(S), 'failed', bad, 'page errors', err[:5]); b.close()
sys.exit(bool(bad))
