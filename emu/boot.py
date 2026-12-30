# 29.67: the house server starts by itself after a restart of the phone, without opening the app, and passes switches on
exec(open('emu/tuya.py').read().split("ST=\"(()=>")[0].replace("log.txt","boot.txt"))
import re,http.server,threading,urllib.parse,http.cookiejar
class F(http.server.BaseHTTPRequestHandler):   # a pretend Tasmota on the computer: 10.0.2.2:8097
    def do_GET(s): b=b'{"POWER":"ON"}'; s.send_response(200); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s,*a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0',8097),F).serve_forever,daemon=True).start()
B='http://127.0.0.1:8805'
def page():
    for _ in range(15):
        try: return Page()
        except Exception: time.sleep(2)
def up():
    adb('forward','tcp:8805','tcp:8800')
    try: return 'Enter the PIN' in urllib.request.urlopen(B+'/',timeout=5).read().decode()
    except Exception: return False
def wait(n):
    t=time.time()
    while time.time()-t<n:
        if up(): return round(time.time()-t)
        time.sleep(3)
    return None
def reboot():
    adb('reboot'); time.sleep(15); subprocess.run(['adb','wait-for-device'],timeout=300)
    for _ in range(100):
        if adb('shell','getprop','sys.boot_completed').strip()=='1': break
        time.sleep(3)
    time.sleep(5)
def switch():
    o=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())); h=o.open(B+'/login',data=b'pin=4321',timeout=15).read().decode(); tok=re.search(r'"token":\s*"([^"]+)"',h).group(1)
    call=lambda p,d: o.open(urllib.request.Request(B+p,data=json.dumps(d).encode(),headers={'X-PC-Token':tok,'Content-Type':'application/json'}),timeout=60).read().decode()
    return call('/api/get',{'url':'http://10.0.2.2:8097/cm?cmnd=Power'}), call('/api/scan',{'range':'10.0.2.2-3','hints':''}), o.open(urllib.request.Request(B+'/api/wifi',headers={'X-PC-Token':tok}),timeout=15).read().decode()
act=lambda: 'MainActivity' in adb('shell','dumpsys','activity','activities').split('Resumed')[-1][:300] or bool(re.search(r'Hist.*MainActivity',adb('shell','dumpsys','activity','activities')))
try:
    log(adb('install','-r','app.apk'))
    for q in ('ACCESS_FINE_LOCATION','POST_NOTIFICATIONS'): adb('shell','pm','grant',PK,'android.permission.'+q)
    adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=page()
    p.ev("openSheet('house');1"); time.sleep(1); check('no PIN yet: no tick box',p.ev("!document.getElementById('hsAuto')")); p.ev("document.getElementById('hsPin').value='4321';houseToggle(true);1"); time.sleep(5)
    log(p.ev('Tasmota.houseInfo()')); check('tick box, off',p.ev("document.getElementById('hsAuto').checked") is False); check('server runs',up())
    log('with the app open',switch())
    reboot(); w=wait(50); check('without the tick: not after a restart',w is None,w)
    adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=page(); p.ev("openSheet('house');1"); time.sleep(1); p.ev("document.getElementById('hsAuto').click();1"); time.sleep(1); i=json.loads(p.ev('Tasmota.houseInfo()')); check('tick saved',i['auto'] is True,i)
    p.ev("document.getElementById('hsAuto').scrollIntoView({block:'center'});1"); time.sleep(4); shot('tick')
    p.ev("Tasmota.houseBattery();1"); time.sleep(4); shot('battery'); adb('shell','input','keyevent','4'); time.sleep(2)
    reboot(); w=wait(120); check('after a restart: runs by itself, seconds:',w is not None,w); log('app screen open:',act(),'pid',adb('shell','pidof',PK).strip())
    g,s,wi=switch(); check('another device switches, app not opened',json.loads(g)=={'ok':True,'body':'{"POWER":"ON"}'},g); check('and scans',json.loads(s)['ok'] and '10.0.2.2' in s,s[:300]); log('wifi',wi)
    adb('shell','cmd','statusbar','expand-notifications'); time.sleep(3); shot('note'); adb('shell','cmd','statusbar','collapse'); log(re.findall(r'android.text=String \((http[^)]*|Waiting[^)]*)',adb('shell','dumpsys','notification','--noredact')))
    adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=page(); check('app opens on the server that runs',json.loads(p.ev('Tasmota.houseInfo()'))['running'] is True); check('green house',p.ev("!document.getElementById('hsBdg').hidden"))
    adb('shell','input','keyevent','3'); log(adb('install','-r','app.apk')); w=wait(60); check('after an update of the app: runs again',w is not None,w)
    adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=page(); p.ev("Tasmota.houseSet(false,'');1"); time.sleep(3); check('turned off',not up())
    reboot(); w=wait(50); check('turned off, tick still there: stays off after a restart',w is None,w)
except Exception:
    import traceback; log('FAIL',traceback.format_exc())
log('\n'.join(l for l in adb('logcat','-d','-t','4000').split('\n') if 'AndroidRuntime' in l or 'ForegroundService' in l)[-3000:])
