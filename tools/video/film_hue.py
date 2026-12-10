import asyncio, json, os
from playwright.async_api import async_playwright

W, H = 412, 641
OUT = '/home/claude/film/shots'
os.makedirs(OUT, exist_ok=True)
MAN = {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True)
        await ctx.add_init_script("try{if(!sessionStorage.getItem('x')){localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');"
                                  "localStorage.setItem('tas_demo_hue','1');localStorage.removeItem('tas_hue');sessionStorage.setItem('x','1')}}catch(e){}")
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8765/demo/')
        await pg.wait_for_timeout(3000)
        scene = [None]
        n = [0]

        def start(name):
            print('scene', name, flush=True)
            scene[0] = name
            MAN[name] = []

        async def shot(weight=1.0):
            n[0] += 1
            f = f'{OUT}/{n[0]:03d}.jpg'
            await pg.screenshot(path=f, type='jpeg', quality=92)
            MAN[scene[0]].append([f, weight])

        async def center(sel):
            return await pg.evaluate("s=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)

        async def tap(sel, weight=0.6, wait=700, js=None):
            xy = await center(sel)
            await pg.evaluate(RING, xy)
            await shot(weight)
            await pg.evaluate("document.getElementById('tapRing').style.display='none'")
            if js:
                await pg.evaluate(js)
            else:
                await pg.evaluate("s=>document.querySelector(s).click()", sel)
            await pg.wait_for_timeout(wait)

        async def scroll_to(sel, block='start', off=0):
            await pg.evaluate("([s,b,o])=>{const e=document.querySelector(s);e.scrollIntoView({block:b});if(o)(e.closest('#sheetBody')||window).scrollBy(0,o)}", [sel, block, off])
            await pg.wait_for_timeout(450)

        async def slide(sel, vals, weight=0.18):
            for v in vals:
                await pg.evaluate("([s,v])=>{const e=document.querySelector(s);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", [sel, v])
                xy = await pg.evaluate("s=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();const f=(e.value-e.min)/(e.max-e.min);return [r.x+10+f*(r.width-20),r.y+r.height/2]}", sel)
                await pg.evaluate(RING, xy)
                await pg.wait_for_timeout(120)
                await shot(weight)
            await pg.evaluate("s=>document.querySelector(s).dispatchEvent(new Event('change',{bubbles:true}))", sel)
            await pg.evaluate("document.getElementById('tapRing').style.display='none'")
            await pg.wait_for_timeout(300)

        # ---- scene: open the menu, Philips Hue
        start('menu')
        await shot(1.2)
        await tap('.burger', wait=800, js='toggleMenu()')
        await shot(1.0)
        await tap("button[onclick*=\"openSheet('hue')\"]", wait=900)
        await shot(2.2)

        # ---- scene: find + pair
        start('pair')
        await tap("#hueBox button.b-on", wait=300)
        await shot(1.2)
        await pg.wait_for_function("!document.querySelector('#hueBox').innerText.includes('Searching')", timeout=40000)
        await pg.wait_for_timeout(400)
        await shot(2.2)
        await tap("#hueBox button.b-on", wait=1800)
        await shot(1.6)

        # ---- scene: add lamps
        start('add')
        await scroll_to("#hueBox button[onclick='hueSearch()']", 'center')
        await shot(1.2)
        await tap("#hueBox button[onclick='hueSearch()']", wait=1200)
        await shot(1.2)
        await pg.wait_for_timeout(4000)
        await shot(0.8)
        await pg.wait_for_function("document.querySelector('#hueBox').innerText.includes('Found')", timeout=60000)
        await pg.wait_for_timeout(500)
        await pg.evaluate("(()=>{const a=document.querySelectorAll('#hueBox .hue-l');a[a.length-1].scrollIntoView({block:'start'});document.getElementById('sheetBody').scrollBy(0,-20)})()")
        await pg.wait_for_timeout(450)
        await shot(1.8)
        await scroll_to("#hueSer", 'center')
        await pg.evaluate(RING, await center('#hueSer'))
        await shot(0.6)
        await pg.evaluate("document.getElementById('tapRing').style.display='none'")
        await pg.fill('#hueSer', '1A2B3C')
        await pg.evaluate("document.activeElement.blur()")
        await shot(0.9)
        await pg.evaluate(RING, await center("#hueBox button[onclick='hueSearch(true)']"))
        await shot(1.0)
        await pg.evaluate("document.getElementById('tapRing').style.display='none'")
        await pg.fill('#hueSer', '')

        # ---- scene: Hue cards
        start('cards')
        await pg.evaluate("closeSheet()")
        await pg.wait_for_timeout(900)
        await pg.evaluate("const e=document.querySelector('.hue-dev[data-hue=\"1\"]');e.scrollIntoView({block:'start'});scrollBy(0,-70)")
        await pg.wait_for_timeout(600)
        await shot(1.6)
        await tap('.hue-dev[data-hue="2"] .dpow', wait=700)
        await shot(1.0)
        await tap('.hue-dev[data-hue="1"] .dpow', wait=700)
        await shot(0.8)
        await tap('.hue-dev[data-hue="1"] .dpow', wait=700)
        await shot(0.6)
        await slide('.hue-dev[data-hue="1"] .brow input', [65, 55, 45, 35, 28, 35, 50, 65, 80, 90])
        await shot(1.0)

        # ---- scene: light screen
        start('light')
        await tap('.hue-dev[data-hue="1"] .brow button', wait=900)
        await shot(1.2)
        await tap('#sheetBody .csw button:nth-child(4)', wait=600)
        await shot(0.8)
        await tap('#sheetBody .csw button:nth-child(5)', wait=600)
        await shot(0.8)
        await slide('#ltHue', [280, 250, 200, 150, 100, 60, 30, 15])
        await shot(0.6)
        await tap('#sheetBody .pre button:nth-child(3)', wait=600)
        await shot(1.0)
        await slide('#ltCt', [400, 340, 280, 230, 200, 260, 330])
        await shot(1.2)

        # ---- scene: schedules
        start('sched')
        await pg.evaluate("closeSheet()")
        await pg.wait_for_timeout(900)
        await shot(0.6)
        await tap('.hue-dev[data-hue="1"] .sch', wait=1100)
        await shot(2.4)
        await pg.evaluate("document.getElementById('schedView').scrollBy(0,330)")
        await pg.wait_for_timeout(500)
        await shot(1.6)
        await pg.evaluate("closeSchedView()")
        await pg.wait_for_timeout(900)

        # ---- scene: edit + auto-off
        start('edit')
        await pg.evaluate("const e=document.querySelector('.hue-dev[data-hue=\"1\"]');e.scrollIntoView({block:'start'});scrollBy(0,-70)")
        await pg.wait_for_timeout(500)
        await tap('.hue-dev[data-hue="1"] .ed', wait=1000)
        await shot(1.6)
        await pg.evaluate("[...document.querySelectorAll('#editViewBody label, #editViewBody .t')].find(e=>/Auto-off/.test(e.innerText)).scrollIntoView({block:'center'})")
        await pg.wait_for_timeout(500)
        await shot(1.0)
        sel = await pg.evaluate("(()=>{const s=[...document.querySelectorAll('#editViewBody select')].find(x=>[...x.options].some(o=>/30 min/.test(o.text)));if(!s)return null;s.id=s.id||'aoSel';return '#'+s.id})()")
        print('autooff select', sel)
        if sel:
            await pg.evaluate(RING, await center(sel))
            await shot(0.6)
            await pg.evaluate("document.getElementById('tapRing').style.display='none'")
            await pg.evaluate("s=>{const e=document.querySelector(s);const o=[...e.options].find(o=>/30 min/.test(o.text));e.value=o.value;e.dispatchEvent(new Event('change',{bubbles:true}))}", sel)
            await pg.wait_for_timeout(400)
        await shot(1.4)

        # ---- scene: link two cards
        start('link')
        await scroll_to('.lk-box', 'center')
        await shot(1.4)
        await tap('.lk-box .lk-row:nth-last-of-type(1) input', wait=500)
        await shot(1.2)
        save = await pg.evaluate("!!document.querySelector('#editView .save, #editSave, button.ev-save')")
        await pg.evaluate("closeEditView()")
        await pg.wait_for_timeout(1000)
        await pg.evaluate("const e=document.querySelector('.hue-dev[data-hue=\"1\"]');e.scrollIntoView({block:'start'});scrollBy(0,-70)")
        await pg.wait_for_timeout(500)
        await shot(1.4)
        await tap('.hue-dev[data-hue="1"] .dpow', wait=900)
        await shot(1.4)
        await tap('.hue-dev[data-hue="1"] .dpow', wait=900)
        await shot(1.4)

        # ---- scene: Bridge data
        start('data')
        await pg.evaluate("openSheet('hue')")
        await pg.wait_for_timeout(900)
        await scroll_to("#hueBox button[onclick=\"openSheet('huedata')\"]", 'center')
        await tap("#hueBox button[onclick=\"openSheet('huedata')\"]", wait=1500)
        await shot(1.8)
        await pg.evaluate("(()=>{let e=document.getElementById('sheetBody');while(e&&!(e.scrollHeight>e.clientHeight+5&&/(auto|scroll)/.test(getComputedStyle(e).overflowY)))e=e.parentElement;(e||document.scrollingElement).scrollBy(0,420)})()")
        await pg.wait_for_timeout(500)
        await shot(1.4)
        await pg.evaluate("(()=>{let e=document.getElementById('sheetBody');while(e&&!(e.scrollHeight>e.clientHeight+5&&/(auto|scroll)/.test(getComputedStyle(e).overflowY)))e=e.parentElement;(e||document.scrollingElement).scrollBy(0,420)})()")
        await pg.wait_for_timeout(500)
        await shot(1.4)

        # ---- scene: caution (the red box itself)
        start('caution')
        await pg.evaluate("openSheet('hue')")
        await pg.wait_for_timeout(900)
        await shot(1.0)

        json.dump(MAN, open('/home/claude/film/manifest.json', 'w'), indent=1)
        print('errors', errs, 'save', save)
        await b.close()

asyncio.run(main())
