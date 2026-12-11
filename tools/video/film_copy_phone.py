import asyncio, json, os
from playwright.async_api import async_playwright

W, H = 412, 641
OUT = '/home/claude/film/shots_cp'
os.makedirs(OUT, exist_ok=True)
MAN = {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
# phone A shares (fake Java ShareServer), phone B finds it (fake answers on :8801)
FAKE_A = """(()=>{let T=0;window.Tasmota.shareStart=(j,c,n,s)=>{window.__J=j;window.__C=c;T=Date.now()+s*1000;return 'ok'};
window.Tasmota.shareStop=()=>{T=0};window.Tasmota.shareLeft=()=>Math.max(0,Math.round((T-Date.now())/1000));
window.Tasmota.appInfo=()=>JSON.stringify({version:'28.11',maker:'samsung',model:'SM-G991B'});})()"""
FAKE_B = """([J,C])=>{window.Tasmota.wifiInfo=()=>JSON.stringify({ip:'10.10.100.20',ssid:'Demo-WiFi'});
const og=window.Tasmota.get.bind(window.Tasmota);window.Tasmota.get=(url,id)=>{if(url.includes(':8801/')){const ok=url.startsWith('http://10.10.100.77:8801');
setTimeout(()=>{if(!ok)return __tasCb(id,false,btoa('timeout'));if(url.includes('/hello'))__tasCb(id,true,btoa(JSON.stringify({app:'scancontrol-share',name:'samsung SM-G991B',left:96})));
else if(url.includes('code='+C))__tasCb(id,true,btoa(unescape(encodeURIComponent(J))));else __tasCb(id,false,btoa('401'));},350);return;}return og(url,id);};}"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        errs = []
        async def phone():
            ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True)
            await ctx.add_init_script("try{if(!sessionStorage.getItem('x')){localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');"
                                      "sessionStorage.setItem('x','1')}}catch(e){}")
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8765/demo/'); await pg.wait_for_timeout(3000)
            await pg.evaluate("try{closeSheet()}catch(e){}")
            return pg
        A = await phone(); await A.evaluate(FAKE_A)
        B = await phone()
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

        async def sheet_to(pg, js_el, off=-60):
            await pg.evaluate("([j,o])=>{const el=eval(j);let e=document.getElementById('sheetBody');while(e&&!(e.scrollHeight>e.clientHeight+5&&/(auto|scroll)/.test(getComputedStyle(e).overflowY)))e=e.parentElement;el.scrollIntoView({block:'start'});if(e)e.scrollBy(0,o)}", [js_el, off])
            await pg.wait_for_timeout(450)

        async def menu_item(pg, onclick, iid):
            await tap(pg, '.burger', wait=800, js='toggleMenu()')
            await pg.evaluate("([o,i])=>{document.querySelector('[onclick=\"'+o+'\"]').id=i}", [onclick, iid])
            await pg.evaluate("i=>document.getElementById(i).scrollIntoView({block:'center'})", iid)
            await pg.wait_for_timeout(300); await shot(pg, 0.9)
            await tap(pg, '#' + iid, wait=600)

        start('share')
        await shot(A, 0.8)
        await menu_item(A, "openSheet('share')", 'mShare')
        await shot(A, 1.6)

        start('code')
        await A.evaluate("[...document.querySelectorAll('#sheetBody button')].find(b=>/Share on this Wi-Fi/.test(b.innerText)).id='swBtn'")
        await sheet_to(A, "document.getElementById('swBtn')", -260)
        await tap(A, '#swBtn', wait=1300)
        await sheet_to(A, "document.getElementById('swBox')", -120)
        await shot(A, 2.6)

        J = await A.evaluate("window.__J"); C = await A.evaluate("window.__C")
        await B.evaluate(FAKE_B, [J, C])
        start('find')
        await shot(B, 0.8)
        await menu_item(B, "openSheet('copyfrom')", 'mCopy')
        await shot(B, 0.8)
        await B.wait_for_timeout(5500)
        await shot(B, 2.0)

        start('type')
        await tap(B, '#cfList .adn-net', wait=600)
        await B.click('#cfIn'); await B.keyboard.type(C, delay=180)
        await B.evaluate("document.activeElement.blur()"); await B.wait_for_timeout(300)
        await sheet_to(B, "document.getElementById('cfCode')", -120)
        await shot(B, 1.6)
        await tap(B, '#cfCode .b-on', wait=1200)

        start('import')
        await shot(B, 2.2)
        await B.evaluate("[...document.querySelectorAll('#sheetBody .b-on')].find(b=>/Merge/.test(b.innerText)).id='mergeBtn'")
        await sheet_to(B, "document.getElementById('mergeBtn')", -300)
        await tap(B, '#mergeBtn', wait=1500)
        await B.evaluate("try{closeSheet()}catch(e){}"); await B.wait_for_timeout(800)
        await shot(B, 1.8)

        json.dump(MAN, open('/home/claude/film/manifest_cp.json', 'w'), indent=1)
        print('errors', errs, 'code', C)
        await b.close()

asyncio.run(main())
