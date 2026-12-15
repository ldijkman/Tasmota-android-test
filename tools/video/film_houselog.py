import asyncio, datetime, functools, http.server, json, os, shutil, threading, zoneinfo
from playwright.async_api import async_playwright

# Films the live demo for "House log, explained so a child gets it" (script: tools/video/script_houselog.md).
# Builds its own film copy of the demo (app + demo-bridge.js injected) and serves it on port 8766.
# Film-only bridge additions: the old phone's house server (houseInfo/houseSet, Android-only in the real app)
# and a second phone that reaches it at 192.168.1.23:8800 (Tasmota.get -> demoHist).
# Clock: Monday 14 Dec 2026 12:15 Berlin, so the 24 h graphs show a whole day with the washing machine run.
R = '/home/claude/tasmota-android-test'
BASE = '/home/claude/film_houselog'
WWW, OUT = BASE + '/www', BASE + '/shots'
W, H = 412, 641
MAN = {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
HIDE = "['tapRing'].forEach(i=>{const e=document.getElementById(i);if(e)e.style.display='none'})"
# screen point of a time on a House log chart (id T or W); y = fraction of the plot height (0 = top), or 'bar' = heating bar row
AT = """([id,hh,mm,fy])=>{const s=document.getElementById('hlSvg'+id),g=s._geo,r=s.getBoundingClientRect(),d=new Date(g.t1*1000);d.setHours(hh,mm,0,0);
let t=d.getTime()/1000;if(t>g.t1)t-=86400;const x=g.L+(t-g.t0)/(g.t1-g.t0)*(g.W-g.L-g.R);
const y=fy==='bar'?12+190+8+3.5:12+fy*(id==='W'?150:190);return [r.left+x,r.top+y]}"""
# screen point on the dashed setpoint line at a time
DASH = """([hh,mm])=>{const s=document.getElementById('hlSvgT'),g=s._geo,r=s.getBoundingClientRect(),p=s.querySelector('[stroke-dasharray]');
const d=new Date(g.t1*1000);d.setHours(hh,mm,0,0);let t=d.getTime()/1000;if(t>g.t1)t-=86400;const X=g.L+(t-g.t0)/(g.t1-g.t0)*(g.W-g.L-g.R);
let best=null;const L=p.getTotalLength();for(let i=0;i<=400;i++){const q=p.getPointAtLength(L*i/400);if(!best||Math.abs(q.x-X)<Math.abs(best.x-X))best=q}
return [r.left+best.x,r.top+best.y]}"""


def build_www():
    os.makedirs(WWW + '/demo', exist_ok=True)
    app = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read()
    open(WWW + '/demo/index.html', 'w', encoding='utf-8').write(app.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1))
    b = open(R + '/demo/demo-bridge.js', encoding='utf-8').read()
    a, g = '  window.Tasmota = {\n', '    get(url, id) {\n'
    assert b.count(a) == 1 and b.count(g) == 1
    b = b.replace(a, "  const FH = window.__FH = {on: false, pin: false};   // FILM ONLY\n" + a + """    houseInfo() { return JSON.stringify({on: FH.on, running: FH.on, pin: FH.pin, urls: FH.on ? ['http://192.168.1.23:8800  Wi-Fi'] : []}); },
    houseSet(on, pin) { if (pin) FH.pin = true; if (on && !FH.pin) return JSON.stringify({err: 'nopin'}); FH.on = !!on; return JSON.stringify({running: FH.on}); },
    houseStoreGet() { return '{}'; }, houseStoreSet() {},
""")
    b = b.replace(g, g + "      if (/^http:\\/\\/192\\.168\\.1\\.23:8800\\/api\\/hist/.test(url)) return reply(id, true, demoHist(url.replace(/^http:\\/\\/[^/]+/, '')), 350);   // FILM ONLY\n")
    open(WWW + '/demo/demo-bridge.js', 'w', encoding='utf-8').write(b)
    if not os.path.exists(WWW + '/img'): os.symlink(R + '/site/img', WWW + '/img')
    shutil.copy(R + '/plafond-led-app/app/src/main/assets/thermostat-script.js', WWW + '/demo/')


async def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT): os.remove(f'{OUT}/{f}')
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True, timezone_id='Europe/Berlin')
        await ctx.add_init_script("try{if(!sessionStorage.getItem('x')){localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');"
                                  "localStorage.setItem('tas_details','0');localStorage.setItem('tas_kwh_price','0.30');"
                                  "['hl_hours','hl_on','hl_src'].forEach(k=>localStorage.removeItem(k));sessionStorage.setItem('x','1')}}catch(e){}")
        await ctx.clock.install(time=datetime.datetime(2026, 12, 14, 12, 15, tzinfo=zoneinfo.ZoneInfo('Europe/Berlin')))
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8766/demo/')
        await pg.wait_for_function("!document.documentElement.classList.contains('ld')", timeout=20000)   # start screen gone
        await pg.wait_for_timeout(1500)
        # film only: the demo counts as "PC" (appInfo code 0), so the phone's menu item is hidden; the demo's own menu button covers the graphs
        await pg.evaluate("document.getElementById('mHouse').hidden=false;const st=document.createElement('style');st.textContent='.dm-btn,.dm-pan{display:none!important}';document.head.appendChild(st)")
        await pg.evaluate("renderDevs()"); await pg.wait_for_timeout(800)
        scene = [None]; n = [0]

        def start(name):
            print('scene', name, flush=True); scene[0] = name; MAN[name] = []

        async def shot(weight=1.0, poster=False):
            n[0] += 1; f = f'{OUT}/{n[0]:03d}.jpg'
            await pg.screenshot(path=f, type='jpeg', quality=92); MAN[scene[0]].append([f, weight])
            if poster: MAN['poster'] = f

        async def center(sel):
            return await pg.evaluate("s=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)

        async def ring(xy, weight=0.8):
            await pg.evaluate(RING, xy); await shot(weight); await pg.evaluate(HIDE)

        async def tap(sel, weight=0.7, wait=700, js=None):
            await ring(await center(sel), weight)
            if js: await pg.evaluate(js)
            else: await pg.evaluate("s=>document.querySelector(s).click()", sel)
            await pg.wait_for_timeout(wait)

        async def touch(xy, weight=0.8, wait=500):   # a finger tap on a graph (pointer events: shows the numbers)
            await ring(xy, weight)
            await pg.touchscreen.tap(xy[0], xy[1]); await pg.wait_for_timeout(wait)

        async def hl_scroll(y):
            await pg.evaluate(f"document.getElementById('hlView').scrollTop={y}"); await pg.wait_for_timeout(450)

        async def hl_into(sel, block='center'):
            await pg.evaluate("([s,b])=>document.querySelector(s).scrollIntoView({block:b})", [sel, block]); await pg.wait_for_timeout(450)

        # ---- 4 the old phone: menu > House server on this phone, PIN, switch on
        start('server')
        await shot(0.8)
        await tap('.burger', 0.8, wait=800, js='toggleMenu()')
        await pg.evaluate("document.getElementById('mHouse').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        await tap('#mHouse', 0.9, wait=900)
        await ring(await center('#hsPin'), 0.9)
        await pg.fill('#hsPin', '1234'); await pg.wait_for_timeout(200)
        await ring(await center('#hsOn'), 0.9)
        await pg.evaluate("document.getElementById('hsOn').click()"); await pg.wait_for_timeout(900)
        await shot(1.8)

        # ---- 5 open the house log
        start('open')
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(700)
        await pg.evaluate("scrollTo(0,0)")
        await tap('.burger', 0.6, wait=800, js='toggleMenu()')
        await pg.evaluate("document.getElementById('mHl').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        await tap('#mHl', 0.8, wait=2600)
        await shot(1.2)

        # ---- 6 temperatures: rooms, dashed = what you asked for, the heating bar, tap = numbers
        start('temp')
        await shot(1.3, poster=True)
        await ring(await pg.evaluate(DASH, [3, 0]), 1.2)
        await ring(await pg.evaluate(AT, ['T', 7, 45, 'bar']), 1.2)
        await touch(await pg.evaluate(AT, ['T', 7, 45, 0.45]), 0.7, wait=600)
        await shot(2.2)

        # ---- 7 watts: the washing machine
        start('watts')
        await pg.evaluate("['hlTipT','hlTipW'].forEach(i=>document.getElementById(i).hidden=true)")
        await hl_into('#hlBoxW', 'center')
        await shot(1.0)
        await touch(await pg.evaluate(AT, ['W', 10, 8, 0.3]), 0.7, wait=600)
        await shot(1.8)

        # ---- 8 back in time: 7 days, 30 days, earlier, now
        start('time')
        await pg.evaluate("['hlTipT','hlTipW'].forEach(i=>document.getElementById(i).hidden=true)")
        await hl_scroll(0)
        await tap('#hlBody .hv-rng button[data-h="168"]', 0.6, wait=1400); await shot(1.0)
        await tap('#hlBody .hv-rng button[data-h="720"]', 0.6, wait=1400); await shot(1.0)
        await tap('#hlPrev', 0.6, wait=1400); await shot(0.9)
        await tap('#hlNow', 0.6, wait=1400); await shot(0.7)
        await pg.evaluate("document.querySelector('#hlBody .hv-rng button[data-h=\"24\"]').click()"); await pg.wait_for_timeout(1400)

        # ---- 9 tap a name: its line hides / comes back
        start('names')
        await hl_scroll(300)
        k = '#hlLeg .hl-c[data-k="kit|w"]'
        await shot(0.8)
        await tap(k, 0.8, wait=900); await shot(1.3)
        await tap(k, 0.6, wait=900); await shot(1.0)

        # ---- 10 kWh used (with a price per kWh: euros too)
        start('kwh')
        await hl_into('#hlKwh', 'center')
        await shot(1.8)
        await ring(await center('#hlKwh tr:last-child td:nth-child(2)'), 1.4)

        # ---- 11 your own phone: address + PIN of the old phone, Connect, once
        start('phone')
        await pg.evaluate("__FH.on=false;HL.src={m:'none'};hlRender();document.getElementById('hlView').scrollTop=0"); await pg.wait_for_timeout(700)
        await shot(1.0)
        await ring(await center('#hlAddr'), 0.8)
        await pg.fill('#hlAddr', '192.168.1.23'); await pg.wait_for_timeout(200)
        await ring(await center('#hlPin'), 0.8)
        await pg.fill('#hlPin', '1234'); await pg.wait_for_timeout(200)
        await tap('#hlConn', 0.9, wait=2200)
        await shot(2.0)

        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1)
        print('errors', errs)
        await b.close()


if __name__ == '__main__':
    build_www()
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8766), functools.partial(Quiet, directory=WWW))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    asyncio.run(main())
    srv.shutdown()
