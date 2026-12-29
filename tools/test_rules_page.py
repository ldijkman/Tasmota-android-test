"""The Rules screen on a real house server (pc/scan-control.py --lan) with pretend switches: make a rule on the page, the server runs it, the page shows it.
   python3 tools/test_rules_page.py        (needs Playwright + Chrome)"""
import datetime, importlib.util, json, os, sys, tempfile, threading, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ['HOME'] = tempfile.mkdtemp(); sys.argv = ['scan-control.py']; sys.dont_write_bytecode = True
sp = importlib.util.spec_from_file_location('sc', R + '/pc/scan-control.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); ok = bad = 0; LOG = []; ON = {}; W = [2.0]


def chk(n, c, x=''):
    global ok, bad
    ok += bool(c); bad += not c; print('OK  ' if c else 'FAIL', n, '' if c else str(x)[:700], flush=True)


def http(url, body=None, *a, **k):
    u = m.urllib.parse.urlsplit(url); h = u.hostname; c = m.urllib.parse.parse_qs(u.query).get('cmnd', [''])[0]
    if h not in ('10.0.0.1', '10.0.0.2'): raise OSError('No route to host')
    if c in ('Power ON', 'Power OFF'): ON[h] = c.endswith('ON'); LOG.append((h, c))
    s = {'POWER': 'ON' if ON.get(h) else 'OFF'}
    return 200, json.dumps({'StatusSNS': {'ENERGY': {'Power': W[0], 'Total': 1}} if h == '10.0.0.1' else {}, 'StatusSTS': s} if c.startswith('Status') else s if c.startswith(('State', 'Power')) else {})


m.http = http; m.newer_pc = lambda: ''; DV = [{'ip': '10.0.0.1', 'friendly': 'Washer', 'name': 'w', 'icon': 'plug', 'mac': 'AABBCCDDEE01'}, {'ip': '10.0.0.2', 'friendly': 'Desk <lamp>', 'name': 'l', 'icon': 'bulb', 'mac': 'AABBCCDDEE02'}]
m._store.update({'tas_devs': json.dumps(DV), 'tas_scenes': json.dumps([{'id': 's1', 'name': 'Evening', 'icon': 'sunset', 'acts': {'10.0.0.2': 'on'}}]), 'tas_share_v': '2', 'tas_wiz_loc': json.dumps({'lat': 52.4, 'lon': 4.9}), 'tas_groups': '[]'})
m.LAN = True; m.LOCAL = R + '/plafond-led-app/app/src/main/assets'; m.load_app(); srv = m.ThreadingHTTPServer(('127.0.0.1', 8834), m.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox']); g = b.new_page(viewport={'width': 412, 'height': 900}); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
    g.add_init_script("localStorage.setItem('tas_tips_seen', '1')"); g.goto('http://127.0.0.1:8834/'); time.sleep(6)
    g.click('[aria-label="Open Rules"]'); time.sleep(1); t = g.inner_text('#rulesBody'); chk('the screen opens, house server is on', 'House server is on' in t and 'No rules yet' in t, t)
    now = datetime.datetime.now() + datetime.timedelta(minutes=2); hm = now.strftime('%H:%M')
    g.click('.rl-new'); g.click('[data-kind=time]'); g.fill('#rlTime', hm); g.dispatch_event('#rlTime', 'change'); g.click('[data-do=act]'); g.select_option('[data-tk="0"]', 's:s1'); g.click('text=Save rule'); time.sleep(1.5)
    r = m.rule_list(); chk('the rule is on the server', len(r) == 1 and r[0]['w']['T'] == hm and r[0]['t'] == [{'s': 's1'}], r); chk('it says when it runs next', hm in g.inner_text('.rul .s'), g.inner_text('.rul'))
    m.rules_clock(now); time.sleep(1.5); chk('the server runs it at its time', ('10.0.0.2', 'Power ON') in LOG, LOG); g.evaluate('rulesAsk().then(rulesDraw)'); time.sleep(1); t = g.inner_text('.rul'); chk('and the page shows it', 'Evening: 1 of 1 done' in t, t)
    # washing machine ready -> lamp on for 10 min
    g.click('.rl-new'); g.click('[data-kind=w]'); g.wait_for_selector('#rlKey option:nth-child(2)', state='attached', timeout=20000); o = g.inner_text('#rlKey'); chk('the watts of the plug are in the list', 'Washer' in o and '2 W' in o and 'lamp' not in o, o)
    g.select_option('#rlKey', 'aabbccddee01|w'); g.click('[data-do=act]'); g.select_option('[data-tk="0"]', 'd:10.0.0.2'); g.select_option('#rlTm0', '10'); g.click('text=Save rule'); time.sleep(1.5); r = m.rule_list()[1]
    chk('saved like the engine wants it', r['w'] == {'k': 'val', 'key': 'aabbccddee01|w', 'op': 'lt', 'v': 5, 'u': 'W', 'm': 3, 'n': 'Washer'} and r['t'] == [{'d': '10.0.0.2', 'a': 'on', 'm': 10}], r)
    g.reload(); time.sleep(4); r2 = json.loads(g.evaluate('JSON.stringify(loadRules()[1])')); chk('the same after a reload', r2 == r, r2)
    LOG.clear(); W[0] = 300; m.rules_watch(1e6); W[0] = 1; m.rules_watch(1e6 + 30); m.rules_watch(1e6 + 120); a = [x for x in LOG if 'Power O' in x[1]]; m.rules_watch(1e6 + 215); time.sleep(1); chk('washing machine ready: the lamp goes on after 3 minutes', not a and ('10.0.0.2', 'Power ON') in LOG, LOG); chk('and off again in 10', '10.0.0.2' in m._R['off'], m._R['off'])
    g.click('[aria-label="Open Rules"]'); time.sleep(1); g.click('.rul:nth-of-type(3) .rl-sw'); time.sleep(1.2); chk('switch a rule off', m.rule_list()[1]['on'] is False, m.rule_list()); t = g.inner_text('#rulesBody'); chk('names are shown safely', 'Desk ‹lamp›' in t or 'Desk <lamp>' in t, t)
    # scene screen + deleting the scene
    g.evaluate('closeRules();openScenes()'); time.sleep(.5); t = g.inner_text('#ssGrid'); chk('bolt on the scene tile', '⚡ Next' in t, t); g.evaluate("editScene('s1')"); chk('Run by itself in the scene editor', hm in g.inner_text('#scRules'), g.inner_text('#scRules'))
    g.evaluate('deleteSceneDraft()'); t = g.inner_text('#confirmText'); g.click('#confirmYes'); time.sleep(1); chk('deleting the scene says so and takes its rule along', '1 rule runs' in t and [x['w']['k'] for x in m.rule_list()] == ['val'], (t, m.rule_list()))
    tok = g.evaluate("fetch('/api/rules', {method: 'POST', body: '{}'}).then(r => r.status)"); chk('nobody without the token', tok == 403, tok)
    g.evaluate("window.__PC.lan = false; openRules(); rulesDraw()"); t = g.inner_text('#rulesBody'); chk('without --lan: the red bar', 'paused: house server is off' in t and '--lan' in t and 'Paused' in t.replace('Rules are paused', '') or 'Switched off' in t, t); chk('no errors on the page', not errs, errs); b.close()
print('\n%d OK, %d wrong' % (ok, bad)); os._exit(bool(bad))
