# 29.57: Rules (When / Then) run by the phone's house server, with two pretend Tasmotas on the host (10.0.2.2:8181 and :8182)
exec(open('emu/tuya.py').read().split("ST=\"(()=>")[0].replace("log.txt","rules.txt"))
import json as J, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
LOG=[]; ON={}; W=[300.0]
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        port=self.server.server_address[1]; c=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('cmnd',[''])[0]
        if c.startswith(('Power O','Dimmer','CT ','HSB')): LOG.append((port,c,time.time()))
        if c.startswith('Power O'): ON[port]=c.endswith('ON')
        if c.startswith(('Dimmer','CT ','HSB')): ON[port]=True
        s={'POWER':'ON' if ON.get(port) else 'OFF'}
        if port==8182: s.update(Dimmer=50,CT=300)
        o={'StatusSNS':{'ENERGY':{'Power':W[0],'Total':1}} if port==8181 else {},'StatusSTS':s,'StatusNET':{'Mac':'AA:BB:CC:DD:EE:%02d'%(port-8180)}} if c.startswith('Status') else s
        b=J.dumps(o).encode(); self.send_response(200); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
for pt in (8181,8182): threading.Thread(target=ThreadingHTTPServer(('0.0.0.0',pt),H).serve_forever,daemon=True).start()
def cmds(t0,port=8182): return [c for q,c,t in LOG if q==port and t>=t0]
def wait(f,s):
    t=time.time()
    while time.time()-t<s and not f(): time.sleep(.5)
    return f()
DV=[{'ip':'10.0.2.2:8181','friendly':'Washer','name':'w','icon':'plug','mac':'AA:BB:CC:DD:EE:01'},{'ip':'10.0.2.2:8182','friendly':'Desk lamp','name':'l','icon':'bulb','mac':'AA:BB:CC:DD:EE:02'}]
SC=[{'id':'s1','name':'Evening','icon':'sunset','acts':{'10.0.2.2:8182':'on'},'lv':{'10.0.2.2:8182':{'b':30,'w':80}}}]
def nowmin(): h,m,s=map(int,adb('shell','date','+%H:%M:%S').strip().split(':')); return h*60+m,s
def ask(p,js,s=45): p.ev("window.__r='';Promise.resolve(%s).then(r=>window.__r=JSON.stringify(r)).catch(e=>window.__r='E '+e);1"%js); return wait(lambda:p.ev('window.__r'),s) or 'nothing'
try:
    adb('uninstall',PK); log(adb('install','-r','app.apk')); adb('shell','pm','grant',PK,'android.permission.ACCESS_FINE_LOCATION'); adb('shell','pm','grant',PK,'android.permission.POST_NOTIFICATIONS'); adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=Page()
    p.ev("localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_devs',%s);localStorage.setItem('tas_scenes',%s);localStorage.setItem('tas_wiz_loc','{\"lat\":52.4,\"lon\":4.9}');location.reload();1"%(J.dumps(J.dumps(DV)),J.dumps(J.dumps(SC)))); time.sleep(10); p=Page()
    p.ev("openRules();1"); time.sleep(1); t=p.ev("document.getElementById('rulesBody').innerText"); check('house server off: red bar','paused: house server is off' in t and 'Turn on' in t,t); shot('r1_paused')
    p.ev("ruleTurnOn();1"); time.sleep(1); check('no PIN yet: the House server screen opens',p.ev("!document.getElementById('sheetBox').hidden")); p.ev("document.getElementById('hsPin').value='1234';houseToggle(true);closeSheet();1"); time.sleep(2); p.ev("rulesDraw();1"); t=p.ev("document.getElementById('rulesBody').innerText"); check('on: the bar says so','House server is on' in t,t)
    n,s=nowmin(); k=(n+(2 if s>25 else 1))%1440; T='%02d:%02d'%(k//60,k%60)   # made right after switching on, without a restart of the app
    p.ev("saveRules([{id:'r1',on:true,ts:Date.now(),w:{k:'time',T:'%s',D:'1111111'},c:[],t:[{s:'s1'}]}]);1"%T); time.sleep(1); shot('r2_rule'); t0=time.time(); adb('shell','input','keyevent','3'); log('rule at',T,'now',n,s,'(app in the background)')
    wait(lambda:cmds(t0),150); time.sleep(3); n2,s2=nowmin(); c=cmds(t0); check('the scene runs at its minute, brightness and white',c[:2]==['Dimmer 30','CT 327'] and n2-k in (0,1),(c,n2,s2,k))
    adb('shell','am','start','-n',PK+'/.MainActivity'); time.sleep(3); r=ask(p,'rulesAsk()'); check('the page gets what it did','Evening: 1 of 1 done' in r,r); time.sleep(1); p.ev("rulesDraw();1"); shot('r3_done')
    r=ask(p,'rulesAsk(true)'); check('watts and switches for the list','aabbccddee01|w' in r and '"W"' in r and 'Desk lamp' in r,r)
    p.ev("saveRules([{id:'r2',on:true,ts:Date.now(),w:{k:'val',key:'aabbccddee01|w',n:'Washer',op:'lt',v:5,u:'W',m:1},c:[{k:'dev',key:'aabbccddee02|on:1',n:'Desk lamp',s:'off'}],t:[{d:'10.0.2.2:8182',a:'on',m:1}]}]);1"); ON[8182]=False; time.sleep(65); t1=time.time(); check('washing: nothing yet',not cmds(t1-60),cmds(t1-60)); W[0]=1.5
    wait(lambda:cmds(t1),140); c=[(x,round(t-t1)) for q,x,t in LOG if q==8182 and t>=t1]; check('ready for a minute: lamp on',c and c[0][0]=='Power ON' and 28<c[0][1]<125,c); wait(lambda:'Power OFF' in cmds(t1),100); c=[(x,round(t-t1)) for q,x,t in LOG if q==8182 and t>=t1]; check('and off again a minute later',len(c)==2 and c[1][0]=='Power OFF' and 45<c[1][1]-c[0][1]<85,c)
    p.ev("closeRules();editRule('r2');1"); time.sleep(6); shot('r4_edit'); p.ev("closeRuleView();openScenes();1"); time.sleep(1); shot('r5_scenes'); check('back button closes the screens',p.ev("(openRules(),__back(),document.getElementById('rulesView').hidden)"))
    p.ev("houseToggle(false);openRules();1"); time.sleep(4); check('off again: red bar','paused' in p.ev("document.getElementById('rulesBody').innerText"))
except Exception:
    import traceback; log(traceback.format_exc())
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL')); open(OUT+'/crash_rules.txt','w').write(c[-6000:])
