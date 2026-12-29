exec(open('emu/tuya.py').read().split("ST=\"(()=>")[0].replace("log.txt","pin.txt"))
import re
fd=subprocess.Popen(['python3','-u','emu/fake_doors.py'],stdout=open(OUT+'/fake_doors.txt','w'),stderr=subprocess.STDOUT); time.sleep(3)
said=lambda: open(OUT+'/fake_doors.txt').read()
def ui():
    adb('shell','uiautomator','dump','/sdcard/u.xml'); return adb('shell','cat','/sdcard/u.xml')
def find(rx,s=20):
    t=time.time()
    while time.time()-t<s:
        x=ui()
        for n in re.findall(r'<node [^>]*>',x):
            if re.search(r'(?:text|content-desc)="(?:%s)"'%rx,n,re.I): return [ (int(a)+int(b))//2 for a,b in zip(*[iter([v for q in [re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',n).groups()] for v in (q[0],q[2],q[1],q[3])])]*2)]
        time.sleep(1)
    return None
def tap(rx,s=20):
    f=find(rx,s)
    if f: adb('shell','input','tap',str(f[0]),str(f[1]))
    return bool(f)
top=lambda: (re.findall(r'(?:topResumedActivity|mResumedActivity|ResumedActivity)[=:].*',adb('shell','dumpsys','activity','activities')) or ['?'])[0][:160]
def page():
    for _ in range(15):
        try: return Page()
        except Exception: time.sleep(2)
def addit(): return tap('add automatically',4) or tap('add to home screen')
def swipe():
    w,h=map(int,re.findall(r'(\d+)x(\d+)',adb('shell','wm','size'))[-1]); adb('shell','input','swipe',str(int(w*.9)),str(h//2),str(int(w*.1)),str(h//2),'200'); time.sleep(3)
def home(): adb('shell','input','keyevent','3'); time.sleep(3)
try:
    log(adb('install','-r','app.apk'))
    for q in ('ACCESS_FINE_LOCATION','POST_NOTIFICATIONS'): adb('shell','pm','grant',PK,'android.permission.'+q)
    adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=page()
    p.ev("window.__r='';appCall('netScan',['10.0.2.1-20'],120000).then(r=>{netLast=r;__r=JSON.stringify(r)},e=>__r='ERR '+e.message);1"); t=time.time(); r=''
    while not r and time.time()-t<90: time.sleep(1); r=p.ev('__r')
    log(round(time.time()-t),'s',r); d=[x for x in json.loads(r)['devices'] if x['ip']=='10.0.2.2'][0]
    check('scan finds camera + house server',d.get('stream')=='http://10.0.2.2:8080/stream' and d.get('cam')=='Garden' and d.get('house')=='http://10.0.2.2:8800/',d)
    p.ev("window.__r='';window.__t0=Date.now();appCall('netScan',['10.0.2.x'],120000).then(r=>__r=(Date.now()-__t0)+' ms, '+r.devices.length,e=>__r='ERR '+e.message);1"); r=''
    while not r and time.time()-t<200: time.sleep(1); r=p.ev('__r')
    log('whole range',r)
    check('pinCan',p.ev('Tasmota.pinCan()') is True); p.ev("openSheet('net');camAddUrl('Garden','http://10.0.2.2:8080/stream');netRender();1"); time.sleep(1); p.ev("[...document.querySelectorAll('.net-btn')].find(b=>/Home screen/.test(b.textContent)).scrollIntoView({block:'center'});1"); time.sleep(1); shot('scan')
    p.ev("pinCamIp('10.0.2.2');1"); time.sleep(3); shot('ask_cam'); check('Android asks, icon added (camera)',addit()); time.sleep(4)
    p=page(); p.ev("pinHouse('10.0.2.2');1"); time.sleep(1); p.ev("document.getElementById('askIn').value='House Pi';document.getElementById('confirmYes').click();1"); time.sleep(3); shot('ask_house'); check('icon added (house)',addit()); time.sleep(4)
    home(); time.sleep(2); shot('home'); 
    if not find('Garden',8): swipe(); shot('home2')
    check('tap the camera icon, app was open',tap('Garden')); time.sleep(5); p=page(); r=p.ev("(document.querySelector('#camView .cam-h b')||{}).textContent+' '+(document.querySelector('#camView .cam-img')||{}).naturalWidth"); check('live camera shows',r=='📷 Garden 320',r); shot('cam_warm')
    adb('shell','am','force-stop',PK); home()
    if not find('Garden',6): swipe()
    check('tap the camera icon, app was closed',tap('Garden')); time.sleep(14); p=page(); r=p.ev("(document.querySelector('#camView .cam-h b')||{}).textContent+' '+(document.querySelector('#camView .cam-img')||{}).naturalWidth"); check('live camera after a cold start',r=='📷 Garden 320',r); shot('cam_cold')
    home()
    if not find('House Pi',6): swipe()
    n=said().count('8800 /\n'); check('tap the house icon',tap('House Pi')); time.sleep(8); log(top()); shot('house'); check('a browser opens it',PK not in top(),(top(),said().count('8800 /\n')-n))
    adb('shell','am','start','-a','android.intent.action.VIEW','-d',"'tasmotascan://cam?u=http%3A%2F%2F1.2.3.4%2Fx&n=Nope'"); time.sleep(5); p=page(); check('a link with an unknown camera opens nothing strange',p.ev("document.querySelector('#camView .cam-h b').textContent+camCustom().length")=='📷 Cameras1'); 
    check('bad house address refused',p.ev("Tasmota.pinHome('house','x','http://evil.example/')") is False)
    # 29.63: this phone as house server: what does its manifest say, and does its own scan show it?
    p.ev("window.__h='';try{__h=String(Tasmota.houseSet(true,'4321'))}catch(e){__h='ERR '+e};1"); time.sleep(5); log('houseSet',p.ev('__h'))
    p.ev("window.__r='';appCall('netScan',[JSON.parse(Tasmota.houseInfo()).urls[0].match(/\\/\\/([\\d.]+)\\./)[1]+'.1-20'],120000).then(r=>{netLast=r;netRender();__r=JSON.stringify(r)},e=>__r='ERR '+e.message);1"); t=time.time(); r=''
    while not r and time.time()-t<90: time.sleep(1); r=p.ev('__r')
    log(r); me=[x for x in json.loads(r)['devices'] if x.get('hkind')=='phone']; check('own house server found, with name and kind',bool(me) and len(me[0].get('hid',''))==12 and bool(me[0].get('hname')),me)
    pc=[x for x in json.loads(r)['devices'] if x.get('hkind')=='pc']; check('the PC card is read',bool(pc) and pc[0]['hname']=='dld-Think' and pc[0]['hnet']=='lan',pc)
    log(p.ev("openSheet('net');netRender();document.getElementById('netOut').innerText")); p.ev("camClose();1"); check('page says this phone',p.ev("[...document.querySelectorAll('.net-row')].some(r=>/this phone/.test(r.innerText)&&/House server on a phone/.test(r.innerText))")); p.ev("document.querySelector('.net-hs').scrollIntoView({block:'center'});1"); time.sleep(1); shot('house_block')
except Exception:
    import traceback; log(traceback.format_exc()); shot('error')
fd.kill()
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL')); open(OUT+'/crash.txt','w').write(c[-6000:])
