exec(open('emu/tuya.py').read().split("ST=\"(()=>")[0].replace("log.txt","name.txt"))
import re
try:
    log(adb('install','-r','app.apk')); time.sleep(3)
    log(adb('shell','dumpsys','package',PK)[:0])
    w,h=map(int,re.findall(r'(\d+)x(\d+)',adb('shell','wm','size'))[-1])
    adb('shell','input','keyevent','3'); time.sleep(4)
    adb('shell','input','swipe',str(w//2),str(int(h*.85)),str(w//2),str(int(h*.15)),'300'); time.sleep(4); shot('drawer')
    adb('shell','uiautomator','dump','/sdcard/u.xml'); x=adb('shell','cat','/sdcard/u.xml')
    if 'Scan' not in x:
        adb('shell','input','swipe',str(w//2),str(int(h*.8)),str(w//2),str(int(h*.25)),'600'); time.sleep(3); shot('drawer2'); adb('shell','uiautomator','dump','/sdcard/u.xml'); x=adb('shell','cat','/sdcard/u.xml')
    log('labels',re.findall(r'(?:text|content-desc)="([^"]*Scan[^"]*)"',x))
    adb('shell','am','start','-W','-n',PK+'/.MainActivity'); time.sleep(12); shot('app')
    log('widgets',[l.strip() for l in adb('shell','dumpsys','appwidget').splitlines() if 'plafondled' in l][:8])
    adb('shell','am','start','-a','android.settings.APPLICATION_DETAILS_SETTINGS','-d','package:'+PK); time.sleep(4); shot('info')
except Exception:
    import traceback; log(traceback.format_exc()); shot('error')
c=adb('logcat','-d','-b','crash'); log('crashes:',c.count('FATAL'))
