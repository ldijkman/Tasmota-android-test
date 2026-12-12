import asyncio, json, os
from playwright.async_api import async_playwright

W, H = 412, 641
BASE = '/home/claude/film_ikea'
OUT = BASE + '/shots'
os.makedirs(OUT, exist_ok=True)
MAN = {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
K = lambda i: f'.ikea-dev[data-ikea="{i}"]'


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True)
        # the demo starts with the IKEA hub NOT paired, so pairing can be filmed
        await ctx.add_init_script("try{if(!sessionStorage.getItem('x')){localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');"
                                  "localStorage.setItem('tas_demo_ikea','1');localStorage.removeItem('tas_ikea');sessionStorage.setItem('x','1')}}catch(e){}")
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/demo/')
        await pg.wait_for_timeout(3000)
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
            await pg.evaluate("document.getElementById('tapRing').style.display='none'")
            if js: await pg.evaluate(js)
            else: await pg.evaluate("s=>document.querySelector(s).click()", sel)
            await pg.wait_for_timeout(wait)

        async def scroll_to(sel, block='start', off=0):
            await pg.evaluate("([s,b,o])=>{const e=document.querySelector(s);e.scrollIntoView({block:b});if(o)(e.closest('#sheetBody')||window).scrollBy(0,o)}", [sel, block, off])
            await pg.wait_for_timeout(450)

        async def slide(sel, vals, weight=0.18):
            for v in vals:
                await pg.evaluate("([s,v])=>{const e=document.querySelector(s);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", [sel, v])
                xy = await pg.evaluate("s=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();const f=(e.value-e.min)/(e.max-e.min);return [r.x+10+f*(r.width-20),r.y+r.height/2]}", sel)
                await pg.evaluate(RING, xy); await pg.wait_for_timeout(120); await shot(weight)
            await pg.evaluate("s=>document.querySelector(s).dispatchEvent(new Event('change',{bubbles:true}))", sel)
            await pg.evaluate("document.getElementById('tapRing').style.display='none'"); await pg.wait_for_timeout(300)

        async def card_top(i):
            await pg.evaluate("s=>{const e=document.querySelector(s);e.scrollIntoView({block:'start'});scrollBy(0,-70)}", K(i)); await pg.wait_for_timeout(600)

        # ---- menu
        start('menu')
        await shot(1.2)
        await tap('.burger', wait=800, js='toggleMenu()')
        await shot(1.0)
        await tap("button[onclick*=\"openSheet('ikea')\"]", wait=900)
        await shot(2.0)

        # ---- find + pair
        start('pair')
        await tap("#ikeaBox button.b-on", wait=300)
        await shot(1.0)
        await pg.wait_for_function("!document.querySelector('#ikeaBox').innerText.includes('Searching')", timeout=40000)
        await pg.wait_for_timeout(400)
        await shot(2.0)
        await tap("#ikeaBox button.b-on", wait=1200)
        await shot(1.6)
        await pg.wait_for_timeout(2600)
        await shot(1.2)
        await pg.wait_for_function("document.querySelector('#ikeaBox').innerText.includes('Paired')", timeout=30000)
        await pg.wait_for_timeout(1500)
        await shot(2.2)

        # ---- cards
        start('cards')
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(1500)
        await card_top('ik-1')
        await shot(1.6)
        await tap(K('ik-3') + ' .dpow', wait=700); await shot(1.0)
        await tap(K('ik-2') + ' .dpow', wait=700); await shot(0.8)
        await slide(K('ik-1') + ' .brow input', [60, 50, 40, 30, 25, 35, 50, 65, 80, 90])
        await shot(1.0)

        # ---- light screen
        start('light')
        await tap(K('ik-1') + ' .brow button', wait=900); await shot(1.2)
        await tap('#sheetBody .csw button:nth-child(4)', wait=600); await shot(0.8)
        await tap('#sheetBody .csw button:nth-child(5)', wait=600); await shot(0.8)
        await slide('#ltHue', [280, 250, 200, 150, 100, 60, 30, 15])
        await shot(0.6)
        await tap('#sheetBody .pre button:nth-child(3)', wait=600); await shot(1.0)
        await slide('#ltCt', [400, 340, 280, 230, 200, 260, 330])
        await shot(1.2)

        # ---- schedules
        start('sched')
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(900)
        await card_top('ik-3')
        await shot(0.8)
        await tap(K('ik-3') + ' .sch', wait=2200); await shot(2.4)
        await pg.evaluate("document.getElementById('schedView').scrollBy(0,330)"); await pg.wait_for_timeout(500)
        await shot(1.6)
        await pg.evaluate("closeSchedView()"); await pg.wait_for_timeout(900)

        # ---- edit + auto-off + link
        start('edit')
        await card_top('ik-1')
        await tap(K('ik-1') + ' .ed', wait=1000); await shot(1.6)
        await scroll_to('#edPulse', 'center')
        await pg.evaluate(RING, await center('#edPulse')); await shot(0.6)
        await pg.evaluate("document.getElementById('tapRing').style.display='none'")
        await pg.evaluate("(()=>{const e=document.getElementById('edPulse');const o=[...e.options].find(o=>/30 min/.test(o.text));e.value=o.value;e.dispatchEvent(new Event('change',{bubbles:true}))})()")
        await pg.wait_for_timeout(400); await shot(1.2)
        await scroll_to('.lk-box', 'center'); await shot(1.2)
        await pg.evaluate("[...document.querySelectorAll('.lk-box label')].find(l=>/Hall ceiling/.test(l.innerText)).id='lkHall'")
        await tap('#lkHall input', wait=600); await shot(1.2)
        await pg.evaluate("document.getElementById('evSave').click()"); await pg.wait_for_timeout(1200)
        await card_top('ik-1'); await shot(1.6)

        # ---- tiles and scenes
        start('tiles')
        await tap('.fnav button[onclick*="openTiles"], button[onclick*="openTiles"]', wait=1200)
        await pg.evaluate("document.querySelector('.tile[data-ip=\"ikea:ik-1\"]').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(500)
        await shot(1.6)
        print('tile before', await pg.evaluate("ikeaDevs['ik-3'].attributes.isOn"))
        await tap('.tile[data-ip="ikea:ik-3"]', wait=1500); await shot(1.4)
        print('tile after', await pg.evaluate("ikeaDevs['ik-3'].attributes.isOn"))
        await pg.evaluate("closeTiles()"); await pg.wait_for_timeout(800)

        # ---- adding devices: sorry
        start('add')
        await pg.evaluate("openSheet('ikea')"); await pg.wait_for_timeout(1200)
        await scroll_to("#ikeaBox button[onclick='ikeaJoin()']", 'center'); await shot(2.6)

        # ---- caution
        start('caution')
        await pg.evaluate("document.querySelector('#ikeaBox .hue-warn').scrollIntoView({block:'start'})"); await pg.wait_for_timeout(600)
        await shot(1.0)

        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1)
        print('errors', errs)
        await b.close()

asyncio.run(main())
