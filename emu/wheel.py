# 29.69: IKEA scroll wheel with a pretend hub (10.0.2.2:8443): the real messages of Luberth's hub switch and dim a pretend Tasmota lamp
exec(open('emu/motion.py').read().split("def rule(i")[0].replace('motion.txt','wheel.txt'))
W0='a465e972-4c6b-45b3-9472-dd406386460f'
for g in (1,2,3): B.devs.append({'id':'%s_%d'%(W0,3*g),'relationId':W0,'type':'controller','deviceType':'genericSwitch','customIcon':'products_rotary_remote' if g==1 else None,'isReachable':True,'capabilities':{'canSend':[],'canReceive':['customName','windowOpen','controlModeLight','controlModeSpeaker']},'attributes':{'customName':'BILRESA scroll wheel','model':'BILRESA scroll wheel','manufacturer':'IKEA of Sweden','firmwareVersion':'1.9.15','switchGroup':g,'switchLabel':'button','controlMode':'light' if g==1 else 'notConfigured','batteryPercentage':100},'remoteLinks':[]})
def press(n,c): B.send({'id':'x','source':'hub','time':'2026-12-31T15:51:20.482Z','specversion':'1.1.0','type':'remotePressEvent','data':{'id':'%s_%d'%(W0,n),'clickPattern':c}})
try:
    adb('uninstall',PK); log(adb('install','-r','app.apk')); adb('shell','pm','grant',PK,'android.permission.ACCESS_FINE_LOCATION'); adb('shell','pm','grant',PK,'android.permission.POST_NOTIFICATIONS'); adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=Page()
    p.ev("localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_devs',%s);localStorage.setItem('tas_ikea','{\"ip\":\"10.0.2.2\"}');location.reload();1"%J.dumps(J.dumps(DV))); time.sleep(8); p=Page()
    log(ask(p,"appCall('ikeaPairStart',['10.0.2.2'],20000)"),ask(p,"appCall('ikeaPairFinish',['10.0.2.2'],20000)")); p.ev("ikeaP=null;ikeaLoad(false);1"); time.sleep(6)
    i=W0+'_3'; t=p.ev("document.querySelector('[data-ikea=\"%s\"]').innerText"%i); check('one card, 3 groups','3 groups' in t,t); p.ev("document.querySelector('[data-ikea=\"%s\"]').scrollIntoView({block:'center'});1"%i); time.sleep(1); shot('w1_card')
    p.ev("ikeaBtnOpen('%s');1"%i); time.sleep(2); r=p.ev("(()=>{const q=s=>document.querySelector('#ikeaPxBox [data-s=\"'+s+'\"]');for(const s of ['g1|dim','%s|singlePress']){const d=q(s);d.open=true;d.querySelector('input[value=\"10.0.2.2:8182\"]').click()}return localStorage.tas_ikea_px})()"%i); check('ticked on the screen and saved','g1|dim' in r and '8182' in r,r); log(p.ev('navigator.userAgent')); shot('w2_screen'); p.ev("closeSheet();1")
    check('the hub is listened to',bool(wait(lambda:B.socks,20))); time.sleep(3)
    ON[8182]=False; p.ev("refreshAllDevs();1"); time.sleep(3); t0=time.time(); press(3,'singlePress'); q=quick(lambda:cmds(t0)); check('press: lamp on',cmds(t0)[:1]==['Power ON'],cmds(t0)); log('seconds',q); time.sleep(2)
    t0=time.time(); press(1,'singlePress'); q=quick(lambda:'Dimmer 55' in cmds(t0)); check('right a little: 50 to 55 %',q is not None,cmds(t0)); log('seconds',q); time.sleep(1); press(1,'doublePress'); quick(lambda:'Dimmer 75' in cmds(t0)); press(2,'singlePress'); quick(lambda:'Dimmer 70' in cmds(t0)); c=[x for x in cmds(t0) if x!='Dimmer']; check('more: 75, left: 70',c==['Dimmer 55','Dimmer 75','Dimmer 70'],c); shot('w3_after')
    t0=time.time(); press(4,'doublePress'); press(9,'singlePress'); time.sleep(3); check('groups 2 and 3 have nothing: nothing happens',not cmds(t0),cmds(t0))
    # 29.70: link group 2 on the hub
    B.sent.clear(); i6=W0+'_6'; LA=p.ev("ikeaOrdered().filter(x=>ikeaDevs[x]&&(ikeaIsLight(ikeaDevs[x])||ikeaDevs[x].deviceType==='outlet')).join()"); log('ikea lamps on the pretend hub:',LA)
    if not LA: B.devs.append({'id':'lamp_1','type':'light','deviceType':'light','isReachable':True,'capabilities':{'canSend':[],'canReceive':['customName','isOn','lightLevel']},'attributes':{'customName':'IKEA lamp','model':'KAJPLATS','isOn':False,'lightLevel':50},'remoteLinks':[]}); p.ev("ikeaLoad(false);1"); time.sleep(4); LA='lamp_1'
    p.ev("ikeaBtnOpen('%s');1"%i); time.sleep(2); p.ev("(()=>{const d=document.querySelector('.ib-gl[data-b=\"%s\"]');d.open=true;d.scrollIntoView({block:'center'});d.querySelector('input').click();d.querySelector('button.b-on').click()})();1"%i6)
    t=wait(lambda:p.ev("(document.querySelector('.ib-gl[data-b=\"%s\"] .ib-glr')||{}).textContent||''"%i6),20); log(B.sent); check('link: confirmed by the hub',str(t).startswith('\u2705'),t)
    check('link: right messages',[x[:2] for x in B.sent]==[('PATCH','/v1/devices/'+i6),('PUT','/v1/remoteLinks/'+i6+'/targets')] and J.loads(B.sent[-1][2])=={'targetIds':[LA.split(',')[0]]},B.sent); shot('w4_link'); p.ev("closeSheet();1")
    # 29.71: group 1 has an IKEA lamp; the hub sends only its brightness while turning: the Tasmota lamp follows
    nm=next(d['id'] for d in B.devs if d.get('type')=='light'); p.ev("ikeaCall('PUT','/remoteLinks/%s/targets',{targetIds:['%s']}).then(()=>ikeaLoad(false));1"%(W0+'_3',nm)); time.sleep(5)
    log(p.ev("JSON.stringify([ikeaLinkIds,ikeaDevs['%s'].attributes])"%nm)); p.ev("keyPower('10.0.2.2:8182',true);1"); time.sleep(3); t0=time.time()
    for v in (32,62,89,100,51,23,1):
        B.send({'id':'y','time':'2026-12-31T17:57:22.393Z','specversion':'3.190.0','source':'urn:com:ikea:homesmart:iotc:matterd','type':'deviceStateChanged','data':{'id':nm,'type':'light','deviceType':'light','isReachable':True,'attributes':{'lightLevel':v},'remoteLinks':[W0+'_3']}}); time.sleep(.5)
    time.sleep(3); c=[x for x in cmds(t0) if x.startswith('Dimmer ')]; check('the lamp follows the IKEA lamp',c[:1]==['Dimmer 32'] and 'Dimmer 100' in c and c[-1]=='Dimmer 1',c); shot('w5_follow')
except Exception:
    import traceback; log(traceback.format_exc())
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL')); open(OUT+'/crash_wheel.txt','w').write(c[-6000:])
