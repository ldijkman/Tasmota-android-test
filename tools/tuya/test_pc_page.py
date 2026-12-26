"""PC 1.35 in a real browser: log in, add, switch, schedules in the device and by this program, a second device (house server).
   python3 tools/tuya/test_pc_page.py   (needs playwright, tinytuya, tuya-device-sharing-sdk)"""
import asyncio, datetime, json, os, socket, subprocess, sys, tempfile, time
from playwright.async_api import async_playwright
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = R + '/tools/tuya/'; T = tempfile.mkdtemp(); PR = []
E = dict(os.environ, HOME=T, SC_TUYA_LOGIN='http://127.0.0.1:8099', PYTHONUNBUFFERED='1')
def run(n, *a):
    p = subprocess.Popen([sys.executable, *a], stdout=open(T + '/' + n, 'w'), stderr=subprocess.STDOUT, env=E); PR.append(p); return p
one = lambda ip, v: run(ip + '.log', '-c', "import sys;sys.path.insert(0,%r);import fake_plug as f;f.plug(%r,%r)" % (D, ip, v))
PLUG, LAMP, K = 'bfplug00000000000001', 'bflamp00000000000001', 'k3y#0123456789ab'
sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try: sk.connect(('10.255.255.255', 1)); ME = sk.getsockname()[0]
except OSError: ME = ''
ok = bad = 0
def chk(n, c, x=''):
    global ok, bad
    ok += bool(c); bad += not c; print('OK  ' if c else 'FAIL', n, '' if c else str(x)[:400], flush=True)
async def main():
    run('tuya.log', D + 'fake_tuya.py'); srv = lambda: run('pc.log', R + '/pc/scan-control.py', '--local', R + '/plafond-led-app/app/src/main/assets', '--no-open', '--lan', '--pin', '1234', '--port', '8841'); s = srv(); time.sleep(4)
    async with async_playwright() as p:
        b = await p.chromium.launch(); er = []
        async def page(u, mob=False):
            c = await b.new_context(viewport={'width': 412, 'height': 900} if mob else {'width': 900, 'height': 950}, geolocation={'latitude': 52, 'longitude': 5}, permissions=['geolocation'])
            await c.add_init_script("localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_first','{\"off\":1}')")
            g = await c.new_page(); g.on('pageerror', lambda e: er.append(str(e))); await g.goto(u); return g
        g = await page('http://127.0.0.1:8841/'); await g.wait_for_timeout(3000); await g.evaluate("window.netPhonePrefix=()=>'127.0.0.'")
        body = lambda g: g.evaluate("document.getElementById('lscBox').innerText")
        await g.evaluate("openSheet('lsc')"); await g.wait_for_timeout(600); chk('asks for the User Code', await g.locator('#tuCodeP').count() == 1, await body(g))
        await g.fill('#tuCodeP', 'AbC123'); await g.evaluate("void tuyaLogin()"); await g.wait_for_timeout(1500); await g.screenshot(path=T + '/qr.png'); chk('QR code shows', await g.locator('#lscBox svg, #lscBox img, #lscBox canvas').count() > 0, await body(g))
        await g.wait_for_function("document.getElementById('lscBox').innerText.includes('LSC Power Plug')", timeout=60000); t = await body(g); chk('devices listed', 'LSC smart GU10' in t and 'lamp' in t, t); chk('no camera in the list', 'Indoor' not in t, t)
        lp = one('127.0.0.36', '3.5L'); time.sleep(1.5); await g.evaluate("i=>lscAdd(i)", LAMP); L = await g.evaluate("lscList()"); chk('lamp added', len(L) == 1 and L[0]['ip'] == '127.0.0.36', [L, await body(g)])
        lp.kill(); lp.wait(); one('127.0.0.35', '3.5'); time.sleep(1.5); await g.evaluate("i=>lscAdd(i)", PLUG); one('127.0.0.36', '3.5L'); L = await g.evaluate("lscList()"); chk('plug added', len(L) == 2 and L[1]['ip'] == '127.0.0.35', L)
        await g.screenshot(path=T + '/sheet.png'); chk('no key in the page', K not in await g.evaluate("JSON.stringify(localStorage)+document.documentElement.innerHTML")); await g.evaluate("closeSheet()"); await g.wait_for_timeout(2500)
        await g.evaluate("i=>lscSet(i,true)", PLUG); await g.wait_for_timeout(2500); t = await g.evaluate("document.getElementById('devList')?.innerText||document.body.innerText"); chk('plug on, watts on the card', ' W' in t, t[:300]); await g.screenshot(path=T + '/cards.png')
        raw = lambda g, m, k: g.evaluate("async([m,k])=>{const x=lscGet?lscGet(m):0;const r=await appCall('lsc',[m,lscList().find(y=>y.m===m).ip,lscList().find(y=>y.m===m).v||'','','['+k+']',String(k)],9000);return r.dps[k]}".replace('lscGet?lscGet(m):0', '0'), [m, k])
        chk('plug really on', await raw(g, PLUG, '1') is True); await g.evaluate("i=>lscSet(i,true)", LAMP); await g.wait_for_timeout(1500); chk('lamp really on', await raw(g, LAMP, '20') is True)
        # schedule inside the plug
        S = "async([m,t])=>{lscUpd(m,{t,dw:1});await lscPush(m)}"; T_ = lambda t, a: {'E': 1, 'M': 0, 'T': t, 'D': '1111111', 'A': a, 'B': 0}
        await g.evaluate(S, [PLUG, {'1': T_('05:00', 1), '2': T_('06:30', 0)}]); chk('schedule written in the plug', bool(await raw(g, PLUG, '42')), await raw(g, PLUG, '42'))
        await g.evaluate("i=>openSchedView('lsc:'+i)", PLUG); await g.wait_for_timeout(4500); n = await g.evaluate("document.getElementById('schedRelayNote').textContent"); chk('note: kept in the plug', 'in the plug itself (confirmed' in n and 'phone' not in n, n); print('     ', n); await g.evaluate("closeSchedView()"); await g.wait_for_timeout(1500)
        # the lamp: switched by this program at the exact minute
        await g.evaluate("i=>lscSet(i,true)", LAMP); w = datetime.datetime.now(); w += datetime.timedelta(minutes=2 if w.second > 25 else 1); hm = w.strftime('%H:%M'); await g.evaluate("i=>lscUpd(i,{keep:'house'})", LAMP); await g.evaluate(S, [LAMP, {'2': T_(hm, 0)}])
        await g.evaluate("i=>openSchedView('lsc:'+i)", LAMP); await g.wait_for_timeout(3000); n = await g.evaluate("document.getElementById('schedRelayNote').textContent"); chk('note: this PC does it', 'Schedule 1: this PC.' in n and 'No answer' not in n, n); print('     ', n); await g.screenshot(path=T + '/sched.png'); await g.evaluate("closeSchedView()"); await g.wait_for_timeout(1500)
        await g.evaluate("i=>lscEdit(i)", LAMP); await g.wait_for_timeout(1200); t = await g.evaluate("document.getElementById('editView').innerText"); chk('Edit: kept in the lamp or this PC', 'this PC' in t and 'this phone' not in t, t); await g.screenshot(path=T + '/edit.png'); await g.evaluate("closeEditView()")
        # a phone at home
        h = None
        if ME:
            h = await page('http://%s:8841/' % ME, True); await h.fill('input', '1234'); await h.keyboard.press('Enter'); await h.wait_for_timeout(6000); t = await h.evaluate("JSON.stringify(lscList().map(x=>x.n||x.ip))+lscCount()"); chk('second device sees both', t.endswith('2'), t)
            chk('second device: no camera login', await h.evaluate("!!(tuyaOk()&&Tasmota.tuyaUrl)") is False); await h.evaluate("i=>lscSet(i,false)", PLUG); await h.wait_for_timeout(1500); chk('second device switches the plug', await raw(h, PLUG, '1') is False)
            await h.evaluate("i=>lscUpd(i,{n:'Boiler'})", PLUG); await g.wait_for_timeout(8000); chk('a change there shows here, no reload', any(x.get('n') == 'Boiler' for x in await g.evaluate("lscList()")), await g.evaluate("lscList()"))
            await h.evaluate("i=>openSchedView('lsc:'+i)", LAMP); await h.wait_for_timeout(3000); n = await h.evaluate("document.getElementById('schedRelayNote').textContent"); chk('note there: the house server PC', 'the house server PC.' in n, n); await h.screenshot(path=T + '/phone.png')
        on = await raw(g, LAMP, '20'); chk('lamp still on before its time', on is True or datetime.datetime.now() >= w.replace(second=0), on)
        while datetime.datetime.now() < w.replace(second=0, microsecond=0) + datetime.timedelta(seconds=4): await asyncio.sleep(.5)
        chk('lamp off within 4 s of its minute', await raw(g, LAMP, '20') is False); print('     ', open(T + '/pc.log').read().splitlines()[-1])
        # after a restart the login, keys and times are still there
        s.kill(); s.wait(); s = srv(); time.sleep(4); await g.goto('http://127.0.0.1:8841/'); await g.wait_for_timeout(5000); chk('after a restart: still added and answering', await g.evaluate("lscList().length===2&&lscList().every(x=>lscUp(x.m))"), await g.evaluate("JSON.stringify(lscSt)")); chk('still logged in', await g.evaluate("Tasmota.tuyaReady()"))
        chk('no page errors', not er, er); await b.close()
try: asyncio.run(main())
finally:
    for q in PR: q.kill()
print(ok, 'ok', bad, 'bad ', T); sys.exit(bad > 0)
