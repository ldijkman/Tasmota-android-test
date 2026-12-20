import asyncio, functools, http.server, json, os, threading
from playwright.async_api import async_playwright

# Films the app part of "Camera Stream" (script: tools/video/script_camerastream.md):
# Cameras screen, Add a camera by its address (old phone http://10.10.100.118:8080/stream), the card in a
# Garden group, the live view, the tile. 10.10.100.118:8080 answers with the old phone's real night picture
# (/home/claude/film_phone/phone.jpg, cut from Lubèrth's screenshot of 20 Dec 2026).
R = '/home/claude/tasmota-android-test'
BASE = '/home/claude/film_phone'
WWW, OUT = BASE + '/www', BASE + '/shots'
W, H = 412, 641
MAN = {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
HIDE = "['tapRing'].forEach(i=>{const e=document.getElementById(i);if(e)e.style.display='none'})"


def build_www():
    os.makedirs(WWW + '/demo', exist_ok=True)
    app = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read()
    open(WWW + '/demo/index.html', 'w', encoding='utf-8').write(app.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1))
    open(WWW + '/demo/demo-bridge.js', 'w', encoding='utf-8').write(open(R + '/demo/demo-bridge.js', encoding='utf-8').read())
    if not os.path.exists(WWW + '/img'): os.symlink(R + '/site/img', WWW + '/img')
    import shutil; shutil.copy(R + '/plafond-led-app/app/src/main/assets/thermostat-script.js', WWW + '/demo/')


async def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT): os.remove(f'{OUT}/{f}')
    CAM = open(BASE + '/phone.jpg', 'rb').read()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True, timezone_id='Europe/Berlin')
        await ctx.route('http://10.10.100.118:8080/**', lambda route: asyncio.ensure_future(route.fulfill(status=200, content_type='image/jpeg', body=CAM)))
        await ctx.add_init_script("try{if(!sessionStorage.getItem('x')){localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');"
                                  "localStorage.setItem('tas_details','0');localStorage.removeItem('tas_cams');sessionStorage.setItem('x','1')}}catch(e){}")
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8768/demo/')
        await pg.wait_for_function("!document.documentElement.classList.contains('ld')", timeout=20000)
        await pg.wait_for_timeout(1500)
        await pg.evaluate("const st=document.createElement('style');st.textContent='.dm-btn,.dm-pan,#demoQrBtn{display:none!important}';document.head.appendChild(st)")
        await pg.evaluate("window.camFind=function(){}")      # no network search in this film: we type the address
        scene = [None]; n = [0]

        def start(name):
            print('scene', name, flush=True); scene[0] = name; MAN[name] = []

        async def shot(weight=1.0, poster=False):
            n[0] += 1; f = f'{OUT}/{n[0]:03d}.jpg'
            await pg.screenshot(path=f, type='jpeg', quality=92); MAN[scene[0]].append([f, weight])
            if poster: MAN['poster'] = f

        async def center(sel):
            return await pg.evaluate("s=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)

        async def ring(xy, weight=0.8):
            await pg.evaluate(RING, xy); await shot(weight); await pg.evaluate(HIDE)

        # ---- add by address
        start('add')
        await shot(0.5)
        await ring(await center('.burger'), 0.7)
        await pg.evaluate('toggleMenu()'); await pg.wait_for_timeout(700)
        await pg.evaluate("document.getElementById('mCam').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        await ring(await center('#mCam'), 0.9)
        await pg.evaluate('camOpen()'); await pg.wait_for_timeout(900)
        await pg.evaluate("document.querySelector('#camView .cam-add').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        await ring(await center('#camView .cam-add summary'), 1.0)
        await pg.evaluate("document.querySelector('#camView .cam-add').open=true"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelector('#camView .cam-add').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        await pg.fill('#camN', 'Old phone'); await pg.wait_for_timeout(150)
        await shot(0.8)
        await pg.fill('#camU', 'http://10.10.100.118:8080/stream'); await pg.wait_for_timeout(150)
        await ring(await center('#camView .cam-add button'), 1.1)
        await pg.evaluate("camAdd()"); await pg.wait_for_timeout(1500)
        await pg.evaluate("document.getElementById('camView').scrollTop=0"); await pg.wait_for_timeout(300)
        await shot(1.6, poster=True)          # live on the Cameras screen

        # ---- card in a Garden group, live, tile
        start('cards')
        await pg.evaluate('camClose()'); await pg.wait_for_timeout(400)
        await pg.evaluate("""(()=>{const g=JSON.parse(localStorage.getItem('tas_groups')||'[]');
            if(!g.find(x=>x.id==='garden'))g.unshift({id:'garden',name:'Garden',color:'#f0a630'});localStorage.setItem('tas_groups',JSON.stringify(g));
            const c=JSON.parse(localStorage.getItem('tas_cams')||'[]');c.forEach(x=>x.g='garden');localStorage.setItem('tas_cams',JSON.stringify(c));})()""")
        await pg.evaluate("renderDevs()"); await pg.wait_for_timeout(1500)
        await pg.evaluate("window.scrollTo(0,0)"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelector('#scanList .cam-dev').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(700)
        await shot(1.6)                       # the card in Garden
        await ring(await center('#scanList .cam-dev .cam-pv'), 0.9)
        await pg.evaluate("document.querySelector('#scanList .cam-dev .cam-pv').click()"); await pg.wait_for_timeout(1200)
        await shot(1.6)                       # live, one camera
        await pg.evaluate('camClose()'); await pg.wait_for_timeout(300)
        await pg.evaluate('openTiles()'); await pg.wait_for_timeout(900)
        await pg.evaluate("document.querySelector('.cam-tile').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(600)
        await shot(1.6)                       # the camera tile
        print('errors', errs)
        await b.close()
    json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1)


if __name__ == '__main__':
    build_www()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8768), functools.partial(http.server.SimpleHTTPRequestHandler, directory=WWW))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    asyncio.run(main())
    srv.shutdown()
