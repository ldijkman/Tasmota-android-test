# 29.72: the IKEA hub gets another address. The pretend hub is at 10.0.2.2:8443; the phone first reaches it as 10.0.2.77 (iptables), then that address is gone
exec(open('emu/motion.py').read().split("def rule(i")[0].replace('motion.txt','move.txt'))
NAT=['-d','10.0.2.77','-p','tcp','--dport','8443','-j','DNAT','--to-destination','10.0.2.2:8443']
try:
    log(adb('root')); time.sleep(6); adb('wait-for-device')
    adb('uninstall',PK); log(adb('install','-r','app.apk')); adb('shell','pm','grant',PK,'android.permission.ACCESS_FINE_LOCATION'); adb('shell','pm','grant',PK,'android.permission.POST_NOTIFICATIONS'); adb('logcat','-c')
    log(adb('shell','iptables','-t','nat','-A','OUTPUT',*NAT)); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=Page()
    p.ev("localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_ikea','{\"ip\":\"10.0.2.77\"}');location.reload();1"); time.sleep(8); p=Page()
    r=ask(p,"appCall('netScan',['10.0.2.1-20'],120000)"); log(r); check('scan: a hub, not ours yet','"ikea":"hub"' in str(r).replace(' ','').replace('\\',''),r)
    log(ask(p,"appCall('ikeaPairStart',['10.0.2.77'],20000)"),ask(p,"appCall('ikeaPairFinish',['10.0.2.77'],20000)")); p.ev("ikeaP=null;ikeaLoad(false);1"); time.sleep(6)
    n=p.ev("document.querySelectorAll('.ikea-dev').length"); check('paired as 10.0.2.77, cards',n>0,n)
    log(adb('shell','iptables','-t','nat','-D','OUTPUT',*NAT)); adb('shell','iptables','-A','OUTPUT','-d','10.0.2.77','-j','REJECT'); t=time.time()
    ok=wait(lambda:p.ev("IKEA.ip") in ('10.0.2.2','10.0.2.3'),150); log('seconds',round(time.time()-t)); check('found by itself at 10.0.2.2',bool(ok),p.ev("JSON.stringify([IKEA,ikeaMsg])")); time.sleep(3)
    check('still paired, cards stay',p.ev("ikeaPaired()&&document.querySelectorAll('.ikea-dev').length")==n,p.ev("ikeaMsg")); shot('m1')
    p.ev("openSheet('net');document.getElementById('netRange').value='custom';netPick();document.getElementById('netCustom').value='10.0.2.1-20';netScan();1"); time.sleep(4); wait(lambda:p.ev("!netBusy"),90); time.sleep(1)
    t=p.ev("document.getElementById('netOut').innerText"); check('scan: your IKEA hub','IKEA DIRIGERA hub' in t and 'your IKEA hub' in t,t); p.ev("document.getElementById('netOut').scrollIntoView();1"); time.sleep(1); shot('m2')
    p.ev("ikeaForget();1"); time.sleep(1); p.ev("netRender();1"); t=p.ev("document.getElementById('netOut').innerText"); check('after Forget: Use this hub','Use this hub' in t,t)
    p.ev("netUseIkea('10.0.2.2');1"); time.sleep(5); t=p.ev("document.getElementById('ikeaBox').innerText"); check('asks to pair again','Pair' in t and not p.ev("ikeaPaired()"),t[:300])
except Exception:
    import traceback; log(traceback.format_exc())
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL')); open(OUT+'/crash_move.txt','w').write(c[-6000:])
# 29.72
# again
