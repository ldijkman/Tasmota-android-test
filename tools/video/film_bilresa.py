import asyncio, base64, json, os
from playwright.async_api import async_playwright

# Films the live demo for "IKEA BILRESA button switches Tasmota" (script: tools/video/script_bilresa.md).
# Serve a folder with demo/index.html (app + demo-bridge.js injected) on port 8766.
# Film-only copy of demo-bridge.js: an Innr bulb on the Hue Bridge, and stand-ins for the Android-only
# Tasmota.ikeaStream / Tasmota.ikeaListen (hub event stream), so "Via this app" and Listen show in the browser.
W, H = 412, 641
BASE = '/home/claude/film_bilresa'
OUT = BASE + '/shots'
os.makedirs(OUT, exist_ok=True)
MAN = {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
HIDE = "['tapRing'].forEach(i=>{const e=document.getElementById(i);if(e)e.style.display='none'})"
K = lambda i: f'.ikea-dev[data-ikea="{i}"]'
ROW = lambda b, p: f'#ikeaBtnBox .ib-row[data-b="{b}"][data-p="{p}"]'
PX = lambda s: f'#ikeaPxBox details[data-s="{s}"]'
PLAF = '.dev[data-ip="10.10.100.114"]'


def ev(bid, pat):
    e = {'type': 'remotePressEvent', 'source': 'hub', 'data': {'id': bid, 'clickPattern': pat}}
    return base64.b64encode(json.dumps(e).encode()).decode()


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

        async def into(sel, block='center'):
            await pg.evaluate("([s,b])=>document.querySelector(s).scrollIntoView({block:b})", [sel, block]); await pg.wait_for_timeout(450)

        async def tap(sel, weight=0.6, wait=700, js=None):
            await pg.evaluate(RING, await center(sel)); await shot(weight)
            await pg.evaluate(HIDE)
            if js: await pg.evaluate(js)
            else: await pg.evaluate("s=>document.querySelector(s).click()", sel)
            await pg.wait_for_timeout(wait)

        async def card_top(sel, off=-70):
            await pg.evaluate("([s,o])=>{const e=document.querySelector(s);e.scrollIntoView({block:'start'});scrollBy(0,o)}", [sel, off]); await pg.wait_for_timeout(600)

        # ---- 3 the button card
        start('card')
        await card_top(K('ik-8_1'), -150)
        await shot(1.4)
        await pg.evaluate(RING, await center(K('ik-8_1') + ' .bat')); await shot(1.0); await pg.evaluate(HIDE)
        await tap(K('ik-8_1') + ' .ib-sch', 1.0, wait=1400)
        await shot(1.2)

        # ---- 4 on the hub (button type: shortcut buttons, then press once / twice / hold)
        start('hub')
        await tap("#ikeaBtnBox button.b-on", 0.8, wait=3200)
        await shot(0.9)
        await pg.evaluate("document.getElementById('toast')?.classList.remove('show')"); await pg.wait_for_timeout(400)
        r1 = ROW('ik-8_1', 'singlePress')
        await into(r1, 'start')
        await tap(r1 + ' input[value="ik-1"]', 0.7, wait=300)
        await tap(r1 + ' input[value="ik-2"]', 0.5, wait=300)
        await shot(0.8)
        r2 = ROW('ik-8_1', 'doublePress')
        await into(r2, 'start')
        await tap(r2 + ' input[value="0"]', 0.6, wait=300)
        await pg.evaluate("s=>{document.querySelector(s+' input[value=\"ik-1\"]').click();document.querySelector(s+' input[value=\"ik-2\"]').click()}", r2)
        await pg.wait_for_timeout(300); await shot(0.8)
        r3 = ROW('ik-8_1', 'longPress')
        await into(r3, 'start')
        await tap(r3 + ' input[value="c"]', 0.6, wait=400)
        await pg.evaluate("s=>{document.querySelector(s+' input[value=\"ik-1\"]').click()}", r3)
        await tap(r3 + ' input[name^="ibc-"][value="8"] + .ib-sw', 0.6, wait=300, js=f"document.querySelector('{r3} input[name^=\"ibc-\"][value=\"8\"]').click()")
        await pg.evaluate("s=>{const r=document.querySelector(s+' .ib-bri');r.value=60;r.dispatchEvent(new Event('input'))}", r3); await pg.wait_for_timeout(200)
        await shot(1.6)
        await into("#ikeaBtnBox button.b-on")
        await tap("#ikeaBtnBox button.b-on", 0.6, wait=2500)
        await shot(1.2)

        # ---- 5 via this app
        start('px')
        await pg.evaluate("document.getElementById('toast')?.classList.remove('show')"); await pg.wait_for_timeout(400)
        s1 = PX('ik-8_1|singlePress')
        await into('#ikeaPxBox', 'start'); await shot(1.2)
        await into(s1)
        await tap(s1 + ' summary', 0.8, wait=500, js=f"document.querySelector('{s1}').open=true")
        await into(s1 + ' input[value="10.10.100.114"]')
        await tap(s1 + ' input[value="10.10.100.114"]', 0.9, wait=400)
        await into(s1, 'start'); await shot(2.0)
        await pg.evaluate(RING, await center(s1 + ' input[type=radio][value="t"]')); await shot(1.2); await pg.evaluate(HIDE)

        # ---- 6 both buttons
        start('both')
        sb = PX('both')
        await pg.evaluate("s=>document.querySelector(s).open=false", s1)
        await into(sb, 'start'); await pg.evaluate("scrollBy(0,0)")
        await tap(sb + ' summary', 0.8, wait=500, js=f"document.querySelector('{sb}').open=true")
        await into(sb + ' input[value="hue:1"]')
        await tap(sb + ' input[value="hue:1"]', 0.8, wait=300)
        await tap(sb + ' input[value="10.10.100.120"]', 0.5, wait=300)
        await tap(sb + ' input[type=radio][value="0"]', 0.6, wait=300)
        await into(sb, 'start'); await shot(2.2)

        # ---- 7 it works: fake hub presses (as the real event stream sends them)
        start('works')
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(700)
        await pg.evaluate("renderDevs()"); await pg.wait_for_timeout(500)
        await card_top(PLAF, -60)
        await shot(1.2)
        for i in range(4):
            await pg.evaluate("b=>window.__ikeaEv(b)", ev('ik-8_1', 'singlePress')); await pg.wait_for_timeout(1300)
            await card_top(PLAF, -60); await shot(1.0)

        # ---- 9 listen to the hub
        start('listen')
        await pg.evaluate("scrollTo(0,0)")
        await tap('.burger', wait=800, js='toggleMenu()')
        await tap("button[onclick*=\"openSheet('ikea')\"]", wait=1500)
        await into("#ikeaBox button[onclick*='ikealisten']")
        await tap("#ikeaBox button[onclick*='ikealisten']", wait=1200)
        await tap("#ikeaLsBox button.b-tog", 0.8, wait=900)
        await shot(1.2)
        await pg.wait_for_timeout(3500)
        await shot(2.0)
        await pg.evaluate("document.querySelectorAll('#ikeaLsBox pre')[2].scrollIntoView({block:'center'})"); await pg.wait_for_timeout(400)
        await shot(1.8)
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(700)

        # ---- 10 Innr bulb on the Hue Bridge
        start('innr')
        await pg.evaluate("renderDevs()"); await pg.wait_for_timeout(600)
        sel = '.hue-dev[data-hue="5"]'
        if not await pg.query_selector(sel): sel = '.dev[data-hue="5"]'
        await card_top(sel, -200)
        await shot(1.4)
        await pg.evaluate(RING, await center(sel + ' b')); await shot(1.2); await pg.evaluate(HIDE)

        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1)
        print('errors', errs)
        await b.close()

asyncio.run(main())
