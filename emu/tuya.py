import subprocess,time,json,sys,urllib.request,os,websocket
API=int(sys.argv[1]); PK='nl.dijkman.plafondled'; OUT=f'out/{API}'; os.makedirs(OUT,exist_ok=True); L=open(OUT+'/log.txt','w'); shots=0
def log(*a):
    s=time.strftime('%H:%M:%S ')+' '.join(map(str,a)); print(s,flush=True); L.write(s+'\n'); L.flush()
def adb(*a,t=120): return subprocess.run(['adb',*a],capture_output=True,text=True,timeout=t).stdout
def shot(n):
    global shots; shots+=1; b=subprocess.run(['adb','exec-out','screencap','-p'],capture_output=True).stdout; f=f'{OUT}/{shots:02d}_{n}.png'; open(f,'wb').write(b); subprocess.run(['convert',f,'-resize','40%','-quality','80',f[:-3]+'jpg']); os.remove(f)
class Page:
    def __init__(s):
        pid=adb('shell','pidof',PK).split()[0]; adb('forward','tcp:9333',f'localabstract:webview_devtools_remote_{pid}'); 
        j=json.load(urllib.request.urlopen('http://127.0.0.1:9333/json',timeout=20)); s.ws=websocket.create_connection([x for x in j if x['type']=='page'][0]['webSocketDebuggerUrl'],timeout=60,suppress_origin=True); s.i=0
    def ev(s,js):
        s.i+=1; s.ws.send(json.dumps({'id':s.i,'method':'Runtime.evaluate','params':{'expression':js,'awaitPromise':True,'returnByValue':True}}))
        while True:
            r=json.loads(s.ws.recv())
            if r.get('id')==s.i: r=r['result']; return r['result'].get('value',r.get('exceptionDetails',{}).get('exception',{}).get('description'))
def check(n,ok,x=''): log('OK  ' if ok else 'FAIL',n,x)
srv=None
def cloud(kind):
    global srv
    if srv: urllib.request.urlopen('http://127.0.0.1:8099/use?d=/tmp/hls_'+kind); return
    srv=subprocess.Popen(['python3','tools/tuya/fake_tuya.py','/tmp/hls_'+kind],env=dict(os.environ,FAKE_HOST='10.0.2.2')); time.sleep(2)
ST="(()=>{const v=document.getElementById('tuV'),s=document.getElementById('tuSay');return v?[v.currentTime,v.videoWidth,v.videoHeight,v.error&&v.error.code+' '+v.error.message,s.hidden?'':s.textContent]:null})()"
try:
    cloud('h264'); log(adb('install','-r','app.apk')); adb('shell','pm','grant',PK,'android.permission.ACCESS_FINE_LOCATION'); adb('shell','pm','grant',PK,'android.permission.POST_NOTIFICATIONS'); adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=Page(); log(p.ev('navigator.userAgent'))
    p.ev("try{closeSheet()}catch(e){}; camOpen()"); time.sleep(2); p.ev("document.querySelector('#camTuya').open=true"); time.sleep(1); p.ev("document.getElementById('tuCode').value='AbC123'; tuyaCode='AbC123'; tuyaLogin(); 1"); time.sleep(2); p.ev("document.querySelector('.tu-qr').scrollIntoView(); 1"); shot('qr'); time.sleep(8); t=p.ev("document.getElementById('tuyaBox').innerText"); check('logged in, camera listed','LSC Indoor Mini' in t,t[-120:]); p.ev("document.getElementById('tuyaBox').scrollIntoView(); 1"); shot('cams')
    for kind in ('live','h264'):
        cloud(kind); log('---',kind)
        p.ev("document.querySelectorAll('#confirmBox').length; if(!camCustom().length) camAddUrl('LSC','tuya:bf1234567890abcdefgh'); camOpen('cam:0'); 1"); t0=time.time(); ok=False
        while time.time()-t0<70:
            time.sleep(2); s=p.ev(ST)
            if s and s[0]>1 and s[1]: ok=True; break
            if s and s[4].startswith('Trying the phone'): break
        check(kind+' in the page',ok,(s,round(time.time()-t0),'s')); shot(kind+'_page'); time.sleep(35 if kind=='live' else 3); s2=p.ev(ST); check(kind+' still going',s2 and s2[0]>(30 if kind=='live' else 1) and not s2[4],s2)
        if kind=='live':
            Q="JSON.stringify([innerWidth,innerHeight,screen.width,screen.height,(()=>{const r=document.querySelector('.cam-p').getBoundingClientRect();return [r.x,r.y,r.width,r.height].map(Math.round)})(),document.querySelectorAll('.big').length,document.getElementById('tuV').currentTime])"
            log('before',p.ev(Q)); p.ev("[...document.querySelectorAll('figcaption a')].find(a=>/Full screen/.test(a.textContent)).click();1"); time.sleep(5); r=json.loads(p.ev(Q)); check('full screen: sideways, whole window',r[0]>r[1] and r[4]==[0,0,r[0],r[1]] and r[1]>=r[3]-2,r); shot('full'); adb('shell','input','keyevent','4'); time.sleep(4); r=json.loads(p.ev(Q)); check('Back: normal again, still playing',r[0]<r[1] and r[5]==0,r); shot('normal')
        p.ev("camClose(); window.__r=''; appCall('tuyaPlayer',['bf1234567890abcdefgh'],90000).then(r=>__r='ok '+JSON.stringify(r),e=>__r='no '+e.message); 1"); r=''
        for _ in range(25):
            time.sleep(2); r=p.ev('__r')
            if r: break
        time.sleep(20 if kind=='live' else 3); shot(kind+'_player'); check(kind+" in Android's own player",r.startswith('ok'),r); adb('shell','input','keyevent','4'); time.sleep(2)
    log(p.ev("appCall('tuyaTest',['bf1234567890abcdefgh'],120000).then(r=>r.txt,e=>e.message)")); 
    p.ev("camOpen('cam:0');1"); time.sleep(8); adb('shell','input','keyevent','3'); time.sleep(3); n=json.load(urllib.request.urlopen('http://127.0.0.1:8099/state'))['hls']; time.sleep(8); n2=json.load(urllib.request.urlopen('http://127.0.0.1:8099/state'))['hls']; check('quiet in the background',n2-n<=1,(n,n2)); adb('shell','am','start','-n',PK+'/.MainActivity'); time.sleep(12); log('back',p.ev(ST)); shot('back')
    p.ev("window.__o=0; appCall('tuyaOut',[],30000).then(()=>__o=1);1"); time.sleep(3); check('logged out',p.ev('Tasmota.tuyaReady()') is False)
except Exception:
    import traceback; log(traceback.format_exc())
if srv: srv.kill()
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL')); open(OUT+'/crash.txt','w').write(c[-6000:]); open(OUT+'/media.txt','w').write('\n'.join(l for l in adb('logcat','-d').split('\n') if any(k in l for k in ('MediaPlayer','GenericSource','HTTPLive','ExtMediaPlayer','cr_Media','VideoView','chromium')))[-9000:])
