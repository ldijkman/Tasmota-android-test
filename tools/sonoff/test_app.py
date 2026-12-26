#!/usr/bin/env python3
# The Sonoff (eWeLink firmware) part of the app page, in the demo (made-up Sonoffs). Needs /tmp/demo (see CLAUDE.md, Testing locally) and Playwright.
import json, os, sys, time
from playwright.sync_api import sync_playwright
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/snfshots'; os.makedirs(OUT, exist_ok=True); ok = bad = 0
def t(n, c, x=''):
    global ok, bad
    ok, bad = ok + bool(c), bad + (not c); print(('OK   ' if c else 'BAD  ') + n, '' if c else x)
R4, CH = '1000d3m001', '1000d3m002'
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 412, 'height': 900}, device_scale_factor=2, timezone_id='Europe/Amsterdam'); g = c.new_page(); errs = []
    g.on('pageerror', lambda e: errs.append(str(e))); g.add_init_script("localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_first','{\"off\":1}')")
    g.goto('file:///tmp/demo/index.html'); g.wait_for_timeout(5000); e = g.evaluate
    shot = lambda n: g.screenshot(path=f'{OUT}/{n}.png')
    t('card on the main list, on', e(f"!!document.querySelector('.snf-dev[data-snf=\"{R4}\"] .dpow.on')")); t('auto-off on the card', 'auto-off 10 min' in e(f"document.querySelector('.snf-dev').innerText") or 'off in' in e(f"document.querySelector('.snf-dev').innerText"), e("document.querySelector('.snf-dev').innerText"))
    e("document.querySelector('.snf-dev').scrollIntoView({block:'center'})"); g.wait_for_timeout(500); shot('card'); e(f"snfToggle('{R4}')"); g.wait_for_timeout(300); t('off at once', not e(f"snfIsOn('{R4}')")); g.wait_for_timeout(2500); t('stays off after reading', not e(f"snfIsOn('{R4}')"))
    e(f"snfToggle('{R4}')"); g.wait_for_timeout(2500); t('on again, countdown runs', e(f"snfIsOn('{R4}')") and 'off in 9:5' in ' '.join(e("document.querySelector('.snf-dev').innerText").split()), e("document.querySelector('.snf-dev').innerText"))
    # menu + keys + find
    e("openSheet('snf')"); g.wait_for_timeout(500); shot('menu'); g.fill('#snfCode', '12'); e('snfKeys()'); g.wait_for_timeout(200); t('2 digits: said so', '6 digits' in e('snfMsg')); e('snfFind()'); g.wait_for_timeout(3500); t('4CH needs its key', 'needs its key' in e("document.getElementById('snfBox').innerText")); shot('needkey')
    g.fill('#snfCode', '123 456'); g.click('text=Get the keys from my PC'); g.wait_for_timeout(5500); t('keys, then found and added', e('snfList().length') == 2 and e(f"snfOf('{CH}').o.length") == 4 and e(f"snfOf('{R4}').o.length") == 1, e('snfMsg')); t('says so', e('snfMsg').startswith('✅'), e('snfMsg')); shot('found')
    e(f"closeSheet();snfOpen('{CH}')"); g.wait_for_timeout(500); e(f"snfSet('{CH}',true,2)"); g.wait_for_timeout(2300); t('one output of 4', e(f"snfOuts && [0,1,2,3].map(k=>snfOut(snfS('{CH}'),k)).join()") == 'false,false,true,false'); shot('four'); e('snfTest()'); g.wait_for_timeout(4500); t('test text', 'read 3' in e('snfTestTxt') and CH not in e('snfTestTxt'), e('snfTestTxt')); e('closeSheet()')
    # edit
    e(f"snfEdit('{R4}')"); g.wait_for_timeout(400); shot('edit'); t('auto-off list to 60 min', e("[...document.querySelectorAll('#edPulse option')].map(o=>o.value).join()") == '0,1,2,3,5,10,15,20,30,45,60,custom', e("[...document.querySelectorAll('#edPulse option')].map(o=>o.value).join()"))
    g.fill('#edF', 'Hall <b>'); g.select_option('#edPulse', '5'); g.click('#evSave'); g.wait_for_timeout(2500); t('name + auto-off saved in the Sonoff', e(f"snfOf('{R4}').n") == 'Hall b' and e(f"snfAoMs(snfOf('{R4}'))") == 300000)
    # schedules
    e(f"openSchedView('snf:{R4}')"); g.wait_for_timeout(2500); tx = e("document.getElementById('schedView').innerText"); t('schedules read back', e("document.querySelector('#on1T, #on1, [id^=on1]') !== null") and '23:15' in e("[...document.querySelectorAll('#schedView input,#schedView select')].map(x=>x.value).join(' ')"), tx[:200]); t('says who switches', 'house server' in e("document.getElementById('schedRelayNote').textContent")); shot('sched')
    e('closeSchedView()'); g.wait_for_timeout(600)
    r = e(f"""(async()=>{{const k='snf:{CH}';await appGet(urlFor(k,'Timer3 '+JSON.stringify({{Enable:1,Mode:0,Time:'7:05',Days:'0111110',Action:1}})));await appGet(urlFor(k,'Timer4 '+JSON.stringify({{Enable:1,Mode:1,Time:'-00:30',Days:'0111110',Action:0}})));await appGet(urlFor(k,'Timers 1'));const a=await appGet(urlFor(k,'Timers'));return JSON.stringify([a.Timer3,a.Timer4])}})()"""); t('times written and read', '"Time":"07:05"' in r and '"Time":"-00:30"' in r and '"Mode":1' in r, r)
    g.wait_for_timeout(900); C = json.loads(e('window.__eweCfg')); d = {x['m']: x for x in C['devs']}; t('the house server gets them', d[CH]['o'] == [0, 1, 2, 3] and [x['n'] for x in d[CH]['t']] == [3, 4] and d[R4]['port'] == 8081 and d[R4]['enc'] is True, C)
    # tiles, scenes, links, group
    e('openTiles()'); g.wait_for_timeout(700); t('tile', e(f"!!document.querySelector('.tile[data-ip=\"snf:{R4}\"]')")); on = e(f"snfIsOn('{R4}')"); e(f"quickToggle('snf:{R4}')"); g.wait_for_timeout(400); t('tile switches', e(f"snfIsOn('{R4}')") != on); shot('tiles'); e('closeTiles()')
    e("runScene('demo-all-on')"); g.wait_for_timeout(4000); t('scene All on', e(f"snfIsOn('{R4}')") and e(f"snfIsOn('{CH}')")); e("runScene('demo-all-off')"); g.wait_for_timeout(4000); t('scene All off', not e(f"snfIsOn('{R4}')") and not e(f"snfIsOn('{CH}')"))
    e(f"localStorage.setItem('tas_links',JSON.stringify([['snf:{R4}','snf:{CH}']]))"); e(f"snfToggle('{R4}')"); g.wait_for_timeout(900); t('linked card follows', e(f"snfIsOn('{CH}')"))
    e("(()=>{const G=loadGroups(),a=snfList();a[0].g=G[0].id;snfSave(a);renderDevs()})()"); g.wait_for_timeout(300); t('in a group', e(f"!!document.querySelector('.grp .snf-dev[data-snf=\"{R4}\"]')")); gid = e('loadGroups()[0].id'); e(f"groupPower('{gid}')"); g.wait_for_timeout(800); t('group switch', not e(f"snfIsOn('{R4}')"))
    # gone, wrong key
    e("Tasmota.eweSend=(...a)=>setTimeout(()=>window.__cb&&0,0)||0"); e("(()=>{const r=Tasmota.eweRead;Tasmota.eweRead=(l,id)=>r('[]',id)})()"); e('snfAt=0;snfLoad()'); g.wait_for_timeout(500); e('snfLoad()'); g.wait_for_timeout(600); t('no answer 2 times = not reachable', 'not reachable' in e("document.querySelector('.snf-dev').innerText")); e(f"snfTake({{id:'{R4}',err:'badkey'}});snfChanged()"); g.wait_for_timeout(300); t('wrong key: said so', 'the key does not fit' in e(f"document.querySelector('.snf-dev[data-snf=\"{R4}\"]').innerText")); shot('gone')
    t('no key in the page', 'devicekey' not in e('JSON.stringify(localStorage)')); t('no page errors', not errs, errs); b.close()
print(ok, 'OK,', bad, 'BAD'); sys.exit(bad)
