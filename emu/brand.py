exec(open('emu/tuya.py').read().split("ST=\"(()=>")[0].replace("log.txt","brand.txt"))
IK='com.ikea.inter.homesmart.system2'
top=lambda: [l.strip() for l in adb('shell','dumpsys','activity','activities').splitlines() if 'ResumedActivity' in l][:2]
BT="JSON.stringify([...document.querySelectorAll('.b-apps button')].map(b=>b.textContent))"
try:
    log(adb('install','-r','app.apk')); adb('logcat','-c'); adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); p=Page()
    log('installed list',p.ev('Tasmota.brandApps()')); p.ev("openSheet('ikea');1"); time.sleep(2)
    check('without the IKEA app: Get',p.ev(BT)=='["Get the IKEA app"]',p.ev(BT)); shot('get')
    p.ev("document.querySelector('.b-apps button').click();1"); time.sleep(8); t=top(); check('Get leaves our app (store or browser)',t and PK not in t[0],t); shot('store')
    log(adb('install','-r','ikea.apk')); adb('shell','am','start','-n',PK+'/.MainActivity'); time.sleep(5)
    check('back with the IKEA app there: Open',p.ev(BT)=='["Open the IKEA app"]',p.ev(BT)); shot('open')
    p.ev("document.querySelector('.b-apps button').click();1"); time.sleep(8); t=top(); check('the other app is in front',t and IK in t[0],t); shot('ikea')
    adb('shell','input','keyevent','4'); time.sleep(4); log('after Back',top())
    adb('shell','am','start','-n',PK+'/.MainActivity'); time.sleep(4)
    p.ev("Tasmota.openApp('com.android.settings');1"); time.sleep(4); t=top(); check('an app that is not in the list stays closed',t and PK in t[0],t)
    for b in ('hue','wiz','tapo','govee','lsc','snf'): p.ev(f"closeSheet();openSheet('{b}');1"); time.sleep(1.5); log(b,p.ev(BT))
    shot('snf')
except Exception:
    import traceback; log(traceback.format_exc()); shot('error')
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL'))
