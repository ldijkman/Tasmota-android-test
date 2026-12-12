import asyncio, json, os
from playwright.async_api import async_playwright
# Films the 12 Dec 2026 changes in the live demo (serve /home/claude/film/www on :8765 first)
W, H = 412, 641
OUT = '/home/claude/film/shots_td'
os.makedirs(OUT, exist_ok=True)
MAN = {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
# a drawn mouse arrow (screenshots don't show the real cursor)
ARROW = """(([x,y])=>{let a=document.getElementById('fakeArrow');if(!a){a=document.createElement('div');a.id='fakeArrow';
a.innerHTML='<svg width="26" height="38" viewBox="0 0 26 38"><path d="M2 2v30l8-8 5 12 5-2-5-12h11z" fill="#fff" stroke="#000" stroke-width="2" stroke-linejoin="round"/></svg>';
a.style.cssText='position:fixed;z-index:100000;pointer-events:none';document.body.appendChild(a)}a.style.left=x+'px';a.style.top=y+'px';a.style.display='block'})"""
ROUTER = """(()=>{const R={upnp:true,router:'10.10.100.1',name:'FRITZ!Box 7590',model:'AVM FRITZ!Box 7590',ext:'84.12.34.56',maps:[
 {ext:'8080',proto:'TCP',ip:'10.10.100.114',port:'80',desc:'test',on:true},{ext:'51413',proto:'UDP',ip:'10.10.100.77',port:'51413',desc:'Transmission',on:true}]};
 window.Tasmota.routerCheck=id=>setTimeout(()=>__tasCb(id,true,btoa(JSON.stringify(R))),900);})()"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        errs = []
        async def page(touch):
            kw = dict(is_mobile=True, has_touch=True) if touch else {}
            ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, **kw)
            await ctx.add_init_script("try{if(!sessionStorage.getItem('x')){localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');"
                                      "sessionStorage.setItem('x','1')}}catch(e){}")
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8765/demo/'); await pg.wait_for_timeout(4500)
            await pg.evaluate("try{closeSheet()}catch(e){}"); await pg.evaluate("scrollTo(0,0)")
            return pg
        P = await page(True)
        scene = [None]; n = [0]

        def start(name):
            print('scene', name, flush=True); scene[0] = name; MAN[name] = []

        async def shot(pg, weight=1.0):
            n[0] += 1; f = f'{OUT}/{n[0]:03d}.jpg'
            await pg.screenshot(path=f, type='jpeg', quality=92); MAN[scene[0]].append([f, weight])

        async def center(pg, sel):
            return await pg.evaluate("s=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)

        async def tap(pg, sel, weight=0.6, wait=700, js=None):
            await pg.evaluate(RING, await center(pg, sel)); await shot(pg, weight)
            await pg.evaluate("document.getElementById('tapRing').style.display='none'")
            if js: await pg.evaluate(js)
            else: await pg.evaluate("s=>document.querySelector(s).click()", sel)
            await pg.wait_for_timeout(wait)

        async def slide(pg, m, weight=1.0):
            await pg.evaluate("m=>{const s=document.querySelector('.td-sl');s.value=m;s.dispatchEvent(new Event('input'))}", m)
            await pg.wait_for_timeout(250)
            # ring on the ball
            xy = await pg.evaluate("()=>{const s=document.querySelector('.td-sl');const r=s.getBoundingClientRect();const f=s.value/1439;return [r.left+10+(r.width-20)*f,r.top+r.height/2]}")
            await pg.evaluate(RING, xy); await shot(pg, weight)
            await pg.evaluate("document.getElementById('tapRing').style.display='none'")

        # 1. Scan network now under the Wi-Fi card
        start('scan')
        await shot(P, 1.0)
        await P.evaluate(RING, await center(P, '#scanBtn')); await shot(P, 1.4)
        await P.evaluate("document.getElementById('tapRing').style.display='none'")

        # 2. All of today: slider, blue line, red now line, every hour
        start('today')
        await tap(P, '.up-all', wait=1500)
        await shot(P, 1.0)
        for m, w in [(420, 0.8), (720, 0.8), (1050, 0.8), (1170, 1.4)]:
            await slide(P, m, w)

        # 3. tap a bar: its schedules
        start('bar')
        await tap(P, '.td-row', wait=1500)
        await shot(P, 1.6)
        await P.evaluate("try{closeSchedView()}catch(e){}; try{closeToday()}catch(e){}"); await P.wait_for_timeout(600)

        # 4. Experimental › Router check
        start('router')
        await P.evaluate(ROUTER)
        await tap(P, '.burger', wait=800, js='toggleMenu()')
        await P.evaluate("document.getElementById('mExp').scrollIntoView({block:'center'})"); await P.wait_for_timeout(300)
        await tap(P, '#mExp', wait=800)
        await shot(P, 0.8)
        await P.evaluate("[...document.querySelectorAll('#sheetBody button')].find(b=>/Check my router/.test(b.innerText)).id='rcBtn'")
        await tap(P, '#rcBtn', wait=1800)
        await P.evaluate("document.getElementById('expOut').scrollIntoView({block:'start'})"); await P.wait_for_timeout(300)
        await shot(P, 2.4)
        await P.evaluate("try{closeSheet()}catch(e){}")

        # 5. With a mouse: big pencil and help bubbles
        M = await page(False)
        start('mouse')
        async def hover(sel, w):
            xy = await center(M, sel)
            await M.mouse.move(xy[0], xy[1]); await M.wait_for_timeout(250)
            await M.evaluate(ARROW, [xy[0] - 2, xy[1] - 2]); await shot(M, w)
        await M.evaluate("document.querySelector('.dev').scrollIntoView({block:'center'})"); await M.wait_for_timeout(400)
        await hover('.dev .dpow', 1.2)
        await hover('.dev .dfn', 1.0)
        await M.evaluate("document.querySelector('.grp-toggle').scrollIntoView({block:'center'})"); await M.wait_for_timeout(400)
        await hover('.grp-toggle', 1.0)
        await hover('#detFab', 1.3)

        # 6. turn the bubbles off
        start('off')
        await M.evaluate("document.getElementById('fakeArrow').style.display='none'"); await M.mouse.move(5, 5)
        await M.evaluate("document.getElementById('mTip') && (document.getElementById('mTip').hidden=true)")
        await M.evaluate("openSheet('settings')"); await M.wait_for_timeout(700)
        await M.evaluate("document.getElementById('mTipRow').scrollIntoView({block:'center'})"); await M.wait_for_timeout(400)
        xy = await center(M, '#mTipT')
        await M.evaluate(RING, xy); await shot(M, 1.4)
        await M.evaluate("document.getElementById('tapRing').style.display='none'")
        await M.click('#mTipT'); await M.wait_for_timeout(400)
        await shot(M, 1.6)

        json.dump(MAN, open('/home/claude/film/manifest_td.json', 'w'), indent=1)
        print('errors', errs)
        await b.close()

asyncio.run(main())
