import asyncio, functools, http.server, json, os, threading
from playwright.async_api import async_playwright

# Films "Start by itself" (script_autostart.md): a film copy of the live demo (house server faked) and the real PC window; serves itself on 8767.
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 412, 641
BASE = '/home/claude/film_autostart'; OUT = BASE + '/shots'
os.makedirs(OUT, exist_ok=True); os.makedirs(BASE + '/site/demo', exist_ok=True)
br = open(R + '/demo/demo-bridge.js', encoding='utf-8').read()
def sub(a, b, n=1):
    global br
    assert br.count(a) >= 1, a; br = br.replace(a, b)
open(BASE + '/site/demo/demo-bridge.js', 'w', encoding='utf-8').write(br)
page = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read()
open(BASE + '/site/demo/index.html', 'w', encoding='utf-8').write(page.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1))


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


http.server.ThreadingHTTPServer.allow_reuse_address = True
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1', 8767), functools.partial(Q, directory=BASE + '/site')).serve_forever, daemon=True).start()
INIT = """try{if(!localStorage.getItem('ff')){localStorage.setItem('ff','1');
localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_demo_first','1');localStorage.setItem('tas_theme','dark');localStorage.setItem('tas_demo_thm','1');localStorage.setItem('tas_clock','0');localStorage.setItem('tas_first','{"off":1}');}
document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');
s.textContent='.dm-btn,.dm-pan,.dmApk,#demoQrBtn,#mTip,#logFab,#detOpts,#dmReset,.dm-reset,#dmTop,.dm-top,.dm-share,.foot,#swDots{display:none!important}';document.head.appendChild(s)})}catch(e){}"""
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
HIDE = "(()=>{const e=document.getElementById('tapRing');if(e)e.style.display='none'})()"
MAN = {}


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--lang=en-GB'], env={**os.environ, 'LANG': 'en_GB.UTF-8', 'LANGUAGE': 'en_GB', 'LC_ALL': 'en_GB.UTF-8'})
        ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True, locale='en-GB', timezone_id='Europe/Amsterdam')
        await ctx.clock.install(time='2026-12-29T12:15:00+01:00'); await ctx.add_init_script(INIT)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8767/demo/'); await pg.wait_for_timeout(4000)
        await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/^\\s*(Info|Share this demo)/.test(b.innerText)).forEach(b=>b.style.setProperty('display','none','important'))")
        scene = [None]; n = [0]

        def start(s): print('scene', s, flush=True); scene[0] = s; MAN[s] = []

        async def shot(w=1.0):
            n[0] += 1; f = f'{OUT}/{n[0]:03d}.jpg'; await pg.screenshot(path=f, type='jpeg', quality=93); MAN[scene[0]].append([f, w])

        async def see(sel, block='center'):
            await pg.evaluate("([s,b])=>document.querySelector(s).scrollIntoView({block:b})", [sel, block]); await pg.wait_for_timeout(250)

        async def ring(sel, w=.7, scroll=True):
            if scroll: await see(sel, 'nearest')
            c = await pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)
            await pg.evaluate(RING, c); await shot(w); await pg.evaluate(HIDE)

        async def tap(sel, w=.7, wait=450):
            await ring(sel, w); await pg.evaluate("s=>document.querySelector(s).click()", sel); await pg.wait_for_timeout(wait)

        async def pick(sel, val, w=.7):
            await ring(sel, w); await pg.select_option(sel, val); await pg.wait_for_timeout(350)

        async def tag(t): await pg.evaluate("t=>{document.querySelector('#modeTag').textContent=t}", t)

        async def box(sel, on=True): await pg.evaluate("([s,o])=>{document.querySelector(s).style.outline=o?'4px solid #ffb300':'';document.querySelector(s).style.outlineOffset='4px'}", [sel, on])

        async def row(ip, block='center'):
            await pg.evaluate("([i,b])=>{document.querySelectorAll('.fr').forEach(e=>e.classList.remove('fr'));const r=[...document.querySelectorAll('.net-row')].find(r=>r.querySelector('.net-ip').textContent===i);r.classList.add('fr');r.scrollIntoView({block:b})}", [ip, block]); await pg.wait_for_timeout(300)

        await pg.evaluate("if(document.getElementById('detOpts'))toggleDetails()"); await pg.wait_for_timeout(2500); await pg.evaluate("window.scrollTo(0,0);document.querySelectorAll('.toast,#toast').forEach(e=>e.style.visibility='hidden')")
        await tag('🔗 🏠 House server on a PC · not connected'); await pg.evaluate("document.querySelector('#modeTag').style.color='#ff6b5e'")
        await pg.evaluate("document.querySelector('#modeTag').classList.add('off')")
        start('off'); await shot(1); await box('#modeTag'); await shot(1)
        await pg.evaluate("ruleRunner=()=>({ok:false,how:'other'})"); await tap('.fnav-b[aria-label="Open Rules"]', .5, 1300)
        await pg.evaluate("{const b=document.querySelector('.rl-bar');if(b)b.style.cssText+=';outline:4px solid #ffb300;outline-offset:3px'}"); await shot(2); await pg.evaluate("closeRules()"); await pg.wait_for_timeout(600)
        await box('#modeTag', False); await pg.evaluate("document.querySelector('#modeTag').classList.remove('off');document.querySelector('#modeTag').style.color=''"); await tag('📱 Android app')
        await pg.evaluate("""window.__h={on:true,running:true,pin:true,urls:['http://10.10.100.118:8800  (Wi-Fi)'],port:8800,auto:false,bat:false};
            Object.assign(window.Tasmota,{houseInfo:()=>JSON.stringify(__h),houseSet:()=>JSON.stringify(__h),houseAuto:o=>{__h.auto=o;return JSON.stringify(__h)},houseBattery(){},houseStoreSet(){},houseStoreGet:()=>'{}'});isPC=()=>false;
            document.getElementById('mHouse').hidden=false;houseBar();houseState()"""); await pg.wait_for_timeout(500)
        start('phone'); await shot(.6); await ring('.burger', .6); await pg.evaluate("toggleMenu()"); await pg.wait_for_timeout(700); await pg.evaluate("houseState()"); await tap('#mHouse', 1.2, 900)
        await see('#hsAuto'); await shot(.7); await tap('#hsAuto', 1, 500); await pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(e=>e.style.visibility='hidden')"); await see('#hsAuto'); await shot(1.2)
        await pg.evaluate("[...document.querySelectorAll('#hsBox button')].find(b=>/battery/i.test(b.textContent)).id='btb'"); await ring('#btb', 1.4)
        await pg.evaluate("__h.bat=true;houseRender()"); await see('#hsAuto'); await shot(1); await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(500)
        start('couch'); await tag('🔗 🏠 House server on a phone'); await pg.evaluate("document.getElementById('hsBdg').hidden=true;__h.running=false;houseBar();window.scrollTo(0,0)"); await pg.wait_for_timeout(300)
        await pg.evaluate("{const d=[...document.querySelectorAll('.dev[data-ip] .dpow')].filter(b=>b.offsetParent)[0];d.id='lamp1'}"); await pg.evaluate("document.getElementById('lamp1').click()"); await pg.wait_for_timeout(1500); await pg.evaluate("document.querySelectorAll('.dev[data-ip] .dpow')[0].id='lamp1'"); await shot(.6); await tap('#lamp1', .8, 1500); await shot(1.4)
        # the real PC program
        import shutil, subprocess, sys, time
        HM = BASE + '/home'; shutil.rmtree(HM, ignore_errors=True); os.makedirs(HM + '/.scan-control')
        for f in ('index.html', 'thermostat-script.js'): shutil.copy(R + '/plafond-led-app/app/src/main/assets/' + f, HM + '/.scan-control/')
        json.dump({'on': True, 'pin': 'x', 'salt': 'x', 'sessions': []}, open(HM + '/.scan-control/lan.json', 'w'))
        pr = subprocess.Popen([sys.executable, R + '/pc/scan-control.py', '--no-open', '--port', '8841'], env=dict(os.environ, HOME=HM), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        try:
            await asyncio.sleep(8); await pg.goto('http://127.0.0.1:8841/'); await pg.wait_for_timeout(3000)
            await pg.evaluate("localStorage.setItem('tas_first','{\"off\":1}');{const q=document.getElementById('pcQrBtn');if(q)q.style.display='none'}")
            start('pc'); await ring('.burger', .8); await pg.evaluate("toggleMenu()"); await pg.wait_for_timeout(700); await ring('#mHouse', 1)
            await pg.evaluate("toggleMenu(false);pcHouse()"); await pg.wait_for_timeout(900); fix = "document.getElementById('pcHsA').textContent='http://10.10.100.120:8800/'"
            await pg.evaluate(fix + ";document.activeElement.blur()"); await shot(.8); await pg.evaluate(RING.replace('document.body.appendChild', "document.getElementById('pcHs').appendChild"), await pg.evaluate("(()=>{const r=document.querySelector('#pcHsAu').getBoundingClientRect();return [r.x+11,r.y+11]})()")); await shot(.8); await pg.evaluate(HIDE)
            await pg.evaluate("document.querySelector('#pcHsAu').click()"); await pg.wait_for_timeout(900); await pg.evaluate("document.activeElement.blur()"); await shot(1)
            assert await pg.evaluate("document.querySelector('#pcHsAu').checked"); await pg.evaluate("document.querySelector('#pcHs label.ck').style.cssText+=';outline:4px solid #ffb300;outline-offset:6px;border-radius:6px'"); await shot(1)
        finally: pr.terminate()
        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1); print('errors', errs, 'shots', n[0]); await b.close()

asyncio.run(main())
