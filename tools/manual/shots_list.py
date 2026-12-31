DET = lambda on: "localStorage.setItem('tas_details','%d');brOpenSet(false);renderDevs();" % on
STUB = """window.Tasmota.houseInfo=()=>JSON.stringify({on:true,running:true,pin:true,urls:['http://10.10.100.23:8800  home Wi-Fi','http://100.64.10.23:8800  Tailscale']});"""
TS = """window.Tasmota.tailscaleInfo=()=>JSON.stringify({installed:true,on:true,ip:'100.64.10.23'});showTs();"""
# name, JS to run first, selector ('' = the whole screen), wait ms, scroll to this first
D = "document.querySelector"
# ---- screens
shot('main', DET(0), wait=1500, marks=['.fnav-b[aria-label="Open Tiles"]@c', '#burger@c', '#wifiCard', '#scanBtn', '.rangebtn', '.up-card', '.gfc', '#brRow button', '.grp-head .tgl@c', '#detFab@c'])
shot('main-details', DET(1), wait=1800, to='.grp')
shot('main-off', DET(0), wait=1500, to='.grp')
shot('brands', DET(0) + "brOpenSet(true);brandRender(true)", '', 900, to='#gfRow')
shot('group', DET(0), '.grp', 1500, to='.grp', marks=['.ggrip', '.grp-toggle@c', '.grp-head .tgl@c'])
shot('tiles', "openTiles()", wait=900); shot('scenes', "openScenes()", wait=900); shot('scene-edit', "openScenes();editScene('demo-evening')", wait=900)
shot('scene-lamps', "openScenes();editScene('demo-evening')", wait=900, to='.sc-row')
shot('rules', "openRules()", wait=1800); shot('rule-new', "openRules();editRule(null)", wait=900); shot('rule-edit', "openRules();editRule('demo-r2')", wait=2200)
shot('heating', "openThermo()", wait=2500, to='.thv:has(.thv-links), .thv'); shot('today', "openToday()", wait=1500)
shot('schedules', "openSchedView('10.10.100.114')", wait=3000); shot('schedules-lamp', "openSchedView('tapo:5c628b112297')", wait=3000)
shot('energy', "openEnergyView('10.10.100.114')", wait=2500); shot('houselog', "openHl()", wait=3500)
shot('history', "openHist('10.10.100.153')", wait=9000); shot('cameras', "camOpen()", wait=3500);
shot('edit', "editDev('10.10.100.114')", wait=1800); shot('edit-more', "editDev('10.10.100.114')", wait=1800, to='#edPulse')
shot('edit-thermo', "editDev('10.10.100.153')", wait=2500); shot('icons', "openIconPicker('bulb',()=>{})", wait=900)
shot('light', "hueLightOpen('1')", wait=900); shot('showopts', "openShowOpts()", wait=500); shot('group-edit', "renameGroup(loadGroups()[0].id)", wait=700)
# ---- cards
shot('card-tasmota', DET(1), '.dev[data-ip="10.10.100.114"]', 1800, marks=['.grip', '.dfn .kb@r', '.dev .ed', '.dev .x@c', '.dev .ipa@r', '.dev .sch', '.dev .en', '.dev .dpow@c'])
shot('card-shelly', "", '.dev[data-ip="10.10.100.153"]');
shot('card-openbeken', "", '.dev[data-ip="10.10.100.170"]')
shot('card-hue', DET(0), '.dev[data-hue="1"]', marks=['.hue-dev .sch', '.hue-dev .brow input@c', '.hue-dev .brow button@c']); shot('card-ikea', "", '.dev[data-ikea="ik-1"]'); shot('card-ikea-plug', "", '.dev[data-ikea="ik-9_1"]')
shot('card-ikea-sensor', "", '.dev[data-ikea="ik-5"]'); shot('card-ikea-remote', "", '.dev[data-ikea^="ik-8"]')
shot('card-wiz', "", '.wiz-dev'); shot('card-tapo-plug', "", '.dev[data-tapo="5c628b112296"]'); shot('card-tapo-bulb', "", '.dev[data-tapo="5c628b112297"]')
shot('card-govee', "", '.govee-dev'); shot('card-lsc', "", '.lsc-dev'); shot('card-sonoff', "", '.snf-dev'); shot('card-camera', "", '.cam-dev')
shot('scan-card', "", '#scanTop')
# ---- menu
shot('menu', MENU + "toggleMenu(true)", wait=500); shot('menu-more', MENU + "toggleMenu(true);document.getElementById('menu').scrollTop=520", wait=500)
shot('menu-theme', "toggleMenu(true)", '.menu .thm', 500)
for n in ('settings', 'hue', 'ikea', 'wiz', 'tapo', 'govee', 'lsc', 'snf', 'net', 'exp', 'share', 'copyfrom', 'tips', 'about', 'reqlog', 'ikeatimers', 'huedata'):
    shot('m-' + n, f"openSheet('{n}')", wait=2200)
shot('ikea-button', "ikeaBtnOpen(Object.keys(ikeaDevs).find(k=>/^ik-8/.test(k)))", wait=1200); shot('ikea-info', "ikeaInfo(Object.keys(ikeaDevs).find(k=>/^ik-8/.test(k)))", wait=1200)
shot('ikea-link', "ikeaBtnOpen('ik-14_3');setTimeout(()=>{const d=document.querySelectorAll('.ib-gl')[1];d.open=true;d.querySelector('input').checked=true},700)", wait=1400); shot('card-ikea-wheel', "", '.dev[data-ikea^="ik-14"]'); shot('ikea-wheel', "ikeaBtnOpen('ik-14_3');setTimeout(()=>{const q=s=>document.querySelector('#ikeaPxBox [data-s=\"'+s+'\"]');q('g1|dim').open=true;document.querySelector('#ikeaPxBox').scrollIntoView()},600)", wait=1600)
shot('m-house', STUB + "openSheet('house')", wait=1500); shot('ts-card', TS, '#netRow', 900)
