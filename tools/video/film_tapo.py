import asyncio, functools, http.server, json, os, threading
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

# Films the Tapo how-to: real screenshots (BASE/real/*.png, 1080x1680) + the live demo as a film copy: a P100 (.103) and a
# P115 (.105), nothing saved and no TP-Link account yet. Serves itself on 8767.
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 412, 641
BASE = '/home/claude/film_tapo'; OUT = BASE + '/shots'
os.makedirs(OUT, exist_ok=True); os.makedirs(BASE + '/site/demo', exist_ok=True)
br = open(R + '/demo/demo-bridge.js', encoding='utf-8').read()
def sub(a, b):
    global br
    assert br.count(a) == 1, (br.count(a), a[:70]); br = br.replace(a, b)
i, j = br.index('  const TAPO = {'), br.index("  try { if (!localStorage.getItem('tas_demo_tapo'))")
br = br[:i] + '''  const TAPO = {
    [SUBNET + '103']: {model: 'P100', type: 'SMART.TAPOPLUG', mac: '5C-62-8B-11-21-03', fw_ver: '1.2.5 Build 240411', nickname: btoa('Coffee machine'), device_on: false, rssi: -49, w: 0, now: 1},
    [SUBNET + '105']: {model: 'P115', type: 'SMART.TAPOPLUG', mac: '5C-62-8B-11-21-05', fw_ver: '1.3.1 Build 240621', nickname: btoa('Living room lamp'), device_on: false, rssi: -52, w: 5}};
''' + br[j:]
sub("  TAPO[SUBNET + '95'].rules = [tapoRule('S1', true, 'normal', 405, 62), tapoRule('S2', false, 'normal', 450, 62)];   // weekdays 06:45–07:30\n", '')
sub("  TAPO[SUBNET + '96'].rules = [tapoRule('S1', true, 'sunset', -15, 127), tapoRule('S2', false, 'normal', 1380, 127)];\n", '')
sub("let tapoAcct = true,", "let tapoAcct = false,")
sub("if (q.method === 'get_energy_usage' && D.type", "if (q.method === 'get_energy_usage' && !D.now && D.type")
sub("['w', 'rules',", "['w', 'now', 'rules',")
open(BASE + '/site/demo/demo-bridge.js', 'w', encoding='utf-8').write(br)
page = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read()
open(BASE + '/site/demo/index.html', 'w', encoding='utf-8').write(page.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1))


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


http.server.ThreadingHTTPServer.allow_reuse_address = True
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1', 8767), functools.partial(Q, directory=BASE + '/site')).serve_forever, daemon=True).start()

INIT = """try{if(!localStorage.getItem('ff')){localStorage.setItem('ff','1');
localStorage.setItem('tas_demo_tapo','1');localStorage.setItem('tas_tapo','[]');
localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_demo_first','1');localStorage.setItem('tas_theme','dark');localStorage.setItem('tas_demo_thm','1');localStorage.setItem('tas_clock','0');localStorage.setItem('tas_first','{"off":1}');}
document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');
s.textContent='.dm-btn,.dm-pan,.dmApk,#demoQrBtn,#modeTag,#mTip,#logFab,#detOpts,#dmReset,.dm-reset,#dmTop,.dm-top,.dm-share{display:none!important}';document.head.appendChild(s)})}catch(e){}"""
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
HIDE = "(()=>{const e=document.getElementById('tapRing');if(e)e.style.display='none'})()"
MAN = {}; REAL = BASE + '/real/'
IF = lambda w, s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf', s)
BG, AMB, WH, GR = (14, 21, 37), (240, 166, 48), (240, 240, 240), (185, 185, 185)


def tip(name, n, lines, draw):   # a tip card: number, drawing, text
    im = Image.new('RGB', (1080, 1680), BG); d = ImageDraw.Draw(im)
    d.ellipse([470, 130, 610, 270], fill=AMB); d.text((540, 200), n, font=IF('Bold', 84), fill=BG, anchor='mm'); draw(im, d)
    for i, (t, w, s, c) in enumerate(lines): d.text((540, 1120 + i * 110), t, font=IF(w, s), fill=c, anchor='mm')
    im.save(REAL + name + '.png')


def key(im, d):   # the small VPN key in the status bar of a phone
    d.rounded_rectangle([110, 520, 970, 700], 50, fill=(30, 42, 68)); d.text((170, 610), '16:20', font=IF('SemiBold', 66), fill=WH, anchor='lm')
    d.ellipse([460, 565, 550, 655], outline=AMB, width=18); d.line([550, 610, 670, 610], fill=AMB, width=18); d.line([625, 610, 625, 650], fill=AMB, width=18); d.line([662, 610, 662, 645], fill=AMB, width=18)
    d.text((920, 610), '74%', font=IF('SemiBold', 56), fill=WH, anchor='rm'); d.ellipse([425, 470, 705, 750], outline=(255, 179, 0), width=10)


def wave(im, d):
    for r in (90, 180, 270): d.arc([540 - r, 760 - r, 540 + r, 760 + r], 215, 325, fill=WH, width=30)
    d.ellipse([510, 730, 570, 790], fill=WH); d.text((540, 890), '2.4 GHz', font=IF('Bold', 110), fill=(61, 220, 132), anchor='mm')


def router(im, d):
    r = Image.open(REAL + 'router_src.png').convert('RGB'); r = r.resize((1020, round(r.height * 1020 / r.width)), Image.LANCZOS); im.paste(r, (30, 350))
    k = 1020 / 455; d.rounded_rectangle([30 + 14 * k, 350 + 133 * k, 30 + 262 * k, 350 + 158 * k], 14, outline=(255, 140, 0), width=9)


def stop(im, d):
    d.polygon([(540, 400), (800, 850), (280, 850)], fill=(229, 72, 77)); d.text((540, 700), '!', font=IF('Bold', 260), fill=WH, anchor='mm')


tip('tip4', '2', [('Do not update the plug', 'Bold', 74, AMB), ('new firmware (from about 1.4)', 'Medium', 50, WH), ('can block other apps', 'Medium', 50, WH)], stop)
tip('tip1', '1', [('Switch your VPN off', 'Bold', 74, AMB), ('Tailscale, for example', 'Medium', 50, WH), ('the key means: VPN is on', 'Medium', 50, GR)], key)
tip('tip2', '2', [('Only 2.4 GHz Wi-Fi', 'Bold', 74, AMB), ('5 GHz does not work', 'Medium', 50, WH)], wave)
tip('tip3', '3', [('Old router?', 'Bold', 74, AMB), ('Wi-Fi mode: from G-Only to Mixed', 'Medium', 50, WH), ('and allow more devices (max DHCP users)', 'Medium', 46, WH), ('this is my own old Linksys', 'Medium', 42, GR)], router)


async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(args=['--lang=en-GB'], env={**os.environ, 'LANG': 'en_GB.UTF-8', 'LANGUAGE': 'en_GB'})
        ctx = await br.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True, locale='en-GB', timezone_id='Europe/Amsterdam')
        await ctx.add_init_script(INIT)
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:8767/demo/'); await pg.wait_for_timeout(3000)
        await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/^\\s*(Info|Share this demo)/.test(b.innerText)).forEach(b=>b.style.setProperty('display','none','important'))")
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

        start('wifi'); real('home', None, 1); real('nowifi', None, 1); real('tip1'); real('tip2'); real('tip3')
        start('firmware'); real('tip4'); real('fw', None, 2); real('fw', None, 2, (48, 1240, 1032, 1430)); real('fw', (912, 1335), 2)

        start('login'); await shot(1); await tap('.burger', .8, 800, 'toggleMenu()')
        await pg.evaluate("[...document.querySelectorAll('.menu button')].find(b=>/TP-Link/.test(b.innerText)).id='filmTp'")
        await pg.evaluate("document.getElementById('filmTp').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(400)
        await tap('#filmTp', 1.2, 1200)
        acct = "[...document.querySelectorAll('#tapoBox label')].find(l=>/TP-Link account/.test(l.innerText))"
        await sheet_to(acct, -40); await ring('#tapoEm', .8)
        await pg.fill('#tapoEm', 'name@example.com'); await shot(.6); await pg.fill('#tapoPw', 'film-password'); await pg.evaluate("document.activeElement.blur()"); await pg.wait_for_timeout(300); await shot(.8)
        await pg.evaluate("[...document.querySelectorAll('#tapoBox button')].find(b=>b.innerText.trim()==='Save').id='filmSave'"); await ring('#filmSave', 1.0)
        await pg.evaluate("tapoAcctSave()"); await pg.wait_for_timeout(350); await pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(e=>e.style.visibility='hidden')"); await sheet_to(acct, -40); await shot(2)

        start('find'); await sheet_to("document.getElementById('tapoWifi')", -30); await shot(1.4)
        await pg.wait_for_function("tapoMsg.startsWith('✅')", timeout=30000); await pg.wait_for_timeout(600); await sheet_to("document.getElementById('tapoWifi')", -30); await shot(2.4)
        await pg.evaluate("document.getElementById('tapoWifi').style.cssText+=';outline:4px solid #ffb300;outline-offset:4px'"); await shot(3); await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(1500)

        start('use'); P0, P5 = '.tapo-dev[data-tapo="5c628b112103"]', '.tapo-dev[data-tapo="5c628b112105"]'
        async def cards(): await pg.evaluate("document.querySelector('.tapo-dev').scrollIntoView({block:'start'});scrollBy(0,-150)"); await pg.wait_for_timeout(500)
        async def fresh(): await pg.evaluate("tapoAt=0;tapoTick()"); await pg.wait_for_timeout(1900)
        await fresh(); await cards(); await shot(1.6); await tap(P5 + ' .dpow', .8, 900); await fresh(); await cards(); await shot(1.2)
        await tap(P5 + ' .dpow', .7, 900); await fresh(); await cards(); await shot(1.2); await tap(P5 + ' .dpow', .1, 900); await fresh(); await cards(); await shot(2)
        await pg.evaluate("s=>document.querySelector(s+' .en-ln').style.cssText+=';outline:3px solid #ffb300;outline-offset:4px;border-radius:6px'", P5); await shot(1.5)

        await pg.evaluate("document.querySelectorAll('.en-ln').forEach(e=>e.style.outline='')")
        start('sched'); await cards(); await tap(P5 + ' .sch', 1.4, 2200); await shot(.8)
        SET = "([n,mo,on,mf,off])=>{setSlot('on'+n,{Mode:mo,Time:on});setSlot('off'+n,{Mode:mf,Time:off});document.getElementById('en'+n).checked=true;schedState(n);for(let i=0;i<7;i++)document.getElementById(`d${n}_${i}`).checked=true;drawTimeline(n)}"
        await pg.evaluate("document.querySelectorAll('.schedshare,.dm-sh').forEach(e=>e.style.display='none')")
        await pg.evaluate(SET, [1, 0, '18:30', 0, '23:00']); await pg.wait_for_timeout(400); await shot(1.6)
        await pg.evaluate(SET, [1, 2, '-00:15', 0, '23:00']); await pg.wait_for_timeout(400); await shot(1.4)
        await pg.evaluate("document.getElementById('d1_1').closest('.days').style.cssText+=';outline:3px solid #ffb300;outline-offset:4px;border-radius:8px'"); await shot(.8)
        await pg.evaluate("document.querySelectorAll('.days').forEach(e=>e.style.outline='')")
        await pg.evaluate("document.getElementById('saveSchedBtn').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(400); await ring('#saveSchedBtn', 1.2)
        await pg.evaluate("doSaveTimers()"); await pg.wait_for_function("/saved/.test(document.getElementById('msg').textContent)", timeout=9000); await pg.wait_for_timeout(300); await shot(1)
        await pg.evaluate("document.getElementById('schedView').scrollTop=250"); await pg.wait_for_timeout(400); await shot(1.4)
        await pg.evaluate("document.getElementById('schedView').scrollTop=0;document.getElementById('schedRelayNote').style.cssText+=';outline:3px solid #ffb300;outline-offset:5px;border-radius:6px'"); await pg.wait_for_timeout(400); await shot(1.6)
        await pg.evaluate("closeSchedView()"); await pg.wait_for_timeout(1800); await cards(); await shot(1.6)

        start('autooff'); await shot(1); await tap(P0 + ' .ed', 1.2, 1500); await sheet_to("document.getElementById('tapoAo')", -170); await ring('#ltAo', 1)
        await pg.select_option('#ltAo', '30'); await pg.wait_for_timeout(1500); await sheet_to("document.getElementById('tapoAo')", -170); await pg.evaluate("document.querySelectorAll('.toast,#toast').forEach(e=>e.style.visibility='hidden')"); await shot(1.4); await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(900)
        await cards(); await tap(P0 + ' .dpow', .6, 900); await fresh(); await pg.wait_for_timeout(2500); await cards(); await shot(2); await pg.wait_for_timeout(1000); await shot(.6); await pg.wait_for_timeout(1000); await shot(.6); await pg.wait_for_timeout(1000); await shot(1.4)
        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1); print('errors', errs, 'shots', n[0]); await br.close()

asyncio.run(main())
