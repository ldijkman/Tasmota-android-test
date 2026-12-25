exec(open('emu/tuya.py').read().split("ST=\"(()=>")[0].replace("log.txt","plug.txt"))
plug=None
def dev(v):
    global plug
    if plug: plug.kill(); plug.wait(); time.sleep(1)
    plug=subprocess.Popen(['python3','tools/tuya/fake_plug.py'],env=dict(os.environ,PLUG_VER=v),stdout=open(f'{OUT}/plug_{v}.txt','w'),stderr=subprocess.STDOUT); time.sleep(1.5)
ID='bfplug00000000000001'
def wait(js,s=90):
    t=time.time()
    while time.time()-t<s:
        r=p.ev(js)
        if r: return r,round(time.time()-t,1)
        time.sleep(.5)
    return p.ev("lscMsg+' | '+tuyaMsg+' | '+JSON.stringify(lscSt)"),'TIMEOUT'

LAMP='bflamp00000000000001'
def decode(f): return open(f'{OUT}/plug_{f}.txt').read()
def tm(id,n,A,min_ahead,extra=''):
    return f"(()=>{{const d=new Date(Date.now()+{min_ahead}*60000),p=v=>String(v).padStart(2,'0');return appGet(urlFor('lsc:{id}','Timer{n} '+JSON.stringify({{Enable:1,Mode:0,Time:p(d.getHours())+':'+p(d.getMinutes()),Days:'1111111',Action:{A}{extra}}})))}})()"
try:
    cloud('h264'); dev('3.5'); log(adb('install','-r','app.apk')); adb('shell','pm','grant',PK,'android.permission.ACCESS_FINE_LOCATION'); adb('shell','pm','grant',PK,'android.permission.POST_NOTIFICATIONS'); adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=Page(); p.ev("window.netPhonePrefix=()=>'10.0.2.';1")
    p.ev("try{closeSheet()}catch(e){}; openSheet('lsc')"); time.sleep(1); p.ev("(e=>{e.value='AbC123';e.oninput()})(document.getElementById('tuCodeP')); tuyaLogin(); 1"); log('list',wait("[...document.querySelectorAll('#lscBox [data-id]')].map(e=>e.dataset.id).join()",30)); shot('list')
    p.ev(f"lscAdd('{ID}'); 1"); time.sleep(1); r=wait("!lscBusy&&lscMsg.slice(0,150)"); check('plug added',r[0].startswith('✅'),r)
    # times in the plug
    p.ev("closeSheet()"); log(p.ev(f"Promise.all([appGet(urlFor('lsc:{ID}','Timer1 '+JSON.stringify({{Enable:1,Mode:0,Time:'07:00',Days:'0111110',Action:1}}))),appGet(urlFor('lsc:{ID}','Timer2 '+JSON.stringify({{Enable:1,Mode:0,Time:'23:30',Days:'0111110',Action:0}})))]).then(()=>appGet(urlFor('lsc:{ID}','Timers 1'))).then(r=>JSON.stringify(r),e=>'ERR '+e.message)"))
    x=p.ev(f"JSON.stringify([lscOf('{ID}').dv,lscOf('{ID}').dc,lscWhere(lscOf('{ID}'))])"); check('times in the plug','confirmed' in x,x); p.ev(f"openSchedView('lsc:{ID}');1"); time.sleep(3); shot('sched'); p.ev("closeSchedView();1")
    p.ev(f"lscUpd('{ID}',{{ao:10}}); lscAoSave('{ID}').then(()=>window.__a=1,e=>window.__a=e.message);1"); time.sleep(3); check('auto-off in the plug',"'44': 'AQJY'" in decode('3.5'),p.ev('window.__a')); p.ev(f"lscOpen('{ID}');lscTest();1"); time.sleep(9); log(p.ev('lscTestTxt')); p.ev("closeSheet()")
    # the house server on this phone switches at the time
    p.ev(f"lscUpd('{ID}',{{keep:'house',dw:1}});1"); log('house on',p.ev("typeof houseSet"),p.ev("Object.keys(window.Tasmota).length"),[m for m in ('houseSet','houseOn','houseStart') if p.ev(f"typeof Tasmota.{m}")=='function'])
    p.ev("(async()=>{try{Tasmota.houseSet(true,'1234')}catch(e){window.__h=e.message}})();1"); time.sleep(4); log('house',p.ev("JSON.stringify(houseInfo())"),p.ev('window.__h'))
    p.ev(f"lscSet('{ID}',false);1"); time.sleep(2); p.ev(tm(ID,1,1,2)); p.ev(tm(ID,2,0,4)); log(p.ev(f"appGet(urlFor('lsc:{ID}','Timers 1')).then(r=>JSON.stringify(r),e=>'ERR '+e.message)"), p.ev(f"lscWhere(lscOf('{ID}'))")); time.sleep(3)
    check('taken out of the plug',"'42': ''" in decode('3.5')); adb('shell','input','keyevent','3'); t0=time.time(); on=off=0
    while time.time()-t0<330 and not off:
        time.sleep(3); L2=[l for l in decode('3.5').split('\n') if "'dps': {'1':" in l]
        if L2 and 'True' in L2[-1] and not on: on=round(time.time()-t0)
        if on and 'False' in L2[-1]: off=round(time.time()-t0)
    check('house server, app in the background: on and off',on and off and 60<off-on<180,(on,off)); adb('shell','am','start','-n',PK+'/.MainActivity'); time.sleep(6)
    # the lamp
    dev('3.5L'); p.ev("openSheet('lsc');1"); time.sleep(1); p.ev(f"lscAdd('{LAMP}'); 1"); time.sleep(1); r=wait("!lscBusy&&lscMsg.slice(0,150)"); check('lamp added',r[0].startswith('✅'),r); log(p.ev(f"JSON.stringify([lscD('{LAMP}'),lscOf('{LAMP}').sw])"))
    p.ev(f"closeSheet();lscOpen('{LAMP}');1"); time.sleep(2); shot('lamp')
    p.ev(f"for(let i=30;i<=60;i++)setTimeout(()=>lscDo('{LAMP}',{{bri:i}}),(i-30)*40);1"); time.sleep(4); check('sliding brightness, colour kept',"'24': '000703e80258'" in decode('3.5L') ,p.ev(f"JSON.stringify(lscD('{LAMP}'))")); log('messages while sliding',decode('3.5L').count("'24':"))
    p.ev(f"lscDo('{LAMP}',{{ct:0}},true);1"); time.sleep(2); p.ev(f"lscDo('{LAMP}',{{hue:240,sat:100}},true);1"); time.sleep(2); shot('blue'); check('white, blue',"'23': 0" in decode('3.5L') and "'24': '00f003e8" in decode('3.5L'))
    p.ev(f"lscUpd('{LAMP}',{{ao:5}});lscSet('{LAMP}',false);1"); time.sleep(2); p.ev(f"lscSet('{LAMP}',true);1"); time.sleep(4); check('auto-off in the lamp',"'26': 300" in decode('3.5L'))
    log(p.ev(f"Promise.all([appGet(urlFor('lsc:{LAMP}','Timer1 '+JSON.stringify({{Enable:1,Mode:0,Time:'07:15',Days:'1111111',Action:1,Bri:40}}))),appGet(urlFor('lsc:{LAMP}','Timer2 '+JSON.stringify({{Enable:1,Mode:0,Time:'22:45',Days:'1111111',Action:0}})))]).then(()=>appGet(urlFor('lsc:{LAMP}','Timers 1'))).then(r=>JSON.stringify(r),e=>'ERR '+e.message)")); x=p.ev(f"JSON.stringify([lscOf('{LAMP}').dv,lscOf('{LAMP}').dc,lscOf('{LAMP}').s12,lscWhere(lscOf('{LAMP}'))])"); check('times in the lamp (second form after a refusal)','confirmed' in x and '"31":"AAEBfwEWLQAAAAABAAA="' in x,x)
    p.ev("closeSheet();openTiles();1"); time.sleep(3); shot('tiles'); p.ev("closeTiles();document.querySelector('.lsc-dev.dimmable').scrollIntoView({block:'center'});1"); time.sleep(2); shot('cards'); p.ev(f"lscEdit('{LAMP}');1"); time.sleep(2); shot('edit'); log('key in the page?', p.ev("JSON.stringify(localStorage).includes('k3y#')"))
except Exception:
    import traceback; log(traceback.format_exc())
if srv: srv.kill()
if plug: plug.kill()
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL')); open(OUT+'/crash.txt','w').write(c[-6000:])
