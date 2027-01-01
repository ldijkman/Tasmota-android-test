"""IKEA BILRESA scroll wheel in the live demo, with the real messages of Lubèrth's hub (31 Dec 2026, hub 2.975.4, wheel 1.9.15).
   python3 tools/ikea/test_wheel.py        (needs Playwright + Chrome)"""
import http.server, json, os, re, shutil, sys, tempfile, threading, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = tempfile.mkdtemp(); ok = bad = 0
h = open(R + '/plafond-led-app/app/src/main/assets/index.html', encoding='utf-8').read(); open(D + '/index.html', 'w', encoding='utf-8').write(h.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1)); shutil.copy(R + '/demo/demo-bridge.js', D)
for f in os.listdir(R + '/plafond-led-app/app/src/main/assets'):
    if f.endswith('.js'): shutil.copy(R + '/plafond-led-app/app/src/main/assets/' + f, D)
def chk(n, c, x=''):
    global ok, bad
    ok += bool(c); bad += not c; print('OK  ' if c else 'FAIL', n, '' if c else str(x)[:600], flush=True)
from playwright.sync_api import sync_playwright
SHOT = os.environ.get('SHOT')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox', '--allow-file-access-from-files'])
    g = b.new_page(viewport={'width': int(os.environ.get('W', 412)), 'height': 900}); E = []; g.on('pageerror', lambda e: E.append(str(e)))
    g.add_init_script("localStorage.setItem('tas_tips_seen','1')"); g.goto('file://' + D + '/index.html'); time.sleep(8); ev = g.evaluate
    def press(n, pat): ev("([i,p])=>window.__ikeaEv(btoa(JSON.stringify({type:'remotePressEvent',source:'hub',data:{id:i,clickPattern:p}})))", ['ik-14_%d' % n, pat]); time.sleep(1.1)
    def bri(): return ev("['L','hue:1','ikea:ik-1'].map(x=>x==='L'?window.__L:x).map(x=>[keyIsOn(x),keyBri(x)])")
    ev("()=>{const l=loadDevs().find(d=>devLight[d.ip]);window.__L=l&&l.ip}"); L = ev('window.__L'); chk('the demo has a Tasmota lamp that can dim', L, L)
    c = ev("Object.keys(ikeaDevs).filter(k=>/ik-14/.test(k))"); chk('one card for the 3 devices', c == ['ik-14_3'], c)
    t = ev("document.querySelector('[data-ikea=ik-14_3]').innerText"); chk('card says 3 groups', '3 groups' in t and 'Button actions' in t, t)
    ev("l=>{IKEA_PX['ik-14_3']={'g1|dim':{a:'t',k:[l,'hue:1','ikea:ik-1']},'ik-14_3|singlePress':{a:'t',k:[l,'hue:1','ikea:ik-1']},'g2|right':{a:'t',k:['scene:demo-all-on']},'g2|left':{a:'t',k:['scene:demo-all-off']},'ik-14_9|doublePress':{a:'1',k:['ikea:ik-3']}}}", L)
    ev("l=>{sceneLight('hue:1',{b:50});sceneLight('ikea:ik-1',{b:50});return lightCmd(l,'Dimmer 50')}", L); time.sleep(4); x = bri(); chk('start: 3 lamps of 3 brands on 50 %', all(o and abs(v - 50) <= 1 for o, v in x), x)
    press(1, 'singlePress'); x = bri(); chk('_1 single = right a little: 55 %', all(abs(v - 55) <= 1 for o, v in x), x)
    press(1, 'doublePress'); press(1, 'doublePress'); x = bri(); chk('_1 double twice: 95 %', all(abs(v - 95) <= 1 for o, v in x), x)
    press(1, 'doublePress'); x = bri(); chk('never above 100 %', all(v == 100 for o, v in x), x)
    press(2, 'singlePress'); x = bri(); chk('_2 single = left a little: 95 %', all(abs(v - 95) <= 1 for o, v in x), x)
    for i in range(6): press(2, 'doublePress')
    x = bri(); chk('left stops at 1 %, does not switch off', all(o and v == 1 for o, v in x), x)
    ev("l=>{sceneLight('hue:1',{b:20});sceneLight('ikea:ik-1',{b:20});return lightCmd(l,'Dimmer 20')}", L); time.sleep(3.2)
    for i in range(4): ev("window.__ikeaEv(btoa(JSON.stringify({type:'remotePressEvent',data:{id:'ik-14_1',clickPattern:'singlePress'}})))")
    time.sleep(4); x = bri(); chk('4 turns at the same moment add up: 20 to 40 %', all(abs(v - 40) <= 1 for o, v in x), x)
    press(3, 'singlePress'); x = bri(); chk('_3 press = all off', not any(o for o, v in x), x); press(2, 'singlePress'); x = bri(); chk('off + left: nothing', not any(o for o, v in x), x)
    press(1, 'singlePress'); x = bri(); chk('off + right: on, 10 %', all(o and abs(v - 10) <= 1 for o, v in x), x)
    ev("sceneLight('hue:1',{b:60})"); ev("ikeaSet('ik-1',{isOn:false},true)"); time.sleep(4); press(1, 'singlePress'); x = bri(); chk('one lamp off stays off, the others dim', not x[1 + 1][0] and abs(x[1][1] - 65) <= 1, x)
    ev("ikeaWheelSet('ik-14_3','swap',1);ikeaWheelSet('ik-14_3','step',3)"); time.sleep(3.2); press(1, 'singlePress'); x = bri(); chk('swapped, big step: 65 to 55 %', abs(x[1][1] - 55) <= 1, x); ev("ikeaWheelSet('ik-14_3','swap',0);ikeaWheelSet('ik-14_3','step',0)")
    press(5, 'singlePress'); time.sleep(2); x = bri(); chk('group 2 left = scene All off', not any(o for o, v in x), x); press(4, 'doublePress'); time.sleep(2); x = bri(); chk('group 2 right = scene All on', all(o for o, v in x), x)
    ev("ikeaSet('ik-3',{isOn:false},true)"); press(9, 'singlePress'); a = ev("keyIsOn('ikea:ik-3')"); press(9, 'doublePress'); chk('group 3 press twice = ON', not a and ev("keyIsOn('ikea:ik-3')"))
    # his other tests: a message of an unknown remote does nothing; the 2-button one still works
    ev("window.__ikeaEv(btoa(JSON.stringify({type:'remotePressEvent',data:{id:'zz_1',clickPattern:'singlePress'}})))")
    ev("()=>{IKEA_PX['ik-8_1']={'ik-8_1|singlePress':{a:'0',k:['ikea:ik-3']},'both':{a:'1',k:['ikea:ik-3']}}}"); f = "([i,p])=>window.__ikeaEv(btoa(JSON.stringify({type:'remotePressEvent',data:{id:i,clickPattern:p}})))"
    ev(f, ['ik-8_1', 'singlePress']); time.sleep(.5); a = ev("keyIsOn('ikea:ik-3')"); ev(f, ['ik-8_1', 'longPress']); time.sleep(.2); ev(f, ['ik-8_2', 'longPress']); time.sleep(.5); chk('2-button BILRESA: press, both', not a and ev("keyIsOn('ikea:ik-3')"))
    # TP-Link and Govee, new in the lists
    k = ev("keyList('').map(x=>x[0]).filter(x=>/^(tapo|govee)/.test(x))"); chk('TP-Link and Govee in the list', len(k) >= 2, k)
    for x in (k[0], k[-1]): ev('x=>keyPower(x,false)', x); a = ev('x=>keyIsOn(x)', x); ev('x=>keyPower(x,true)', x); chk('switches ' + x[:5], not a and ev('x=>keyIsOn(x)', x))
    # the screens
    ev("ikeaBtnOpen('ik-14_3')"); time.sleep(1); t = g.inner_text('#ikeaBtnBox'); chk('screen: 3 groups', all(q in t for q in ('Group 1', 'Group 2', 'Group 3', 'Turn = brighter or dimmer', 'Swap left and right', 'more ↻')), t[:900])
    q = '[data-s="g3|dim"]'; g.click(q + ' summary'); g.check(q + ' input[value="hue:1"]'); s = ev("JSON.parse(localStorage.tas_ikea_px)['ik-14_3']['g3|dim']"); chk('tick a lamp: saved', s == {'a': 't', 'k': ['hue:1']} and '1 lamp' in g.inner_text(q + ' summary'), s); chk('not wider than the screen', ev('document.documentElement.scrollWidth<=innerWidth'))
    ev("sceneLight('hue:1',{b:40})"); time.sleep(3.2); g.locator('button', has_text='more ↻').nth(2).click(); time.sleep(.5); x = bri(); chk('demo button more ↻ in group 3: 60 %', abs(x[1][1] - 60) <= 1, x)
    if SHOT: g.locator('#ikeaPxBox').scroll_into_view_if_needed(); g.screenshot(path=SHOT + '/w1.png')
    g.uncheck(q + ' input[value="hue:1"]'); chk('untick: gone', 'g3|dim' not in ev("JSON.parse(localStorage.tas_ikea_px)['ik-14_3']")); ev("closeSheet()"); ev("ikeaInfo('ik-14_3')"); time.sleep(1); t = g.inner_text('#ibInfo'); chk('what each button does', 'dims' in t and 'Turn right' in t and 'All on' in t, t); R1 = ev("[...document.querySelectorAll('#ibInfo li')].map(x=>x.innerText)"); chk('29.73: every device on its own line', len(R1) > 4 and not any(', ' in x for x in R1), R1)
    if SHOT: g.screenshot(path=SHOT + '/w2.png'); ev("ikeaInfoClose();document.querySelector('[data-ikea=ik-14_3]').scrollIntoView({block:'center'})"); time.sleep(.6); g.screenshot(path=SHOT + '/w3.png')
    # 29.70: link a group on the hub
    ev("()=>{ikeaInfoClose&&ikeaInfoClose();ikeaBtnOpen('ik-14_3');}"); time.sleep(1); G = '.ib-gl[data-b=ik-14_6]'
    chk('link: 3 groups, nothing linked', g.locator('.ib-gl').count() == 3 and 'nothing linked' in g.inner_text(G + ' summary'), g.inner_text('#ikeaGrpBox'))
    ev("()=>{const o=appCall;window.__C=[];appCall=function(f,a,t){if(f==='ikea'&&a[1]!=='GET')__C.push(a.slice(1));return o(f,a,t)}}")
    def save(sel, *c):
        for x, v in c: g.set_checked(sel + ' input[value="%s"]' % x, v)
        g.click(sel + ' button.b-on'); g.wait_for_function("s=>{const r=document.querySelector(s+' .ib-glr');return r&&r.textContent}", arg=sel, timeout=15000); return g.inner_text(sel + ' .ib-glr')
    g.click(G + ' summary'); t = save(G, ('ik-1', True), ('ik-3', True)); C = ev('__C')
    chk('link: mode light, then the whole list', [c[:2] for c in C] == [['PATCH', '/v1/devices/ik-14_6'], ['PUT', '/v1/remoteLinks/ik-14_6/targets']] and sorted(json.loads(C[1][2])['targetIds']) == ['ik-1', 'ik-3'], C)
    chk('link: confirmed, shown, still open', t.startswith('✅') and 'nothing' not in g.inner_text(G + ' summary') and ev("document.querySelector('.ib-gl[data-b=ik-14_6]').open"), t)
    if SHOT: g.locator('#ikeaGrpBox').scroll_into_view_if_needed(); g.screenshot(path=SHOT + '/w4.png')
    chk('group 1 and 3 untouched', ev("!ikeaLinkIds['ik-14_3']&&!ikeaLinkIds['ik-14_9']"))
    # something linked that is not in our list must stay
    ev("async()=>{const r=await ikeaCall('GET','/devices');window.__sen=r.find(d=>d.id==='ik-5').id;await ikeaCall('PUT','/remoteLinks/ik-14_6/targets',{targetIds:['ik-1','ik-5']});await ikeaLoad(true);await ikeaBtnLoad();__C=[]}")
    g.click(G + ' summary'); t = save(G, ('ik-1', False), ('ik-2', True)); C = ev('__C'); chk('link: hidden one stays', sorted(json.loads(C[-1][2])['targetIds']) == ['ik-2', 'ik-5'] and t.startswith('✅'), [t, C])
    # the hub says no / says yes but does nothing
    ev("()=>{const o=appCall;window.__o=o;appCall=function(f,a,t){return f==='ikea'&&a[1]==='PUT'?Promise.reject(new Error('HTTP 404 {\"error\":\"Not Found\"}')):o(f,a,t)}}"); t = save(G, ('ik-3', True)); chk('link: a refusal is shown, ticks stay', 'said no: HTTP 404' in t and g.is_checked(G + ' input[value=ik-3]') and g.is_enabled(G + ' button.b-on'), t)
    ev("()=>{appCall=function(f,a,t){return f==='ikea'&&a[1]==='PUT'?Promise.resolve({}):__o(f,a,t)}}"); ev("document.querySelector('.ib-gl[data-b=ik-14_6] .ib-glr').textContent=''"); g.click(G + ' button.b-on'); g.wait_for_function("s=>{const r=document.querySelector(s+' .ib-glr');return r&&r.textContent}", arg=G, timeout=20000); t = g.inner_text(G + ' .ib-glr'); chk('link: hub did nothing = said so', 'list is different' in t, t)
    ev('()=>{appCall=__o}'); chk('link: not wider than the screen', ev('document.documentElement.scrollWidth<=innerWidth')); ev('closeSheet()')
    # 29.71: his real text of 31 Dec 18:57 again, with the real times: group 1 = ik-1 + ik-2, group 3 = ik-1. Tapo + LSC + Tasmota lamp must follow
    K = ev("sceneDevs().filter(d=>/^(tapo|lsc)/.test(d.ip)&&sceneDim(d)).map(d=>d.ip)") + [L]
    ev("""async K=>{await ikeaCall('PUT','/remoteLinks/ik-14_3/targets',{targetIds:['ik-1','ik-2']});await ikeaCall('PUT','/remoteLinks/ik-14_9/targets',{targetIds:['ik-1']});await ikeaLoad(true);
      IKEA_PX['ik-14_3']={'g1|dim':{a:'t',k:K},'g1|right':{a:'t',k:[...K,'ikea:ik-3']},'g3|dim':{a:'t',k:['hue:1']}};for(const x of K)await keyPower(x,true);sceneLight('hue:1',{b:50});
      ['ik-1','ik-2'].forEach(i=>Object.assign(ikeaDevs[i].attributes,{lightLevel:1,isOn:false}));window.__T=[];window.__sw=0;const kp=keyPower;keyPower=(x,o)=>{__sw++;return kp(x,o)};const sl=sceneLight;sceneLight=(x,l)=>{__T.push([x,l.b]);return sl(x,l)};const lc=lightCmd;lightCmd=(x,c)=>{__T.push([x,+c.slice(7)]);return lc(x,c)};
      ikeaLoad=async()=>{}}""", K); time.sleep(3)
    RT = json.load(open(R + '/tools/ikea/real_turn.json')); go = "R=>R.forEach(([t,y,d])=>setTimeout(()=>window.__ikeaEv(btoa(JSON.stringify({type:y,data:d}))),t))"
    ev(go, [r for r in RT if r[0] < 40000]); time.sleep(48); T = ev('__T'); print('   ', T)
    for x in K:
        v = [b for k, b in T if k == x]; chk('follows ' + x[:12], v[:4] == [62, 89, 100, 51] or (v and v[0] in (32, 62) and 100 in v and v[-1] == 1 and v.index(100) < len(v) - 1), v); chk('ends on 1 %, still on', ev('x=>keyIsOn(x)&&keyBri(x)<=1', x), ev('x=>[keyIsOn(x),keyBri(x)]', x))
    chk('group 3 (same lamp) did nothing', not [1 for k, _ in T if k == 'hue:1'], T); chk('dimmed lamps are not toggled, the plug once', ev('__sw') == 1, ev('__sw'))
    ev("__T.length=0"); ev(go, [[0, 'deviceStateChanged', {'id': 'ik-1', 'attributes': {'lightLevel': 44}}]]); time.sleep(1); T = ev('__T'); chk('only the lamp of group 3 changes: group 3', T == [['hue:1', 44]], T)
    ev("__T.length=0;ikeaDevs['ik-2'].attributes.isOn=false"); ev(go, [[0, 'deviceStateChanged', {'id': 'ik-2', 'attributes': {'isOn': True}}], [60, 'deviceStateChanged', {'id': 'ik-2', 'attributes': {'lightLevel': 77}}]]); time.sleep(1); chk('switching on is not a turn', not ev('__T'), ev('__T'))
    ev("ikeaSet('ik-1',{lightLevel:20},true)"); ev("__T.length=0"); ev(go, [[100, 'deviceStateChanged', {'id': 'ik-1', 'attributes': {'lightLevel': 21}}]]); time.sleep(1); chk('dimmed in our app: the others do not follow', not ev('__T'), ev('__T'))
    chk('no errors on the page', not E, E); b.close()
print('\n%d OK, %d wrong' % (ok, bad)); sys.exit(bool(bad))
