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
try:
    cloud('h264'); dev('3.3'); log(adb('install','-r','app.apk')); adb('shell','pm','grant',PK,'android.permission.ACCESS_FINE_LOCATION'); adb('shell','pm','grant',PK,'android.permission.POST_NOTIFICATIONS'); adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=Page(); log('prefix',p.ev('netPhonePrefix()'))
    p.ev("try{closeSheet()}catch(e){}; openSheet('lsc')"); time.sleep(1); p.ev("(e=>{e.value='AbC123';e.oninput()})(document.getElementById('tuCodeP')); tuyaLogin(); 1"); time.sleep(2); shot('qr'); log('list',wait("(document.querySelector('#lscBox [data-id]')||{}).dataset&&document.getElementById('lscBox').innerText.slice(-330)",30)); shot('list')
    for v in ('3.3','3.4','3.5','3.1'):
        dev(v); p.ev(f"window.netPhonePrefix=()=>'10.0.2.'; lscAdd('{ID}'); 1"); time.sleep(1); r=wait("!lscBusy&&lscMsg.slice(0,150)"); check(v+' added',r[0].startswith('✅'),r); log(v,p.ev("JSON.stringify([lscOf('%s').ip,lscOf('%s').v,lscD('%s')])"%(ID,ID,ID)))
        a=p.ev(f"lscSet('{ID}',true).then(()=>lscIsOn('{ID}'))"); time.sleep(4); b=p.ev("document.querySelector('.lsc-dev').innerText"); s=p.ev(f"JSON.stringify(lscSt['{ID}'])"); c=p.ev(f"lscSet('{ID}',false).then(()=>lscIsOn('{ID}'))"); check(v+' on, watts, off',a is True and c is False and 'W' in b,(a,b.replace('\n',' | '),c,s))
        if v=='3.4': shot('added'); p.ev(f"lscOpen('{ID}');lscTest();1"); time.sleep(7); shot('sheet'); log(p.ev('lscTestTxt')); p.ev("closeSheet()"); time.sleep(1); p.ev("document.querySelector('.lsc-dev').scrollIntoView({block:'center'})"); time.sleep(1); shot('card'); p.ev("openSheet('lsc')")
    log('key in the page?', p.ev("JSON.stringify(localStorage).includes('k3y#')"), p.ev("JSON.stringify(tuyaDevs).includes('k3y#')"))
    plug.kill(); plug.wait(); plug=None; time.sleep(34); check('plug gone = not reachable',p.ev(f"lscUp('{ID}')") is False,p.ev(f"JSON.stringify(lscSt['{ID}'])")); shot('gone')
    p.ev("window.__o=0; appCall('tuyaOut',[],30000).then(()=>__o=1);1"); time.sleep(3); dev('3.1'); time.sleep(20); check('works without a Tuya login',p.ev(f"Tasmota.tuyaReady()===false&&lscUp('{ID}')") is True)
    adb('shell','am','force-stop',PK); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(14); p=Page(); check('after a restart',p.ev(f"lscUp('{ID}')") is True)
except Exception:
    import traceback; log(traceback.format_exc())
if srv: srv.kill()
if plug: plug.kill()
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL')); open(OUT+'/crash.txt','w').write(c[-6000:])
