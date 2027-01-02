import base64, hashlib, io, json, math, os, re, subprocess, sys
from html import escape as E
import numpy as np
from PIL import Image, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# "Raspberry Pi: a house server on one card", long and calm. Stills = HTML made into a picture by Chrome, PIL fades them and draws the taps.
# Voice text: script_pi.md, real pages: film_pi.py, his own screenshots: U. STILLS=1: only the stills. ONLY=scene,scene: only those pictures / parts. JOIN=1: only put the parts together.
HERE = os.path.dirname(os.path.abspath(__file__)); B = '/home/claude/film_pi'; D = B + '/build'; U = '/mnt/user-data/uploads/'; SITE = HERE + '/../../site/img/'; os.makedirs(D + '/tts', exist_ok=True)
FPS, SR, LEAD, TAIL, GAP, SPEED = 30, 24000, .5, 1.0, .42, .86
V = {c[1]: c[3] for c in ([x.strip() for x in l.strip().strip('|').split('|')] for l in open(HERE + '/script_pi.md', encoding='utf-8') if re.match(r'\| \d+ \|', l))}
ORDER = list(V); ONLY = [x for x in os.environ.get('ONLY', '').split(',') if x]; BOX = json.load(open(B + '/box.json'))
NI, AM, GR, WH, GY, RE = '#0e1525', '#f0a630', '#3ddc84', '#f0f0f0', '#9fb0cc', '#ff6b5e'
CSS = f'''*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1920px;background:{NI};font-family:Inter;color:{WH};position:relative;overflow:hidden}}
.cap{{position:absolute;left:0;top:0;width:1080px;height:240px;background:#000;border-bottom:5px solid {AM};text-align:center;padding-top:48px}}.cap b{{display:block;font-size:64px;line-height:1.2;color:{AM};font-weight:750}}.cap span{{display:block;font-size:40px;margin-top:10px;color:#b9b9b9;font-weight:500}}
.st{{position:absolute;top:268px;left:60px;width:960px;display:flex;gap:14px}}.st i{{flex:1;height:64px;border-radius:16px;background:#1a2440;color:#7486a8;font:700 30px/64px Inter;text-align:center}}.st i.d{{background:#1d3a2c;color:{GR}}}.st i.n{{background:{AM};color:#1b1405}}
.pic{{position:absolute;border-radius:22px;overflow:hidden;box-shadow:0 20px 60px #0009;border:3px solid #33415f}}.pic img{{display:block;width:100%}}.mk{{position:absolute;border:7px solid {AM};border-radius:16px;box-shadow:0 0 0 4px #0008}}
.big{{position:absolute;left:50px;width:980px;text-align:center;font-weight:680;font-size:60px;line-height:1.28}}.big small{{display:block;font-size:45px;font-weight:500;color:{GY};margin-top:14px}}
.card{{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;text-align:center;padding:0 50px}}.card p{{font-weight:650;font-size:56px;line-height:1.28}}.off{{opacity:.13}}
.li{{position:absolute;left:70px;width:940px;display:flex;flex-direction:column;gap:30px}}.li div{{display:flex;align-items:center;gap:34px;background:#16203a;border:2px solid #26345a;border-radius:26px;padding:28px 34px;font-weight:680;font-size:50px;line-height:1.2}}.li div small{{display:block;font-size:37px;font-weight:500;color:{GY};margin-top:6px}}.li em{{font-style:normal;flex:none;width:84px;height:84px;border-radius:50%;background:{AM};color:#1b1405;font-weight:800;text-align:center;line-height:84px}}
.tm{{position:absolute;left:30px;width:1020px;background:#2b2b2b;border-radius:20px;overflow:hidden;box-shadow:0 20px 60px #000a}}.tm .t{{background:#191919;color:#ddd;font-weight:650;font-size:32px;text-align:center;padding:20px}}.tm pre,.ed pre{{font-family:"DejaVu Sans Mono";white-space:pre-wrap}}.tm pre{{font-size:36px;line-height:1.5;padding:30px 32px 40px;color:#f2f2f2}}.tm .p{{color:#8ae234;font-weight:700}}.cu{{background:#f2f2f2;color:#f2f2f2}}
.ed{{position:absolute;left:30px;width:1020px;background:#fff;border-radius:20px;overflow:hidden;color:#1d2433;box-shadow:0 20px 60px #000a}}.ed .t{{background:#e6e9ef;font-weight:650;font-size:32px;padding:20px 34px;color:#3b4457}}.ed pre{{font-size:31px;line-height:1.62;padding:26px 0}}.ed pre div{{padding:0 30px;min-height:50px}}.ed .h{{color:#7b8596;font-size:29px}}.ed pre div:not(.h){{font-weight:700;font-size:34px}}.ed .n{{background:#fff1cf;box-shadow:inset 12px 0 0 {AM};font-weight:700;font-size:36px}}.ed .cu{{background:#1d2433;color:#1d2433}}
.w{{position:absolute;left:60px;width:960px;background:#fff;color:#1d2433;border-radius:26px;overflow:hidden;box-shadow:0 20px 60px #0009}}.w .t{{background:#e8ecf3;padding:24px 34px;font-size:34px;font-weight:650;color:#5a667c;text-align:center}}.w .r{{display:flex;align-items:center;gap:24px;padding:32px 40px;border-top:2px solid #e4e8f0;font-size:44px;font-weight:620}}.w .r small{{display:block;font-size:33px;font-weight:500;color:#6b778d;margin-top:6px}}.w .r>span{{flex:1}}.w .hot{{background:#fff4de;box-shadow:inset 0 0 0 7px {AM}}}.w .dim{{opacity:.42}}.b3{{display:flex;flex-direction:column;gap:26px;padding:40px}}.b3 b{{display:block;border:3px solid #c9d1df;border-radius:18px;padding:30px;font-size:44px;text-align:center;color:#8a95a9;font-weight:650}}.b3 b.on{{border-color:#1fa463;color:#14724a;background:#eaf8f0}}.b3 b.hot{{border-color:{AM};color:#1d2433;background:#fff4de}}
.foot{{position:absolute;left:0;width:1080px;top:1850px;text-align:center;font-size:30px;color:#7486a8}}svg{{position:absolute;left:0;top:0}}text{{font-family:Inter;text-anchor:middle}}'''
cap = lambda a, b: f'<div class="cap"><b>{a}</b><span>{b}</span></div>'
NM = ['1 Get', '2 Write', '3 Wi-Fi', '4 Start', '5 Open']
def head(c, k=0): return cap(*c) + ('<div class="st">' + ''.join(f'<i class="{"d" if i < k else "n" if i == k else ""}">{"✓ " if i < k else ""}{t}</i>' for i, t in enumerate(NM, 1)) + '</div>' if k else '')
_im = {}
def pic(f, box=None, x=40, y=380, w=1000, marks=(), q=92):
    """a real picture, cropped; marks = rectangles in pixels of the whole picture"""
    k = (f, box)
    if k not in _im:
        im = ImageOps.exif_transpose(Image.open(f)).convert('RGB'); im = im.crop(box) if box else im; o = io.BytesIO(); im.save(o, 'JPEG', quality=q); _im[k] = (im.size, 'data:image/jpeg;base64,' + base64.b64encode(o.getvalue()).decode())
    (iw, ih), u = _im[k]; s = w / iw; ox, oy = (box or (0, 0))[:2]
    return f'<div class="pic" style="left:{x}px;top:{y}px;width:{w}px;height:{ih * s:.0f}px"><img src="{u}"></div>' + ''.join(f'<div class="mk" style="left:{x + (a - ox) * s - 10:.0f}px;top:{y + (b - oy) * s - 10:.0f}px;width:{c * s + 20:.0f}px;height:{d * s + 20:.0f}px"></div>' for a, b, c, d in marks)
big = lambda y, t, s='': f'<div class="big" style="top:{y}px">{t}{f"<small>{s}</small>" if s else ""}</div>'
col = lambda c, t: f'<span style="color:{c}">{t}</span>'
FOOT = '<div class="foot">drawing: your screen can look a bit different</div>'
def items(n, L, y=420): return f'<div class="li" style="top:{y}px">' + ''.join(f'<div class="{"" if i < n else "off"}"><em>{a}</em><span>{b}<small>{c}</small></span></div>' for i, (a, b, c) in enumerate(L)) + '</div>'
SC = {}   # scene: stills [(sentence, seconds after its start, html, at once)], taps [(sentence, after, x, y)]
def typing(k, q, fn, t, cps=7): return [(k, q + i / cps, fn(t[:i + 1]), 1) for i in range(len(t))]
# ---- drawings
def board(x, y, k, led=True):
    return f'<g transform="translate({x} {y}) scale({k})"><rect x="-210" y="-140" width="420" height="280" rx="22" fill="#1f8f4e" stroke="#0f5b30" stroke-width="6"/><rect x="-190" y="-124" width="270" height="30" rx="4" fill="#14181f"/>' + ''.join(f'<circle cx="{-180 + i * 13.5:.1f}" cy="{-116 + j * 14}" r="3.6" fill="#e0b64a"/>' for i in range(20) for j in (0, 1)) + f'<rect x="-70" y="-60" width="92" height="92" rx="8" fill="#20262f"/><rect x="46" y="-50" width="70" height="76" rx="6" fill="#20262f"/><rect x="134" y="-128" width="92" height="74" rx="6" fill="#c9ced8"/><rect x="134" y="-40" width="92" height="74" rx="6" fill="#c9ced8"/><rect x="134" y="48" width="92" height="78" rx="6" fill="#aeb5c2"/><rect x="-176" y="104" width="62" height="46" rx="6" fill="#c9ced8"/><rect x="-92" y="108" width="52" height="42" rx="6" fill="#8d95a5"/><rect x="-20" y="108" width="52" height="42" rx="6" fill="#8d95a5"/><circle cx="-190" cy="66" r="8" fill="{"#ff4d4d" if led else "#5a2c2c"}"/><circle cx="-190" cy="40" r="8" fill="{"#7dff9a" if led else "#2c5a38"}"/></g>'
def sdcard(x, y, k): return f'<g transform="translate({x} {y}) scale({k})"><path d="M-70 -95H34L70 -58V95H-70Z" fill="#26324d" stroke="{AM}" stroke-width="7" stroke-linejoin="round"/>' + ''.join(f'<rect x="{-54 + i * 19}" y="-80" width="12" height="38" rx="3" fill="#e0b64a"/>' for i in range(5)) + f'<rect x="-50" y="-20" width="100" height="90" rx="8" fill="#f0f0f0"/><text y="20" font-size="28" font-weight="800" fill="#1d2433">SD</text><text y="52" font-size="24" font-weight="700" fill="#5a667c">32 GB</text></g>'
def lap(x, y, k, inner=''): return f'<g transform="translate({x} {y}) scale({k})"><rect x="-210" y="-150" width="420" height="270" rx="18" fill="#141b2c" stroke="#7c8aa8" stroke-width="9"/><path d="M-250 128H250L228 160H-228Z" fill="#7c8aa8"/>{inner}</g>'
svg = lambda s: f'<svg width="1080" height="1920">{s}</svg>'
T = lambda x, y, t, z=40, f=WH, w=650: f'<text x="{x}" y="{y}" font-size="{z}" fill="{f}" font-weight="{w}">{t}</text>'
# ---- 1-3
def intro(n):
    o = lambda k: '' if n > k else ' class="off"'
    return f'<div class="card"><p style="font-size:100px;line-height:1.12;color:{AM};font-weight:800">Raspberry Pi:<br>a house server<br>on one card</p><div style="height:560px;position:relative;margin-top:30px"><svg viewBox="0 0 980 560" style="width:980px;height:560px">{board(560, 290, 1.25)}{sdcard(170, 300, 1.25)}</svg></div><p{o(1)}>Step by step, and not too fast</p><p{o(3)} style="color:{GR}">Too fast? Press pause</p></div>'
SC['intro'] = ([(0, 0, intro(1)), (1, 0, intro(2)), (3, 0, intro(4))], [])
c = ('What is a house server?', 'a small computer, always on'); L = [('1', 'Always on', 'it only uses a few watts'), ('2', 'Every phone, tablet and PC', 'opens our app from it'), ('3', 'Your rules run day and night', 'also when your phone is off'), ('4', 'After a power cut', 'it starts again by itself')]
SC['why'] = ([(0, 0, head(c) + svg(board(540, 560, 1.3)) + items(0, L, 830))] + [(i + 1, 0, head(c) + svg(board(540, 560, 1.3)) + items(i + 1, L, 830)) for i in range(4)], [])
c = ('What you need', 'before we start'); L = [('1', 'A Raspberry Pi', 'Pi 3, 4, 5, 400, 500 or Zero 2 W'), ('2', 'An SD card', '4 GB or more. It will be erased'), ('3', 'A good power supply', 'the official one is best'), ('4', 'A PC with a card reader', 'Windows, Mac or Linux'), ('5', 'A screen on the Pi', 'nice, but you do not need one')]
SC['need'] = ([(0, 0, head(c) + items(0, L, 330))] + [(i + 1, 0, head(c) + items(i + 1, L, 330)) for i in range(5)] + [(7, 0, head(c) + items(5, L, 330) + big(1560, col(AM, 'Very old Pi?'), 'Pi 1, 2, Zero or Zero W: look on our page'))], [])
# ---- 4 download
c = ('Step 1: download', 'from our website'); S = B + '/shots/'; PY = 380; pg = lambda n, m=(), h=1500: pic(S + n + '.png', (0, 0, 1080, h), 40, PY, 1000, m); ps = 1000 / 1080
dl = BOX['dl']; url = big(1790, 'ldijkman.github.io/Tasmota-android-test/works.html#pi').replace('font-size', 'x').replace('class="big" style="', f'class="big" style="font-size:34px;color:{GY};')
SC['down'] = ([(0, 0, head(c, 1) + svg(sdcard(540, 760, 2.2)) + big(1120, 'The file for your SD card')), (2, 0, head(c, 1) + pg('p1') + url), (4, 0, head(c, 1) + pg('p2', [dl]) + url), (5, .3, head(c, 1) + pg('p2', [dl], 1130) + big(1500, 'About 624 MB', 'this takes some minutes')), (7, 0, head(c, 1) + pg('p2', [dl], 1130) + big(1500, col(RE, 'Do not unpack it'), 'keep the name: scan-control-pi-64bit.img.xz'))], [(4, 1.0, 40 + (dl[0] + dl[2] / 2) * ps, PY + (dl[1] + dl[3] / 2) * ps)])
# ---- 5-7 the card
c = ('Step 2: write the card', 'with Raspberry Pi Imager')
imw = lambda n: f'<div class="w" style="top:400px"><div class="t">raspberrypi.com/software</div><div class="r"><span>Raspberry Pi Imager<small>free, by Raspberry Pi</small></span></div>' + ''.join(f'<div class="r {"" if n > i else "dim"}"><span>{a}<small>{b}</small></span></div>' for i, (a, b) in enumerate([('Windows and Mac', 'download it from this page'), ('Linux Mint, Ubuntu', 'Software Manager: rpi-imager')])) + '</div>'
SC['imager'] = ([(0, 0, head(c, 2) + svg(sdcard(300, 820, 1.7) + lap(740, 820, 1.1))), (2, 0, head(c, 2) + imw(0)), (4, 0, head(c, 2) + imw(1)), (5, 0, head(c, 2) + imw(2)), (6, 0, head(c, 2) + svg(lap(540, 760, 1.5) + sdcard(540, 1180, 1.2) + f'<path d="M540 1060V1010M510 1036l30 -30l30 30" stroke="{AM}" stroke-width="12" fill="none" stroke-linecap="round"/>') + big(1400, 'Put the SD card in your PC')), (7, .9, head(c, 2) + svg(lap(540, 760, 1.5) + sdcard(540, 1180, 1.2)) + big(1400, col(RE, 'Everything on the card<br>will be erased'), 'is there something on it that you need?'))], [])
c = ('Step 2: write the card', 'choose three things')
def im3(a=0, o=0, s=0, w=0, h='', extra=''):
    b = lambda on, k, t0, t1: f'<b class="{"hot" if h == k else "on" if on else ""}">{"✓ " + t1 if on else t0}</b>'
    return f'<div class="w" style="top:380px"><div class="t">Raspberry Pi Imager</div><div class="b3">{b(a, "a", "Choose your Pi", "Raspberry Pi 4")}{b(o, "o", "Choose the operating system", "scan-control-pi-64bit.img.xz")}{b(s, "s", "Choose the storage", "SD card, 32 GB")}{b(w, "w", "WRITE", "WRITE")}</div></div>' + extra + FOOT
LST = lambda h: '<div class="w" style="top:380px"><div class="t">Operating system</div>' + ''.join(f'<div class="r dim"><span>{t}</span></div>' for t in ('Raspberry Pi OS (64-bit)', 'Raspberry Pi OS (other)', 'Other general-purpose OS', 'Media player OS', 'Games')) + f'<div class="r{" hot" if h else ""}"><span>Use custom<small>choose a file from your computer</small></span></div></div>' + big(1400, 'The last one: ' + col(AM, 'Use custom')) + FOOT
FIL = '<div class="w" style="top:380px"><div class="t">Downloads</div><div class="r dim"><span>holiday.jpg</span></div><div class="r hot"><span>scan-control-pi-64bit.img.xz<small>624 MB</small></span></div><div class="r dim"><span>letter.pdf</span></div></div>' + big(1060, 'The file that you downloaded') + FOOT
STO = '<div class="w" style="top:380px"><div class="t">Storage</div><div class="r hot"><span>SD card reader<small>31.9 GB</small></span></div><div class="r dim"><span>USB disk<small>1000 GB</small></span></div></div>' + big(900, col(AM, 'Look at the size'), 'the wrong disk means: everything on it is gone') + FOOT
ASK = '<div class="w" style="top:900px"><div class="r" style="display:block;text-align:center;padding:50px"><span>Use extra settings?</span><div style="display:flex;gap:30px;justify-content:center;margin-top:40px"><b style="border:3px solid #c9d1df;border-radius:16px;padding:20px 60px;color:#8a95a9">Yes</b><b style="background:#fff4de;border:6px solid %s;border-radius:16px;padding:20px 60px">No</b></div></div></div>' % AM
SC['choose'] = ([(0, 0, head(c, 2) + im3()), (1, 0, head(c, 2) + im3(h='a')), (2, 0, head(c, 2) + im3(1)), (3, 0, head(c, 2) + im3(1, h='o')), (4, 0, head(c, 2) + LST(0)), (5, 0, head(c, 2) + LST(1)), (6, 0, head(c, 2) + FIL), (7, 0, head(c, 2) + im3(1, 1, h='s')), (9, 0, head(c, 2) + STO), (10, 0, head(c, 2) + im3(1, 1, 1, extra=ASK)), (12, 0, head(c, 2) + im3(1, 1, 1, extra=big(1190, 'We fill in the Wi-Fi later', 'in one small text file'))), (13, 0, head(c, 2) + im3(1, 1, 1, h='w'))], [(2, .1, 540, 560), (5, .5, 540, 1130), (6, 1.4, 540, 690), (9, 2.0, 540, 560), (11, .2, 640, 1080), (13, .9, 540, 1000)])
c = ('Step 2: write the card', 'real pictures, Lubèrth’s PC'); IB = (200, 130, 880, 579); G = {'a': '0ff1e49d-image.png', 'b': '99f83420-image.png', 'v': '0e972b96-image.png', 'd': '58416d81-image.png'}; wi = lambda k, m=(), t='': head(c, 2) + pic(U + G[k], IB, 40, 420, 1000, m, 95) + t
SC['write'] = ([(0, 0, wi('a')), (2, 0, wi('a', [(245, 500, 590, 30)], big(1230, 'Writing …', 'a few minutes'))), (3, 0, wi('b', [(245, 500, 590, 30)], big(1230, 'Writing … 99%'))), (4, 0, wi('b', [(245, 500, 590, 30)], big(1230, 'Writing … 99%', 'it can stay here for some minutes'))), (5, 0, wi('b', [], big(1230, col(AM, 'Do not stop it. Just wait.')))), (6, 0, wi('v', [(245, 500, 590, 30)], big(1230, 'Verifying …', 'it checks every bit of the card'))), (7, .9, wi('d', [(300, 333, 410, 24)], big(1230, col(GR, 'Your card is ready'))))], [])
# ---- 8 bootfs
c = ('Step 3: fill in your Wi-Fi', 'in one small text file')
PARTS = lambda w: '<div class="w" style="top:420px"><div class="t">New: 2 parts on the card</div><div class="r hot"><span>bootfs<small>the small part. We need this one</small></span></div><div class="r dim"><span>rootfs<small>leave this one alone</small></span></div></div>' + w
FMT = f'<div class="w" style="top:960px"><div class="t">Windows</div><div class="r" style="display:block;text-align:center;padding:50px 40px"><span>You need to format the disk<br>before you can use it.</span><div style="display:flex;gap:30px;justify-content:center;margin-top:40px"><b style="border:3px solid #c9d1df;border-radius:16px;padding:20px 50px;color:#8a95a9">Format disk</b><b style="background:#fff4de;border:6px solid {AM};border-radius:16px;padding:20px 60px">Cancel</b></div></div></div>'
bf = lambda box, m, t: head(c, 3) + pic(U + '0be429a5-image.png', box, 40, 420, 1000, m, 95) + t; FB = (69, 16, 884, 640); RG = (616, 242, 136, 23)
SC['bootfs'] = ([(0, 0, head(c, 3) + svg(sdcard(540, 760, 2.0)) + big(1100, 'No network cable?', 'then the Pi must know your Wi-Fi')), (2, 0, head(c, 3) + svg(board(540, 760, 1.6)) + big(1100, 'Cable in the Pi?', 'skip this step')), (4, 0, head(c, 3) + svg(lap(540, 740, 1.5) + sdcard(540, 1160, 1.2)) + big(1380, 'Card out, and in again')), (5, 0, head(c, 3) + PARTS('')), (6, 0, head(c, 3) + PARTS(FMT + FOOT)), (8, 0, head(c, 3) + PARTS(FMT + big(1560, col(RE, 'Never format it')) + FOOT)), (9, 0, bf(FB, [], big(1270, 'All files on bootfs'))), (10, 0, bf(FB, [], big(1270, 'About 50 files', 'leave them alone'))), (11, 0, bf(FB, [RG], big(1270, 'You need only one'))), (12, 0, bf((560, 130, 884, 420), [RG], big(1400, col(AM, 'scan-control.txt'), 'double-click it')))], [(7, .3, 690, 1290)])
# ---- 9-11 the text file (the real text)
TX = open(HERE + '/../../pi/files/boot/scan-control.txt', encoding='utf-8').read().split('\n')
c = ('Step 3: the text file', 'type behind the = signs')
def ed(v={}, hot='', a=0, z=99, top=380, note='', cur=True, star=''):
    """lines a..z of the real file; v = filled in values, hot = the line that is busy"""
    o = ''
    for l in TX[a:z]:
        k = l.split('=')[0] if re.match(r'[A-Z_]+=', l) else ''
        if k and k in v: l = k + '=' + v[k]
        o += f'<div class="{"n" if k and k == hot else "h" if l.startswith("#") else ""}">{E(l)}{"<span class=cu>_</span>" if k and k == hot and cur else ""}</div>'
    return head(c, 3) + f'<div class="ed" style="top:{top}px"><div class="t">scan-control.txt {star}</div><pre>{o}</pre></div>' + note
A1 = (9, 15); v1 = {}; real = head(c, 3) + pic(U + '9688a459-image.png', (186, 104, 814, 560), 40, 420, 1000, (), 95)
K = lambda v, hot, t, s='': ed(v, hot, *A1, note=big(1020, t, s), top=420)
WN, WP = 'MyHomeWifi', 'my-wifi-password'
SC['txt1'] = ([(0, 0, real + big(1230, 'The real file, on Lubèrth’s PC')), (1, 0, real + big(1230, 'Notepad, or any text editor')), (2, 0, ed({}, '', 9, 15, note=big(1020, 'Lines with <b>#</b> only explain', 'you can leave them as they are'), top=420)), (3, 0, K({}, 'WIFI_NAME', 'Type behind the ' + col(AM, '=') + ' sign')), (4, 0, K({}, 'WIFI_NAME', 'The name of your Wi-Fi'))] + typing(4, 1.5, lambda t: K({'WIFI_NAME': t}, 'WIFI_NAME', 'The name of your Wi-Fi'), WN, 5) +
    [(5, 1.0, K({'WIFI_NAME': WN}, 'WIFI_NAME', 'Exactly the same', 'MyHomeWifi is not myhomewifi')), (6, 0, K({'WIFI_NAME': WN}, 'WIFI_PASSWORD', 'The password of your Wi-Fi'))] + typing(6, .8, lambda t: K({'WIFI_NAME': WN, 'WIFI_PASSWORD': t}, 'WIFI_PASSWORD', 'The password of your Wi-Fi'), WP, 7) + [(7, .9, K({'WIFI_NAME': WN, 'WIFI_PASSWORD': WP}, 'WIFI_COUNTRY', 'Your country', 'NL, BE, DE, FR, GB, US …'))], [])
A2 = (16, 27); v0 = {}
K2 = lambda v, hot, t, s='': ed(v, hot, *A2, note=big(1350, t, s), top=370)
SUR = col(RE, 'Less than 8? Then you are in for a surprise when you want to ssh')
SC['txt2'] = ([(0, 0, K2({}, 'PIN', 'The PIN for your phones')), (2, 0, K2({}, 'PIN', 'The PIN for your phones', '4 to 8 digits'))] + typing(2, .5, lambda t: K2({'PIN': t}, 'PIN', 'The PIN for your phones', '4 to 8 digits'), '4826', 3) + [(3, 0, K2({'PIN': '4826'}, 'PIN', 'Or leave it empty', 'you choose it in the browser later')), (4, 0, K2({'PIN': '4826'}, 'LOGIN_PASSWORD', col(RE, 'Watch out: the login password'))), (6, 0, K2({'PIN': '4826'}, 'LOGIN_PASSWORD', 'Only for the terminal')), (7, 0, K2({'PIN': '4826'}, 'LOGIN_PASSWORD', col(RE, '8 characters or more')))] + typing(7, .8, lambda t: K2({'PIN': '4826', 'LOGIN_PASSWORD': t}, 'LOGIN_PASSWORD', col(RE, '8 characters or more')), 'blue-lamp-42', 6) +
    [(8, 0, K2({'PIN': '4826', 'LOGIN_PASSWORD': 'lamp123'}, 'LOGIN_PASSWORD', 'Too short, only 7')), (9, 0, K2({'PIN': '4826', 'LOGIN_PASSWORD': 'lamp123'}, 'LOGIN_PASSWORD', 'The Pi makes its own', 'and shows it on its own screen')), (10, 0, K2({'PIN': '4826', 'LOGIN_PASSWORD': 'lamp123'}, 'LOGIN_PASSWORD', SUR)), (12, 0, K2({'PIN': '4826', 'LOGIN_PASSWORD': 'blue-lamp-42'}, 'AUTO_UPDATE', 'Leave it on yes', 'new versions come by themselves'))], [])
FULL = {'WIFI_NAME': WN, 'WIFI_PASSWORD': WP, 'PIN': '4826', 'LOGIN_PASSWORD': 'blue-lamp-42'}
sv = lambda v, n, s='': (ed(v, '', 9, 27, star=s, top=370) + n)
SC['save'] = ([(0, 0, sv(FULL, big(1660, 'Save it: ' + col(AM, 'Ctrl + S')))), (1, 0, head(c, 3) + svg(lap(540, 720, 1.5) + sdcard(540, 1130, 1.2)) + big(1360, 'Eject the card', 'then take it out')), (2, 0, sv(FULL, big(1660, 'Is that safe?'))), (4, 0, sv(FULL, big(1660, 'The Pi reads it at the start'))), (5, .8, sv({}, big(1660, col(GR, 'Passwords and PIN are gone'), 'the Pi takes them out itself')))], [])
# ---- 12-13 start
c = ('Step 4: switch it on', 'and wait a few minutes'); ar = lambda x, y, x2, y2: f'<path d="M{x} {y}L{x2} {y2}" stroke="{AM}" stroke-width="14" stroke-linecap="round" stroke-dasharray="2 26"/>'
PH = U + 'f8b9a779-image.jpg'; ph = lambda t: head(c, 4) + pic(PH, (560, 0, 1900, 1190), 40, 420, 1000, (), 90) + t
SC['start'] = ([(0, 0, head(c, 4) + svg(board(540, 780, 1.7, False))), (2, 0, head(c, 4) + svg(board(540, 780, 1.7, False) + sdcard(540, 1290, 1.1) + ar(540, 1170, 540, 1050)) + big(1500, 'The card goes in the Pi')), (3, 0, head(c, 4) + svg(board(540, 780, 1.7, False)) + big(1200, 'Screen? Connect it first')), (5, 0, head(c, 4) + svg(board(540, 780, 1.7, True)) + big(1200, 'Now the power')), (6, 0, ph(big(1370, 'Many lines of text', 'real photo, Lubèrth’s Pi 4'))), (7, 0, ph(big(1370, 'That is Linux, starting up'))), (8, 0, ph(big(1370, 'The first start: a few minutes'))), (9, 0, ph(big(1370, col(AM, 'Just let it work'))))], [])
c = ('The Pi is ready', 'this is on its own screen'); P = SITE + 'pi-image-screen.jpg'; W0, Z1, Z2, Z3 = (0, 0, 1400, 712), (70, 280, 740, 450), (740, 80, 1100, 410), (70, 280, 740, 530)
def scr(z, m, t, y=1130):
    a = pic(P, W0, 40, 400, 1000, m if not z else ()); return head(c, 4) + a + (pic(P, z, 40, 960, 1000, m) if z else '') + big(y, t[0], t[1] if len(t) > 1 else '')
SC['screen'] = ([(0, 0, scr(None, [], ('There it is!',))), (1, 0, scr(None, [], ('A real photo', 'the fire is the wood stove, not the Pi'))), (2, 0, scr(Z1, [(95, 287, 285, 26)], (col(GR, 'It is running'),), 1330)), (3, 0, scr(Z1, [(322, 326, 340, 42)], ('The address', 'for your phone and your PC'), 1330)), (4, 0, scr((740, 80, 1100, 410), [], ('Scan it with your phone',), 1700).replace('left:40px;top:960px;width:1000px', 'left:190px;top:960px;width:700px').replace('height:917px', 'height:642px')), (5, 0, scr(Z3, [(98, 384, 555, 58)], ('How to log in', 'for the terminal, later'), 1440)), (7, 0, scr(Z3, [(318, 405, 138, 13)], ('The password in this photo<br>is made up', 'your Pi shows its own'), 1440)), (8, 0, scr(None, [], (col(RE, '“The power supply is too weak”'), 'or: undervoltage detected'))), (9, 0, scr(None, [], (col(AM, 'Use a better power supply'), 'a weak one can damage your card')))], [])
# ---- 14-16 the phone
c = ('Step 5: open it', 'on your phone'); AW = 880
def phone(src, box, top=370, h=1500, m=()):
    return f'<div style="position:absolute;left:{540 - AW / 2 - 24}px;top:{top}px;width:{AW + 48}px;height:{h}px;border-radius:76px;background:#05070c;border:6px solid #43506e"></div>' + pic(src, box, 540 - AW / 2, top + 30, AW, m).replace('border-radius:22px', '').replace('class="pic" style="', f'class="pic" style="border-radius:52px;border:0;max-height:{h - 60}px;')
ADR = lambda a, t, s: head(c, 5) + f'<div class="w" style="top:480px"><div class="t">the browser on your phone</div><div class="r" style="justify-content:center;padding:60px 20px;font-size:{50 if len(a) < 30 else 46}px;font-weight:750;color:#1b55c9">{a}</div></div>' + big(880, t, s)
SC['open'] = ([(0, 0, head(c, 5) + svg(board(300, 800, .9) + f'<rect x="700" y="610" width="210" height="380" rx="34" fill="#141b2c" stroke="{AM}" stroke-width="9"/>' + ar(510, 800, 680, 800))), (2, 0, head(c, 5) + svg(board(300, 800, .9) + f'<rect x="700" y="610" width="210" height="380" rx="34" fill="#141b2c" stroke="{AM}" stroke-width="9"/>' + ar(510, 800, 680, 800)) + big(1160, 'The same Wi-Fi', 'not the guest Wi-Fi')), (3, 0, head(c, 5) + pic(P, (740, 80, 1100, 410), 190, 440, 700) + big(1180, 'Scan the QR code', 'with the camera of your phone')), (4, 0, ADR('http://scan-control.local:8800', 'No screen? Type this', '')), (6, 0, ADR('http://scan-control.local:8800', 'scan-control.local', 'and then :8800')), (7, 0, ADR('http://10.10.100.141:8800', 'Does that not work?', 'not every phone knows that name')), (8, 0, ADR('http://10.10.100.141:8800', 'Look in the list of your router', 'for scan-control')), (9, 0, ADR('http://10.10.100.141:8800', 'Use that number', 'yours is different from this one'))], [])
c = ('Choose a PIN', 'only the first time'); pn = lambda n: phone(S + n + '.png', (0, 0, 988, 1540))
s9 = AW / 988
SC['pin'] = ([(0, 0, head(c, 5) + pn('pin0')), (1, .3, head(c, 5) + pn('pin1')), (1, 1.1, head(c, 5) + pn('pin2')), (4, 0, head(c, 5) + pn('pin2'))], [(1, .1, 540, 400 + 1012 * s9), (1, .9, 540, 400 + 1244 * s9), (3, .5, 540, 400 + BOX['go'][1] * 2.4 * s9)])
c = ('This is our app', 'in the browser, nothing to install'); sA = AW / 1080; a1 = phone(U + '79bf1342-image.jpg', (0, 100, 1080, 1867)); a2 = phone(U + '307f1430-image.jpg', (0, 230, 1080, 1997))
SC['app'] = ([(0, 0, head(c, 5) + a1), (3, .6, head(('Searching …', 'every switch and lamp at home'), 5) + a1), (4, 0, head(('There they are', 'the real list, Lubèrth’s house'), 5) + a2), (6, 0, head(('Other phones too', 'they ask for the PIN one time'), 5) + a2)], [(2, .9, 540 - AW / 2 + 360 * sA, 400 + 1006 * sA), (5, .6, 540 - AW / 2 + 922 * sA, 400 + 86 * sA)])
# ---- 17-19 ssh
c = ('Extra: the terminal', 'for people who want to know more'); PS = '<text x="-180" y="-90" font-size="34" style="text-anchor:start;font-family:DejaVu Sans Mono" fill="#8ae234">$ <tspan fill="#fff">ssh</tspan></text>'
two = lambda n: svg(lap(300, 740, .95, PS) + board(810, 740, .78) + ar(500, 700, 640, 700) + T(300, 970, 'your PC') + T(810, 970, 'the Pi')) + n
SC['ssh1'] = ([(0, 0, head(c) + svg(board(540, 740, 1.6)) + big(1080, col(GR, 'Your house server is ready'))), (1, 0, head(c) + svg(board(540, 740, 1.6)) + big(1080, 'You can stop here', 'the rest is extra')), (2, 0, head(c) + two(big(1100, 'Log in on the Pi, from your PC'))), (3, 0, head(c) + two(big(1100, col(AM, 'ssh')))), (4, 0, head(c) + two(big(1100, 'You type on your PC', 'the Pi does the work'))), (5, 0, head(c) + two(big(1100, 'The Pi can stand in a closet', 'without a screen or a keyboard')))], [])
c = ('Log in with ssh', 'from your PC'); PR = '<span class="p">you@your-pc:~$</span> '; CU = '<span class="cu">_</span>'; PI = '<span class="p">pi@scan-control:~ $</span> '
tm = lambda body, n='', t='Terminal', top=380: head(c) + f'<div class="tm" style="top:{top}px"><div class="t">{t}</div><pre>{body}</pre></div>' + n
Q = "The authenticity of host 'scan-control.local' can't be established.\n…\nAre you sure you want to continue connecting (yes/no)? "; SS = 'ssh pi@scan-control.local'; PW = "\npi@scan-control.local's password: "
N1 = big(1150, 'Linux: ' + col(AM, 'Ctrl + Alt + T')); N2 = big(1150, 'Windows: ' + col(AM, 'Terminal') + ' or PowerShell')
SC['ssh2'] = ([(0, 0, tm(PR + CU + '\n\n\n')), (1, 0, tm(PR + CU + '\n\n\n', N1)), (2, 0, tm(PR + CU + '\n\n\n', N2)), (3, 0, tm(PR + CU + '\n\n\n', big(1150, 'Type this line')))] + typing(4, .8, lambda t: tm(PR + t + CU + '\n\n\n', big(1150, col(AM, SS))), SS, 6) + [(5, .7, tm(PR + SS + '\n' + Q + CU, big(1150, 'Press Enter'))), (6, 0, tm(PR + SS + '\n' + Q + CU, big(1150, 'Are you sure?', 'it asks this only the first time')))] + typing(7, 1.1, lambda t: tm(PR + SS + '\n' + Q + t + CU, big(1150, 'The whole word: ' + col(AM, 'yes'))), 'yes', 3) +
    [(8, 0, tm(PR + SS + '\n' + Q + 'y', big(1150, col(RE, 'Only y is not enough'), 'Lubèrth tried it'))), (9, 0, tm(PR + SS + '\n' + Q + 'yes' + PW + CU, big(1250, 'The login password', 'from the text file, or from the Pi’s screen'))), (10, 0, tm(PR + SS + '\n' + Q + 'yes' + PW + CU, big(1250, 'You see nothing while you type', 'no dots, no stars. That is normal'))), (13, 0, tm(PR + SS + '\n' + Q + 'yes' + PW + CU, big(1250, 'Press Enter')))], [])
c = ('You are in!', 'real pictures, from Lubèrth’s PC'); TB = (70, 72, 826, 644); F7, F9 = U + '7564b981-image.png', U + 'b47b47ad-image.png'
cm = lambda m, t, s='': head(c) + pic(F9, TB, 40, 300, 1000 if not m else 560, (), 95).replace('left:40px', 'left:%dpx' % (40 if not m else 260)) + (pic(F9, (76, 398, 690, 582), 40, 780, 1000, m, 95) if m else '') + big(1180, t, s)
row = lambda n: (88, 410 + (n - 1) * 16.05 - 4, 585, 9)
SC['ssh3'] = ([(0, 0, head(c) + pic(F7, (70, 194, 818, 499), 40, 400, 1000, (), 95)), (1, 0, head(c) + pic(F7, (70, 194, 818, 499), 40, 400, 1000, (), 95) + big(960, 'The lamp says hello')), (2, 0, head(c) + pic(F7, (70, 194, 818, 499), 40, 400, 1000, (), 95) + big(960, 'Type: ' + col(AM, 'scan-control'), 'then press Enter')), (3, 0, cm([], 'Everything it can do')), (4, 0, cm([row(5)], 'scan-control pin', 'choose a new PIN')), (5, 0, cm([row(6)], 'scan-control update', 'get the newest version now')), (6, 0, cm([row(8)], 'scan-control wifi', 'choose another Wi-Fi')), (7, 0, cm([row(7)], 'scan-control log', 'see what it is doing. Ctrl + C = stop')), (8, 0, cm([row(11)], 'This one is important')), (9, 0, cm([row(11)], col(AM, 'scan-control poweroff'), 'switch the Pi off')), (10, 0, cm([row(11)], col(AM, 'First this, then pull the plug'), 'better for your SD card'))], [])
# ---- 20-21 linux
c = ('Useful Linux commands', 'for the Pi and for your PC'); LX = [('date', 'date and time'), ('free -h', 'memory'), ('df -h /', 'how full is the card'), ('hostname -I', 'the address of the Pi'), ('vcgencmd measure_temp', 'how hot is it (only a Pi)'), ('passwd', 'a new login password'), ('exit', 'back to your own PC')]
def sheet(n): return head(c) + '<div class="li" style="top:310px;gap:22px">' + ''.join(f'<div class="{"" if i < n else "off"}" style="display:block;padding:22px 34px"><span style="font-family:DejaVu Sans Mono;font-size:44px;color:#8ae234">{a}</span><small style="font-size:40px">{b}</small></div>' for i, (a, b) in enumerate(LX)) + '</div>' + big(1690, col(GR, 'The first five only look')).replace('font-size:54px', '')
SC['linux'] = ([(0, 0, sheet(0)), (2, 0, sheet(1)), (3, 0, sheet(2)), (4, 0, sheet(3)), (5, 0, sheet(4)), (6, 0, sheet(5)), (7, 1.2, sheet(6)), (9, 0, sheet(7))], [])
c = ('About 60 Linux commands', 'on our website, with Copy buttons'); lp = lambda n, m=(): pic(S + n + '.png', (0, 0, 1080, 1420), 40, 300, 1000, m); cp = BOX['copy']; LU = big(1830, '').replace('></div>', f'><span style="font-size:33px;white-space:nowrap;color:{GY}">ldijkman.github.io/Tasmota-android-test/works.html#linux</span></div>')
SC['page'] = ([(0, 0, head(c) + lp('l1') + LU), (2, 0, head(c) + lp('l2') + LU), (2, 2.6, head(c) + lp('l3') + LU), (4, 0, head(c) + lp('l2', [cp]) + LU), (5, .3, head(c) + lp('l2', [cp]) + big(1660, 'Paste: ' + col(AM, 'Ctrl + Shift + V')) + LU), (6, 0, head(c) + lp('l3') + big(1660, '✏️ = it changes something') + LU), (7, 0, head(c) + lp('l3') + big(1660, 'A good rule, everywhere') + LU), (8, 0, head(c) + lp('l3') + big(1640, col(RE, 'Never paste a command<br>that you do not understand')) + LU)], [(4, .4, 40 + (cp[0] + cp[2] / 2) * ps, 300 + (cp[1] + cp[3] / 2) * ps)])
# ---- 22-24
c = ('Good to know', 'when something does not work'); L = [('?', 'The page does not open', 'same Wi-Fi? Not the guest Wi-Fi?'), ('?', 'Wi-Fi password wrong', 'Pi off, fill in the text file again'), ('✓', 'A fixed address in your router', 'then your bookmark keeps working'), ('✗', 'No open ports in your router', 'not at home? Use Tailscale'), ('1', 'Only one house server', 'with two, your rules run twice')]
kn = lambda n: head(c) + items(n, L, 350)
SC['know'] = ([(0, 0, kn(0)), (1, 0, kn(1)), (3, 0, kn(2)), (5, 0, kn(3)), (7, 0, kn(4)), (10, 0, kn(5))], [])
c = ('In short', 'five steps'); L = [('1', 'Download the file', 'do not unpack it'), ('2', 'Write it on a card', 'Raspberry Pi Imager, Use custom'), ('3', 'Fill in your Wi-Fi', 'scan-control.txt'), ('4', 'Switch it on', 'wait a few minutes'), ('5', 'Open it on your phone', 'scan-control.local:8800')]
SC['short'] = ([(0, 0, head(c) + items(0, L, 360))] + [(k, 0, head(c) + items(n, L, 360)) for n, k in enumerate((1, 2, 3, 4, 5), 1)], [])
SC['outro'] = ([(0, 0, f'<div class="card"><p style="font-size:92px;color:{AM};font-weight:800">Did it work?</p><p style="margin-top:20px">Please tell us</p><p style="margin-top:90px;font-size:50px">ldijkman.github.io/<br>Tasmota-android-test</p><p style="margin-top:20px;color:{GY};font-size:42px">works.html#pi &nbsp;·&nbsp; works.html#linux</p><p style="margin-top:90px;color:{GR};font-size:62px">Free · no ads</p><p style="margin-top:110px">Made by Lubèrth Dijkman</p><p style="margin-top:50px;color:{AM};font-size:54px">Built together with Claude,<br>by Anthropic</p></div>')], [])
assert ORDER == list(SC), (ORDER, list(SC))
POSTER = f'<div style="position:absolute;inset:0;height:1350px;overflow:hidden;text-align:center"><div style="padding-top:44px;font-weight:800;color:{AM};font-size:104px;line-height:1.08">Raspberry Pi:<br>house server<br>on one card</div>' + pic(P, (60, 20, 1150, 712), 60, 470, 960) + f'<div style="position:absolute;top:1130px;width:1080px;font-weight:700;font-size:56px;line-height:1.3">SD card image, step by step<br>{col(GR, "download · Wi-Fi · ssh · Linux")}</div></div>'
sent = {n: re.split(r'(?<=[.!?])\s+', V[n]) for n in ORDER}
for n in ORDER: assert max(k for k, *_ in SC[n][0]) < len(sent[n]), (n, len(sent[n]))
mine = [n for n in ORDER if not ONLY or n in ONLY]
def stills():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); g = b.new_page(viewport={'width': 1080, 'height': 1920})
        for n in mine:
            for j, s in enumerate(SC[n][0]):
                g.set_content(f'<style>{CSS}</style>{s[2]}'); g.wait_for_timeout(40); g.screenshot(path=f'{D}/{n}_{j}.png')
        g.set_content(f'<style>{CSS}</style>{POSTER}'); g.wait_for_timeout(60); g.screenshot(path=f'{D}/poster.png', clip={'x': 0, 'y': 0, 'width': 1080, 'height': 1350}); b.close()
    Image.open(f'{D}/poster.png').convert('RGB').resize((432, 540), Image.LANCZOS).save(B + '/poster-raspberry-pi-card.jpg', quality=90)
if not os.environ.get('JOIN'): stills()
if os.environ.get('STILLS'): sys.exit()
# ---- voice
import kokoro_tts
def say(s):
    f = D + '/tts/' + hashlib.sha1((s + str(SPEED)).encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f[:-4] + f'.{os.getpid()}.npy', kokoro_tts.speak(s, speed=SPEED).astype(np.float32)); os.replace(f[:-4] + f'.{os.getpid()}.npy', f)
    return np.load(f)
def note(f, n, a, dec): x = np.arange(int(SR * n)) / SR; return (np.sin(2 * np.pi * f * x) * np.exp(-x * dec) * np.minimum(x * 200, 1) * a).astype(np.float32)
def timing(n):
    ss = [say(x) for x in sent[n]]; t, at = LEAD, []
    for x in ss: at.append(t); t += len(x) / SR + GAP
    need = max([at[s[0]] + s[1] + 1.1 for s in SC[n][0]])
    return ss, at, round(max(t - GAP + TAIL + (1.5 if n == 'outro' else 0), need) * FPS) / FPS
if os.environ.get('JOIN'):
    audio, tot = [], 0
    for n in ORDER:
        ss, at, T_ = timing(n); b = np.zeros(round(T_ * SR), np.float32)
        def add(t0, x): i = int(t0 * SR); m = min(len(x), len(b) - i); b[i:i + m] += x[:m]
        for a, x in zip(at, ss): add(a, x)
        for k, o, *_ in SC[n][1]: add(at[k] + o + .2, note(1400, .05, .09, 90))
        audio.append(b); print(n, T_, round(tot, 1)); tot += T_
    kokoro_tts.save(f'{D}/voice.wav', np.concatenate(audio)); print('total', round(tot, 1))
    open(f'{D}/all.txt', 'w').write(''.join(f"file '{D}/{i:02d}_{n}.mp4'\n" for i, n in enumerate(ORDER))); final = B + '/shelly-tasmota-raspberry-pi-card.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
    os.replace(final + '.tmp.mp4', final); print('ok', final); sys.exit()
# ---- frames
def sprite(r, f): y, x = np.mgrid[-r:r, -r:r] + .5; d = np.hypot(x, y) / r; a = np.zeros((2 * r, 2 * r, 4), np.uint8); f(a, d); return Image.fromarray(a)
def ring(a, d): a[..., :3] = (255, 179, 0); a[..., 3] = np.where(d < .84, 80, np.where(d < .98, 255, 0))
RING = sprite(76, ring); ease = lambda x: 0 if x <= 0 else 1 if x >= 1 else x * x * (3 - 2 * x)
for n in mine:
    i = ORDER.index(n); o = f'{D}/{i:02d}_{n}.mp4'; _, at, T_ = timing(n); tmp = o[:-4] + '.tmp.mp4'; N = round(T_ * FPS)
    st = sorted([(0 if s[0] == 0 and s[1] == 0 else at[s[0]] + s[1], j, len(s) > 3) for j, s in enumerate(SC[n][0])]); load = lambda j: Image.open(f'{D}/{n}_{j}.png').convert('RGB')
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-'] + (['-vf', f'fade=out:st={T_ - .8:.2f}:d=0.8'] if n == 'outro' else []) + ['-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE); last, cur, old, q = None, None, None, -1
    for f in range(N):
        t = f / FPS; z = max(k for k, s in enumerate(st) if s[0] <= t + 1e-6)
        if z != q: old, cur, q = (load(st[z - 1][1]) if z else None), load(st[z][1]), z
        k = 1 if not z or st[z][2] else ease((t - st[z][0]) / .35); mv = [(x, y, min(1, a / .12, (.7 - a) / .15)) for s, b, x, y in SC[n][1] for a in [t - at[s] - b] if 0 <= a <= .7]
        if mv or k < 1 or last != z:
            im = cur.copy() if k >= 1 else Image.blend(old, cur, k)
            for x, y, a in mv: im.paste(RING, (int(x - 76), int(y - 76)), RING.getchannel('A').point(lambda v: int(v * a)))
            raw = im.tobytes(); last = z if not mv and k >= 1 else None
        ff.stdin.write(raw)
    ff.stdin.close(); assert ff.wait() == 0; os.replace(tmp, o); print(n, T_, flush=True)
