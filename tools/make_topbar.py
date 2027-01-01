# Builds the floating top bar (#topBar) and puts it into a page: python3 tools/make_topbar.py site/index.html site/index.html ; same for site/projects.html.
# Edit the menu list M below, then run it for BOTH pages, then the 8 language tools.
import sys,html
APK='https://github.com/ldijkman/Tasmota-android-test/releases/latest/download/PlafondLED.apk'
OPEN='intent://open#Intent;scheme=tasmotascan;package=nl.dijkman.plafondled;S.browser_fallback_url=https%3A%2F%2Fgithub.com%2Fldijkman%2FTasmota-android-test%2Freleases%2Flatest%2Fdownload%2FPlafondLED.apk;end'
FB='<img src="img/facebook.png" alt="" width="18" height="18" style="vertical-align:-4px;margin-right:6px;border-radius:50%">'
YT='<img src="img/youtube.png" alt="" width="18" height="18" style="vertical-align:-4px;margin-right:6px">'
IK='<img src="/Tasmota-android-test/img/ikea-home.png" alt="" width="16" height="20" style="display:inline-block;vertical-align:-4px;margin-right:4px;border-radius:3px">'
TG='<img src="img/telegram-group.png" alt="" width="18" height="18" style="vertical-align:-4px;margin-right:6px">'
D=lambda i: f"js:document.getElementById('{i}').showModal()"
M=[
 ('🤖','Android',[('⬇️ Download APK',APK),('📲 Open the app',OPEN),('📰 Latest app changes',D('chg')),('🔒 App safety','/Tasmota-android-test/safety.html'),
   ('🏠 House server on the phone',[('🎬 Video','#video-shelly-tasmota-house-server-on-phone'),('🔀 Traffic flow','/Tasmota-android-test/projects.html#house-server-flow')]),
   ('🧰 Old phone tips',[('🚨 Turn off NL-Alert','/Tasmota-android-test/nl-alert.html'),('♻️ Factory reset old phone','/Tasmota-android-test/factory-reset.html')])]),
 ('🍎','Apple',[('⬇️ Download scan-control.py (Mac, not tested yet)','https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/scan-control.py'),('📱 iPhone &amp; iPad video','#video-shelly-tasmota-iphone-ipad-explained'),('🔀 House server traffic flow','/Tasmota-android-test/projects.html#house-server-flow'),('💻 PC as house server','/Tasmota-android-test/projects.html#pc-version'),('🍓 Pi house server + Tailscale','/Tasmota-android-test/projects.html#raspberry-pi')]),
 ('🐧','Linux',[('⬇️ Download scan-control.py','https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/scan-control.py'),('💻 PC version: how to start','/Tasmota-android-test/projects.html#pc-version'),('🎬 PC version video','#video-shelly-tasmota-pc-version'),('🖥️ Chart setup on a PC','/Tasmota-android-test/chart-setup.html'),('🍓 Pi house server + Tailscale','/Tasmota-android-test/projects.html#raspberry-pi')]),
 ('🪟','Windows',[('⬇️ Download ScanControl.exe (not tested yet)','https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/ScanControl.exe'),('⬇️ Old PC: Windows 7 / 32-bit exe','https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/ScanControl-win7-32bit.exe'),('⬇️ Download scan-control.py (needs Python)','https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/scan-control.py'),('💻 PC version: how to start','/Tasmota-android-test/projects.html#pc-version'),('🎬 PC version video','#video-shelly-tasmota-pc-version'),('🖥️ Chart setup on a PC','/Tasmota-android-test/chart-setup.html')]),
 ('🌡️','Thermostat',[('🌡️ 30 euro thermostat','#thermostat-kit'),('🔥 Shelly thermostat (script in the Shelly)','/Tasmota-android-test/projects.html#thermostat'),('🛡️ How the heating stays safe','/Tasmota-android-test/projects.html#frost-guard'),('🌡️ Tasmota thermostat (testing)','/Tasmota-android-test/projects.html#tasmota-thermostat'),('📷 Thermostat screenshots','/Tasmota-android-test/projects.html#thermo-shots'),
   ('📈 Temperature chart',[('📈 Live chart','/Tasmota-android-test/projects.html#temp-history'),('🖥️ Chart setup on a PC','/Tasmota-android-test/chart-setup.html')])]),
 ('🎮','Demo',[('▶️ Live demo','demo/'),('🔥 Live thermostat demo','demo/#thermostat'),('📈 Live chart demo','demo/#history')]),
  ('🤓','Nerd',[('🤓 Build it yourself','/Tasmota-android-test/projects.html'),('💡 Philips Hue (test)','/Tasmota-android-test/projects.html#philips-hue'),(IK+'IKEA KAJPLATS in our App','/Tasmota-android-test/projects.html#ikea'),('📈 House log (how to)','/Tasmota-android-test/projects.html#house-log'),('🔌 LSC / Tuya (Action)','/Tasmota-android-test/projects.html#lsc-tuya'),('🔘 Sonoff without flashing','/Tasmota-android-test/projects.html#sonoff-ewelink'),('🧩 OpenBeken (Action LSC)','/Tasmota-android-test/projects.html#openbeken'),('📷 ESP32-S3 camera','/Tasmota-android-test/projects.html#esp32-cam'),('🔔 Doorbell camera (idea)','/Tasmota-android-test/projects.html#doorbell'),('🏃 Motion detection (ideas)','/Tasmota-android-test/projects.html#motion-ideas'),('💡 WiZ (Philips Smart LED)','/Tasmota-android-test/projects.html#wiz'),('🔀 House server traffic flow','/Tasmota-android-test/projects.html#house-server-flow'),('📡 MQTT idea','/Tasmota-android-test/projects.html#mqtt-idea'),('💡🤯 Brainstorm','#brainstorm'),
   ('📷 Screenshots',[('Tasmota','#shots'),('Shelly','#shelly-shots'),('Thermostat','/Tasmota-android-test/projects.html#thermo-shots')])]),
 ('📚','More',[('📖 How it works','/Tasmota-android-test/manual.html'),('✨ Features','#features'),('🎬 Videos','/Tasmota-android-test/videos.html'),('❓ Questions','#faq'),('💬 Comments','#cmt'),
   ('🐙 GitHub',[('Discussions','https://github.com/ldijkman/Tasmota-android-test/discussions'),('Issues','https://github.com/ldijkman/Tasmota-android-test/issues'),('Source code','https://github.com/ldijkman/Tasmota-android-test/tree/main/plafond-led-app')]),
   ('👋 Social',[(FB+'Lubèrth','https://m.facebook.com/luberth.dijkman/'),(YT+'YouTube','https://youtube.com/@luberthdijkman'),(TG+'t.me/Tasmota_Shelly','https://t.me/Tasmota_Shelly'),(TG+'t.me/Shelly_DE','https://t.me/Shelly_DE')])]),
 ('ℹ️','About',[('❓ What is this about?','#simple-h'),('🔐 Your switches stay yours','#yours-h'),('🔒 App safety','/Tasmota-android-test/safety.html'),("💜 Why free?","js:document.getElementById('why').showModal()"),
   ('🏆 Hall of Fame','https://github.com/ldijkman/Tasmota-android-test/discussions/3'),('🤖 AI cost so far','#aiCost'),('💬 Ideas, questions, feedback','#feedback'),
   ('👤 Lubèrth',[(FB+'Facebook','https://m.facebook.com/luberth.dijkman/'),(YT+'YouTube','https://youtube.com/@luberthdijkman'),('☕ I like coffee','https://paypal.me/ldijkman')])]),
]
def link(t,h):
    if h.startswith('js:'): return f'<a href="#" onclick="event.preventDefault();tbClose();{h[3:]}">{t}</a>'
    ext=h.startswith('https://') and 'github.io' not in h and '/releases/' not in h
    return f'<a href="{h}"'+(' target="_blank" rel="noopener"' if ext else '')+f'>{t}</a>'
def items(L):
    o=''
    for t,h in L:
        if isinstance(h,list): o+=f'<li class="tb-sub"><a href="#" role="button" aria-expanded="false">{t}<span class="tb-ar">»</span></a><ul class="tb-dd">{items(h)}</ul></li>'
        else: o+='<li>'+link(t,h)+'</li>'
    return o
bar='<div id="topBar" role="navigation" aria-label="Top menu">\n'
for e,t,L in M:
    bar+=f'  <div class="tb-i"><button type="button" class="tb-b" aria-expanded="false" aria-haspopup="true"><span class="tb-hide">{e}&nbsp;</span>{t} ▾</button><ul class="tb-dd">{items(L)}</ul></div>\n'
bar+='''  <div class="tb-i"><a class="tb-b tb-w" href="#appchanges" onclick="event.preventDefault();tbClose();document.getElementById('chg').showModal()">App changes</a></div>
  <div class="tb-i"><a class="tb-b tb-w" href="#webchanges" onclick="event.preventDefault();tbClose();document.getElementById('wchg').showModal()">Website changes</a></div>
  <div class="tb-i"><a class="tb-b tb-y" href="#why" onclick="event.preventDefault();tbClose();document.getElementById('why').showModal()"><span class="tb-hide">💜&nbsp;</span>Why free?</a></div>
</div>
<style>
#topBar{position:fixed;top:0;left:0;right:0;height:40px;z-index:70;display:flex;justify-content:center;align-items:stretch;background:#0a101e;border-bottom:1px solid #26314a;padding-top:env(safe-area-inset-top);box-sizing:content-box}
#topBar .tb-i{position:relative;display:flex;flex:none}
#topBar .tb-b{display:flex;align-items:center;padding:0 11px;background:none;border:0;color:var(--ink);font:inherit;font-size:.86rem;font-weight:600;text-decoration:none;cursor:pointer;white-space:nowrap}
#topBar .tb-b:hover,#topBar .tb-i.open>.tb-b{background:#1c2740;color:var(--amber)}
#topBar .tb-w{color:var(--amber)}#topBar .tb-y{color:#c79bff}
#topBar ul{margin:0;padding:0;list-style:none}
#topBar .tb-dd{display:none;position:absolute;top:100%;left:0;min-width:240px;background:#e3eef5;border:1px solid #9fb4c4;box-shadow:0 8px 20px rgba(0,0,0,.45);z-index:2}
#topBar li{position:relative}
#topBar .tb-dd a{display:flex;align-items:center;padding:10px 14px;color:#10202e;text-decoration:none;font-size:.9rem;border-top:1px solid #c5d5e0;white-space:nowrap}
#topBar .tb-dd li:first-child>a{border-top:0}
#topBar .tb-dd a:hover,#topBar li.open>a{background:#c9dde9}
#topBar .tb-sub>a{background:#eef0f2}
#topBar .tb-ar{margin-left:auto;padding-left:14px;font-size:1.35rem;line-height:1;font-weight:700;color:#2c5f86}
#topBar .tb-dd .tb-dd{top:-1px;left:100%}
#topBar .tb-i.open>.tb-dd,#topBar li.open>.tb-dd{display:block}
@media (hover:hover) and (min-width:761px){#topBar .tb-i:hover>.tb-dd,#topBar li:hover>.tb-dd{display:block}}
#topBar .tb-i:nth-last-child(-n+5) .tb-dd .tb-dd{left:auto;right:100%}
/* phones: the bar scrolls sideways, a menu opens full width under it, submenus open inside it */
@media (max-width:760px){
  #topBar{justify-content:flex-start;overflow-x:auto;scrollbar-width:none}#topBar::-webkit-scrollbar{display:none}
  #topBar .tb-b{padding:0 9px;font-size:.8rem}
  #topBar .tb-i{position:static}
  #topBar .tb-dd{position:fixed;top:calc(41px + env(safe-area-inset-top));left:8px;right:8px;min-width:0;max-height:calc(100vh - 70px);max-height:calc(100dvh - 70px);overflow-y:auto;border-radius:0 0 10px 10px}
  #topBar .tb-dd .tb-dd{position:static;max-height:none;box-shadow:none;border:0;border-top:1px solid #c5d5e0;border-radius:0;background:#d4e3ec}
  #topBar .tb-dd .tb-dd a{padding-left:30px}
  #topBar .tb-sub>a .tb-ar{transition:transform .15s}#topBar .tb-sub.open>a .tb-ar{transform:rotate(90deg)}
}
/* phones: fade + arrow at the edge when there is more to swipe to */
.tb-more{display:none;position:fixed;top:env(safe-area-inset-top);height:40px;width:38px;z-index:71;border:0;padding:0;color:var(--amber);font-size:1.5rem;font-weight:700;line-height:1;cursor:pointer}
.tb-more.r{right:0;background:linear-gradient(to right,rgba(10,16,30,0),#0a101e 55%);text-align:right;padding-right:6px}
.tb-more.l{left:0;background:linear-gradient(to left,rgba(10,16,30,0),#0a101e 55%);text-align:left;padding-left:6px}
@media (max-width:760px){.tb-more.show{display:block;animation:tbNudge 1.6s ease-in-out 3}}
@keyframes tbNudge{0%,100%{transform:translateX(0)}50%{transform:translateX(3px)}}
.tb-more.l.show{animation:none}
@media (prefers-reduced-motion:reduce){.tb-more.show{animation:none}}
#garland{top:calc(40px + env(safe-area-inset-top))!important}
nav{margin-top:40px}
</style>
<script>
function tbClose(){ document.querySelectorAll('#topBar .open').forEach(i => { i.classList.remove('open'); const b = i.querySelector(':scope > .tb-b, :scope > a'); if (b) b.setAttribute('aria-expanded', 'false'); }); }
document.querySelectorAll('#topBar button.tb-b').forEach(b => b.addEventListener('click', e => {
  e.stopPropagation(); const i = b.parentNode, open = !i.classList.contains('open'); tbClose();
  if (open){ i.classList.add('open'); b.setAttribute('aria-expanded', 'true'); } }));
document.querySelectorAll('#topBar .tb-sub > a').forEach(a => a.addEventListener('click', e => {
  e.preventDefault(); e.stopPropagation(); const li = a.parentNode, open = !li.classList.contains('open');
  li.parentNode.querySelectorAll(':scope > li.open').forEach(x => { x.classList.remove('open'); x.firstElementChild.setAttribute('aria-expanded', 'false'); });
  if (open){ li.classList.add('open'); a.setAttribute('aria-expanded', 'true'); } }));
document.querySelectorAll('#topBar .tb-dd li:not(.tb-sub) > a').forEach(a => a.addEventListener('click', tbClose));
document.addEventListener('click', e => { if (!e.target.closest('#topBar')) tbClose(); });
(() => {   // fade + arrow: more menus to the right (or left) on a phone
  const bar = document.getElementById('topBar'), mk = (c, t, d) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'tb-more ' + c;
    b.textContent = t; b.setAttribute('aria-label', d > 0 ? 'More menus' : 'Back'); b.onclick = e => { e.stopPropagation(); tbClose(); bar.scrollBy({left: d * 180, behavior: 'smooth'}); };
    bar.after(b); return b; };
  const r = mk('r', '›', 1), l = mk('l', '‹', -1);
  const upd = () => { const x = bar.scrollLeft, m = bar.scrollWidth - bar.clientWidth;
    r.classList.toggle('show', m > 4 && x < m - 4); l.classList.toggle('show', m > 4 && x > 4); };
  bar.addEventListener('scroll', upd, {passive: true}); addEventListener('resize', upd); upd(); [300, 1000, 2500].forEach(t => setTimeout(upd, t)); addEventListener('load', upd);
})();
</script>
'''
src,dst=sys.argv[1],sys.argv[2]
s=open(src).read()
a=s.index('<div id="topBar"'); E="addEventListener('load', upd);\n})();\n</script>\n"; b=s.index(E)+len(E)
s=s[:a]+bar+s[b:]
if dst.endswith('demo.html'):
    s=s.replace('<head>','<head>\n<meta name="robots" content="noindex">',1)
if 'projects.html' in dst:
    import re as _re
    ids=set(_re.findall(r'\bid="([^"]+)"',s))
    def _f(m):
        h=m.group(1)
        if h in ids or h in ('why','appchanges','webchanges','top','') or h.startswith('video-'): return m.group(0)
        return 'href="/Tasmota-android-test/#'+h+'"'
    s=_re.sub(r'href="#([^"]*)"',_f,s)
open(dst,'w').write(s)
