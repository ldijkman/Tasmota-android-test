import asyncio, functools, http.server, json, os, sys, threading
from playwright.async_api import async_playwright
# Films the app for "Let the router do it" (render_router.py): not at home, Tailscale off -> on, one lamp off -> on. Uses the film copy of film_ad.py ('few').
B = '/home/claude/film_router'; O = B + '/shots/'; W, H = 412, 800
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1', 8772), functools.partial(Q, directory='/home/claude/film_ad/site')).serve_forever, daemon=True).start()
INIT = """document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.dm-btn,.dm-pan,.dmApk,#demoQrBtn,#modeTag,#mTip,#logFab,#detFab,#detOpts,#dmTop,.dm-top,.dm-share,#clk,#firstCard,#swDots,#upCard,#todayCard{display:none!important}';document.head.appendChild(s);
 const T=window.Tasmota,g=T.get.bind(T);window.__ts=false;T.wifiInfo=()=>JSON.stringify({status:'off'});T.tailscaleInfo=()=>JSON.stringify({installed:true,on:window.__ts,ip:window.__ts?'100.64.0.7':''});T.tailscale=w=>{setTimeout(()=>window.__ts=w,500)};
 T.get=function(u,id){if(window.__ts||!window.__away)return g.apply(null,arguments);return g(String(u).replace(/10\\.10\\.100\\.\\d+/,'10.10.100.99'),id)};});
['tips_seen','demo_thm','demo_first'].forEach(k=>localStorage.setItem('tas_'+k,'1'));localStorage.setItem('tas_theme','dark');localStorage.setItem('tas_clock','0');localStorage.setItem('tas_first','{"off":1}');
if(!localStorage.getItem('ff')){localStorage.setItem('ff','1');['th1','tth','xmas','obk','sc','hue','wiz','tapo','govee','ikea','sc2','lsc','lsc2','snf','ewe','sonoff','cam','cams','lamp','mot','rules'].forEach(k=>localStorage.setItem('tas_demo_'+k,'1'));localStorage.setItem('tas_devs','[]');}"""

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--lang=en-GB'], env={**os.environ, 'LANG': 'en_GB.UTF-8', 'LANGUAGE': 'en_GB'}); box = {}
        c = await br.new_context(viewport={'width': W, 'height': H}, device_scale_factor=2.4, is_mobile=True, has_touch=True, locale='en-GB'); await c.add_init_script(INIT); g = await c.new_page(); g.on('pageerror', lambda e: print('ERR', e))
        await g.goto('http://127.0.0.1:8772/few/'); await g.wait_for_timeout(3500); await g.evaluate("[...document.querySelectorAll('button')].filter(b=>/^\\s*(Info|Share this demo)/.test(b.innerText)).forEach(b=>b.style.setProperty('display','none','important'))")
        await g.evaluate("document.querySelector('#scanBtn').click()"); await g.wait_for_function("loadDevs().length>=6", timeout=20000); await g.wait_for_timeout(3000)
        D = '.dev[data-ip="10.10.100.131"]'
        if await g.evaluate("isOn(loadDevs().find(d=>d.ip==='10.10.100.131'))"): await g.evaluate("s=>document.querySelector(s).click()", D + ' .dpow'); await g.wait_for_timeout(2500)
        async def top(): await g.evaluate("document.getElementById('scanTop')&&(document.getElementById('scanTop').style.display='none');[...document.querySelectorAll('main>.card')].filter(x=>/coming up/i.test(x.innerText)).forEach(x=>x.style.display='none');document.querySelector('.dev').parentNode.prepend(document.querySelector('%s'));['114'].forEach(x=>{const e=document.querySelector('.dev[data-ip=\"10.10.100.'+x+'\"]');if(e)e.style.display='none'});scrollTo(0,0)" % D)
        async def shot(n):
            await top(); await g.wait_for_timeout(250); await g.screenshot(path=O + n + '.png')
            for k, s in (('ts', '#tsTgl'), ('pow', D + ' .dpow')): box[k] = await g.evaluate("s=>{const q=document.querySelector(s);if(!q)return null;const r=q.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", s)
        await g.evaluate("window.__away=true;showTs();showWifi();refreshAllDevs()"); await g.wait_for_timeout(9000); await shot('away')
        await g.evaluate("tsToggle()"); await g.wait_for_timeout(200); await shot('wait')
        await g.wait_for_timeout(1500); await g.evaluate("refreshAllDevs()"); await g.wait_for_timeout(5000); await shot('on')
        await g.evaluate("s=>document.querySelector(s).click()", D + ' .dpow'); await g.wait_for_timeout(2000); await shot('lamp')
        json.dump(box, open(B + '/box.json', 'w')); print(box); await br.close()
asyncio.run(main())
