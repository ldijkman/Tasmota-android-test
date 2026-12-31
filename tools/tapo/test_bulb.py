# Tapo bulb (L530): schedules with brightness + auto-off by its countdown, in the demo (needs /tmp/demo/index.html, see CLAUDE.md "Testing locally")
import json
from playwright.sync_api import sync_playwright
ok=bad=0
def T(n,c,x=''):
    global ok,bad
    if c: ok+=1
    else: bad+=1
    print('OK ' if c else 'BAD',n,x if not c else '',flush=True)
L='5c628b112297'; B='5c628b112296'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); c=b.new_context(viewport={'width':360,'height':780},device_scale_factor=2,timezone_id='Europe/Amsterdam'); pg=c.new_page(); er=[]; pg.on('pageerror',lambda e:er.append(str(e)))
    pg.goto('file:///tmp/demo/index.html'); pg.wait_for_timeout(4500); E=pg.evaluate
    # mode: '' = takes all; 'noauto' = refuses "auto"; 'full' = refuses an On without a brightness (the demo answers -1003 to broken text)
    E("""()=>{ window.Q=[]; window.mode=''; const t=Tasmota.tapo.bind(Tasmota); Tasmota.tapo=(ip,pr,j,id)=>{ const q=JSON.parse(j), d=(q.params||{}).desired_states; Q.push(q); const no=/(add|edit)_schedule/.test(q.method)&&d&&d.on&&(mode==='noauto'&&'auto' in d||mode==='full'&&d.brightness==null); t(ip,pr,no?'{':j,id); };
      window.ask=(m,q,pr)=>tapoAsk(tapoOf(m),q,pr); window.rules=async m=>(await tapoRules(tapoOf(m))); }""")
    pg.wait_for_function("devSched['tapo:%s']"%L,timeout=20000); pg.wait_for_timeout(500)
    card=lambda m: pg.inner_text(f'[data-tapo="{m}"]').replace('\n',' ')
    ds=lambda i: E(f"rules('{L}').then(r=>r[{i}]&&r[{i}].desired_states)")
    T('card: next time, with the brightness when it is an On','next: on 40 %' in card(L) or 'next: off' in card(L),card(L))
    def openS(m): E(f"openSchedView('tapo:{m}')"); pg.wait_for_function("schedIp===devNow()&&!document.getElementById('schedView').hidden",timeout=9000); pg.wait_for_timeout(900)
    def setS(n,en,days,on,off,mo=0,mf=0,bri=''): E("""([n,en,days,on,off,mo,mf,bri])=>{ setSlot('on'+n,{Mode:mo,Time:on}); setSlot('off'+n,{Mode:mf,Time:off}); document.getElementById('en'+n).checked=en; [...days].forEach((c,i)=>document.getElementById(`d${n}_${i}`).checked=c==='1'); document.getElementById('bri'+n).value=bri; }""",[n,en,days,on,off,mo,mf,bri])
    def save(): E("Q.length=0"); E("doSaveTimers()"); pg.wait_for_timeout(500); return pg.inner_text('#msg')
    wr=lambda: [q for q in E('Q') if 'schedule' in q['method'] and not q['method'].startswith('get')]
    openS(L); pg.evaluate("closeSheet()"); T('brightness row shows',E("!document.getElementById('brirow1').hidden")); T('40 % read',E("document.getElementById('bri1').value")=='40'); T('line says: in the lamp','Kept in the lamp itself' in pg.inner_text('#schedRelayNote'),pg.inner_text('#schedRelayNote')); pg.screenshot(path='/tmp/b1.png')
    m=save(); T('nothing changed: nothing written','saved' in m and not wr(),(m,wr()))
    setS(1,True,'1111111','00:30','22:30',2,0,'20'); m=save(); T('other brightness: one edit, white kept','saved' in m and len(wr())==1 and ds(0)=={'auto':False,'brightness':20,'color_temp':2700,'hue':0,'on':True,'saturation':0},(m,wr(),ds(0)))
    E(f"tapoSet('{L}',{{on:true,hue:240,sat:100}},true)"); pg.wait_for_timeout(600)
    setS(2,True,'0111110','07:00','08:00',0,0,'5'); m=save(); T('new one: in the colour of now','saved' in m and ds(2)=={'auto':False,'brightness':5,'color_temp':0,'hue':240,'on':True,'saturation':100} and ds(3)=={'on':False},(m,ds(2),ds(3)))
    setS(3,True,'1000001','10:00','11:00'); m=save(); T('keep as it was = only on','saved' in m and ds(4)=={'on':True},(m,ds(4)))
    setS(2,True,'0111110','07:00','08:00',0,0,''); m=save(); T('brightness back to keep','saved' in m and ds(2)=={'on':True},(m,ds(2)))
    E("mode='noauto'"); setS(4,True,'1111111','12:00','12:10',0,0,'60'); m=save(); T('bulb that refuses "auto": tried without','saved' in m and ds(6)=={'brightness':60,'color_temp':0,'hue':240,'on':True,'saturation':100},(m,ds(6)))
    E("mode='full'"); setS(5,True,'1111111','13:00','13:10'); m=save(); d=ds(8); T('bulb that wants a brightness: gets the one of now','saved' in m and d and d['brightness']==60,(m,d)); E("mode=''")
    n=E(f"rules('{L}').then(r=>r.length)"); T('10 rules, no doubles',n==10,n)
    # 37 % from the Tapo app
    E(f"rules('{L}').then(r=>ask('{L}','edit_schedule_rule',{{...r[0],desired_states:{{...r[0].desired_states,brightness:37,transition_period:1800000}}}}))"); E("closeSchedView()"); pg.wait_for_timeout(1300); openS(L)
    T('37 % from the Tapo app shows',E("document.getElementById('bri1').value")=='37'); m=save(); T('and stays',not [q for q in wr() if q['params'].get('s_type')=='sunset'] and ds(0)['brightness']==37,wr())
    setS(1,True,'1111111','00:45','22:30',2,0,'37'); m=save(); T('other time: its fade and colour stay',ds(0)['transition_period']==1800000 and ds(0)['color_temp']==2700,ds(0))
    E("copyIp='tapo:%s'"%B); T('can copy from a bulb',E("hueCopyDevs().some(d=>d.ip==='tapo:%s')"%L)); E("closeSchedView()"); pg.wait_for_timeout(900)
    openS(B); T('plug: no brightness row',E("document.getElementById('brirow1').hidden")); E("closeSchedView()"); pg.wait_for_timeout(900)
    # auto-off
    cd=lambda: E(f"ask('{L}','get_countdown_rules',{{start_index:0}}).then(r=>r.rule_list.filter(q=>q.enable).map(q=>[q.delay,q.desired_states.on]))")
    E(f"tapoSet('{L}',{{on:false}},true)"); pg.wait_for_timeout(700); E(f"tapoLightOpen('{L}')"); pg.wait_for_selector('#ltAo'); pg.select_option('#ltAo','30'); pg.wait_for_timeout(700); pg.locator('#ltAo').scroll_into_view_if_needed(); pg.screenshot(path='/tmp/b2.png'); T('off: nothing counts yet',cd()==[],cd())
    E("closeSheet()"); E(f"tapoToggle('{L}')"); pg.wait_for_timeout(1500); T('switched on: the bulb counts',cd()==[[1800,False]],cd()); T('card counts down','off in 29:' in card(L) or 'off in 30:' in card(L),card(L)); pg.locator(f'[data-tapo="{L}"]').scroll_into_view_if_needed(); pg.screenshot(path='/tmp/b3.png')
    E("Q.length=0"); E(f"tapoSet('{L}',{{on:true,bri:33}})"); pg.wait_for_timeout(800); T('other brightness does not start it again',not [q for q in E('Q') if 'add_countdown' in q['method']])
    E(f"tapoToggle('{L}')"); pg.wait_for_timeout(1000); T('switched off: stops',cd()==[] and not E(f"tapoOf('{L}').ci"),cd())
    E(f"tapoToggle('{L}')"); pg.wait_for_timeout(1000); E(f"ask('{L}','set_device_info',{{device_on:false}})"); pg.wait_for_timeout(200); E("tapoLoad()"); pg.wait_for_timeout(900); T('switched off in the Tapo app: ours stops too',cd()==[] and not E(f"tapoOf('{L}').ci"),cd())
    E(f"tapoUpd('{L}',{{ao:0.05}})"); E(f"tapoToggle('{L}')"); pg.wait_for_timeout(5500); T('at 0 it is off',E(f"ask('{L}','get_device_info').then(r=>r.device_on)") is False)
    E(f"tapoUpd('{L}',{{ao:30}})"); E(f"tapoSet('{L}',{{on:true}},true)"); pg.wait_for_timeout(900); E(f"tapoAoSet('{L}',0)"); pg.wait_for_timeout(900); T('auto-off off while it counts: stops, lamp stays on',cd()==[] and E(f"tapoIsOn('{L}')"),cd()); T('card says nothing any more','off in' not in card(L) and 'auto-off' not in card(L),card(L))
    T('no wide page',E("document.documentElement.scrollWidth<=innerWidth")); T('no errors',not er,er); b.close()
print(ok,'OK',bad,'BAD')
