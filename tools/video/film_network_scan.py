import asyncio, json, os
from playwright.async_api import async_playwright

W, H = 412, 641
OUT = '/home/claude/film/shots_net'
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
                                  "sessionStorage.setItem('x','1')}}catch(e){}")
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


        async def sheet_scroll(dy):
            await pg.evaluate("(dy)=>{let e=document.getElementById('sheetBody');while(e&&!(e.scrollHeight>e.clientHeight+5&&/(auto|scroll)/.test(getComputedStyle(e).overflowY)))e=e.parentElement;(e||document.scrollingElement).scrollBy(0,dy)}", dy)
            await pg.wait_for_timeout(450)

        async def sheet_to(js_el, off=-60):
            await pg.evaluate("([j,o])=>{const el=eval(j);let e=document.getElementById('sheetBody');while(e&&!(e.scrollHeight>e.clientHeight+5&&/(auto|scroll)/.test(getComputedStyle(e).overflowY)))e=e.parentElement;el.scrollIntoView({block:'start'});if(e)e.scrollBy(0,o)}", [js_el, off])
            await pg.wait_for_timeout(450)

        start('menu')
        await shot(1.0)
        await tap('.burger', wait=800, js='toggleMenu()')
        await pg.evaluate("document.getElementById('mNet').scrollIntoView({block:'center'})")
        await pg.wait_for_timeout(300)
        await shot(0.8)
        await tap('#mNet', wait=900)
        await shot(1.6)

        start('scan')
        await tap('#netGo', wait=700)
        await shot(0.7)
        await pg.wait_for_timeout(1000)
        await shot(0.7)
        await pg.wait_for_function("!netBusy", timeout=30000)
        await pg.wait_for_timeout(500)
        await shot(1.8)

        start('list')
        await sheet_to("document.querySelector('#netOut .net-row')", -70)
        await shot(1.6)
        await sheet_to("[...document.querySelectorAll('#netOut .net-row')].find(r=>/Hue Bridge/.test(r.innerText))", -20)
        await shot(1.6)
        await sheet_to("[...document.querySelectorAll('#netOut .net-row')].find(r=>/Printer/.test(r.innerText))", -20)
        await shot(1.6)
        await sheet_to("[...document.querySelectorAll('#netOut .net-row')].find(r=>/Kitchen/.test(r.innerText))", -20)
        await shot(1.6)

        start('add')
        await sheet_to("[...document.querySelectorAll('#netOut .net-row')].find(r=>/Plus1PM/.test(r.innerText))", -120)
        await shot(1.2)
        await pg.evaluate("[...document.querySelectorAll('#netOut .net-row')].find(r=>/Plus1PM/.test(r.innerText)).querySelector('button').id='addBtn'")
        await tap('#addBtn', wait=2500)
        await sheet_to("[...document.querySelectorAll('#netOut .net-row')].find(r=>/Plus1PM/.test(r.innerText))", -120)
        await shot(2.0)

        start('fold')
        await sheet_to("document.querySelector('#netOut .net-fold') || [...document.querySelectorAll('#netOut .net-row')].pop()", -260)
        await shot(1.2)
        if await pg.evaluate("!!document.querySelector('#netOut .net-fold summary')"):
            await tap('#netOut .net-fold summary', wait=500)
            await sheet_to("document.querySelector('#netOut .net-fold')", -260)
            await shot(1.6)
        await sheet_to("document.querySelector('#netOut .net-fold') || [...document.querySelectorAll('#netOut .net-row')].pop()", -120)
        await pg.evaluate(RING, await center('#netOut .net-row .net-ip'))  if False else None
        await shot(1.2)

        start('range')
        await sheet_to("document.getElementById('netRange')", -80)
        await pg.evaluate(RING, await center('#netRange'))
        await shot(0.9)
        await pg.evaluate("document.getElementById('tapRing').style.display='none'")
        await pg.select_option('#netRange', '192.168.178.x')
        await pg.wait_for_timeout(300)
        await shot(1.0)
        await pg.select_option('#netRange', 'custom')
        await pg.wait_for_timeout(300)
        await shot(0.8)
        await pg.fill('#netCustom', '10.10.100.140-170')
        await pg.evaluate("document.activeElement.blur()")
        await pg.wait_for_timeout(200)
        await shot(1.0)
        await tap('#netGo', wait=600)
        await shot(0.6)
        await pg.wait_for_function("!netBusy", timeout=30000)
        await pg.wait_for_timeout(500)
        await sheet_to("document.getElementById('netRange')", -80)
        await shot(2.2)

        start('copy')
        await sheet_to("document.querySelector('#netOut .hint')", -200)
        await shot(1.6)

        json.dump(MAN, open('/home/claude/film/manifest_net.json', 'w'), indent=1)
        print('errors', errs)
        await b.close()

asyncio.run(main())
