# 29.36: LSC / Tuya through the phone's house server: a browser on another device logs in, adds, switches, sets times
exec(open('emu/tuya.py').read().split("ST=\"(()=>")[0].replace("log.txt","house.txt"))
plug=None
def dev(v):
    global plug
    plug=subprocess.Popen(['python3','tools/tuya/fake_plug.py'],env=dict(os.environ,PLUG_VER=v),stdout=open(f'{OUT}/house_{v}.txt','w'),stderr=subprocess.STDOUT); time.sleep(1.5)
ID='bfplug00000000000001'
try:
    cloud('h264'); dev('3.5'); adb('uninstall',PK); log(adb('install','-r','app.apk')); adb('shell','pm','grant',PK,'android.permission.ACCESS_FINE_LOCATION'); adb('shell','pm','grant',PK,'android.permission.POST_NOTIFICATIONS'); adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=Page()
    p.ev("openSheet('house');1"); time.sleep(1); p.ev("document.getElementById('hsPin').value='1234';houseToggle(true);closeSheet();1"); time.sleep(2); p.ev("location.reload();1"); time.sleep(6); time.sleep(3); log('house',p.ev("JSON.stringify(houseInfo())")); log(adb('forward','tcp:8800','tcp:8800'))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome'); c=b.new_context(viewport={'width':900,'height':950}); c.add_init_script("localStorage.setItem('tas_tips_seen','1')"); g=c.new_page(); er=[]; g.on('pageerror',lambda e:er.append(str(e)))
        g.goto('http://127.0.0.1:8800/'); g.wait_for_timeout(4000); g.evaluate("window.netPhonePrefix=()=>'10.0.2.'"); log(g.evaluate("JSON.stringify([__PC.version,__PC.lsc,Tasmota.tuyaReady()])"))
        g.evaluate("openSheet('lsc')"); g.wait_for_timeout(800); g.fill('#tuCodeP','AbC123'); g.evaluate("void tuyaLogin()"); g.wait_for_function("document.getElementById('lscBox').innerText.includes('LSC Power Plug')",timeout=60000); check('browser: login + list',True)
        g.evaluate("i=>lscAdd(i)",ID); L_=g.evaluate("lscList()"); check('browser: plug added',len(L_)==1 and L_[0]['ip']=='10.0.2.2',[L_,g.evaluate("lscMsg")]); g.screenshot(path=OUT+'/house1.png'); g.evaluate("closeSheet()"); g.wait_for_timeout(1500)
        g.evaluate("i=>lscSet(i,true)",ID); g.wait_for_timeout(2500); check('browser: on, watts',g.evaluate("i=>lscSt[i].ok&&lscSt[i].D['1']===true&&lscSt[i].D['19']>0",ID),g.evaluate("JSON.stringify(lscSt)")); check('no key in the page','k3y#' not in g.evaluate("JSON.stringify(localStorage)"))
        g.evaluate("async m=>{const T=(t,a)=>({E:1,M:0,T:t,D:'1111111',A:a,B:0});lscUpd(m,{t:{1:T('05:00',1),2:T('06:30',0)},dw:1});await lscPush(m)}",ID); check('browser: times in the plug','confirmed' in g.evaluate("i=>lscOf(i).dc",ID),g.evaluate("i=>JSON.stringify(lscOf(i))",ID))
        time.sleep(8); x=p.ev("JSON.stringify(lscList().map(x=>[x.m,x.ip,x.t]))"); check('the phone itself has it too',ID in x and '05:00' in x,x); p.ev(f"lscUpd('{ID}',{{n:'Boiler'}});1"); g.wait_for_timeout(8000); check('a change on the phone shows in the browser',g.evaluate("lscList()[0].n")=='Boiler')
        g.evaluate("i=>lscSet(i,false)",ID); time.sleep(1); hm=adb('shell','date','+%H:%M:%S').strip(); t0=time.time(); H,M,S=map(int,hm.split(':')); n=2 if S>30 else 1; k=(H*60+M+n)%1440
        g.evaluate("async([m,t])=>{lscUpd(m,{keep:'house',t:{1:{E:1,M:0,T:t,D:'1111111',A:1,B:0}},dw:1});await lscPush(m)}",[ID,'%02d:%02d'%(k//60,k%60)]); log(g.evaluate("i=>lscWhere(lscOf(i))",ID)); check('not before its time',g.evaluate("async i=>(await lscCall(lscOf(i))).dps['1']",ID) is False)
        while time.time()-t0<n*60-S+4: time.sleep(.3)
        check('house server phone: on within 4 s of the minute',g.evaluate("async i=>(await lscCall(lscOf(i))).dps['1']",ID) is True,(hm,k))
        g.evaluate("Tasmota.tuyaOut('x')"); g.wait_for_timeout(1500); check('log out from another device: refused',g.evaluate("Tasmota.tuyaReady()") and p.ev("Tasmota.tuyaReady()")); log('page errors',er); g.screenshot(path=OUT+'/house2.png'); b.close()
except Exception:
    import traceback; log(traceback.format_exc())
if srv: srv.kill()
if plug: plug.kill()
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL')); open(OUT+'/crash_house.txt','w').write(c[-6000:])
