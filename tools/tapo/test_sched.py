# Tapo schedules + auto-off in the demo (needs /tmp/demo/index.html, see CLAUDE.md "Testing locally")
from playwright.sync_api import sync_playwright
ok=bad=0
def T(n,c,x=''):
    global ok,bad
    if c: ok+=1
    else: bad+=1
    print('OK ' if c else 'BAD',n,x if not c else '')
A='5c628b112295'; B='5c628b112296'; L='5c628b112297'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); c=b.new_context(viewport={'width':360,'height':780},device_scale_factor=2,timezone_id='Europe/Amsterdam'); pg=c.new_page(); er=[]; pg.on('pageerror',lambda e:er.append(str(e)))
    pg.goto('file:///tmp/demo/index.html'); pg.wait_for_timeout(4500); E=pg.evaluate
    E("""()=>{ window.Q=[]; window.fail=null; const t=Tasmota.tapo.bind(Tasmota); Tasmota.tapo=(ip,pr,j,id)=>{ const q=JSON.parse(j); Q.push(q.method); if(fail&&fail(q,ip)) return t('1.2.3.4',pr,j,id); t(ip,pr,j,id); };
      window.ask=(m,q,pr)=>tapoAsk(tapoOf(m),q,pr); window.rules=async m=>(await tapoRules(tapoOf(m))).map(r=>[r.id,r.enable?1:0,r.s_type,r.s_type=='normal'?r.s_min:r.time_offset,r.week_day,r.desired_states.on?1:0].join(' ')); }""")
    pg.wait_for_function("devSched['tapo:%s']&&devSched['tapo:%s']"%(A,B),timeout=20000); pg.wait_for_timeout(400)
    card=lambda m: pg.inner_text(f'[data-tapo="{m}"]').replace('\n',' ')
    T('card shows the next time','next:' in card(A) and 'next:' in card(B),card(A)+card(B)); T('lamp: next time too','next:' in card(L),card(L))
    T('sunset time worked out',E(f"devSched['tapo:{B}'].set")>900,E(f"devSched['tapo:{B}'].set"))
    T('Today view has them',E("dayEvents(0).concat(dayEvents(1),dayEvents(2)).some(e=>e.ip==='tapo:%s')"%B))
    def openS(m): E(f"openSchedView('tapo:{m}')"); pg.wait_for_function("schedIp===devNow()&&!document.getElementById('schedView').hidden",timeout=9000); pg.wait_for_timeout(900)
    slot=lambda n: E(f"[document.getElementById('en{n}').checked,daysStr({n}),JSON.stringify(slotValues('on{n}')),JSON.stringify(slotValues('off{n}'))].join('|')")
    openS(A); T('8 schedules',E("document.querySelectorAll('#schedList .sched').length")==8)
    T('schedule 1 read',slot(1)=='true|0111110|{"mode":0,"time":"06:45"}|{"mode":0,"time":"07:30"}',slot(1)); T('schedule 2 empty',slot(2).startswith('false|'),slot(2))
    T('line says: in the plug','Kept in the plug itself' in pg.inner_text('#schedRelayNote'),pg.inner_text('#schedRelayNote')); T('no location button',E("document.getElementById('locBtn').style.display")=='none'); T('plug clock',E("Math.abs(tasClock-Date.now())")<90000)
    pg.screenshot(path='/tmp/s1.png')
    def setS(n,en,days,on,off,mo=0,mf=0): E("""([n,en,days,on,off,mo,mf])=>{ setSlot('on'+n,{Mode:mo,Time:on}); setSlot('off'+n,{Mode:mf,Time:off}); document.getElementById('en'+n).checked=en; [...days].forEach((c,i)=>document.getElementById(`d${n}_${i}`).checked=c==='1'); }""",[n,en,days,on,off,mo,mf])
    def save(): E("Q.length=0"); E("doSaveTimers()"); pg.wait_for_timeout(300); return pg.inner_text('#msg')
    m=save(); T('save, nothing changed: nothing written','saved' in m and not [q for q in E('Q') if 'add' in q or 'edit' in q or 'remove' in q],(m,E('Q')))
    # all 8
    for n in range(2,9): setS(n,True,'1111111',f'{8+n:02d}:00',f'{8+n:02d}:30')
    setS(3,True,'1000001','-01:30','00:20',2,2); m=save(); R=E(f"rules('{A}')")
    T('8 pairs = 16 rules',len(R)==16 and 'saved' in m,(m,R)); T('sunset -90 / +20 on Sat + Sun',any(x.endswith('sunset -90 65 1') for x in R) and any(x.endswith('sunset 20 65 0') for x in R),R); T('no location warning','⚠' not in pg.inner_text('#schedRelayNote'))
    E("closeSchedView()"); pg.wait_for_timeout(1200); openS(A); T('read back after reopen',slot(3)=='true|1000001|{"mode":2,"time":"-01:30"}|{"mode":2,"time":"00:20"}' and slot(8).startswith('true|1111111|{"mode":0,"time":"16:00"}'),slot(3)+slot(8))
    # change one, switch one off, clear one
    setS(2,True,'0111110','10:05','10:35'); setS(4,False,'1111111','12:00','12:30'); setS(5,False,'0000000','13:00','13:30'); m=save(); R=E(f"rules('{A}')"); q=E('Q')
    T('only what changed',q.count('edit_schedule_rule')==4 and q.count('add_schedule_rule')==0 and q.count('remove_schedule_rules')==1,q); T('inactive keeps its times',len(R)==14 and any(' 0 normal 720 127 1' in x for x in R),R)
    E("closeSchedView()"); pg.wait_for_timeout(1200); openS(A); T('order kept',slot(4)=='false|1111111|{"mode":0,"time":"12:00"}|{"mode":0,"time":"12:30"}' and slot(5).startswith('false|0000000') and slot(6).startswith('true|1111111|{"mode":0,"time":"14:00"}'),slot(4)+slot(5)+slot(6))
    # two times change places
    setS(6,True,'1111111','14:30','14:00'); m=save(); R=E(f"rules('{A}')"); T('on and off change places','saved' in m and any(x.endswith('normal 870 127 1') for x in R) and any(x.endswith('normal 840 127 0') for x in R) and len(R)==14,(m,R))
    # the same moment
    setS(5,True,'1111111','15:00','15:10'); m=save(); R=E(f"rules('{A}')"); T('same moment: clear message','schedule 5: the plug refuses two times at the same moment' in m,m); T('no On without Off left',len(R)==14 and not any('normal 910' in x for x in R),R)
    setS(5,True,'1111111','13:01','13:11'); m=save(); T('better times: saved','saved' in m and len(E(f"rules('{A}')"))==16,m)
    setS(3,True,'1000001','-07:00','00:20',2,2); m=save(); T('more than 6 hours from the sun','at most 6 hours' in m,m); setS(3,True,'1000001','-01:30','00:20',2,2)
    # the Off cannot be written: the On goes too
    setS(5,False,'0000000','00:00','00:00'); save(); setS(5,True,'1111111','03:00','04:00'); E("()=>{fail=q=>q.method==='add_schedule_rule'&&!q.params.desired_states.on}"); E("doSaveTimers()"); pg.wait_for_timeout(2600); m=pg.inner_text('#msg'); E("()=>{fail=null}"); R=E(f"rules('{A}')"); T('Off fails: On is taken back','not reachable' in m and not any('normal 180' in x for x in R),(m,R))
    E("()=>{fail=()=>true}"); E("doSaveTimers()"); pg.wait_for_timeout(2600); T('plug away: says so','not reachable' in pg.inner_text('#msg'),pg.inner_text('#msg')); E("()=>{fail=null}")
    E("closeSchedView()"); pg.wait_for_timeout(1500)
    # made in the Tapo app
    E(f"""async()=>{{ const m='{B}', z={{enable:true,mode:'repeat',week_day:127,s_type:'normal',time_offset:0,e_min:0,e_type:'normal',e_action:'none',day:1,month:1,year:2026}}; await ask(m,'add_schedule_rule',{{...z,s_min:60,desired_states:{{on:true}}}}); await ask(m,'add_schedule_rule',{{...z,s_min:500,mode:'once',week_day:0,desired_states:{{on:false}}}});
      await ask(m,'add_schedule_rule',{{...z,s_min:600,week_day:62,desired_states:{{on:false}}}}); await ask(m,'add_schedule_rule',{{...z,s_min:540,week_day:62,desired_states:{{on:true}}}}); }}""")
    openS(B); t=pg.inner_text('#schedRelayNote'); T('pair from the Tapo app shows',slot(2)=='true|0111110|{"mode":0,"time":"09:00"}|{"mode":0,"time":"10:00"}',slot(2)); T('others are named','on at 01:00' in t and 'off at 08:20 (once)' in t and 'leaves them alone' in t,t); pg.screenshot(path='/tmp/s2.png')
    m=save(); T('Save leaves them alone',len(E(f"rules('{B}')"))==6 and 'saved' in m,E(f"rules('{B}')"))
    E("copyIp='tapo:%s'"%B); T('can copy from the other plug',E("hueCopyDevs().some(d=>d.ip==='tapo:%s')"%A)); E("closeSchedView()"); pg.wait_for_timeout(1000)
    # auto-off
    E(f"tapoLightOpen('{B}')"); pg.wait_for_selector('#ltAo'); pg.select_option('#ltAo','30'); pg.wait_for_timeout(900); T('auto-off written',E(f"ask('{B}','get_auto_off_config').then(r=>r.enable+' '+r.delay_min)")=='true 30')
    pg.locator('#ltAo').scroll_into_view_if_needed(); pg.screenshot(path='/tmp/s3.png'); pg.wait_for_timeout(1500); E("closeSheet()"); pg.wait_for_timeout(600); T('card counts down','off in 29:' in card(B) or 'off in 30:' in card(B),card(B)); pg.locator(f'[data-tapo="{A}"]').scroll_into_view_if_needed(); pg.wait_for_timeout(200); pg.screenshot(path='/tmp/s4.png')
    E(f"tapoLightOpen('{B}')"); pg.wait_for_selector('#ltAo'); pg.select_option('#ltAo','0'); pg.wait_for_timeout(2500); E("closeSheet()"); pg.wait_for_timeout(500); T('auto-off off again','off in' not in card(B) and 'auto-off' not in card(B),card(B))
    T('other cards still work',E("""async()=>{ openSchedView(loadDevs()[0].ip); await new Promise(r=>setTimeout(r,1500)); const t=schedIp===devNow(); closeSchedView(); return t; }"""))
    T('no wide page',E("document.documentElement.scrollWidth<=innerWidth")); T('no errors',not er,er); b.close()
print(ok,'OK',bad,'BAD')
