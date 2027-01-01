import asyncio, functools, http.server, json, os, threading
from playwright.async_api import async_playwright
# Films the live demo for the 25 s ad (render_ad.py): the scan with nothing saved, one lamp card off / on, the list with all brands, a schedule.
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); BASE = '/home/claude/film_ad'; O = BASE + '/shots/'; W, H = 412, 760
js = open(R + '/demo/demo-bridge.js', encoding='utf-8').read(); page = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read().replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1)
js = js.replace('Desk lamp', 'Floor lamp'); SCAN = ['114', '115', '120', '131', '150', '151']; few = js
for a, b in (('const ips = Object.keys(devices);', "const FILM = " + json.dumps(SCAN) + ".map(x => SUBNET + x), ips = Object.keys(devices).filter(x => FILM.includes(x));"), ('Object.keys(shellies).filter(ip => inRange(range, ip)).map(ip => {', 'Object.keys(shellies).filter(ip => FILM.includes(ip) && inRange(range, ip)).map(ip => {')): assert few.count(a) == 1; few = few.replace(a, b)
for d, s in (('few', few), ('all', js)):
    os.makedirs(f'{BASE}/site/{d}', exist_ok=True); open(f'{BASE}/site/{d}/demo-bridge.js', 'w', encoding='utf-8').write(s); open(f'{BASE}/site/{d}/index.html', 'w', encoding='utf-8').write(page)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1', 8771), functools.partial(Q, directory=BASE + '/site')).serve_forever, daemon=True).start()
CSS = """document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.dm-btn,.dm-pan,.dmApk,#demoQrBtn,#modeTag,#mTip,#logFab,#detFab,#detOpts,#dmTop,.dm-top,.dm-share,#clk,#firstCard{display:none!important}';document.head.appendChild(s)});
localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');localStorage.setItem('tas_demo_thm','1');localStorage.setItem('tas_clock','0');localStorage.setItem('tas_first','{"off":1}');localStorage.setItem('tas_demo_first','1');"""
NONE = """if(!localStorage.getItem('ff')){localStorage.setItem('ff','1');['th1','tth','xmas','obk','sc','hue','wiz','tapo','govee','ikea','sc2','lsc','lsc2','snf','ewe','sonoff','cam','cams','lamp','mot','rules'].forEach(k=>localStorage.setItem('tas_demo_'+k,'1'));localStorage.setItem('tas_devs','[]');}"""
async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--lang=en-GB'], env={**os.environ, 'LANG': 'en_GB.UTF-8', 'LANGUAGE': 'en_GB'}); box = {}
        async def new(d, init):
            c = await br.new_context(viewport={'width': W, 'height': H}, device_scale_factor=2.6, is_mobile=True, has_touch=True, locale='en-GB'); await c.add_init_script(init); g = await c.new_page()
            await g.goto(f'http://127.0.0.1:8771/{d}/'); await g.wait_for_timeout(3500); await g.evaluate("[...document.querySelectorAll('button')].filter(b=>/^\\s*(Info|Share this demo)/.test(b.innerText)).forEach(b=>b.style.setProperty('display','none','important'))"); return g
        shot = lambda g, n, **k: g.screenshot(path=O + n + '.png', **k)
        B = "s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.x,r.y,r.width,r.height]}"
        g = await new('few', CSS + NONE); await g.evaluate("if(document.body.className.indexOf('h-dn')<0&&window.toggleDetails)0"); await shot(g, 'scan0'); box['scan'] = await g.evaluate(B, '#scanBtn')
        await g.evaluate("document.querySelector('#scanBtn').click()"); await g.wait_for_timeout(900); await shot(g, 'scan1'); await g.wait_for_function("loadDevs().length>=6", timeout=20000); await g.wait_for_timeout(2500)
        await g.evaluate("document.getElementById('detFab').click()"); await g.wait_for_timeout(3000); await g.evaluate('scrollTo(0,0)'); await g.wait_for_timeout(2500); await shot(g, 'found', full_page=True)
        D = '.dev[data-ip="10.10.100.131"]'; await g.evaluate("s=>document.querySelector(s).scrollIntoView({block:'center'})", D); await g.wait_for_timeout(400)
        for n in ('a', 'b'):
            on = await g.evaluate("isOn(loadDevs().find(d=>d.ip==='10.10.100.131'))"); b = box['card'] = await g.evaluate(B, D); box['pow'] = await g.evaluate(B, D + ' .dpow')
            await shot(g, 'card_on' if on else 'card_off', clip={'x': b[0], 'y': b[1], 'width': b[2], 'height': b[3]}); await g.evaluate("s=>document.querySelector(s).click()", D + ' .dpow'); await g.wait_for_timeout(2500)
        g = await new('all', CSS); await g.evaluate("if(!document.querySelector('.h-dn')) document.getElementById('detFab').click()"); await g.wait_for_timeout(3500); await g.evaluate('scrollTo(0,0)'); await g.wait_for_timeout(1500); await shot(g, 'all', full_page=True)
        await g.evaluate("showSchedFor ? document.querySelector('.dev[data-ip=\"10.10.100.114\"] .sch').click() : 0"); await g.wait_for_timeout(2800); await shot(g, 'sched')
        g = await new('all', CSS + "localStorage.setItem('tas_scenes',JSON.stringify([['a','Evening','sunset','#f0a630'],['b','Movie','movie','#a78bfa'],['c','Party','party','#f472b6']].map((x,i)=>({id:'ad-'+x[0],name:x[1],icon:x[2],icolor:x[3],pos:i,acts:{'hue:1':'on','hue:2':'on','ikea:ik-1':'on'},lv:{},others:false,timers:''}))));['sc','sc2'].forEach(k=>localStorage.setItem('tas_demo_'+k,'1'));")
        await g.evaluate('openScenes()'); await g.wait_for_timeout(1500)
        for k in 'abc':
            b = await g.evaluate(B, f'#ssGrid .sctile[data-id="ad-{k}"]'); await shot(g, 'sc_' + k, clip={'x': b[0], 'y': b[1], 'width': b[2], 'height': b[3]})
        json.dump(box, open(BASE + '/box.json', 'w')); print(box); await br.close()
asyncio.run(main())
