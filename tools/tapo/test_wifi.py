from playwright.sync_api import sync_playwright
ok=0;bad=0
def T(n,c,x=''):
    global ok,bad
    if c: ok+=1
    else: bad+=1
    print('OK ' if c else 'BAD',n,x if not c else '')
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={'width':360,'height':780},device_scale_factor=2); pg=c.new_page(); er=[]; pg.on('pageerror',lambda e:er.append(str(e)))
    pg.goto('file:///tmp/demo/index.html'); pg.wait_for_timeout(3500)
    pg.evaluate("""()=>{ window.W={ssid:'Linksys',ip:'10.10.100.23',status:'ok',perm:true,loc:true}; const T=window.Tasmota; window.away=false; window.opened=0; window.finds=[]; window.probes=[];
      T.wifiInfo=()=>JSON.stringify(W); T.openWifi=()=>{opened++}; const f=T.tapoFind.bind(T), t=T.tapo.bind(T);
      window.cb=null; T.tapoFind=(q,id)=>{ if(away||q!=='10.10.100.') return fakeNone(id); f(q,id); };
      T.tapo=(ip,pr,j,id)=>{ probes.push(j); if(away) return t('1.2.3.4',pr,j,id); t(ip,pr,j,id); }; }""")
    src=open('/tmp/demo/demo-bridge.js').read()
    pg.evaluate("""()=>{ const o=window.appCall||appCall; }""")
    # an empty answer: use probe of the bridge through a wrapped appCall
    pg.evaluate("""()=>{ const o=appCall; window.appCall=appCall=function(fn,a,ms){ if(fn==='tapoFind'){ finds.push(a[0]); if(away||a[0]!=='10.10.100.') return new Promise(r=>setTimeout(()=>r({devs:[]}),300)); } return o(fn,a,ms); }; }""")
    vis="document.getElementById('tapoWifi').innerText.replace(/\\s+/g,' ')"
    pg.evaluate("tapoAt=0;tapoLoad()"); pg.wait_for_timeout(1500)
    T('Wi-Fi name saved',pg.evaluate("tapoList().every(x=>x.w==='Linksys')"),pg.evaluate("JSON.stringify(tapoList())"))
    pg.evaluate("openSheet('tapo')"); pg.wait_for_timeout(500)
    T('same Wi-Fi: no warning', 'Linksys' in pg.evaluate(vis) and '⚠' not in pg.evaluate(vis),pg.evaluate(vis))
    pg.locator('#tapoWifi').scroll_into_view_if_needed(); pg.screenshot(path='/tmp/w1.png')
    pg.evaluate("away=true; W.ssid='Ziggo'; W.ip='192.168.178.234'"); 
    pg.evaluate("tapoLoad()"); pg.wait_for_timeout(2500); pg.evaluate("tapoLoad()"); pg.wait_for_timeout(4500)
    t=pg.evaluate(vis); T('other Wi-Fi: warning with both names', 'Ziggo' in t and '⚠' in t and 'Linksys (10.10.100.x)' in t,t)
    T('name of plugs kept',pg.evaluate("tapoList().every(x=>x.w==='Linksys')"))
    T('list text short', 'not on this Wi-Fi' in pg.inner_text('#tapoBox') and 'failed to connect' not in pg.inner_text('#tapoBox'))
    pg.evaluate("finds.length=0;tapoFind()"); pg.wait_for_timeout(1500)
    T('searches both networks',pg.evaluate("finds.join()")=='192.168.178.,10.10.100.',pg.evaluate("finds.join()"))
    T('message',"another Wi-Fi than your devices" in pg.inner_text('#tapoBox'))
    pg.locator('#tapoWifi').scroll_into_view_if_needed(); pg.evaluate("document.getElementById('tapoWifi').scrollIntoView({block:'start'})"); pg.wait_for_timeout(300); pg.screenshot(path='/tmp/w2.png')
    pg.click('#tapoWifi button'); T('button opens Wi-Fi',pg.evaluate("opened")==1)
    pg.fill('#tapoIp','10.10'); pg.evaluate("away=false; W.ssid='Linksys'; W.ip='10.10.100.23'"); pg.wait_for_timeout(4500)
    t=pg.evaluate(vis); T('back: warning gone','⚠' not in t and 'Linksys' in t,t)
    T('devices answer again',pg.evaluate("tapoList().every(x=>tapoUp(x.m))"))
    pg.evaluate("tapoRemove(tapoList()[1].m)"); pg.wait_for_timeout(300); pg.locator('button:visible',has_text='Remove').last.click(); pg.wait_for_timeout(400)
    n=pg.evaluate("tapoList().length"); pg.evaluate("finds.length=0;tapoFind()"); pg.wait_for_timeout(4500)
    T('removed plug found again',n==2 and pg.evaluate("tapoList().length")==3,n); T('one search on the same Wi-Fi',pg.evaluate("finds.join()")=='10.10.100.',pg.evaluate("finds.join()"))
    # 29.40: jump to another Wi-Fi and tap Find at once
    pg.evaluate("tapoAt=0;tapoLoad()"); pg.wait_for_timeout(1500)
    pg.evaluate("away=true; W.ssid='Ziggo'; W.ip='192.168.178.234'; tapoFind()"); pg.wait_for_timeout(1300)
    t=pg.evaluate(vis); T('Find at once: red box','⚠' in t and 'Linksys (10.10.100.x)' in t,t); T('Find at once: right message','another Wi-Fi than your devices' in pg.inner_text('#tapoBox') and 'New firmware can hide the device from other apps' not in pg.inner_text('#tapoBox'))
    pg.evaluate("away=false; W.ssid='Linksys'; W.ip='10.10.100.23'"); pg.wait_for_timeout(4500); T('back again','⚠' not in pg.evaluate(vis) and pg.evaluate("tapoList().every(x=>tapoUp(x.m))"))
    pg.evaluate("away=true; W.ssid='Ziggo'; W.ip='192.168.178.234'"); pg.wait_for_timeout(200); q0=pg.evaluate("performance.now()")
    pg.wait_for_function("document.getElementById('tapoWifi').innerText.includes('⚠')",timeout=20000); T('no Find: red by itself soon',pg.evaluate("performance.now()")-q0<9000,pg.evaluate("performance.now()")-q0)
    pg.evaluate("away=false; W.ssid='Linksys'; W.ip='10.10.100.23'"); pg.wait_for_timeout(4500)
    # Tailscale: another network, but the devices do answer
    pg.evaluate("W.ssid='Hotel'; W.ip='192.168.5.9'"); pg.wait_for_timeout(6000); T('away with Tailscale: no warning','⚠' not in pg.evaluate(vis),pg.evaluate(vis))
    pg.evaluate("W.ssid='Linksys'; W.ip='10.10.100.23'"); pg.wait_for_timeout(2500)
    pg.evaluate("tapoSave([]);W.ip='192.168.178.234';W.ssid='Ziggo';tapoRender()"); pg.wait_for_timeout(300); t=pg.evaluate(vis); T('none saved: other switches','other switches' in t and '10.10.100.x' in t,t)
    pg.evaluate("W.ip='';W.ssid='';W.status='none'"); pg.wait_for_timeout(2300); t=pg.evaluate(vis); T('no Wi-Fi','not on Wi-Fi' in t,t)
    pg.evaluate("W.ip='10.10.100.23';W.ssid='';W.status='noname';tapoFind()"); pg.wait_for_timeout(4500)
    pg.evaluate("(async()=>{const x=tapoList()[0];tapoLightOpen(x.m);await tapoTest(x.m)})()"); pg.wait_for_timeout(4500); t=pg.evaluate("tapoTestTxt")
    T('test hides id','demo95' not in t and '(hidden)' in t); T('test asks from 0','get_schedule_rules","params":{"start_index":0}' in t,t[:300])
    pg.evaluate("closeSheet()"); pg.wait_for_timeout(2500); T('timer stops',pg.evaluate("tapoWfT")==0)
    T('no wide page',pg.evaluate("document.documentElement.scrollWidth<=innerWidth")); T('no errors',not er,er)
    b.close()
print(ok,'OK',bad,'BAD')
from PIL import Image
a=[Image.open(f'/tmp/w{i}.png').convert('RGB') for i in (1,2)]; c=Image.new('RGB',(1450,1560)); c.paste(a[0],(0,0)); c.paste(a[1],(730,0)); c.save('/tmp/w12.png')
