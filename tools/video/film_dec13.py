import asyncio, json, os
from playwright.async_api import async_playwright

# Films the live demo for "New 13 December": swipe between screens, IKEA timers on the hub,
# IKEA auto-off (exact, on the lamp screen), IKEA sensor battery + updated time.
# Serve a folder with demo/index.html (app + demo-bridge.js injected) on port 8766.
W, H = 412, 641
BASE = '/home/claude/film_dec13'
OUT = BASE + '/shots'
os.makedirs(OUT, exist_ok=True)
MAN = {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
# a hand-drawn swipe arrow (amber dot + trail) from x0 to x1 at height y
ARROW = """(([x0,x1,y])=>{let a=document.getElementById('swArrow');if(!a){a=document.createElement('div');a.id='swArrow';document.body.appendChild(a)}
const l=Math.min(x0,x1),w=Math.abs(x1-x0);a.style.cssText=`position:fixed;left:${l}px;top:${y-6}px;width:${w}px;height:12px;border-radius:6px;z-index:99999;pointer-events:none;
background:linear-gradient(${x1<x0?'270deg':'90deg'},rgba(255,179,0,.05),rgba(255,179,0,.85));box-shadow:0 0 14px rgba(255,179,0,.6)`;
let d=document.getElementById('swDot');if(!d){d=document.createElement('div');d.id='swDot';document.body.appendChild(d)}
d.style.cssText=`position:fixed;left:${x1-24}px;top:${y-24}px;width:48px;height:48px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.3);z-index:99999;pointer-events:none`})"""
HIDE = "['tapRing','swArrow','swDot'].forEach(i=>{const e=document.getElementById(i);if(e)e.style.display='none'})"
K = lambda i: f'.ikea-dev[data-ikea="{i}"]'


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True)
        await ctx.add_init_script("try{if(!sessionStorage.getItem('x')){localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');"
                                  "localStorage.setItem('tas_details','0');sessionStorage.setItem('x','1')}}catch(e){}")
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8766/demo/')
        await pg.wait_for_timeout(2500)
        await pg.evaluate("IKEA.ip||ikeaUse('10.10.100.60')"); await pg.wait_for_timeout(5000)
        await pg.evaluate("renderDevs()"); await pg.wait_for_timeout(800)
        scene = [None]; n = [0]

        def start(name):
            print('scene', name, flush=True); scene[0] = name; MAN[name] = []

        async def shot(weight=1.0):
            n[0] += 1; f = f'{OUT}/{n[0]:03d}.jpg'
            await pg.screenshot(path=f, type='jpeg', quality=92); MAN[scene[0]].append([f, weight])

        async def center(sel):
            return await pg.evaluate("s=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)

        async def tap(sel, weight=0.6, wait=700, js=None):
            await pg.evaluate(RING, await center(sel)); await shot(weight)
            await pg.evaluate(HIDE)
            if js: await pg.evaluate(js)
            else: await pg.evaluate("s=>document.querySelector(s).click()", sel)
            await pg.wait_for_timeout(wait)

        async def swipe(direction, weight=0.7):
            x0, x1 = (330, 90) if direction > 0 else (90, 330)
            await pg.evaluate(ARROW, [x0, x1, 330]); await shot(weight)
            await pg.evaluate(HIDE)
            await pg.evaluate(f"swGo({direction})"); await pg.wait_for_timeout(450)
            await shot(1.1)

        async def card_top(i, off=-70):
            await pg.evaluate("([s,o])=>{const e=document.querySelector(s);e.scrollIntoView({block:'start'});scrollBy(0,o)}", [K(i), off]); await pg.wait_for_timeout(600)

        # ---- swipe between the screens
        start('swipe')
        await shot(1.2)
        for _ in range(3): await swipe(1)
        for _ in range(3): await swipe(-1, 0.5)

        # ---- timers on the hub
        start('timers')
        await tap('.burger', wait=800, js='toggleMenu()')
        await tap("button[onclick*=\"openSheet('ikea')\"]", wait=1500)
        await pg.evaluate("document.querySelector(\"#ikeaBox button[onclick*='ikeatimers']\").scrollIntoView({block:'center'})"); await pg.wait_for_timeout(500)
        await tap("#ikeaBox button[onclick*='ikeatimers']", wait=2000)
        await shot(3.0)
        await pg.evaluate("document.getElementById('sheetBody').scrollBy(0,260)"); await pg.wait_for_timeout(400)
        await shot(1.4)
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(700)

        # ---- auto-off on the lamp screen
        start('autooff')
        await pg.evaluate("if(ikeaIsOn('ik-1')) ikeaToggle('ik-1')"); await pg.wait_for_timeout(1200)
        await pg.evaluate("renderDevs()"); await pg.wait_for_timeout(600)
        await card_top('ik-1')
        await tap(K('ik-1') + ' .brow button', wait=1000)
        await pg.evaluate("document.getElementById('ltAo').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(500)
        await pg.evaluate(RING, await center('#ltAo')); await shot(1.0); await pg.evaluate(HIDE)
        await pg.select_option('#ltAo', '1'); await pg.wait_for_timeout(400)
        await shot(2.6)
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(600)
        await card_top('ik-1')
        await tap(K('ik-1') + ' .dpow', wait=2500)
        await shot(1.6)
        await pg.wait_for_timeout(3000); await shot(1.0)

        # ---- same list as Tasmota and Shelly
        start('list')
        await tap(K('ik-1') + ' .ed', wait=1000)
        await pg.evaluate("document.getElementById('edPulse').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(500)
        await shot(1.0)
        await pg.select_option('#edPulse', 'custom'); await pg.fill('#edPulseMin', '25'); await pg.wait_for_timeout(300)
        await pg.evaluate(RING, await center('#edPulseMin')); await shot(2.2); await pg.evaluate(HIDE)
        await pg.evaluate("closeEditView()"); await pg.wait_for_timeout(600)

        # ---- sensor: battery + updated
        start('sensor')
        await card_top('ik-5', -160)
        el = await pg.query_selector(K('ik-5'))
        await shot(2.4)
        await pg.evaluate(RING, await center(K('ik-5') + ' .ikea-seen')); await shot(1.6); await pg.evaluate(HIDE)
        await pg.evaluate("openShowOpts()"); await pg.wait_for_timeout(700)
        await pg.evaluate("document.querySelector('.showopts input[data-k=\"bat\"]').closest('label').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(400)
        await pg.evaluate(RING, await center('.showopts input[data-k="bat"]')); await shot(2.0); await pg.evaluate(HIDE)

        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1)
        print('errors', errs)
        await b.close()

asyncio.run(main())
