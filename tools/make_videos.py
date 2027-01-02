"""site/videos.html = all videos, with search.   python3 tools/make_videos.py
Titles, pictures and lengths come from the video list in site/index.html; a new video there without a line in ITEMS stops this.
Spoken texts (also searched) come from tools/video/script_*.md and render_*.py. Frame: tools/videos/videos.html. Check: tools/videos/check.py."""
import ast, glob, html, json, os, re, zlib
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); rd = lambda p: open(R + '/' + p, encoding='utf-8').read(); esc = lambda s: html.escape(s, quote=True)
W = rd('tools/works/works.html'); M = rd('site/index.html'); MAN = rd('site/manual.html'); bad = []
ST = 'shelly-tasmota-'
GROUPS = [('start', 'Start here', 'New with the App? Watch these first.'),
          ('brand', 'Brands', 'How to get them into the App, step by step.'),
          ('time', 'Schedules, scenes and rules', 'Let the house do it.'),
          ('look', 'Groups, cards and icons', 'Make the App yours.'),
          ('heat', 'Heating, graphs and power', 'Thermostat, temperatures and watts.'),
          ('cam', 'Cameras', 'An old phone or a 10 euro board. No cloud.'),
          ('house', 'House server, PC and iPad', 'The App on every screen in the house.'),
          ('away', 'Tailscale: away from home', 'Your lamps from anywhere, without opening your router.'),
          ('old', 'Older videos', 'Still right, but the App looks different now. Or there is a newer video.')]
# file, group, date, title, what you learn, links (text, address), search words that are not in the title
m = lambda i, t='How it works': (t, 'manual.html#' + i)
ITEMS = [
 ('scan-control-one-app', 'start', '2027-01-01', 'An app for every lamp!? One is enough', 'The App in half a minute: scan, tap, a mood for the whole room, and lamps that go on by themselves.', [m('start'), ('Try the live demo', 'demo/')], 'ad short intro what is it scene scenes mood sunset hue ikea tapo shelly tasmota trailer facebook'),
 (ST + 'first-start', 'start', '2026-12-25', 'First start, step by step', 'Find your lamps, give them a name and a group, set a time. Hue and IKEA too.', [m('start')], 'begin beginner new install wifi scan pair tutorial help'),
 (ST + 'full-tour', 'start', '2026-12-01', 'The full tour, at a calm pace', 'The main screens one after the other: list, edit, schedules, tiles, scenes, heating.', [m('list')], 'overview demo everything screens tiles heating schedules icons colour bulb'),
 (ST + 'network-scan', 'start', '2026-12-10', 'Network scan: every device on your Wi-Fi', 'See what is on your Wi-Fi: names, addresses, and what it is.', [m('m-net')], 'ip address mac router printer find search devices'),
 (ST + 'find-new-devices', 'start', '2026-12-11', 'Find new devices: set up a new switch', 'The App finds a new Tasmota or Shelly and puts it on your Wi-Fi.', [m('m-findnew')], 'add pair access point ap setup wifi password'),
 (ST + 'copy-from-phone', 'start', '2026-12-11', 'Copy your setup from another phone', 'Switches, groups and scenes to a second phone, with one QR code.', [m('second-phone')], 'share import export backup transfer qr family new phone'),
 (ST + 'tapo', 'brand', '2026-12-26', 'TP-Link Tapo plugs: how to', 'Wi-Fi tips, login, on and off, watts, and schedules kept in the plug.', [m('m-tapo'), ('The long story', 'projects.html#tapo'), ('All models', 'works.html#tplink')], 'kasa p100 p115 l530 energy power socket'),
 (ST + 'lsc-action', 'brand', '2026-12-26', 'LSC Smart Connect (Action): how to', 'Log in once for the key. Then the plug and the lamp work on your own Wi-Fi.', [m('m-lsc'), ('The long story', 'projects.html#lsc-tuya'), ('Tuya brands', 'works.html#lsc')], 'tuya smart life user code qr gu10 plug lamp key'),
 (ST + 'philips-hue', 'brand', '2026-12-10', 'Philips Hue in the App', 'Press the button on the Bridge, and your Hue lamps are in the list.', [m('m-hue'), ('The long story', 'projects.html#philips-hue')], 'bridge zigbee lamp bulb colour innr pairing signify'),
 (ST + 'ikea', 'brand', '2026-12-12', 'IKEA lamps and plugs in the App', 'Connect the DIRIGERA hub, then switch, dim and colour the lamps.', [m('m-ikea'), ('The long story', 'projects.html#ikea')], 'dirigera hub kajplats tradfri matter thread zigbee grillplats bulb'),
 (ST + 'ikea-buttons', 'brand', '2026-12-14', 'An IKEA button switches Tasmota, Shelly and Hue', 'The BILRESA button for all your brands. Also both buttons at once.', [m('card-ikea'), ('The scroll wheel', 'works.html#wheel')], 'bilresa remote wall switch dimmer knob'),
 (ST + 'openbeken-schedules', 'brand', '2026-12-17', 'OpenBeken schedules, kept in the plug', 'Times stay in the plug, also after a power cut.', [m('card-brands'), ('The long story', 'projects.html#openbeken')], 'obk beken bk7231 lsc tuya flash autoexec timer'),
 ('shelly-how-to', 'brand', '2026-11-20', 'Add and use a Shelly', 'A new Shelly 1 Gen3, from the box to its first schedule.', [m('add-shelly'), ('All Shelly models', 'works.html#shelly')], 'new setup wifi relay gen3 install pair'),
 ('shelly-device-card', 'brand', '2026-11-21', 'The Shelly card explained', 'Line by line: temperature, signal, firmware, Bluetooth, auto-off.', [m('card-shelly')], 'mac ip uptime mqtt access point ap update badge gen3'),
 ('shelly-1-gen3-button', 'brand', '2026-11-22', 'Shelly 1 Gen3: the tiny button', 'Hold 5 seconds for its own Wi-Fi, 10 seconds for a factory reset.', [m('card-shelly')], 'reset label potential-free contact dry contact 230 v manual erase'),
 (ST + 'rules', 'time', '2026-12-29', 'Rules: your house does it by itself', 'When this happens, then do that: after sunset, laundry ready, all off at night.', [m('make-rule'), ('Try it in the demo', 'demo/#rules')], 'automation automatic if then ifttt trigger washing machine watts'),
 (ST + 'scenes-moods', 'time', '2026-12-27', 'Scenes with moods, and an IKEA button runs one', 'Brightness, colour and warm or cool white per lamp, in one tap.', [m('make-scene'), ('Try it in the demo', 'demo/#scenes')], 'colour dim evening atmosphere bilresa button movie'),
 ('tasmota-timers', 'time', '2026-11-16', 'Timers with sunrise and sunset', 'On and off times, weekdays, and a few minutes before or after the sun.', [m('make-schedule'), ('Try it in the demo', 'demo/#schedules')], 'schedule clock time weekday offset sun evening'),
 ('tasmota-auto-off', 'time', '2026-11-18', 'Auto-off, also with the button', 'It switches itself off after some minutes, without the phone.', [m('autooff')], 'countdown timer pulse pulsetime bathroom fan minutes'),
 ('tasmota-scenes', 'time', '2026-11-17', 'Make a scene', 'More lamps with one tap, like “Movie night”.', [m('make-scene')], 'group several switches movie all off'),
 ('tasmota-arrange-scenes', 'time', '2026-11-18', 'Arrange scenes on a grid', 'Drag the scenes to the place where you want them.', [m('scenes')], 'move order sort drag swap empty spot'),
 ('shelly-toilet-fan', 'time', '2026-11-21', 'Toilet fan with a Shelly', 'One press on the button: the fan runs, and stops by itself.', [m('autooff')], 'bathroom ventilation push button sw input wiring auto-off extractor'),
 ('shelly-christmas-tree', 'time', '2026-11-22', 'Christmas tree on a timer', 'On after sunset, off at bedtime. With a twinkling icon.', [m('make-schedule')], 'xmas lights schedule sunset garden'),
 ('tasmota-groups', 'look', '2026-11-17', 'Groups, details and removing a switch', 'Make rooms, drag cards, fold a group, remove what is gone.', [m('make-group')], 'room order delete drag move fold hide'),
 (ST + 'group-chips', 'look', '2026-12-05', 'Show only the groups you want', 'Each phone or tablet can show its own rooms.', [m('group')], 'filter chips room hide tablet house server'),
 ('tasmota-icons', 'look', '2026-11-16', 'Change icon and colour', '7,400 icons, and your own colour when a lamp is on.', [m('edit')], 'picture symbol name rename coffee machine'),
 ('tasmota-wall-panel', 'look', '2026-11-17', 'Old phone or tablet as wall panel', 'Screen stays on, goes dim, and the App is the home screen.', [m('wallpanel')], 'kiosk dim keep screen on home button mount'),
 ('tasmota-add-device', 'look', '2026-11-16', 'Add a new Tasmota', 'From the menu: pick the device, type your Wi-Fi password, done.', [m('add-new')], 'new setup wifi access point flash'),
 ('shelly-thermostat-26-7', 'heat', '2026-11-27', 'The thermostat, step by step', 'A Shelly and a sensor become your thermostat, with Comfort and Eco.', [m('make-thermostat'), ('What you need', './#thermostat-kit')], 'heating boiler temperature 30 euro ds18b20 script comfort eco'),
 (ST + 'thermostat-rules', 'heat', '2026-12-06', 'A thermostat in every Tasmota', 'One button puts the lines in your Tasmota. No script, no own build.', [m('make-thermostat'), ('The long story', 'projects.html#tasmota-thermostat')], 'heating rule1 mem1 sensor ds18b20 dht22 boiler'),
 ('shelly-thermostat-heat-cool', 'heat', '2026-11-28', 'Heat or cool: airco mode', 'In summer the same thermostat switches the airco.', [m('heating')], 'cooling air conditioning aircon summer snowflake wood stove'),
 ('shelly-addon-ds18b20', 'heat', '2026-11-25', 'Sensor Add-on with a DS18B20', 'Put a temperature sensor on your Shelly, and see it in the App.', [('The wiring', 'projects.html#shelly-addon'), m('card-shelly')], 'temperature sensor add-on one wire peripheral offset calibrate'),
 ('shelly-temperature-history', 'heat', '2026-11-29', 'Temperature history chart', 'Room, target and heating in one chart. Swipe to last night.', [m('history'), ('See a live chart', 'projects.html#chart')], 'graph google sheet log night heating'),
 ('chart-setup-on-a-pc', 'heat', '2026-11-30', 'Chart setup on a PC', 'The two Google links, step by step.', [('The PC guide', 'chart-setup.html')], 'google sheet form link copy history graph log computer'),
 (ST + 'power-lines', 'heat', '2026-12-03', 'Power lines: watts in the chart', 'See when the lamp or the kettle was on. Also: the house server on iPhone.', [m('history')], 'energy watt kwh electricity usage consumption graph'),
 (ST + 'house-log', 'heat', '2026-12-15', 'House log, explained so a child gets it', 'Your house keeps a diary of temperatures, watts and on or off. No Google.', [m('houselog'), ('The long story', 'projects.html#house-log')], 'graph energy kwh electricity usage consumption history chart sqlite csv'),
 (ST + 'camera-stream', 'cam', '2026-12-20', 'Camera Stream: an old phone as a live camera', 'Install one small app, and the old phone is a camera in your house.', [m('cameras'), ('The long story', 'projects.html#old-phone-cam')], 'webcam security ip camera mjpeg vlc android surveillance'),
 (ST + 'baby-camera', 'cam', '2026-12-21', 'Old phone as baby camera, picture and sound', 'See and hear the baby room from any phone. No cloud, no account.', [('The long story', 'projects.html#old-phone-cam'), m('cameras')], 'baby monitor babyphone listen microphone cry crib night camera stream'),
 (ST + 'esp32-camera', 'cam', '2026-12-19', 'ESP32-S3 camera, live in the App', 'A board of about 10 euro: flash it from the browser, and watch.', [('Flash page', 'cam-flash.html'), ('The long story', 'projects.html#esp32-cam')], 'webcam esp32-cam flash rtsp mjpeg ov2640 security ip camera'),
 (ST + 'raspberry-pi-card', 'house', '2027-01-02', 'Raspberry Pi: a house server on one SD card', 'Long and calm: download, write the card, fill in the text file, first start, ssh, and useful Linux commands.', [('Download and how to', 'works.html#pi'), ('Useful Linux commands', 'works.html#linux'), m('houseserver')], 'raspberry pi rpi image img sd card imager scan-control.txt ssh login password terminal linux commands bash nmtui raspi-config headless bootfs undervoltage pi4 pi5 pi3 zero'),
 (ST + 'house-server-autostart', 'house', '2026-12-30', 'House server: starts by itself after a restart', 'One tick, and it is back after a power cut. Phone, PC and Pi.', [m('autostart'), ('All commands', 'works.html#autostart')], 'boot autostart reboot power failure systemd windows linux mac raspberry pi'),
 (ST + 'find-house-server', 'house', '2026-12-29', 'Find your house server with Network scan', 'Forgot the address? Scan, open it, and make an icon for it.', [m('find-server')], 'ip address pin lost home screen shortcut'),
 (ST + 'house-server-on-phone', 'house', '2026-12-06', 'House server on the phone', 'An old Android phone serves the App to every screen in the house.', [m('houseserver')], 'ipad iphone browser pin qr code tablet'),
 (ST + 'iphone-ipad-explained', 'house', '2026-12-02', 'iPhone and iPad, explained', 'How to use the App in Safari, with its own icon.', [m('iphone')], 'apple ios safari home screen app store house server pc'),
 (ST + 'pc-version', 'house', '2026-12-02', 'The App on your PC', 'One file for Windows, Linux or Mac.', [m('pc'), ('Download', 'works.html#versions')], 'computer laptop python exe desktop windows linux mac'),
 (ST + 'router-tailscale', 'away', '2027-01-01', 'Let the router do it', 'Some routers have Tailscale inside, like GL.iNet. Five steps, and no old phone at home.', [m('away'), ('Tailscale guide', 'https://github.com/ldijkman/Tasmota-android-test/blob/main/tailscale.md')], 'tailscale vpn router gl.inet glinet gl-be6500 flint openwrt subnet lan key expiry outside mobile data anywhere'),
 ('tasmota-tailscale', 'away', '2026-11-16', 'Away from home with Tailscale VPN', 'Switch your lamps from anywhere, without opening your router.', [m('away')], 'remote outside internet mobile data 4g 5g holiday secure'),
 (ST + 'new-13-december', 'old', '2026-12-13', 'News of 13 December', 'Swipe between screens, IKEA timers on the hub, auto-off.', [m('gestures')], 'swipe ikea timer hub battery sensor'),
 (ST + 'new-12-december', 'old', '2026-12-12', 'News of 12 December', 'The slider of All of today, Router check, and mouse help.', [m('today')], 'timeline router security ports bluetooth mouse'),
 (ST + 'iphone-ipad-tested', 'old', '2026-12-02', 'iPhone and iPad, tested', 'The first test with real switches. Newer: “iPhone and iPad, explained”.', [m('iphone')], 'apple ios safari linux mint house server'),
 (ST + 'iphone-ipad', 'old', '2026-12-02', 'iPhone and iPad: the house server', 'The first version. Newer: “iPhone and iPad, explained”.', [m('iphone')], 'apple ios safari'),
 ('tasmota-install', 'old', '2026-11-18', 'Install and first scan', 'The first version. Newer: “First start, step by step”.', [m('start')], 'download apk unknown apps update'),
 ('tasmota-demo', 'old', '2026-11-16', 'The App in a minute', 'The very first App. Newer: “The full tour”.', [m('list')], 'overview themes'),
]
# sub-items in the list: a name and every video about it, also from other groups (Tailscale has a group of its own, its line shows all of these)
SUBS = [('shelly', 'Shelly', ['shelly-how-to', 'shelly-device-card', 'shelly-1-gen3-button', ST + 'first-start', 'shelly-thermostat-26-7', 'shelly-thermostat-heat-cool', 'shelly-addon-ds18b20', 'shelly-temperature-history', 'shelly-toilet-fan', 'shelly-christmas-tree']),
        ('tasmota', 'Tasmota', ['tasmota-add-device', ST + 'first-start', 'tasmota-timers', 'tasmota-auto-off', ST + 'thermostat-rules']),
        ('hue', 'Philips Hue', [ST + 'philips-hue', ST + 'first-start', ST + 'ikea-buttons']),
        ('ikea', 'IKEA', [ST + 'ikea', ST + 'ikea-buttons', ST + 'scenes-moods', ST + 'first-start', ST + 'new-13-december']),
        ('tapo', 'TP-Link Tapo', [ST + 'tapo']),
        ('lsc', 'LSC / Tuya', [ST + 'lsc-action', ST + 'openbeken-schedules']),
        ('openbeken', 'OpenBeken', [ST + 'openbeken-schedules']),
        ('tailscale', 'Tailscale', [ST + 'router-tailscale', 'tasmota-tailscale', ST + 'iphone-ipad-explained', ST + 'pc-version', ST + 'baby-camera', ST + 'esp32-camera'])]
# words in other languages and other ways to say it: added when the English word is in title, line or words
ALSO = {'baby': 'babyfoon babycam babyfon', 'heating': 'verwarming heizung chauffage', 'thermostat': 'thermostaat', 'lamp': 'light lights licht verlichting lampe', 'plug': 'socket outlet stopcontact stekker steckdose', 'schedule': 'timer timers schema zeitplan tijd', 'timer': 'schedule schedules', 'sunset': 'zonsondergang sonnenuntergang', 'christmas': 'kerst kerstboom weihnachten', 'energy': 'power stroom strom verbruik verbrauch', 'camera': 'cam kamera', 'button': 'knop schalter remote', 'fan': 'ventilator', 'temperature': 'temperatuur temperatur'}

txt = lambda s: html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s))).strip()
LIST = {}
for a in re.finditer(r'<button class="vcard"[^>]*data-v="([^"]+)\.mp4".*?</button>', M, re.S):
    LIST[a.group(1)] = re.search(r'src="(img/[^"]+)"', a.group(0)).group(1)
LIST['scan-control-one-app'] = 'img/poster-one-app.jpg'   # only on this page, not in the list of the main page
names = [i[0] for i in ITEMS]; assert set(LIST) == set(names) and len(names) == len(set(names)), 'video list and ITEMS differ: %s' % (set(LIST) ^ set(names))

# ---- spoken texts
SAY = {}
for f in glob.glob(R + '/tools/video/render_*.py'):
    t = open(f, encoding='utf-8').read(); v = re.search(r'([a-z]+-[\w-]+)\.mp4', t); k = f.split('render_')[1][:-3]; L = []
    p = R + '/tools/video/script_%s.md' % k
    if os.path.exists(p): L = [l.strip().strip('|').split('|')[-1].strip() for l in open(p, encoding='utf-8') if re.match(r'\|\s*\d+\s*\|', l)]
    else:
        for n in ast.walk(ast.parse(t)):
            if isinstance(n, ast.Dict) and len(n.values) > 4 and all(isinstance(x, ast.Constant) and isinstance(x.value, str) and len(x.value) > 25 for x in n.values): L = [x.value for x in n.values]; break
    if L and v:
        s = ' '.join(L)
        for a, b in (('Loo-bairt Dike-mun', 'Lubèrth Dijkman'), ('Loo-bairt', 'Lubèrth'), ('el dike-mun', 'ldijkman'), ('J P G', 'JPG'), ('E S P thirty-two S three', 'ESP32-S3'), ('V L C', 'VLC'), ('S S H', 'ssh'), ('boot F S', 'bootfs'), ('N L is', 'NL is'), ('U S B', 'USB'), ('P C', 'PC'), ('Q R', 'QR'), ('O V', 'OV'), ('T P', 'TP')): s = s.replace(a, b)
        SAY[v.group(1)] = re.sub(r'[*`]', '', s)
SAY['scan-control-one-app'] = ' '.join(ast.literal_eval(re.search(r'^SAY = (\{.*?\})', open(R + '/tools/video/render_ad.py', encoding='utf-8').read(), re.S | re.M).group(1)).values())
assert set(SAY) <= set(names), set(SAY) - set(names)

assert all(v in names for x in SUBS for v in x[2]), [v for x in SUBS for v in x[2] if v not in names]
mins = lambda s: '%d:%02d min' % (s // 60, s % 60)
def length(p):   # seconds, out of the mp4 itself (mvhd)
    b = open(p, 'rb').read(); i = b.index(b'mvhd') + 4; v = b[i]; o = i + (20 if v else 12); return round(int.from_bytes(b[o + 4:o + (16 if v == 1 else 8)][:8 if v else 4], 'big') / int.from_bytes(b[o:o + 4], 'big'))
SHI = '<svg viewBox="0 0 24 24" aria-hidden="true"><use href="#shi"/></svg>'
ids = set(re.findall(r'\bid="([^"]+)"', MAN)); tiles = {}
for f, g, d, t, s, links, words in ITEMS:
    for _, u in links:
        p, h = (u.split('#') + [''])[:2]
        if p == 'manual.html' and h not in ids: bad.append(u)
        if p == 'projects.html' and f'id="{h}"' not in rd('site/projects.html'): bad.append(u)
    low = (t + ' ' + s + ' ' + words).lower(); more = ' '.join(v for k, v in ALSO.items() if re.search(r'\b' + k, low))
    sec = length(f'{R}/demo/{f}.mp4')
    data = json.dumps([[a, b] for a, b in links], ensure_ascii=False)
    tiles.setdefault(g, []).append(f'<li data-v="{f}" data-d="{d}" data-n="{esc(t + " " + words)}" data-m="{esc(more)}" data-s="{esc(SAY.get(f, ""))}" data-l="{esc(data)}"><a href="#video-{f}"><span class="th"><img src="{LIST[f]}" alt="" width="432" height="540" loading="lazy"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3v18l16-9z"/></svg></span><span class="tx"><b>{esc(t)}</b><small>{esc(s)}</small><em>{mins(sec)}</em></span></a><button type="button" class="ts" aria-label="Share: {esc(t)}" title="Share this video">{SHI}</button></li>')
assert not bad, bad
secs = ''.join(f'<section class="sec" id="s-{g}" data-k="{g}"><h2>{esc(n)}</h2><p>{esc(x)}</p><ul class="tiles">{"".join(tiles[g])}</ul></section>' for g, n, x in GROUPS)
kind = lambda k, n, c, x='': f'<button type="button" data-k="{k}" aria-pressed="{str(not k).lower()}"{x}>{esc(n)} <i>{c}</i></button>'
KINDS = kind('', 'All', len(ITEMS))
for g, n, _ in GROUPS:
    if g != 'away': KINDS += kind(g, n, len(tiles[g]))
    if g == 'start': KINDS += kind('t:tailscale', 'Tailscale (away)', len(SUBS[-1][2]))   # high in the list, in sight
    if g == 'brand': KINDS += ''.join(kind('t:' + k, b, len(v), ' class="sub"') for k, b, v in SUBS if k != 'tailscale')
fill = {'STYLE': re.search(r'<style>\n(.*?)</style>', W, re.S).group(1), 'MSTYLE': re.search(r'/\*@STYLE\*/\n(.*?)</style>', rd('tools/manual/manual.html'), re.S).group(1),
        'SHARE': re.search(r'<button class="shbtn szbtn".*?</button>\n<div id="shToast" role="status"></div>', W, re.S).group(0), 'TERMS': W[W.index('let tw = null;'):W.index('draw(); route();')], 'SECS': secs, 'N': str(len(ITEMS)),
        'SUBS': json.dumps({k: v for k, _, v in SUBS}), 'KINDS': KINDS}
# ---- site/player.js: the same player buttons for the pop-ups of works.html, manual.html and projects.html (run those builders after this one)
V = rd('tools/videos/videos.html'); P = {'/*@ALL*/[]': json.dumps([[i[0], i[3], 1] if i[1] == 'old' else [i[0], i[3]] for i in ITEMS], ensure_ascii=False, separators=(',', ':')), '/*@SHI*/': re.search(r'<symbol id="shi"[^>]*>(.*?)</symbol>', V, re.S).group(1), '/*@MCSS*/': re.search(r'st\.textContent = `(.*?)`;', V, re.S).group(1)}
pj = rd('tools/videos/player.js')
for a, b in P.items(): assert pj.count(a) == 1, a; pj = pj.replace(a, b)
if not os.path.exists(R + '/site/player.js') or rd('site/player.js') != pj: open(R + '/site/player.js', 'w', encoding='utf-8').write(pj); print('site/player.js is new: run make_works, make_manual and make_projects too')
page = re.sub(r'<!--@(\w+)-->|/\*@(\w+)\*/', lambda m: fill[m.group(1) or m.group(2)], rd('tools/videos/videos.html'))
page = re.sub(r'src="(theme|feedback|player)\.js"', lambda m: 'src="%s.js?v=%08x"' % (m.group(1), zlib.crc32(open(R + '/site/%s.js' % m.group(1), 'rb').read())), page)
open(R + '/site/videos.html', 'w', encoding='utf-8').write(page)
M2 = re.sub(r'(id="vAll">)\d+', r'\g<1>%d' % len(ITEMS), M)   # the number on the big button of the main page
if M2 != M: open(R + '/site/index.html', 'w', encoding='utf-8').write(M2); print('main page: new number of videos, run the 9 translation tools')
print(len(ITEMS), 'videos,', len(SAY), 'with spoken text,', len(page) // 1024, 'KB')
