exec(open('emu/tuya.py').read().split("ST=\"(()=>")[0].replace("log.txt","sonoff.txt"))
fs=subprocess.Popen(['python3','-u','tools/sonoff/fake_sonoff.py'],stdout=open(OUT+'/fake_sonoff.txt','w'),stderr=subprocess.STDOUT)
kp=subprocess.Popen(['python3','-u','tools/sonoff/fake_key.py'],stdout=open(OUT+'/fake_key.txt','w'),stderr=subprocess.STDOUT); time.sleep(5)
import re
CODE=''.join(re.search(r'(?m)^ +(\d{3}) (\d{3})$',open(OUT+'/fake_key.txt').read()).groups())
R4,OLD,DIY='1000000001','1000000002','1000000004'
said=lambda: open(OUT+'/fake_sonoff.txt').read()
def wait(js,s=60):
    t=time.time()
    while time.time()-t<s:
        r=p.ev(js)
        if r: return r,round(time.time()-t,1)
        time.sleep(.5)
    return p.ev("snfMsg+' | '+JSON.stringify(snfSt)"),'TIMEOUT'
def tm(n,A,min_ahead): return f"(()=>{{const d=new Date(Date.now()+{min_ahead}*60000),p=v=>String(v).padStart(2,'0');return appGet(urlFor('snf:{R4}','Timer{n} '+JSON.stringify({{Enable:1,Mode:0,Time:p(d.getHours())+':'+p(d.getMinutes()),Days:'1111111',Action:{A}}})))}})()"
try:
    log(adb('install','-r','app.apk')); adb('shell','pm','grant',PK,'android.permission.ACCESS_FINE_LOCATION'); adb('shell','pm','grant',PK,'android.permission.POST_NOTIFICATIONS'); adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=Page(); p.ev("window.netPhonePrefix=()=>'10.0.2.';1")
    p.ev("try{closeSheet()}catch(e){}; openSheet('snf')"); time.sleep(1); shot('menu')
    p.ev("document.getElementById('snfCode').value='"+('111111' if CODE!='111111' else '222222')+"';snfKeys();1"); time.sleep(1); r=wait("!snfBusy&&snfMsg",30); check('wrong number refused','not the number' in str(r[0]),r)
    p.ev(f"document.getElementById('snfCode').value='{CODE}';snfKeys();1"); time.sleep(1); r=wait("!snfBusy&&/added|\\u26a0/.test(snfMsg)&&snfMsg",60); check('keys from the PC, Sonoffs found and added',str(r[0]).startswith('✅'),r); shot('found')
    log(p.ev("JSON.stringify(snfList())")); check('3 readable, 4CH needs its key',p.ev("snfList().map(x=>x.m).sort().join()")=='1000000001,1000000002,1000000004' and p.ev("snfSeen.find(f=>f.id==='1000000003').err")=='key'); check('BASIC R4 = 1 output, old BASIC = switch',p.ev(f"JSON.stringify([snfOf('{R4}').o,snfOf('{OLD}').o])")=='[[0],null]')
    for d,w in ((R4,'switches'),(OLD,'switch'),(DIY,'switch')):
        p.ev(f"snfSet('{d}',true);1"); time.sleep(3); a=p.ev(f"snfIsOn('{d}')"); check(d+' on',a and f'{d} {w}' in said(),said()[-160:]); p.ev(f"snfSet('{d}',false);1"); time.sleep(3); check(d+' off',p.ev(f"snfIsOn('{d}')") is False)
    p.ev(f"snfAoSave('{R4}',1).then(()=>window.__a='ok',e=>window.__a=e.message);1"); time.sleep(4); check('auto-off in the Sonoff',p.ev('window.__a')=='ok' and '"width": 60000' in said() and p.ev(f"snfAoMs(snfOf('{R4}'))")==60000,p.ev('window.__a'))
    p.ev(f"closeSheet();snfSet('{R4}',true);1"); time.sleep(3); p.ev("document.querySelector('.snf-dev').scrollIntoView({block:'center'});1"); time.sleep(1); shot('cards'); r=wait(f"!snfIsOn('{R4}')&&'off'",80); check('Sonoff went off by itself, the card follows',r[0]=='off' and r[1]!='TIMEOUT' and r[1]>45,r); p.ev(f"snfAoSave('{R4}',0);1"); time.sleep(3)
    p.ev(f"snfOpen('{R4}');snfTest();1"); time.sleep(6); log(p.ev('snfTestTxt')); shot('test'); p.ev("closeSheet();1")
    p.ev(f"openSchedView('snf:{R4}');1"); time.sleep(3); shot('sched'); p.ev("closeSchedView();1")
    for k in range(12): p.ev(f"snfSet('{R4}',{'true' if k%2==0 else 'false'});1"); time.sleep(1.2)
    time.sleep(2); check('12 times in a row, never refused','escaped slash' not in said() and said().count(R4+' switches')>=15,(said().count('escaped slash'),said().count(R4+' switches')))
    if os.path.exists('emu/house'):
        # the house server on this phone, app in the background, a new address in between
        p.ev("(async()=>{try{Tasmota.houseSet(true,'1234')}catch(e){window.__h=e.message}})();1"); time.sleep(4); log('house',p.ev("JSON.stringify(houseInfo())"),p.ev('window.__h')); p.ev(tm(1,1,2)); p.ev(tm(2,0,4)); log(p.ev(f"appGet(urlFor('snf:{R4}','Timers 1')).then(r=>JSON.stringify(r),e=>'ERR '+e.message)"),p.ev('snfWhere()')); time.sleep(3); n0=said().count(R4+' switches')
        adb('shell','input','keyevent','3'); t0=time.time(); on=off=0
        while time.time()-t0<330 and not off:
            time.sleep(2); l=[x for x in said().split('\n') if x.startswith(R4+' switches')][n0:]
            if l and '"on"' in l[-1] and not on: on=round(time.time()-t0); log('on at',time.strftime('%H:%M:%S'))
            if on and '"off"' in l[-1]: off=round(time.time()-t0); log('off at',time.strftime('%H:%M:%S'))
        check('house server, app in the background: on and off',on and off and 90<off-on<150,(on,off)); adb('shell','am','start','-n',PK+'/.MainActivity'); time.sleep(6)
    check('key in the page?',p.ev("JSON.stringify(localStorage).includes('89ab-cdef')") is False); fs.kill(); time.sleep(1); p.ev("snfAt=0;snfLoad();1"); time.sleep(5); p.ev("snfLoad();1"); time.sleep(6); check('Sonoffs gone: not reachable',p.ev(f"snfUp('{R4}')") is False,p.ev("JSON.stringify(snfSt).slice(0,200)"))
except Exception:
    import traceback; log(traceback.format_exc())
for x in (fs,kp):
    try: x.kill()
    except Exception: pass
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL')); open(OUT+'/crash.txt','w').write(c[-6000:])
