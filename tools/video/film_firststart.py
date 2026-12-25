import asyncio, functools, http.server, json, os, re, threading
from playwright.async_api import async_playwright

# Films the live demo for "First start": nothing saved yet, scan, name, group, swipe, schedule, find new, Hue, IKEA, tips.
# Builds its own film copy of the demo (the scan finds only SCAN) and serves it on port 8766. MAP=1: contact sheet only.
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 412, 641
BASE = '/home/claude/film_first'
OUT = BASE + '/shots'
os.makedirs(OUT, exist_ok=True); os.makedirs(BASE + '/site/demo', exist_ok=True)
SCAN = ['114', '115', '120', '131', '150', '151']
js = open(R + '/demo/demo-bridge.js', encoding='utf-8').read()
a = 'const ips = Object.keys(devices);'
assert js.count(a) == 1
js = js.replace(a, "const FILM = " + json.dumps(SCAN) + ".map(x => SUBNET + x), ips = Object.keys(devices).filter(x => FILM.includes(x));")
b = 'Object.keys(shellies).filter(ip => inRange(range, ip)).map(ip => {'
assert js.count(b) == 1
js = js.replace(b, 'Object.keys(shellies).filter(ip => FILM.includes(ip) && inRange(range, ip)).map(ip => {')
open(BASE + '/site/demo/demo-bridge.js', 'w', encoding='utf-8').write(js)
page = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read()
open(BASE + '/site/demo/index.html', 'w', encoding='utf-8').write(page.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1))


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


http.server.ThreadingHTTPServer.allow_reuse_address = True
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1', 8766), functools.partial(Q, directory=BASE + '/site')).serve_forever, daemon=True).start()

INIT = """try{if(!localStorage.getItem('ff')){localStorage.setItem('ff','1');
['th1','tth','xmas','obk','sc','hue','wiz','tapo','govee','ikea','sc2','thm'].forEach(k=>localStorage.setItem('tas_demo_'+k,'1'));
localStorage.setItem('tas_devs','[]');localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');localStorage.setItem('tas_clock','0');localStorage.setItem('tas_first','{"off":1}');}
document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');
s.textContent='.dm-btn,.dm-pan,.dmApk,#demoQrBtn,#modeTag,#mTip,#logFab,#dmReset,.dm-reset,#dmTop,.dm-top,.dm-share{display:none!important}';document.head.appendChild(s)})}catch(e){}"""
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
ARROW = """(([x0,x1,y])=>{let a=document.getElementById('swArrow');if(!a){a=document.createElement('div');a.id='swArrow';document.body.appendChild(a)}
const l=Math.min(x0,x1),w=Math.abs(x1-x0);a.style.cssText=`position:fixed;left:${l}px;top:${y-6}px;width:${w}px;height:12px;border-radius:6px;z-index:99999;pointer-events:none;
background:linear-gradient(${x1<x0?'270deg':'90deg'},rgba(255,179,0,.05),rgba(255,179,0,.85));box-shadow:0 0 14px rgba(255,179,0,.6)`;
let d=document.getElementById('swDot');if(!d){d=document.createElement('div');d.id='swDot';document.body.appendChild(d)}
d.style.cssText=`position:fixed;left:${x1-24}px;top:${y-24}px;width:48px;height:48px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.3);z-index:99999;pointer-events:none`})"""
HIDE = "['tapRing','swArrow','swDot'].forEach(i=>{const e=document.getElementById(i);if(e)e.style.display='none'})"
FAKE = """window.APP_FAKE=1;
window.Tasmota.wifiScan = id => setTimeout(() => __tasCb(id, true, btoa(JSON.stringify({nets:[
 {ssid:'tasmota-5C1A2B-6699',level:-48,g24:true},{ssid:'ShellyPlus1PM-B8D61A',level:-62,g24:true},
 {ssid:'Demo-WiFi',level:-40,g24:true},{ssid:'Neighbours',level:-82,g24:true}]}))), 900);
window.Tasmota.setupShelly = window.Tasmota.setupShelly || ((a,b,c,id)=>{});
window.Tasmota.setupDevice = (ap, ssid, pass, id) => setTimeout(() => __tasCb(id, true, btoa('sent')), 2500);"""
D = lambda ip: f'.dev[data-ip="10.10.100.{ip}"]'
MAN = {}


async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(args=['--lang=en-GB'], env={**os.environ, 'LANG': 'en_GB.UTF-8', 'LANGUAGE': 'en_GB'})   # 24 h time fields
        ctx = await br.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True, locale='en-GB')
        await ctx.add_init_script(INIT)
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8766/demo/'); await pg.wait_for_timeout(3000)
        await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/^\\s*(Info|Share this demo)/.test(b.innerText)).forEach(b=>{b.style.setProperty('display','none','important')})")
        scene = [None]; n = [0]

        def start(name):
            print('scene', name, flush=True); scene[0] = name; MAN[name] = []

        async def shot(weight=1.0):
            n[0] += 1; f = f'{OUT}/{n[0]:03d}.jpg'
            await pg.screenshot(path=f, type='jpeg', quality=92); MAN[scene[0]].append([f, weight])

        async def center(sel):
            return await pg.evaluate("s=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)

        async def ring(sel, weight=1.0):
            await pg.evaluate(RING, await center(sel)); await shot(weight); await pg.evaluate(HIDE)

        async def tap(sel, weight=0.6, wait=700, js=None):
            await ring(sel, weight)
            if js: await pg.evaluate(js)
            else: await pg.evaluate("s=>document.querySelector(s).click()", sel)
            await pg.wait_for_timeout(wait)

        async def top(sel, off=-70):
            await pg.evaluate("([s,o])=>{document.querySelector(s).scrollIntoView({block:'start'});scrollBy(0,o)}", [sel, off]); await pg.wait_for_timeout(500)

        async def sheet_to(js_el, off=-60):
            await pg.evaluate("([j,o])=>{const el=eval(j);let e=document.getElementById('sheetBody');while(e&&!(e.scrollHeight>e.clientHeight+5&&/(auto|scroll)/.test(getComputedStyle(e).overflowY)))e=e.parentElement;el.scrollIntoView({block:'start'});if(e)e.scrollBy(0,o)}", [js_el, off])
            await pg.wait_for_timeout(450)

        async def swipe(direction, weight=0.8, after=1.6):
            x0, x1 = (330, 90) if direction > 0 else (90, 330)
            await pg.evaluate(ARROW, [x0, x1, 400]); await shot(weight); await pg.evaluate(HIDE)
            await pg.evaluate(f"swGo({direction})"); await pg.wait_for_timeout(2300); await shot(after)

        await pg.evaluate("[...document.querySelectorAll('.menu button,.menu a')].filter(b=>/Reset demo/.test(b.innerText)).forEach(b=>b.style.setProperty('display','none','important'))")

        async def menu(sel, weight=0.8):
            await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(300)
            await tap('.burger', wait=800, js='toggleMenu()')
            await pg.evaluate("s=>document.querySelector(s).scrollIntoView({block:'center'})", sel); await pg.wait_for_timeout(300)
            await tap(sel, weight, wait=900)

        start('wifi'); await shot(1.6); await ring('#wifiCard', 3.4); await shot(2.4)

        start('scan'); await tap('#scanBtn', 1.2, 700); await shot(2.0)
        await pg.wait_for_function("loadDevs().length>=6", timeout=20000); await pg.wait_for_timeout(2500)
        await shot(1.6); await top('#scanCard'); await shot(1.4)

        start('switch')
        await ring('#detFab', 1.8)
        await pg.evaluate("document.getElementById('detFab').click()"); await pg.wait_for_timeout(2600); await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(2600)
        await top('#scanCard', -90); await shot(1.8)
        for want, w in (('true', 1.0), ('false', 0.8)):
            await tap(D('120') + ' .dpow', w, 300)
            for _ in range(20):
                if await pg.evaluate("isOn(loadDevs().find(d=>d.ip==='10.10.100.120'))") == (want == 'true'): break
                await pg.wait_for_timeout(300)
            else: print('NOT SWITCHED', want)
            await pg.wait_for_timeout(900); await shot(1.3)

        start('name'); await ring(D('150'), 1.2)
        await tap('#detFab', 1.0, 3400); await top(D('150'), -160); await tap(D('150') + ' .ed', 1.2, 1200); await shot(0.8)
        await pg.fill('#edF', 'Coffee machine'); await pg.evaluate("document.activeElement.blur()"); await pg.wait_for_timeout(300); await shot(1.4)
        await pg.evaluate("[...document.querySelectorAll('#editView button')].filter(b=>/^\\s*Save/.test(b.innerText)).pop().id='filmSave'")
        await pg.evaluate("document.getElementById('filmSave').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        await tap('#filmSave', 0.8, 2500)
        await pg.evaluate("if(!document.getElementById('editView').hidden) closeEditView()"); await pg.wait_for_timeout(600)
        await pg.evaluate("document.getElementById('detFab').click()"); await pg.wait_for_timeout(3600)
        await top('#scanCard', -90); await shot(1.4)

        start('group')
        await pg.evaluate("document.querySelector('.addgrp').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(400)
        await tap('.addgrp', 1.0, 700); await pg.fill('#askIn', 'Living room'); await pg.evaluate("document.activeElement.blur()")
        await pg.evaluate("document.querySelector('#swatches .sw[data-c=\"#3ccf6e\"]').click()"); await pg.wait_for_timeout(300); await shot(1.8)
        await tap('#confirmYes', 0.7, 900)
        await pg.evaluate("document.querySelector('.grp').scrollIntoView({block:'start'});scrollBy(0,-90)"); await pg.wait_for_timeout(500); await shot(0.8)
        for ip in ('114', '131'):
            x, y = await center(D(ip) + ' .grip')
            await pg.evaluate(RING, [x, y]); await shot(0.8)
            await pg.mouse.move(x, y); await pg.mouse.down()
            tx, ty = await pg.evaluate("()=>{const z=document.querySelector('.grp[data-id] .zone, .grp .zone');const r=z.getBoundingClientRect();return [r.x+60,r.bottom-12]}")
            for k in range(1, 7):
                xx, yy = x + (tx - x) * k / 6 * .2, y + (ty - y) * k / 6
                await pg.mouse.move(xx, yy, steps=3); await pg.evaluate(RING, [xx, yy]); await pg.wait_for_timeout(90); await shot(0.16)
            await pg.mouse.up(); await pg.evaluate(HIDE); await pg.wait_for_timeout(700); await shot(0.9)
        await shot(0.6)

        start('swipe'); await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(300)
        await swipe(1); await swipe(1); await pg.evaluate("swGo(1)"); await pg.wait_for_timeout(2300)
        if not await pg.evaluate("document.getElementById('thermoView').hidden"): await pg.evaluate("swGo(1)"); await pg.wait_for_timeout(2300)

        start('sched'); await pg.wait_for_timeout(400)
        await top(D('114'), -170); await tap(D('114') + ' .sch', 1.2, 2600); await shot(3.0)
        await pg.evaluate("document.getElementById('schedView').scrollBy(0,330)"); await pg.wait_for_timeout(400); await shot(2.4)
        await pg.evaluate("closeSchedView()"); await pg.wait_for_timeout(700)

        start('new'); await pg.evaluate(FAKE)
        await menu("[onclick=\"openSheet('findnew')\"]"); await pg.wait_for_timeout(1600); await shot(1.2)
        await pg.evaluate("[...document.querySelectorAll('#fnList .adn-net')].find(b=>/tasmota-/.test(b.innerText)).id='tas'")
        await tap('#tas', 1.0, 800)
        await pg.click('#adnPass'); await pg.keyboard.type('secret-wifi-pass', delay=15); await pg.click('#adnName'); await pg.keyboard.type('Bedroom lamp', delay=20)
        await pg.evaluate("document.activeElement.blur()"); await pg.wait_for_timeout(300); await shot(1.4)
        await sheet_to("document.querySelector('#adn .b-on')", -300); await tap('#adn .b-on', 0.8, 3200); await shot(1.4)
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(700)

        start('hue'); await menu("button[onclick*=\"openSheet('hue')\"]"); await shot(0.8)
        await tap('#hueBox button.b-on', 0.8, 300)
        await pg.wait_for_function("!document.querySelector('#hueBox').innerText.includes('Searching')", timeout=40000); await pg.wait_for_timeout(400); await shot(1.4)
        await tap('#hueBox button.b-on', 0.8, 1800); await shot(1.2)
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(1800)
        await pg.evaluate("document.querySelector('.hue-dev').scrollIntoView({block:'start'});scrollBy(0,-90)"); await pg.wait_for_timeout(700); await shot(2.0)

        start('ikea'); await menu("button[onclick*=\"openSheet('ikea')\"]"); await shot(0.8)
        await tap('#ikeaBox button.b-on', 0.8, 300)
        await pg.wait_for_function("!document.querySelector('#ikeaBox').innerText.includes('Searching')", timeout=40000); await pg.wait_for_timeout(400); await shot(1.2)
        await tap('#ikeaBox button.b-on', 0.8, 1200); await shot(1.0)
        await pg.wait_for_function("document.querySelector('#ikeaBox').innerText.includes('Paired')", timeout=30000); await pg.wait_for_timeout(1500)
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(1800)
        await pg.evaluate("document.querySelector('.ikea-dev').scrollIntoView({block:'start'});scrollBy(0,-90)"); await pg.wait_for_timeout(700); await shot(2.2)

        start('help'); await menu("[onclick=\"openSheet('tips')\"]", 1.2); await shot(1.8)
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(500)
        w = await ctx.new_page(); await w.goto('file://' + R + '/site/index.html', wait_until='domcontentloaded'); await w.wait_for_timeout(2500)   # the website: its videos
        await w.add_style_tag(content='#aiOut,#apkJoke,#askBub,#askPeek,#stLine,#fxBtn,#fxTip,#santa,#qrFloat,#dlbar,#pgZoom,#srchBtn,#fmenu,#snowFx{display:none!important}')
        for _ in range(3): await w.evaluate("document.documentElement.style.scrollBehavior='auto';scrollTo(0,document.getElementById('videos').getBoundingClientRect().top+scrollY-90)"); await w.wait_for_timeout(700)
        n[0] += 1; f = f'{OUT}/{n[0]:03d}.jpg'; await w.screenshot(path=f, type='jpeg', quality=92); MAN['help'].append([f, 1.6]); await w.close()
        start('poster'); await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(500); await shot(1)
        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1)
        print('errors', errs); await br.close()

asyncio.run(main())
