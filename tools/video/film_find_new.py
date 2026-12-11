import asyncio, json, os
from playwright.async_api import async_playwright

W, H = 412, 641
OUT = '/home/claude/film/shots_fn'
os.makedirs(OUT, exist_ok=True)
MAN = {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
# the demo has no Wi-Fi radio: fake nearby hotspots and a device that accepts the Wi-Fi
FAKE = """window.APP_FAKE=1;
window.Tasmota.wifiScan = id => setTimeout(() => __tasCb(id, true, btoa(JSON.stringify({nets:[
 {ssid:'tasmota-5C1A2B-6699',level:-48,g24:true},{ssid:'ShellyPlus1PM-B8D61A',level:-62,g24:true},
 {ssid:'OpenBK7231N_3F2A1C',level:-66,g24:true},{ssid:'WLED-AP',level:-78,g24:true},
 {ssid:'Demo-WiFi',level:-40,g24:true},{ssid:'Neighbours',level:-82,g24:true}]}))), 900);
window.Tasmota.setupShelly = window.Tasmota.setupShelly || ((a,b,c,id)=>{});
window.Tasmota.setupDevice = (ap, ssid, pass, id) => setTimeout(() => __tasCb(id, true, btoa('sent')), 2500);"""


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
        await pg.evaluate(FAKE)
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

        async def sheet_to(js_el, off=-60):
            await pg.evaluate("([j,o])=>{const el=eval(j);let e=document.getElementById('sheetBody');while(e&&!(e.scrollHeight>e.clientHeight+5&&/(auto|scroll)/.test(getComputedStyle(e).overflowY)))e=e.parentElement;el.scrollIntoView({block:'start'});if(e)e.scrollBy(0,o)}", [js_el, off])
            await pg.wait_for_timeout(450)

        start('menu')
        await shot(1.0)
        await tap('.burger', wait=800, js='toggleMenu()')
        await pg.evaluate("document.querySelector(\"[onclick=\\\"openSheet('findnew')\\\"]\").id='mFind'")
        await pg.evaluate("document.getElementById('mFind').scrollIntoView({block:'center'})")
        await pg.wait_for_timeout(300); await shot(0.9)
        await tap('#mFind', wait=500)

        start('scan')
        await shot(1.2)
        await pg.wait_for_timeout(1200)
        await shot(2.4)

        start('other')
        await pg.evaluate("[...document.querySelectorAll('#fnList .adn-net')].find(b=>/OpenBK/.test(b.innerText)).id='obk'")
        await tap('#obk', wait=500)
        await sheet_to("document.getElementById('fnHow')", -200)
        await shot(2.2)
        await pg.evaluate("[...document.querySelectorAll('#fnList .adn-net')].find(b=>/WLED/.test(b.innerText)).id='wled'")
        await sheet_to("document.getElementById('fnList')", -40)
        await tap('#wled', wait=500)
        await sheet_to("document.getElementById('fnHow')", -200)
        await shot(2.0)

        start('pick')
        await sheet_to("document.getElementById('fnList')", -40)
        await pg.evaluate("[...document.querySelectorAll('#fnList .adn-net')].find(b=>/tasmota-/.test(b.innerText)).id='tas'")
        await tap('#tas', wait=700)
        await shot(1.6)
        await pg.click('#adnPass'); await pg.keyboard.type('secret-wifi-pass', delay=25)
        await pg.click('#adnName'); await pg.keyboard.type('Garden lights', delay=40)
        await pg.evaluate("document.activeElement.blur()"); await pg.wait_for_timeout(300)
        await shot(1.8)

        start('connect')
        await sheet_to("document.querySelector('#adn .b-on')", -300)
        await tap('#adn .b-on', wait=600)
        await shot(1.2)
        await pg.wait_for_timeout(2600)
        await shot(1.6)

        json.dump(MAN, open('/home/claude/film/manifest_fn.json', 'w'), indent=1)
        print('errors', errs)
        await b.close()

asyncio.run(main())
