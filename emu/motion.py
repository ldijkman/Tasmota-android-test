# 29.68: motion sensors through the phone's house server: pretend IKEA hub (10.0.2.2:8443, websocket) + Hue Bridge (10.0.2.2:8183)
exec(open('emu/rules.py').read().split("def nowmin()")[0].replace("rules.txt","motion.txt"))
import sys; sys.path.insert(0,'emu'); import fake_box
B=fake_box.start(8183,'0.0.0.0')
def ask(p,js,s=45): p.ev("window.__r='';Promise.resolve(%s).then(r=>window.__r=JSON.stringify(r)||'null').catch(e=>window.__r='E '+e);1"%js); return wait(lambda:p.ev('window.__r'),s) or 'nothing'
def quick(f,s=8):
    t=time.time()
    while time.time()-t<s and not f(): time.sleep(.02)
    return round(time.time()-t,2) if f() else None
def rule(i,key,t,**w): return dict(id=i,on=True,ts=int(time.time()*1000),w=dict(dict(k='sw',key=key,n='x',s='on',m=0),**w),c=[],t=t)
def save(p,*r): p.ev("saveRules(%s);1"%J.dumps(list(r)))
try:
    adb('uninstall',PK); log(adb('install','-r','app.apk')); adb('shell','pm','grant',PK,'android.permission.ACCESS_FINE_LOCATION'); adb('shell','pm','grant',PK,'android.permission.POST_NOTIFICATIONS'); adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=Page()
    p.ev("localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_devs',%s);localStorage.setItem('tas_hue','{\"ip\":\"10.0.2.2:8183\",\"key\":\"k\",\"lat\":52,\"lon\":5}');localStorage.setItem('tas_ikea','{\"ip\":\"10.0.2.2\"}');location.reload();1"%J.dumps(J.dumps(DV))); time.sleep(8); p=Page()
    log(ask(p,"appCall('ikeaPairStart',['10.0.2.2'],20000)"),ask(p,"appCall('ikeaPairFinish',['10.0.2.2'],20000)")); p.ev("ikeaP=null;ikeaLoad(false);hueLoad(false);1"); time.sleep(4); t=p.ev("document.getElementById('scanList').innerText").replace('\xa0',' '); check('cards: Hall, Cellar, Front door, Stairs',all(x in t for x in ('Hall','Cellar','Front door','Stairs','No motion','Closed','40 lx','21.5')),t); p.ev("document.querySelector('[data-hue-s]').scrollIntoView();1"); shot('m1_cards')
    p.ev("openSheet('house');1"); time.sleep(1); p.ev("document.getElementById('hsPin').value='1234';houseToggle(true);closeSheet();1"); time.sleep(3); r=ask(p,'rulesAsk(true)'); check('the sensors are in the list',all(x in r for x in ('ikea:oc_2|motion','ikea:oc_2|lux','ikea:v1|motion','ikea:d1|open','hue:s5|motion','hue:s5|t')) and 'ikea:oc_1' not in r,r)
    LT=[{'d':'10.0.2.2:8182','a':'on','m':1}]; p.ev("openRules();editRule(null);1"); time.sleep(1); p.ev("document.querySelector('[data-kind=mot]').click();1"); time.sleep(8); shot('m2_form'); p.ev("closeRuleView();1")
    save(p,rule('a','ikea:oc_2|motion',LT)); check('the hub is listened to',bool(wait(lambda:B.socks,15))); time.sleep(5); adb('shell','input','keyevent','3'); time.sleep(6); n=len(B.asked); t0=time.time(); B.ikea('oc_2',isDetected=True); q=quick(lambda:cmds(t0)); check('IKEA motion, app in the background: lamp on within a second',q is not None and q<1.2,q); log('ikea seconds',q)
    time.sleep(40); check('still motion after 40 s: on',ON.get(8182)); time.sleep(45); check('still motion after 85 s (1 min rule): stays on',ON.get(8182) and 'Power OFF' not in cmds(t0),cmds(t0)); B.ikea('oc_2',isDetected=False); t1=time.time(); check('off a minute after the motion stopped',bool(wait(lambda:'Power OFF' in cmds(t1),95)) and 45<time.time()-t1<90,(cmds(t1),time.time()-t1))
    adb('shell','am','start','-n',PK+'/.MainActivity'); time.sleep(3); save(p,rule('b','hue:s5|motion',LT)); time.sleep(8); check('the hub is let go',not B.socks,B.socks); t0=time.time(); B.hue(True); q=quick(lambda:cmds(t0)); check('Hue motion: lamp on within 2 seconds',q is not None and q<2.2,q); log('hue seconds',q); B.hue(False)
    save(p,rule('c','ikea:d1|open',[{'d':'10.0.2.2:8181','a':'on'}])); wait(lambda:B.socks,15); time.sleep(4); t0=time.time(); B.ikea('d1',isOpen=True); q=quick(lambda:cmds(t0,8181)); check('door opens',q is not None and q<1.2,q);
    time.sleep(1); p.ev("rulesAsk().then(rulesDraw);1"); time.sleep(3); shot('m3_rules'); r=ask(p,'rulesAsk()'); check('the page says it ran','switched' in r,r)
    p.ev("houseToggle(false,false,true);1"); time.sleep(6); n=len(B.asked); check('house server off: hub let go',not B.socks,B.socks)
except Exception:
    import traceback; log(traceback.format_exc())
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL')); open(OUT+'/crash_motion.txt','w').write(c[-6000:])
