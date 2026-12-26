import asyncio, functools, http.server, json, os, threading
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw

# Films the LSC / Tuya how-to: masked screenshots of the real LSC app (BASE/real/*.png, 1080x1680) + the live demo with
# no LSC device saved and stand-ins for the Tuya login (tuyaStart, tuyaCheck, tuyaCams, lscAdd). Serves itself on 8767.
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 412, 641
BASE = '/home/claude/film_lsc'; OUT = BASE + '/shots'
os.makedirs(OUT, exist_ok=True); os.makedirs(BASE + '/site/demo', exist_ok=True)
open(BASE + '/site/demo/demo-bridge.js', 'w', encoding='utf-8').write(open(R + '/demo/demo-bridge.js', encoding='utf-8').read())
page = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read()
open(BASE + '/site/demo/index.html', 'w', encoding='utf-8').write(page.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1))


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


http.server.ThreadingHTTPServer.allow_reuse_address = True
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1', 8767), functools.partial(Q, directory=BASE + '/site')).serve_forever, daemon=True).start()

INIT = """try{if(!localStorage.getItem('ff')){localStorage.setItem('ff','1');
['lsc','lsc2'].forEach(k=>localStorage.setItem('tas_demo_'+k,'1'));localStorage.setItem('tas_lsc','[]');
localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');localStorage.setItem('tas_demo_thm','1');localStorage.setItem('tas_clock','0');localStorage.setItem('tas_first','{"off":1}');}
document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');
s.textContent='.dm-btn,.dm-pan,.dmApk,#demoQrBtn,#modeTag,#mTip,#logFab,#detOpts,#dmReset,.dm-reset,#dmTop,.dm-top,.dm-share{display:none!important}';document.head.appendChild(s)})}catch(e){}"""
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
HIDE = "(()=>{const e=document.getElementById('tapRing');if(e)e.style.display='none'})()"
FAKE = """(()=>{const T=window.Tasmota,ok=(id,o,ms)=>setTimeout(()=>__tasCb(id,true,btoa(JSON.stringify(o))),ms);let inn=false;
T.tuyaReady=()=>inn;T.tuyaStart=(c,id)=>ok(id,{qr:'https://ldijkman.github.io/Tasmota-android-test/'},900);
T.tuyaCheck=id=>{ok(id,{ok:!!window.FILM_OK},150);if(window.FILM_OK)inn=true};T.tuyaOut=id=>ok(id,{},100);
T.tuyaCams=id=>ok(id,{devs:[{id:'demoxmastree0000lsc1',n:'LSC Power Plug',cat:'cz',on:true},{id:'demospotlight000lsc3',n:'LSC smart GU10',cat:'dj',on:true}]},900);
const C={demoxmastree0000lsc1:{ip:'10.10.100.92',v:'3.5',cat:'cz',mod:'LSC Power Plug',n:'LSC Power Plug',dps:{'1':false,'9':0},codes:{'1':{c:'switch_1',s:0},'9':{c:'countdown_1',s:0},'42':{c:'cycle_time',s:0}}},
demospotlight000lsc3:{ip:'10.10.100.94',v:'3.5',cat:'dj',mod:'LSC smart GU10',n:'LSC smart GU10',dps:{'20':false,'21':'colour','22':1000,'23':300,'24':'007803e803e8','26':0},
codes:{'20':{c:'switch_led',s:0},'21':{c:'work_mode',s:0},'22':{c:'bright_value_v2',s:0},'23':{c:'temp_value_v2',s:0},'24':{c:'colour_data_v2',s:0},'26':{c:'countdown_1',s:0},'31':{c:'sleep_mode',s:0},'32':{c:'wakeup_mode',s:0}}}};
T.lscAdd=(m,pre,id)=>{T.lsc(m,C[m].ip,'',JSON.stringify(C[m].dps),false,'','film');ok(id,C[m],3500)};})()"""
MAN = {}; REAL = BASE + '/real/'


async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(args=['--lang=en-GB'], env={**os.environ, 'LANG': 'en_GB.UTF-8', 'LANGUAGE': 'en_GB'})
        ctx = await br.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True, locale='en-GB', timezone_id='Europe/Amsterdam')
        await ctx.add_init_script(INIT)
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8767/demo/'); await pg.wait_for_timeout(3000)
        await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/^\\s*(Info|Share this demo)/.test(b.innerText)).forEach(b=>b.style.setProperty('display','none','important'))")
        await pg.evaluate(FAKE)
        scene = [None]; n = [0]

        def start(name): print('scene', name, flush=True); scene[0] = name; MAN[name] = []

        def name(): n[0] += 1; return f'{OUT}/{n[0]:03d}.jpg'

        async def shot(weight=1.0):
            f = name(); await pg.screenshot(path=f, type='jpeg', quality=92); MAN[scene[0]].append([f, weight])

        def real(img, xy=None, weight=1.0, box=None):   # a real screenshot, with a tap ring or a box around a row
            im = Image.open(REAL + img + '.png').convert('RGB')
            if xy or box:
                o = Image.new('RGBA', im.size); d = ImageDraw.Draw(o)
                if xy: x, y = xy; d.ellipse([x - 74, y - 74, x + 74, y + 74], fill=(255, 179, 0, 70), outline=(255, 179, 0, 255), width=10)
                if box: d.rounded_rectangle(box, 40, outline=(255, 179, 0, 255), width=10)
                im = Image.alpha_composite(im.convert('RGBA'), o).convert('RGB')
            f = name(); im.save(f, quality=93); MAN[scene[0]].append([f, weight])

        async def center(sel): return await pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)

        async def ring(sel, weight=1.0): await pg.evaluate(RING, await center(sel)); await shot(weight); await pg.evaluate(HIDE)

        async def tap(sel, weight=0.6, wait=700, js=None):
            await ring(sel, weight)
            await pg.evaluate(js) if js else await pg.evaluate("s=>document.querySelector(s).click()", sel)
            await pg.wait_for_timeout(wait)

        async def sheet_to(js_el, off=-60):
            await pg.evaluate("([j,o])=>{const el=eval(j);let e=el.parentElement;while(e&&!(e.scrollHeight>e.clientHeight+5&&/(auto|scroll)/.test(getComputedStyle(e).overflowY)))e=e.parentElement;el.scrollIntoView({block:'start'});(e||window).scrollBy(0,o)}", [js_el, off])
            await pg.wait_for_timeout(450)

        start('lscapp'); real('home', None, 2.2); real('home', (996, 67), 1.0); real('plus', None, .5); real('plus', None, 1.4, (478, 162, 1040, 290)); real('home', None, 1.6, (40, 1030, 530, 1432))
        start('code'); real('home', None, 1.2); real('home', (972, 1610), 1.6); real('profile', None, .5); real('profile', (996, 67), 1.2)
        real('settings', None, .4); real('settings', None, 1.4, (52, 375, 1028, 545)); real('account', None, .6); real('account', None, 1.4, (52, 1495, 1028, 1680)); real('account', (846, 1588), 2)

        start('paste'); await shot(1.0); await tap('.burger', .8, 800, 'toggleMenu()')
        await pg.evaluate("document.getElementById('mLsc').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(400)
        await tap('#mLsc', 1.2, 1000); await shot(.8)
        await sheet_to("document.getElementById('tuCodeP')", -330); await ring('#tuCodeP', .9)
        await pg.fill('#tuCodeP', 'AbCd1234Ef'); await pg.evaluate("document.activeElement.blur()"); await pg.wait_for_timeout(300); await shot(.9)
        await pg.evaluate("[...document.querySelectorAll('#lscBox button')].find(b=>/Show QR/.test(b.innerText)).id='filmQr'"); await pg.evaluate("document.querySelector('#sheetBox .modal-card').scrollTop=9999"); await pg.wait_for_timeout(300); await tap('#filmQr', 1.0, 2000)

        start('scan'); await sheet_to("document.querySelector('.tu-qr')", -110); await shot(2)
        real('home', (996, 67), 1.0); real('plus', None, 1.4, (478, 560, 1040, 690)); await shot(1.6)
        await pg.evaluate("document.querySelector('.tu-qr').nextElementSibling.style.cssText+=';outline:3px solid #ffb300;outline-offset:2px;border-radius:6px;font-size:16px;color:#fff'"); await shot(3)
        real('account', None, 2, (40, 690, 1040, 850))

        start('add'); await pg.evaluate("window.FILM_OK=1"); await pg.wait_for_function("(tuyaDevs||[]).length===2", timeout=20000); await pg.wait_for_timeout(3500)
        await sheet_to("[...document.querySelectorAll('#lscBox h4')].find(h=>/Add a plug/.test(h.innerText))", -200); await shot(2)
        await tap('#lscBox button[data-id="demospotlight000lsc3"]', 1.2, 900); await sheet_to("document.querySelector('#lscBox .tu-msg')", -120); await shot(2.4)
        await pg.wait_for_function("lscMsg[0]==='✅'", timeout=20000); await pg.wait_for_timeout(500); await sheet_to("document.querySelector('#lscBox [role=status]')", -120); await shot(1.4)
        await pg.evaluate("lscAdd('demoxmastree0000lsc1')"); await pg.wait_for_function("lscMsg[0]==='✅'&&lscList().length===2", timeout=20000)
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(1500)

        start('use'); L = '.lsc-dev[data-lsc="demospotlight000lsc3"]'; P = '.lsc-dev[data-lsc="demoxmastree0000lsc1"]'
        async def cards(): await pg.evaluate("document.querySelector('.lsc-dev').scrollIntoView({block:'start'});scrollBy(0,-150)"); await pg.wait_for_timeout(500)
        await cards(); await shot(1.8); await tap(L + ' .dpow', .8, 1800); await cards(); await shot(1); await tap(L + ' .dpow', .7, 1800); await cards(); await shot(1)
        await tap(L + ' .dpow', .2, 1800); await pg.evaluate("lscOpen('demospotlight000lsc3')"); await pg.wait_for_timeout(900); await pg.evaluate("document.querySelector('#sheetBox .modal-card').scrollTop=0"); await pg.wait_for_timeout(300); await shot(1)
        await pg.evaluate("lscDo('demospotlight000lsc3',{bri:40});document.getElementById('ltDim').value=40"); await pg.wait_for_timeout(700); await shot(1)
        await pg.evaluate("lscPreset('demospotlight000lsc3',80,370)"); await pg.wait_for_timeout(900); await shot(1)
        HUE = lambda h: f"(()=>{{const e=document.getElementById('ltHue');e.value={h};e.dispatchEvent(new Event('input'));e.dispatchEvent(new Event('change'))}})()"
        await pg.evaluate(HUE(300)); await pg.wait_for_timeout(900); await shot(1); await pg.evaluate(HUE(20)); await pg.wait_for_timeout(900); await shot(1)
        await pg.evaluate(HUE(130)); await pg.wait_for_timeout(900)
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(1200); await cards(); await shot(2)

        start('sched'); await tap(P + ' .sch', 1.4, 2600); await shot(1)
        await pg.evaluate("closeSchedView()"); await pg.wait_for_timeout(4000)   # the screen goes back to the device before it: wait, or its times show up here
        await pg.evaluate("""()=>{const a=lscList();a.find(x=>x.cat==='cz').t={1:{E:1,M:0,T:'18:30',D:'1111111',A:1,B:0},2:{E:1,M:0,T:'23:00',D:'1111111',A:0,B:0}};
          a.find(x=>x.cat==='dj').t={1:{E:1,M:0,T:'07:00',D:'0111110',A:1,B:0},2:{E:1,M:0,T:'23:15',D:'1111111',A:0,B:0}};a.forEach(x=>{x.dc='';x.dw=0});lscSave(a);['demoxmastree0000lsc1','demospotlight000lsc3'].forEach(m=>{delete devSched['lsc:'+m]});lscSchedTick()}""")
        await pg.evaluate("openSchedView('lsc:demoxmastree0000lsc1')"); await pg.wait_for_timeout(2600); await shot(2)
        await pg.evaluate("document.getElementById('schedView').scrollBy(0,330)"); await pg.wait_for_timeout(500); await shot(1.5)
        await pg.evaluate("closeSchedView()"); await pg.wait_for_timeout(1500); await cards(); await shot(2)
        await pg.evaluate("lscEdit('demospotlight000lsc3')"); await pg.wait_for_timeout(1200); await sheet_to("document.getElementById('lscFd')", -260); await ring('#lscFd', 3); await shot(1.5)
        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1); print('errors', errs, 'shots', n[0]); await br.close()

asyncio.run(main())
