import asyncio, functools, http.server, json, os, threading
from playwright.async_api import async_playwright

# Films the Rules video (script_rules.md) in a film copy of the live demo; serves itself on 8767.
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 412, 641
BASE = '/home/claude/film_rules'; OUT = BASE + '/shots'
os.makedirs(OUT, exist_ok=True); os.makedirs(BASE + '/site/demo', exist_ok=True)
br = open(R + '/demo/demo-bridge.js', encoding='utf-8').read()
def sub(a, b, n=1):
    global br
    assert br.count(a) >= 1, a; br = br.replace(a, b)
# the LSC plug plays the bathroom fan
sub("'LSC plug'", "'Bathroom fan'"); sub("'Bedroom climate'", "'Bathroom'"); sub("['gar', 'Garage', 'on:1', 'on', '',", "['gar', 'Garden lights', 'on:1', 'on', '',"); sub("return h >= 18 && h < 18.4 ? 1 : 0", "return 1")
i = br.index("    localStorage.setItem('tas_rules', JSON.stringify(["); j = br.index("    localStorage.setItem('tas_demo_rules', '1')")
br = br[:i] + """    localStorage.setItem('tas_rules', JSON.stringify([
      {id: 'f1', on: true, ts: 1, w: {k: 'time', T: '23:30', D: '1111111'}, c: [], t: [{s: 'demo-all-off'}]}]));
""" + br[j:]
open(BASE + '/site/demo/demo-bridge.js', 'w', encoding='utf-8').write(br)
page = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read()
open(BASE + '/site/demo/index.html', 'w', encoding='utf-8').write(page.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1))


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


http.server.ThreadingHTTPServer.allow_reuse_address = True
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1', 8767), functools.partial(Q, directory=BASE + '/site')).serve_forever, daemon=True).start()
INIT = """try{if(!localStorage.getItem('ff')){localStorage.setItem('ff','1');
localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_demo_first','1');localStorage.setItem('tas_theme','dark');localStorage.setItem('tas_demo_thm','1');localStorage.setItem('tas_clock','0');localStorage.setItem('tas_first','{"off":1}');}
document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');
s.textContent='.dm-btn,.dm-pan,.dmApk,#demoQrBtn,#modeTag,#mTip,#logFab,#detOpts,#dmReset,.dm-reset,#dmTop,.dm-top,.dm-share,.foot,#swDots{display:none!important}';document.head.appendChild(s)})}catch(e){}"""
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
HIDE = "(()=>{const e=document.getElementById('tapRing');if(e)e.style.display='none'})()"
MAN = {}


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--lang=en-GB'], env={**os.environ, 'LANG': 'en_GB.UTF-8', 'LANGUAGE': 'en_GB', 'LC_ALL': 'en_GB.UTF-8'})
        ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True, locale='en-GB', timezone_id='Europe/Amsterdam')
        await ctx.clock.install(time='2026-12-29T12:15:00+01:00'); await ctx.add_init_script(INIT)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8767/demo/'); await pg.wait_for_timeout(4000)
        await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/^\\s*(Info|Share this demo)/.test(b.innerText)).forEach(b=>b.style.setProperty('display','none','important'))")
        scene = [None]; n = [0]

        def start(s): print('scene', s, flush=True); scene[0] = s; MAN[s] = []

        async def shot(w=1.0):
            n[0] += 1; f = f'{OUT}/{n[0]:03d}.jpg'; await pg.screenshot(path=f, type='jpeg', quality=93); MAN[scene[0]].append([f, w])

        async def see(sel, block='center'):
            await pg.evaluate("([s,b])=>document.querySelector(s).scrollIntoView({block:b})", [sel, block]); await pg.wait_for_timeout(250)

        async def ring(sel, w=.7, scroll=True):
            if scroll: await see(sel, 'nearest')
            c = await pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)
            await pg.evaluate(RING, c); await shot(w); await pg.evaluate(HIDE)

        async def tap(sel, w=.7, wait=450):
            await ring(sel, w); await pg.evaluate("s=>document.querySelector(s).click()", sel); await pg.wait_for_timeout(wait)

        async def pick(sel, val, w=.7):
            await ring(sel, w); await pg.select_option(sel, val); await pg.wait_for_timeout(350)

        async def notoast(): await pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(e=>e.style.visibility='hidden')")

        async def save(last=1.4):
            await tap('#ruleView .rl-foot .b-on', .9, 600); await notoast(); await see('#rulesBody .rul:last-of-type'); await pg.wait_for_timeout(200); await shot(last)

        start('what')
        await shot(.9); await tap('.fnav-b[aria-label="Open Rules"]', .9, 1300); await shot(1.6)
        await pg.evaluate("document.querySelector('.rul .w').style.cssText+=';outline:2px solid #ffb300;outline-offset:1px;border-radius:5px'"); await shot(1.2)
        await pg.evaluate("document.querySelector('.rul .w').style.outline='';document.querySelector('.rul .t').style.cssText+=';outline:2px solid #ffb300;outline-offset:1px;border-radius:5px'"); await shot(1.2)
        await pg.evaluate("document.querySelector('.rul .t').style.outline=''"); await tap('.rul .rl-sw', .8, 600); await shot(1.4); await tap('.rul .rl-sw', .1, 600)

        start('sunset')
        await shot(.5); await tap('.rl-new', .9, 700); await shot(2.5); await tap('[data-kind=sun]', .9, 700); await shot(.7)
        for k in range(3): await tap('[data-step="5"]', .45, 250)
        await shot(1.3); await tap('[data-do=act]', .8, 500); await see('[data-tk="0"]'); await pick('[data-tk="0"]', 's:demo-evening', .7); await see('[data-tk="0"]'); await shot(1.3); await save(2.2)

        start('wash')
        await tap('.rl-new', .7, 700); await tap('[data-kind=w]', .9, 1700); await shot(.5)
        o = await pg.evaluate("[...document.querySelectorAll('#rlKey option')].find(o=>/Washing/.test(o.text)).value"); await pick('#rlKey', o, .8); await shot(1.6)
        await tap('[data-do=chk]', .7, 500); await see('[data-chk=btw]'); await tap('[data-chk=btw]', .7, 500); await see('[data-ca]'); await shot(2)
        await tap('[data-do=act]', .6, 500); await see('[data-tk="0"]'); await pick('[data-tk="0"]', 'd:10.10.100.131', .7); await see('#rlTm0'); await pick('#rlTm0', '10', .7); await see('#rlTm0'); await shot(1); await save(2)

        start('bath')
        await tap('.rl-new', .5, 700); await tap('[data-kind=val]', .8, 1700)
        o = await pg.evaluate("[...document.querySelectorAll('#rlKey option')].find(o=>/Bathroom.*%/.test(o.text)).value"); await pick('#rlKey', o, .7); await shot(1.4)
        await pg.evaluate("document.querySelector('[data-do=act]').click()"); await pg.wait_for_timeout(300); await pg.select_option('[data-tk="0"]', 'd:10.10.100.170'); await pg.wait_for_timeout(300); await see('#rlTm0'); await pick('#rlTm0', '20', .8); await see('#rlTm0'); await shot(1.2); await save(1.8)

        start('garden')
        await tap('.rl-new', .5, 700); await tap('[data-kind=sw]', .7, 1700)
        o = await pg.evaluate("[...document.querySelectorAll('#rlKey option')].find(o=>/Garden lights/.test(o.text)).value"); await pg.select_option('#rlKey', o); await pg.wait_for_timeout(300); await pick('#rlM', '120', .6); await shot(1.2)
        await pg.evaluate("document.querySelector('[data-do=act]').click()"); await pg.wait_for_timeout(300); await pg.select_option('[data-tk="0"]', 'd:10.10.100.120'); await pg.wait_for_timeout(300); await see('[data-rs=t0]'); await tap('[data-rs=t0] [data-v=off]', .7, 400); await see('[data-rs=t0]'); await shot(1); await save(1.6)

        start('list')
        await pg.evaluate("rulesDraw();document.getElementById('rulesView').scrollTop=0"); await pg.wait_for_timeout(300); await shot(1.6); await pg.evaluate("document.getElementById('rulesView').scrollTop=330"); await pg.wait_for_timeout(300); await shot(1.6)
        await pg.evaluate("document.getElementById('rulesView').scrollTop=0"); await tap('.hd-jump[aria-label="Open Scenes"]', .8, 900); await shot(1.4)
        await pg.evaluate("[...document.querySelectorAll('#ssGrid *')].filter(e=>!e.children.length&&/⚡/.test(e.textContent)).forEach(e=>e.style.cssText+=';outline:3px solid #ffb300;outline-offset:4px;border-radius:6px')"); await shot(2)

        start('server')
        await pg.evaluate("closeScenes();openRules()"); await pg.wait_for_timeout(900); await shot(1.2)
        await pg.evaluate("document.querySelector('.rl-bar').style.cssText+=';outline:4px solid #ffb300;outline-offset:3px'"); await shot(3)
        await pg.evaluate("window.__rr=ruleRunner;ruleRunner=()=>({ok:false,how:'phone',pin:1});rulesDraw()"); await pg.wait_for_timeout(300); await shot(1.4); await ring('.rl-bar button', 1)
        await pg.evaluate("ruleRunner=window.__rr;rulesDraw()"); await pg.wait_for_timeout(300); await shot(1.6)
        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1); print('errors', errs, 'shots', n[0]); await b.close()

asyncio.run(main())
