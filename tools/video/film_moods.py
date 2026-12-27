import asyncio, base64, json, os
from playwright.async_api import async_playwright

# Films the live demo for "Scenes now have moods + a BILRESA button can run a scene"
# (script: tools/video/script_moods.md). Serve a folder with demo/index.html
# (app + the real demo/demo-bridge.js injected) on port 8766, in the same command.
W, H = 412, 641
BASE = '/home/claude/film_moods'
OUT = BASE + '/shots'
os.makedirs(OUT, exist_ok=True)
MAN = {}
RING = """(([x,y])=>{let r=document.getElementById('tapRing');if(!r){r=document.createElement('div');r.id='tapRing';
r.style.cssText='position:fixed;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;border:4px solid #ffb300;background:rgba(255,179,0,.28);z-index:99999;pointer-events:none;box-shadow:0 0 18px rgba(255,179,0,.7)';
document.body.appendChild(r)}r.style.left=x+'px';r.style.top=y+'px';r.style.display='block'})"""
HIDE = "['tapRing'].forEach(i=>{const e=document.getElementById(i);if(e)e.style.display='none'})"

# the mood scene we seed, and the BILRESA rule that runs it
SEED = """() => {
  const scs = JSON.parse(localStorage.getItem('tas_scenes')||'[]');
  if (!scs.some(s=>s.id==='demo-mood')){
    scs.unshift({id:'demo-mood', name:'Evening', icon:'sunset', pos:0,
      acts:{'hue:1':'on','hue:2':'on','ikea:ik-1':'on','ikea:ik-2':'on'},
      lv:{'hue:1':{b:70,c:'#ff8f1f'},'hue:2':{b:55,c:'#3a6bff'},'ikea:ik-1':{b:60,c:'#ff4d2a'},'ikea:ik-2':{b:40,w:85}},
      others:false, timers:''});
    localStorage.setItem('tas_scenes', JSON.stringify(scs));
  }
  const px = JSON.parse(localStorage.getItem('tas_ikea_px')||'{}');
  px['ik-8_1'] = {'ik-8_1|singlePress':{k:['scene:demo-mood']}};
  localStorage.setItem('tas_ikea_px', JSON.stringify(px));
  return 1;
}"""


def ev(bid, pat):
    e = {'type': 'remotePressEvent', 'source': 'hub', 'data': {'id': bid, 'clickPattern': pat}}
    return base64.b64encode(json.dumps(e).encode()).decode()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1080 / W, is_mobile=True, has_touch=True)
        await ctx.add_init_script("try{if(!sessionStorage.getItem('x')){localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_theme','dark');"
                                  "localStorage.setItem('tas_details','0');sessionStorage.setItem('x','1')}}catch(e){}")
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8766/demo/')
        await pg.wait_for_timeout(2500)
        await pg.evaluate("IKEA.ip||ikeaUse('10.10.100.60')"); await pg.wait_for_timeout(4000)
        # seed the mood scene + BILRESA rule, then reload so everything reads it fresh
        await pg.evaluate(SEED)
        await pg.reload(); await pg.wait_for_timeout(4500)
        # stand-in for the Android-only hub event stream, so "Via this app" (ikeaPxHtml) renders in the browser
        await pg.evaluate("if(window.Tasmota)window.Tasmota.ikeaStream=window.Tasmota.ikeaStream||function(){}")
        await pg.evaluate("renderDevs();renderScenes&&renderScenes()"); await pg.wait_for_timeout(800)
        scene = [None]; n = [0]

        def start(name):
            print('scene', name, flush=True); scene[0] = name; MAN[name] = []

        async def shot(weight=1.0):
            n[0] += 1; f = f'{OUT}/{n[0]:03d}.jpg'
            await pg.screenshot(path=f, type='jpeg', quality=92); MAN[scene[0]].append([f, weight])

        async def center(sel):
            return await pg.evaluate("s=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}", sel)

        async def into(sel, block='center'):
            await pg.evaluate("([s,b])=>{const e=document.querySelector(s);if(e)e.scrollIntoView({block:b})}", [sel, block]); await pg.wait_for_timeout(450)

        async def tap(sel, weight=0.6, wait=700, js=None):
            await pg.evaluate(RING, await center(sel)); await shot(weight)
            await pg.evaluate(HIDE)
            if js: await pg.evaluate(js)
            else: await pg.evaluate("s=>document.querySelector(s).click()", sel)
            await pg.wait_for_timeout(wait)

        # ---- 2 Scenes screen
        start('scenes')
        await pg.evaluate("openScenes()"); await pg.wait_for_timeout(900)
        await shot(1.6)
        await into('#ssGrid .sctile[data-id="demo-mood"]'); await shot(1.2)

        # ---- 3 a mood per lamp (open the editor)
        start('edit')
        await pg.evaluate("editScene('demo-mood')"); await pg.wait_for_timeout(900)
        await pg.evaluate("document.getElementById('sceneBody').scrollTop=0"); await pg.wait_for_timeout(300)
        await shot(1.2)
        # colour row
        await into('.sc-lv[data-ip="hue:1"]'); await pg.wait_for_timeout(300); await shot(1.6)
        # white (warm/cool) row
        await into('.sc-lv[data-ip="ikea:ik-2"]'); await pg.wait_for_timeout(300)
        w = '.sc-lv[data-ip="ikea:ik-2"] .sc-w'
        if await pg.query_selector(w):
            await pg.evaluate(RING, await center(w)); await shot(2.0); await pg.evaluate(HIDE)
        else:
            await shot(2.0)
        await pg.evaluate("closeSceneView()"); await pg.wait_for_timeout(600)

        # ---- 4 one tap runs the mood
        start('run')
        await pg.evaluate("ikeaSet&&ikeaSet('ik-1',{isOn:false});ikeaSet&&ikeaSet('ik-2',{isOn:false});hueSet&&hueSet('1',{on:false});hueSet&&hueSet('2',{on:false})")
        await pg.wait_for_timeout(600); await pg.evaluate("renderScenes()"); await pg.wait_for_timeout(300)
        await into('#ssGrid .sctile[data-id="demo-mood"]'); await shot(1.2)
        await pg.evaluate(RING, await center('#ssGrid .sctile[data-id="demo-mood"]')); await shot(1.0); await pg.evaluate(HIDE)
        await pg.evaluate("runScene('demo-mood')"); await pg.wait_for_timeout(1600)
        await shot(1.8)
        # show the coloured cards on the main list
        await pg.evaluate("closeScenes()"); await pg.wait_for_timeout(700)
        await pg.evaluate("renderDevs()"); await pg.wait_for_timeout(500)
        await into('.hue-dev[data-hue="1"],.dev[data-hue="1"]', 'start'); await pg.wait_for_timeout(300); await shot(1.6)

        # ---- 5 a BILRESA button can run it (Via this app, scene ticked)
        start('bilresa')
        await pg.evaluate("scrollTo(0,0)")
        await pg.evaluate("ikeaBtnOpen('ik-8_1')"); await pg.wait_for_timeout(1300)
        await into('#ikeaPxBox', 'start'); await shot(1.2)
        s1 = '#ikeaPxBox details[data-s="ik-8_1|singlePress"]'
        await pg.evaluate(f"const d=document.querySelector('{s1}');if(d)d.open=true"); await pg.wait_for_timeout(500)
        await into(s1 + ' input[value="scene:demo-mood"]')
        await pg.evaluate(RING, await center(s1 + ' input[value="scene:demo-mood"]')); await shot(2.2); await pg.evaluate(HIDE)
        await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(700)

        # ---- 6 one press runs the mood
        start('press')
        await pg.evaluate("ikeaSet&&ikeaSet('ik-1',{isOn:false});ikeaSet&&ikeaSet('ik-2',{isOn:false});hueSet&&hueSet('1',{on:false});hueSet&&hueSet('2',{on:false})")
        await pg.wait_for_timeout(600); await pg.evaluate("renderDevs()"); await pg.wait_for_timeout(500)
        await into('.hue-dev[data-hue="1"],.dev[data-hue="1"]', 'start'); await pg.wait_for_timeout(200); await shot(1.4)
        await pg.evaluate("b=>window.__ikeaEv(b)", ev('ik-8_1', 'singlePress')); await pg.wait_for_timeout(1700)
        await pg.evaluate("renderDevs()"); await pg.wait_for_timeout(400)
        await into('.hue-dev[data-hue="1"],.dev[data-hue="1"]', 'start'); await pg.wait_for_timeout(200); await shot(2.2)

        json.dump(MAN, open(BASE + '/manifest.json', 'w'), indent=1)
        print('errors', errs)
        await b.close()

asyncio.run(main())
