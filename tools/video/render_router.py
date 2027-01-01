import base64, hashlib, json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts
# "Your lamps from anywhere: let the router do it". Every still is HTML / SVG made into a picture by Chrome, then PIL fades them and moves the dot and the finger.
# Voice text: script_router.md, app shots: film_router.py. STILLS=1: only the stills. REDO=scene,scene: only those again.
HERE = os.path.dirname(os.path.abspath(__file__)); B = '/home/claude/film_router'; D = B + '/build'; os.makedirs(D + '/tts', exist_ok=True)
FPS, SR, LEAD, TAIL, GAP = 30, 24000, .35, .6, .18
V = {c[1]: c[3] for c in ([x.strip() for x in l.strip().strip('|').split('|')] for l in open(HERE + '/script_router.md', encoding='utf-8') if re.match(r'\| \d+ \|', l))}
ORDER = list(V); BOX = json.load(open(B + '/box.json'))
NI, AM, GR, WH, GY, RE = '#0e1525', '#f0a630', '#3ddc84', '#f0f0f0', '#9fb0cc', '#ff6b5e'
uri = lambda p: 'data:image/png;base64,' + base64.b64encode(open(p, 'rb').read()).decode()
CSS = f'''*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1920px;background:{NI};font-family:Inter;color:{WH};position:relative;overflow:hidden}}
.cap{{position:absolute;left:0;top:0;width:1080px;height:240px;background:#000;border-bottom:5px solid {AM};text-align:center;padding-top:50px}}.cap b{{display:block;font-size:64px;line-height:1.2;color:{AM};font-weight:750}}.cap span{{display:block;font-size:40px;margin-top:10px;color:#b9b9b9;font-weight:500}}
svg{{position:absolute;left:0;top:0}}text{{font-family:Inter;text-anchor:middle}}
.win{{position:absolute;left:60px;width:960px;background:#fff;color:#1d2433;border-radius:34px;overflow:hidden;box-shadow:0 30px 80px #0008}}.bar{{background:#e8ecf3;padding:26px 34px;font-size:36px;color:#5a667c;display:flex;gap:22px;align-items:center}}.bar u{{flex:1;background:#fff;border-radius:99px;padding:14px 32px;text-decoration:none;color:#1d2433}}
.row{{display:flex;align-items:center;gap:26px;padding:36px 44px;border-top:2px solid #e4e8f0;font-size:44px;font-weight:600}}.row>span{{flex:1}}.row small{{display:block;font-size:32px;font-weight:500;color:#6b778d;margin-top:8px}}.dim{{opacity:.38}}.hot{{background:#fff4de;box-shadow:inset 0 0 0 7px {AM}}}
.tg{{width:116px;height:64px;border-radius:99px;background:#c7cfdd;position:relative;flex:none}}.tg:after{{content:"";position:absolute;left:7px;top:7px;width:50px;height:50px;border-radius:50%;background:#fff}}.tg.on{{background:#1fa463}}.tg.on:after{{left:59px}}
.btn{{display:inline-block;background:#3b6df0;color:#fff;border-radius:18px;padding:24px 54px;font-size:44px;font-weight:700}}.foot{{position:absolute;left:0;width:1080px;top:1810px;text-align:center;font-size:30px;color:#7486a8}}
.big{{position:absolute;left:60px;width:960px;text-align:center;font-weight:700;font-size:58px;line-height:1.3}}
.card{{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;text-align:center;padding:0 50px}}.card p{{font-weight:650;font-size:56px;line-height:1.28}}.off{{opacity:.16}}'''
cap = lambda a, b: f'<div class="cap"><b>{a}</b><span>{b}</span></div>'
# ---- drawings
def bulb(x, y, s, on):
    c = '#ffc247' if on else '#4b5875'
    rays = ''.join(f'<line x1="{x + math.cos(a) * 1.25 * s:.0f}" y1="{y + math.sin(a) * 1.25 * s:.0f}" x2="{x + math.cos(a) * 1.6 * s:.0f}" y2="{y + math.sin(a) * 1.6 * s:.0f}" stroke="#ffc247" stroke-width="{s * .12:.0f}" stroke-linecap="round"/>' for a in (math.pi * k / 6 for k in range(6, 13))) if on else ''
    g = f'<circle cx="{x}" cy="{y}" r="{s * 3.4:.0f}" fill="url(#gl)"/>' if on else ''
    return g + rays + f'<circle cx="{x}" cy="{y}" r="{s}" fill="{c}"/><path d="M{x - .55 * s} {y + .7 * s}h{1.1 * s}l{-.13 * s} {.65 * s}h{-.84 * s}z" fill="{c}"/><rect x="{x - .4 * s}" y="{y + 1.45 * s}" width="{.8 * s}" height="{.16 * s}" rx="4" fill="#9aa7bf"/><rect x="{x - .33 * s}" y="{y + 1.7 * s}" width="{.66 * s}" height="{.16 * s}" rx="4" fill="#9aa7bf"/>'
def router(x, y, hot, k=1):
    c = AM if hot else '#7c8aa8'
    return f'<g transform="translate({x} {y}) scale({k})"><g stroke="{c}" stroke-width="13" stroke-linecap="round"><path d="M-84 -36V-160M-28 -36V-176M28 -36V-176M84 -36V-160"/></g><rect x="-122" y="-46" width="244" height="92" rx="24" fill="#1d2840" stroke="{c}" stroke-width="8"/><circle cx="-76" cy="0" r="10" fill="{GR}"/><circle cx="-40" cy="0" r="10" fill="{GR}"/><rect x="4" y="-8" width="80" height="16" rx="8" fill="{c}"/></g>'
def handy(x, y, k, hot, inner=''):
    c = AM if hot else '#7c8aa8'
    return f'<g transform="translate({x} {y}) scale({k})"><rect x="-100" y="-180" width="200" height="360" rx="34" fill="#141b2c" stroke="{c}" stroke-width="{9 / max(k, .6):.0f}"/><rect x="-28" y="-160" width="56" height="10" rx="5" fill="{c}"/>{inner}</g>'
PX, PY = 540, 480; RT, OL, LA = (540, 1236), (285, 1566), (800, 1500)   # his wish 1 Jan 17:47: everything goes through the router, also to an old phone
INN = f'C{RT[0]} 1420 {OL[0]} 1330 {OL[0]} 1470'   # from the router on to the old phone
def tube(old):
    d = f'M{PX} 690V{RT[1]}' + (f'V1290{INN}' if old else '')
    return f'<path d="{d}" fill="none" stroke="{GR}" stroke-width="86" stroke-linecap="round" opacity=".9"/><path d="{d}" fill="none" stroke="#12301f" stroke-width="70" stroke-linecap="round"/><path d="{d}" fill="none" stroke="{GR}" stroke-width="4" stroke-dasharray="16 26" opacity=".6"/>'
W1, W2 = f'M{OL[0] + 66} 1560C520 1560 590 1470 590 1290', f'M610 1290C610 1400 {LA[0]} 1330 {LA[0]} {LA[1] - 114}'   # over the Wi-Fi: old phone back to the router, router to the lamp
wifi = lambda old: ''.join(f'<path d="{d}" fill="none" stroke="{AM}" stroke-width="9" stroke-linecap="round" stroke-dasharray="2 24"/>' for d in ([W1, W2] if old else [W2]))
def world(c, door=None, lamp=False, cross=False, hot='', old=1, note='', lab=('You', 'Your home'), lock=False, net=True):
    on = '<rect x="-52" y="-26" width="104" height="104" rx="26" fill="%s"/>' % ('#3a2c10' if lamp else '#222c44') + bulb(0, 14, 24, lamp)
    s = f'<svg width="1080" height="1920"><defs><radialGradient id="gl"><stop offset="0" stop-color="#ffc247" stop-opacity=".55"/><stop offset="1" stop-color="#ffc247" stop-opacity="0"/></radialGradient></defs>'
    s += f'<path d="M70 1210L540 960L1010 1210" fill="none" stroke="#5b6b8d" stroke-width="20" stroke-linejoin="round" stroke-linecap="round"/><path d="M130 1190V1740H950V1190L540 972Z" fill="{"#1c2338" if not lamp else "#2b2a2c"}" stroke="#5b6b8d" stroke-width="10"/>'
    if door: s += tube(door == 'old') + (wifi(door == 'old') if net else '')
    s += bulb(*LA, 62, lamp) + router(*RT, hot == 'router')
    if old: s += f'<rect x="{OL[0] - 58}" y="{OL[1] - 104}" width="116" height="208" rx="20" fill="#1c2338"/><g opacity="{old}">' + handy(*OL, .58, hot == 'old', f'<path d="M-36 20L10 -60L0 0H36L-10 80L0 20Z" fill="{GR}"/>') + '</g>'
    s += handy(PX, PY, 1, False, on)
    T = lambda x, y, t, z=36, f=GY, w=600: f'<text x="{x}" y="{y}" font-size="{z}" fill="{f}" font-weight="{w}">{t}</text>'
    s += T(820, 470, lab[0], 46, WH, 700) + T(820, 524, 'not at home', 36) + T(RT[0] + 200, RT[1] + 12, 'router', 36, AM if hot == 'router' else GY) + T(LA[0], 1680, 'lamp', 36, '#ffc247' if lamp else GY)
    if old: s += f'<g opacity="{old}">' + T(OL[0], 1718, 'old phone', 36, AM if hot == 'old' else GY) + '</g>'
    if cross: s += f'<circle cx="540" cy="880" r="74" fill="{RE}"/><path d="M510 850l60 60M570 850l-60 60" stroke="#fff" stroke-width="18" stroke-linecap="round"/>'
    if lock: s += f'<g transform="translate(405 860)"><circle r="62" fill="{GR}"/><rect x="-28" y="-10" width="56" height="42" rx="8" fill="#0c2a18"/><path d="M-17 -10v-12a17 17 0 0 1 34 0v12" fill="none" stroke="#0c2a18" stroke-width="10"/></g>'
    if note: s += f'<rect x="60" y="1770" width="960" height="104" rx="30" fill="#1a2440" stroke="{AM}" stroke-width="4"/>' + T(540, 1838, note, 44, WH, 700)
    return cap(*c) + s + '</svg>'
FOOT = '<div class="foot">drawing: your page can look a bit different</div>'
OFF = 150   # the windows sit a bit lower, the taps too
win = lambda c, url, rows, top=330, extra='': cap(*c) + f'<div class="win" style="top:{top + OFF}px"><div class="bar"><u>{url}</u></div>{rows}</div>{extra}{FOOT}'
tg = lambda on: f'<i class="tg{" on" if on else ""}"></i>'
row = lambda t, r='', sub='', k='': f'<div class="row {k}"><span>{t}{f"<small>{sub}</small>" if sub else ""}</span>{r}</div>'
AW, AH = 930, 1450
def appshot(c, n):
    return cap(*c) + f'<div style="position:absolute;left:{540 - AW / 2 - 22}px;top:300px;width:{AW + 44}px;height:{AH + 44}px;border-radius:76px;background:#05070c;border:6px solid #43506e;padding:16px"><div style="width:{AW}px;height:{AH}px;border-radius:56px;overflow:hidden"><img src="{uri(f"{B}/shots/{n}.png")}" style="width:{AW}px;display:block"></div></div>'
ap = lambda k: (540 - AW / 2 + BOX[k][0] * AW / 412, 322 + BOX[k][1] * AW / 412)
# ---- scenes: stills (sentence, seconds after its start, html) · dots (sentence, after, seconds, path) · taps (sentence, after, x, y)
def bez(*p): return [tuple(sum(c * q[i] for c, q in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), p)) for i in (0, 1)) for t in np.linspace(0, 1, 40)]
LAMPWAY = bez((610, 1290), (610, 1400), (LA[0], 1330), (LA[0], LA[1] - 84))
WAY = [(PX, 690), RT] + LAMPWAY
OLDWAY = [(PX, 690), (RT[0], 1290)] + bez((RT[0], 1290), (RT[0], 1420), (OL[0], 1330), (OL[0], 1470)) + [(OL[0], 1560)] + bez((OL[0] + 66, 1560), (520, 1560), (590, 1470), (590, 1290)) + LAMPWAY
SC = {}
def intro(n):
    o = lambda k: '' if n > k else ' off'
    return f'<div class="card"><p style="font-size:104px;line-height:1.14;color:{AM};font-weight:800">Your lamps,<br>from anywhere</p><p class="{o(1)}" style="margin-top:80px">No old phone at home</p><div class="{o(2)}"><svg viewBox="-200 -210 400 290" style="position:static;width:560px;height:406px;margin-top:70px">{router(0, 0, True)}</svg><p style="color:{GR};font-size:72px;margin-top:40px">Your router does it</p></div><p style="font-size:44px;color:{AM};margin-top:100px">Tasmota &amp; Shelly Scan &amp; Control</p></div>'
SC['intro'] = ([(0, 0, intro(1)), (1, 0, intro(2)), (2, 0, intro(3))], [], [])
c = ('Not at home?', 'your lamp does not hear you')
SC['away'] = ([(0, 0, world(c, old=0)), (1, 0, world(c, old=0, cross=True)), (2, 0, world(c, old=0, cross=True, note='mobile data outside · Wi-Fi inside'))], [(0, 1.5, .8, [(540, 690), (540, 850)])], [(0, 1.1, 540, 505)])
c = ('Tailscale: a private tunnel', 'between your own devices')
SC['door'] = ([(0, 0, world(c, old=0)), (0, 1.0, world(c, door='router', old=0, net=False)), (1, 0, world(c, door='old', hot='router', net=False)), (2, 0, world(c, door='old', hot='old', net=False, note='the door: it knows the way')), (3, 0, world(c, door='old', hot='old', note='on the charger, day and night')), (3, 3.9, world(c, door='old', hot='old', lamp=True, note='on the charger, day and night'))], [(3, .5, 3.4, OLDWAY)], [])
c = ('Let the router be the door', 'nothing extra to keep on')
SC['router'] = ([(0, 0, world(c, door='old', hot='router', old=.35)), (1, 0, world(c, door='router', hot='router', old=0)), (2, 0, world(c, door='router', hot='router', old=0, note='GL.iNet GL-BE6500 (Flint 3e)'))], [], [])
c, u = ('1. Switch Tailscale on', 'on the page of your router'), '192.168.8.1'
side = lambda h: row('Internet', k='dim') + row('Wireless', k='dim') + row('Clients', k='dim') + row('Applications', '▾') + row('&nbsp;&nbsp;&nbsp;AdGuard Home', k='dim') + row('&nbsp;&nbsp;&nbsp;Tailscale', '›', k='hot' if h else '') + row('System', k='dim')
pg = lambda on, h=0: row('Tailscale', tg(on), 'your router joins your Tailscale', 'hot' if h else '') + '<div class="row"><span></span><i class="btn" style="font-style:normal">Apply</i></div>'
SC['s1'] = ([(0, 0, win(c, u, side(0), extra='')), (2, 1.0, win(c, u, side(1))), (3, 0, win(c, u, pg(0), 520)), (3, .9, win(c, u, pg(1), 520))], [], [(2, 1.5, 540, 1160), (3, .6, 905, 722), (3, 1.7, 865, 895)])
c = ('2. Log in', 'the router asks you once')
LK = '<div class="row hot"><span>Device Bind Link<small>tap the link to add this router</small></span><b style="color:#3b6df0;font-size:60px">↗</b></div>'
CN = '<div class="row"><span style="text-align:center">Connect device<small>Do you want to add your router to your Tailscale?</small><i class="btn" style="font-style:normal;margin-top:44px">Connect</i></span></div>'
SC['s2'] = ([(0, 0, win(c, u, row('Tailscale', tg(1)), 520)), (1, 0, win(c, u, row('Tailscale', tg(1)) + LK, 520)), (2, 1.0, win(c, 'login.tailscale.com', CN, 520)), (3, 0, win(c, 'login.tailscale.com', CN, 520, '<div class="big" style="top:1410px">No account yet?<br><span style="color:%s">Make one, it is free for home use</span></div>' % GR))], [], [(2, .3, 950, 876), (2, 2.3, 540, 880)])
c = ('3. Share your home', 'so your lamps are in the tunnel too')
L3 = lambda on, h, d='': row('Tailscale', tg(1)) + row('Advertise WAN Subnets', tg(0), k=d) + row('Advertise LAN Subnets', tg(on), 'older firmware: Allow Remote Access LAN', 'hot' if h else '') + row('Custom Exit Node', tg(0), k=d) + row('Run Exit Node', tg(0), k=d)
SC['s3'] = ([(0, 0, win(c, u, L3(0, 0), 400)), (1, .9, win(c, u, L3(1, 1), 400)), (2, 0, win(c, u, L3(1, 1), 400, '<div class="big" style="top:1530px">LAN = your home network</div>')), (3, 0, win(c, u, L3(1, 0).replace('class="row "', 'class="row"'), 400, '<div class="big" style="top:1530px">The others stay <span style="color:%s">off</span></div>' % AM))], [], [(1, .6, 905, 885)])
c, t = ('4. Approve it', 'many people forget this one'), 'login.tailscale.com'
mc = lambda h, e='': row('your-phone', '⋯', 'connected', 'dim') + row('your-router', '<b style="font-size:70px;line-height:.5">⋯</b>', e or 'Subnets <b style="color:#d9822b">!</b>', 'hot' if h else '')
MN = lambda k: '<div class="win" style="top:%dpx;left:330px;width:690px;border:3px solid #d5dbe7">' % (905 + OFF) + row('Edit route settings', k='hot' if k == 1 else '') + row('Disable key expiry', k='hot' if k == 2 else '') + row('Remove', k='dim') + '</div>'
RT4 = lambda on: row('Subnet routes', sub='your-router shares:') + row('192.168.8.0/24', f'<b style="width:70px;height:70px;border-radius:16px;border:6px solid {"#1fa463" if on else "#9aa7bf"};background:{"#1fa463" if on else "#fff"};color:#fff;text-align:center;line-height:56px;font-size:52px">{"✓" if on else ""}</b>', 'your home network', 'hot') + '<div class="row"><span></span><i class="btn" style="font-style:normal">Save</i></div>'
SC['s4'] = ([(0, 0, win(c, t, mc(0), 470)), (2, 1.2, win(c, t, mc(1), 470)), (2, 2.9, win(c, t, mc(1), 470, MN(0))), (3, 0, win(c, t, mc(1), 470, MN(1))), (3, 1.2, win(c, t, RT4(0), 470)), (3, 2.2, win(c, t, RT4(1), 470))], [], [(2, 2.4, 940, 858), (3, .6, 640, 975), (3, 1.9, 938, 857), (3, 3.0, 880, 1032)])
c = ('5. Disable key expiry', 'or you must log in again')
SC['s5'] = ([(0, 0, win(c, t, mc(1, 'Subnets <b style="color:#1fa463">✓</b>'), 470, MN(0))), (1, .3, win(c, t, mc(1, 'Subnets <b style="color:#1fa463">✓</b>'), 470, MN(2))), (2, 0, win(c, t, mc(1, 'Subnets ✓ &nbsp;<b style="color:#1fa463">Expiry disabled</b>'), 470, '<div class="big" style="top:1160px"><span style="color:%s">Done.</span> You do this only once.</div>' % GR))], [], [(1, .9, 640, 1115)])
c, c2 = ('Now your phone', 'Tailscale app, same account'), ('Not at home', 'Wi-Fi off, mobile data on')
SC['app'] = ([(0, 0, cap(*c) + '<svg width="1080" height="1920">' + handy(540, 980, 2.6, True, f'<g transform="scale(.62)"><circle cx="0" cy="-40" r="92" fill="#12301f" stroke="{GR}" stroke-width="10"/><path d="M-36 -44v-20a36 36 0 0 1 72 0v20" fill="none" stroke="{GR}" stroke-width="14"/><rect x="-52" y="-46" width="104" height="72" rx="14" fill="{GR}"/></g><text y="92" font-size="27" font-weight="700" fill="#fff">Tailscale</text><text y="124" font-size="17" fill="{GY}">Connected</text>') + '</svg>'),
     (2, 0, appshot(c2, 'away')), (3, .8, appshot(c2, 'wait')), (3, 1.5, appshot(('Tailscale is on', 'your lamps answer again'), 'on')), (4, 1.0, appshot(('Light on!', 'just like at home'), 'lamp'))], [], [(2, 1.2, *ap('ts')), (3, .35, *ap('ts')), (4, .7, *ap('pow'))])
c = ('It works from anywhere', 'phone, tunnel, router, lamp')
SC['works'] = ([(0, 0, world(c, door='router', hot='router', old=0)), (1, 0, world(c, door='router', hot='router', old=0, lamp=True)), (2, 0, world(c, door='router', hot='router', old=0, lamp=True, lock=True, note='encrypted · no open ports'))], [(0, .7, 3.2, WAY)], [(0, .35, 540, 505)])
def know(n):
    o = lambda k: '' if n > k else 'off'; P = lambda k, a, b: f'<div class="{o(k)}" style="margin-top:56px"><p>{a}</p><p style="color:{GR};font-size:46px;margin-top:8px">{b}</p></div>'
    return f'<div class="card"><p style="font-size:92px;color:{AM};font-weight:800">Good to know</p>{P(1, "Test it at home first", "phone: Wi-Fi off, mobile data on")}{P(2, "Buying one? Check the model list", "small and older ones cannot do it")}{P(3, "GL.iNet calls it a beta", "it needs firmware 4.2 or newer")}{P(4, "Router with OpenWrt", "can do it too")}{P(5, "Modem from your provider", "mostly not: use an old phone, PC or Pi")}</div>'
SC['know'] = ([(0, 0, know(1)), (1, 0, know(2)), (2, 0, know(3)), (4, 0, know(4)), (5, 0, know(5)), (6, 0, know(6))], [], [])
SC['outro'] = ([(0, 0, f'<div class="card"><p style="font-size:88px;color:{AM};font-weight:800">Try it: live demo</p><p style="margin-top:36px;font-size:54px">ldijkman.github.io/<br>Tasmota-android-test</p><p style="margin-top:110px;color:{GR};font-size:62px">Free · no ads</p><p style="margin-top:130px">Made by Lubèrth Dijkman</p><p style="margin-top:50px;color:{AM};font-size:54px">Built together with Claude,<br>by Anthropic</p></div>')], [], [])
for n in ('s1', 's2', 's3', 's4', 's5'): SC[n] = (SC[n][0], SC[n][1], [(a, b, x, y + OFF) for a, b, x, y in SC[n][2]])
assert ORDER == list(SC), (ORDER, list(SC))
POSTER = f'<div style="position:absolute;inset:0;height:1350px;overflow:hidden"><div style="text-align:center;padding-top:44px;font-weight:800;color:{AM};font-size:112px;line-height:1.1">Your lamps,<br>from anywhere</div><div style="text-align:center;font-weight:650;font-size:54px;margin-top:18px">the router does it, with Tailscale</div><div style="position:absolute;left:205px;top:400px;width:700px;height:960px;overflow:hidden"><div style="position:absolute;transform-origin:0 0;transform:scale(.62) translateY(-250px)">' + re.sub(r'<div class="cap">.*?</div>', '', world(('', ''), door='router', hot='router', old=0, lamp=True)) + '</div></div></div>'
# ---- pictures
from playwright.sync_api import sync_playwright
def stills():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); g = b.new_page(viewport={'width': 1080, 'height': 1920})
        for n in ORDER:
            for j, (_, _, h) in enumerate(SC[n][0]):
                g.set_content(f'<style>{CSS}</style>{h}'); g.wait_for_timeout(60); g.screenshot(path=f'{D}/{n}_{j}.png')
        g.set_content(f'<style>{CSS}</style>{POSTER}'); g.wait_for_timeout(60); g.screenshot(path=f'{D}/poster.png', clip={'x': 0, 'y': 0, 'width': 1080, 'height': 1350}); b.close()
    Image.open(f'{D}/poster.png').convert('RGB').resize((432, 540), Image.LANCZOS).save(B + '/poster-router-tailscale.jpg', quality=90)
stills()
if os.environ.get('STILLS'): sys.exit()
# ---- voice
def say(s):
    f = D + '/tts/' + hashlib.sha1(s.encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f, kokoro_tts.speak(s, speed=.92).astype(np.float32))
    return np.load(f)
def note(f, n, a, dec): x = np.arange(int(SR * n)) / SR; return (np.sin(2 * np.pi * f * x) * np.exp(-x * dec) * np.minimum(x * 200, 1) * a).astype(np.float32)
audio, T, AT = [], {}, {}
for n in ORDER:
    ss = [say(x) for x in re.split(r'(?<=[.!?])\s+', V[n])]; t, AT[n] = LEAD, []
    for x in ss: AT[n].append(t); t += len(x) / SR + GAP
    assert max(k for k, *_ in SC[n][0]) < len(ss), n
    T[n] = round((t - GAP + TAIL + (1.5 if n == 'outro' else .8 if n == 'works' else 1.6 if n == 'app' else 0)) * FPS) / FPS; b = np.zeros(round(T[n] * SR), np.float32)
    def add(t0, x): i = int(t0 * SR); m = min(len(x), len(b) - i); b[i:i + m] += x[:m]
    for a, x in zip(AT[n], ss): add(a, x)
    for k, o, *_ in SC[n][2]: add(AT[n][k] + o + .2, note(1400, .05, .09, 90))
    if n in ('works', 'app'): k = {'works': AT[n][1], 'app': AT[n][-1] + 1}[n]; [add(k + i * .07, note(f, .9, .05, 5)) for i, f in enumerate((523, 659, 1047))]
    audio.append(b); print(n, T[n], [round(len(x) / SR, 1) for x in ss], flush=True)
kokoro_tts.save(f'{D}/voice.wav', np.concatenate(audio)); print('total', round(sum(T.values()), 1))
# ---- frames
def sprite(r, f): y, x = np.mgrid[-r:r, -r:r] + .5; d = np.hypot(x, y) / r; a = np.zeros((2 * r, 2 * r, 4), np.uint8); f(a, d); return Image.fromarray(a)
def dot(a, d): a[..., :3] = (255, 200, 80); a[..., 3] = np.clip(np.where(d < .36, 255, 255 * np.clip(1 - d, 0, 1) ** 1.6 * 1.1), 0, 255); a[d < .2, :3] = (255, 255, 255)
DOT = sprite(70, dot)
def ring(a, d): a[..., :3] = (255, 179, 0); a[..., 3] = np.where(d < .84, 80, np.where(d < .98, 255, 0))
RING = sprite(76, ring); ease = lambda x: 0 if x <= 0 else 1 if x >= 1 else x * x * (3 - 2 * x)
def along(P, k):
    L = np.cumsum([0] + [math.dist(a, b) for a, b in zip(P, P[1:])]); return np.interp(k * L[-1], L, [p[0] for p in P]), np.interp(k * L[-1], L, [p[1] for p in P])
parts = []
for i, n in enumerate(ORDER):
    o = f'{D}/{i:02d}_{n}.mp4'; parts.append(o)
    if os.environ.get('REDO') and n not in os.environ['REDO'].split(',') and os.path.exists(o): continue
    st = [(0 if (k, q) == (0, 0) else AT[n][k] + q, Image.open(f'{D}/{n}_{j}.png').convert('RGB')) for j, (k, q, _) in enumerate(SC[n][0])]; N = round(T[n] * FPS); tmp = o[:-4] + '.tmp.mp4'
    vf = ['-vf', f'fade=out:st={T[n] - .8:.2f}:d=0.8'] if n == 'outro' else []
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-'] + vf + ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE); last = None
    for f in range(N):
        t = f / FPS; j = max(q for q, (a, _) in enumerate(st) if a <= t); k = ease((t - st[j][0]) / .3) if j else 1; mv = []
        for s, q, d, P in SC[n][1]:
            z = (t - AT[n][s] - q) / d
            if 0 <= z <= 1: mv.append((DOT, along(P, ease(z)), 1))
        for s, q, x, y in SC[n][2]:
            z = t - AT[n][s] - q
            if 0 <= z <= .6: mv.append((RING, (x, y), min(1, z / .12, (.6 - z) / .15)))
        if mv or k < 1 or last is None or last[0] != j:
            im = st[j][1].copy() if k >= 1 else Image.blend(st[j - 1][1], st[j][1], k)
            for S, (x, y), a in mv: im.paste(S, (int(x - S.width / 2), int(y - S.height / 2)), S.getchannel('A').point(lambda v: int(v * a)))
            raw = im.tobytes(); last = (j,) if not mv and k >= 1 else (-1,)
        ff.stdin.write(raw)
    ff.stdin.close(); assert ff.wait() == 0; os.replace(tmp, o)
open(f'{D}/all.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts)); final = B + '/shelly-tasmota-router-tailscale.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final); print('ok', final)
