"""Schedules screen: the thermostat / auto-off box of one device must not show up at the next one (29.44).
Build the demo first (CLAUDE.md, Testing locally), then: python3 tools/test_sched_box.py"""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':412,'height':900}); er=[]; pg.on('pageerror',lambda e:er.append(str(e))); pg.goto('file:///tmp/demo/index.html'); pg.wait_for_timeout(5000)
    pg.evaluate("""(()=>{const a=loadDevs(),d=a.find(x=>/\\.153$/.test(x.ip));d.thermo=1;saveDevs(a);window.TH=d.ip;window.PL='10.10.100.114';devPulse[PL]={set:900,rem:0,at:Date.now()};
      const f0=fetchPulse;window.SLOW=1800;fetchPulse=async function(ip){await new Promise(r=>setTimeout(r,SLOW));if(ip===PL){devPulse[ip]={set:900,rem:0,at:Date.now()};return devPulse[ip]}return f0.apply(this,arguments)}})()""")
    N="(()=>{const e=document.getElementById('schedPulseNote');return e.hidden?'':e.innerText.replace(/\\s+/g,' ')})()"
    K=pg.evaluate("['snf:'+snfList()[0].m,'hue:1','ikea:ik-1','lsc:'+JSON.parse(localStorage.tas_lsc)[0].m,'wiz:'+JSON.parse(localStorage.tas_wiz)[0].m,'tapo:'+JSON.parse(localStorage.tas_tapo)[0].m,'10.10.100.131']")
    bad=0
    for a in ('TH','PL'):
        for k in K:
            pg.evaluate(f"openSchedView({a});0"); pg.wait_for_timeout(300); pg.evaluate("closeSchedView();0"); pg.wait_for_timeout(300); pg.evaluate(f"openSchedView('{k}');0"); pg.wait_for_timeout(4200); n=pg.evaluate(N); bad+=bool(n); print('OK  ' if not n else 'FAIL',a,'->',k[:16],n[:50]); pg.evaluate("closeSchedView();0"); pg.wait_for_timeout(300)
    for a,w in (('TH','Thermostat.'),('PL','auto-off')):
        if a=='TH': pg.evaluate('thermoSave(TH,1);0')   # the demo has no thermostat script, so the app takes the mark off again
        pg.evaluate(f"openSchedView({a});0"); pg.wait_for_timeout(4200); n=pg.evaluate(N); ok=w in n; bad+=not ok; print('OK  ' if ok else 'FAIL','its own box still shows:',a,n[:60]); pg.evaluate("closeSchedView();0"); pg.wait_for_timeout(300)
    print('page errors',er,'BAD',bad); b.close()
