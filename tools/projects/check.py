"""Every project of site/projects.html: page errors, width, pictures, contrast (dark + light), links, search, buttons.   python3 tools/projects/check.py [folder for screenshots]"""
import http.server, os, re, sys, threading
from functools import partial
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); O = sys.argv[1] if len(sys.argv) > 1 else ''; bad = 0
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, p): return super().translate_path(p.replace('/Tasmota-android-test/', '/', 1))
v = http.server.ThreadingHTTPServer(('127.0.0.1', 8768), partial(Q, directory=R + '/site')); threading.Thread(target=v.serve_forever, daemon=True).start()
def chk(t, c, x=''):
    global bad
    bad += not c; (not c or not t.startswith('.')) and print('OK  ' if c else 'FAIL', t, '' if c else str(x)[:900], flush=True)
CON = '''() => { const P = s => { const m = s.match(/[\\d.]+/g).map(Number); return m.length < 4 ? [...m, 1] : m; }, L = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
 const bg = e => { const S = []; for (; e; e = e.parentElement){ const c = getComputedStyle(e); if (c.backgroundImage !== 'none') return null; const b = P(c.backgroundColor); if (b[3] > 0){ S.push(b); if (b[3] === 1) break; } } let r = S.pop() || [255,255,255,1]; while (S.length){ const t = S.pop(); r = [0,1,2].map(i => t[i] * t[3] + r[i] * (1 - t[3])); } return r; };
 const out = {}; for (const e of document.querySelectorAll('.art.cur *')){ if (e.closest('svg') || !e.offsetParent || ![...e.childNodes].some(n => n.nodeType === 3 && /[a-z0-9]{2}/i.test(n.data))) continue; const s = getComputedStyle(e), b = bg(e); if (!b) continue; const f = P(s.color), a = L(f), c = L(b), r = (Math.max(a, c) + .05) / (Math.min(a, c) + .05); if (r < 4.3) out[e.tagName + '.' + e.className + ' ' + s.color + ' on ' + b.map(Math.round).slice(0, 3)] = r.toFixed(1) + ' ' + e.textContent.trim().slice(0, 40); } return out; }'''
with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox'])
    for th, W, H in (('', 390, 844), ('light', 390, 844), ('', 1280, 900), ('light', 1280, 900), ('', 768, 1000)):
        x = b.new_context(viewport={'width': W, 'height': H}); x.add_init_script(f"localStorage.sc_theme='{th}'"); g = x.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e)))
        g.route(re.compile(r'^https?://(?!127)'), lambda r: r.abort()); g.goto('http://127.0.0.1:8768/Tasmota-android-test/projects.html'); g.wait_for_timeout(600); N = f'{th or "dark"} {W}'
        chk(f'{N} list', g.evaluate('document.documentElement.scrollWidth') <= W and not g.evaluate("[...document.querySelectorAll('.tiles img')].filter(i=>i.complete&&!i.naturalWidth).map(i=>i.src)"), g.evaluate("[document.documentElement.scrollWidth,[...document.querySelectorAll('.tiles img')].filter(i=>i.complete&&!i.naturalWidth).map(i=>i.src)]"))
        if O: g.screenshot(path=f'{O}/list-{th or "dark"}-{W}.png', full_page=True)
        for k in g.evaluate("[...document.querySelectorAll('.art')].map(a=>a.id)"):
            g.evaluate("k => { location.hash = k }", k); g.wait_for_timeout(120); g.evaluate("document.querySelectorAll('.art.cur details').forEach(d=>d.open=true); document.querySelectorAll('.art.cur img').forEach(i=>i.loading='eager')"); g.wait_for_timeout(450)
            over = g.evaluate("W=>document.documentElement.scrollWidth<=W?'':[...document.querySelectorAll('.art.cur *')].filter(e=>e.getBoundingClientRect().right>W+1&&!e.closest('.strip,.tlog-shots,pre,.lc-wrap,.tbl')).slice(0,4).map(e=>e.tagName+'.'+e.className)", W)
            chk(f'.{N} {k} width', not over, over); im = g.evaluate("[...document.querySelectorAll('.art.cur img')].filter(i=>i.complete&&!i.naturalWidth&&i.src.includes('127.0.0.1')).map(i=>i.src)"); chk(f'.{N} {k} pictures', not im, im)
            c = g.evaluate(CON); chk(f'.{N} {k} contrast', not c, c)
            if O: g.screenshot(path=f'{O}/{k}-{th or "dark"}-{W}.png', full_page=True)
        chk(f'{N} no page errors', not er, er); x.close()
    x = b.new_context(viewport={'width': 1280, 'height': 900}, permissions=['clipboard-read', 'clipboard-write']); g = x.new_page(); U = 'http://127.0.0.1:8768/Tasmota-android-test/'; g.route(re.compile(r'^https?://(?!127)'), lambda r: r.abort()); g.goto(U + 'projects.html'); ev = g.evaluate
    for q, k in (('ipad', 'pc-house-server'), ('bilresa', 'ikea'), ('thermostat', 'thermostat'), ('how do i flash', 'esp32-cam')):
        g.fill('#q', q); r = ev("[...document.querySelectorAll('.tiles>li')].filter(l=>l.offsetParent).map(l=>l.querySelector('a').hash.slice(1))"); chk('search ' + q, k in r and len(r) < 20, r)
    g.fill('#q', 'zzzz'); chk('nothing found says so', g.is_visible('#none')); g.click('#reset')
    for h in ('temp-history', 'frost-guard', 'heating-wiring', 'thermo-shots', 'tapo-wifi', 'ikea-open-api'):
        g.goto('about:blank'); g.goto(U + 'projects.html#' + h); g.wait_for_timeout(1300); t = ev("h=>{const e=document.getElementById(h);return e&&e.offsetParent?e.getBoundingClientRect().top:null}", h); chk('old place #' + h, t is not None and -5 < t < 500, t)
    for h, to in (('shelly-products', 'works.html#shelly'), ('tapo-products', 'works.html#tplink')): g.goto('about:blank'); g.goto(U + 'projects.html#' + h); g.wait_for_timeout(900); chk('#' + h + ' goes to ' + to, g.url.endswith(to), g.url)
    g.goto(U + 'projects.html#tasmota-thermostat'); g.wait_for_timeout(400); g.click('.tth-sens [data-k=BME280]'); g.click('#tthCopy'); g.wait_for_timeout(200); t = ev('navigator.clipboard.readText()'); chk('sensor choice changes the lines, Copy copies them', 'BME280#Temperature' in t and 'DS18B20' not in t, t)
    g.goto(U + 'projects.html#chart'); g.wait_for_timeout(700); n = ev("document.querySelectorAll('#tlogSvg *').length"); chk('the chart draws (example data without internet)', n > 20, n)
    g.locator('.art.cur .zi').first.click(); chk('a picture opens large', g.is_visible('#pd img')); g.keyboard.press('Escape'); g.wait_for_timeout(300); chk('and closes, still on the project', not g.is_visible('#pd') and g.url.endswith('#chart'), g.url)
    bl = ev("[...new Set([...document.querySelectorAll('main a[href]')].map(a=>a.getAttribute('href')).filter(h=>!/^(https?:|#|mailto|intent|tasmotascan)/.test(h)))]"); miss = [h for h in bl if (f := h.split('#')[0].split('?')[0]) and not f.replace('./', '').startswith('demo') and not os.path.exists(R + '/site/' + (f if not f.endswith('/') else f + 'index.html'))]; chk('links to other pages exist', not miss, miss)
    vid = [h for h in bl if '#video-' in h and not os.path.exists(R + '/demo/' + h.split('#video-')[1] + '.mp4')]; chk('videos exist', not vid, vid); b.close()
print(bad, 'wrong'); sys.exit(bad > 0)
