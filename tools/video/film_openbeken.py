import asyncio, json, os
from playwright.async_api import async_playwright

# Films the live demo for the OpenBeken schedules video (app 28.79): the LSC plug card, the Schedules screen,
# Save, a "power cut" (__obkBoot in demo-bridge.js), and the no-time warning.
# The demo is opened from a file:// copy (demo/index.html with demo-bridge.js injected): over http the page
# would send commands to its own server address instead of the fake plug.
W, H = 412, 641
BASE = '/home/claude/film_obk'
OUT = BASE + '/shots'
os.makedirs(OUT, exist_ok=True)
MAN, DATA = {}, {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
HIDE = "(()=>{const e=document.getElementById('tapRing');if(e)e.style.display='none'})()"
CARD = "[...document.querySelectorAll('.dev')].find(x=>x.textContent.includes('LSC plug'))"
SLOT = """(([id,m,s,t])=>{const e=document.getElementById(id+'_m');e.value=String(m);modeChanged(id);document.getElementById(id+'_s').value=s;document.getElementById(id).value=t;drawTimeline(+id.replace(/\\D/g,''))})"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True, timezone_id='Europe/Amsterdam')
        await ctx.add_init_script("try{if(!sessionStorage.getItem('x')){localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');"
                                  "localStorage.setItem('tas_details','1');sessionStorage.setItem('x','1')}}catch(e){}")
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + BASE + '/demo/index.html')
        await pg.wait_for_timeout(7000)
        await pg.add_style_tag(content='.dm-btn,#demoQrBtn,#logFab{display:none!important}')
        scene = [None]; n = [0]

        def start(name):
            print('scene', name, flush=True); scene[0] = name; MAN[name] = []

        async def shot(weight=1.0):
            n[0] += 1; f = f'{OUT}/{n[0]:03d}.jpg'
            await pg.screenshot(path=f, type='jpeg', quality=92); MAN[scene[0]].append([f, weight])

        async def ring(js):   # js returns the element
            xy = await pg.evaluate(f"(()=>{{const e={js};const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}})()")
            await pg.evaluate(RING, xy)

        async def into(js, block='center', dy=0):
            await pg.evaluate(f"(()=>{{const e={js};e.scrollIntoView({{block:'{block}'}});}})()")
            if dy: await pg.evaluate(f"(()=>{{const v=document.getElementById('schedView');(v&&!v.hidden?v:window).scrollBy(0,{dy})}})()")
            await pg.wait_for_timeout(500)

        # ---- the card
        start('card')
        await into(CARD, 'center'); await shot(1.4)
        await ring(CARD + ".querySelector('.meta.fw')"); await shot(1.4); await pg.evaluate(HIDE)
        await ring(CARD + ".querySelector('button.sch')"); await shot(1.0); await pg.evaluate(HIDE)
        await pg.evaluate(CARD + ".querySelector('button.sch').click()"); await pg.wait_for_timeout(3500)

        # ---- make two schedules
        start('make')
        await shot(0.8)
        await pg.evaluate(SLOT, ['on1', 0, '+', '07:00']); await pg.evaluate("document.getElementById('en1').checked=true;schedState(1)")
        await ring("document.getElementById('on1')"); await shot(1.2); await pg.evaluate(HIDE)
        await pg.evaluate(SLOT, ['off1', 0, '+', '08:30'])
        await pg.evaluate("[...'0111110'].forEach((c,i)=>{const e=document.getElementById('d1_'+i);if(e)e.checked=c==='1'});drawTimeline(1)")
        await ring("document.getElementById('off1')"); await shot(1.4); await pg.evaluate(HIDE)
        await into("document.getElementById('sched2')", 'start', -10)
        await pg.evaluate("document.getElementById('en2').checked=true;schedState(2)")
        await pg.evaluate(SLOT, ['on2', 2, '-', '00:15'])
        await ring("document.getElementById('on2_m')"); await shot(1.5); await pg.evaluate(HIDE)
        await pg.evaluate(SLOT, ['off2', 0, '+', '23:00'])
        await pg.evaluate("[...'1111111'].forEach((c,i)=>{const e=document.getElementById('d2_'+i);if(e)e.checked=true});drawTimeline(2)")
        await ring("document.getElementById('off2')"); await shot(1.6); await pg.evaluate(HIDE)
        await into("document.getElementById('sched1')", 'start', -95)
        await pg.screenshot(path=BASE + '/poster_shot.jpg', type='jpeg', quality=92); MAN['poster'] = BASE + '/poster_shot.jpg'   # filled in, no tap ring

        # ---- save: written to autoexec.bat
        start('save')
        await into("document.getElementById('saveSchedBtn')", 'center')
        await ring("document.getElementById('saveSchedBtn')"); await shot(0.9); await pg.evaluate(HIDE)
        await pg.evaluate("saveTimers()"); await pg.wait_for_timeout(6000)
        await into("document.getElementById('saveSchedBtn')", 'center'); await shot(1.0)
        DATA['autoexec'] = await pg.evaluate("__obkDev().files['autoexec.bat']")
        DATA['sun'] = await pg.evaluate("__obkDev().files['sc_sun.bat']")
        MAN['save'].append(['TERM_AUTOEXEC', 3.2])

        # ---- power cut: events gone, autoexec.bat runs again
        start('cut')
        await pg.evaluate("closeSchedView()"); await pg.wait_for_timeout(2500)
        await into(CARD, 'center'); await shot(1.2)
        DATA['before'] = await pg.evaluate("__obkDev().ev.length")
        await pg.evaluate("__obkDev().ev=[]")
        MAN['cut'].append(['TERM_EMPTY', 1.3])
        await pg.evaluate("__obkBoot()")
        DATA['after'] = await pg.evaluate("__obkDev().ev.map(e=>e.id+'  '+e.when+'  '+e.mask+'  '+e.cmd)")
        MAN['cut'].append(['TERM_BACK', 2.4])
        await pg.evaluate("fetchSched('10.10.100.170').then(renderDevs)"); await pg.wait_for_timeout(1500)
        await ring(CARD + ".querySelector('button.sch')"); await shot(1.4); await pg.evaluate(HIDE)

        # ---- time: header with the plug's time and sun times, then the no-time warning
        start('time')
        await pg.evaluate(CARD + ".querySelector('button.sch').click()"); await pg.wait_for_timeout(3500)
        await ring("document.getElementById('svSub')"); await shot(1.6); await pg.evaluate(HIDE)
        await pg.evaluate("""(()=>{const T=window.Tasmota,g=T.get;T.get=function(u,id){if(/10\\.10\\.100\\.170/.test(u)&&/cmnd=Status%207/.test(u))return window.__tasCb(id,true,btoa(JSON.stringify({StatusTIM:{Local:'1970-01-01T00:12:00',Timezone:'+00:00'}})));return g.apply(this,arguments)}})()""")
        await pg.evaluate("syncTime()"); await pg.wait_for_timeout(2000)
        await into("document.getElementById('msg')", 'center'); await shot(2.0)

        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1)
        json.dump(DATA, open(BASE + '/data.json', 'w'), indent=1)
        print('errors', errs)
        await b.close()

asyncio.run(main())
