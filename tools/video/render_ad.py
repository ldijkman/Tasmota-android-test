import hashlib, json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# The 25 s ad for Facebook: every frame is drawn. Shots: film_ad.py. STILLS=1 = only some frames in /tmp/adst. Words stay between y 250 and 1250 (the buttons of a reel cover the rest).
F = '/usr/share/fonts/opentype/inter/'; font = lambda w, s: ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY, GREEN, NIGHT = (240, 166, 48), (245, 245, 245), (176, 186, 205), (61, 220, 132), (14, 21, 37)
FPS, SR, W, H = 30, 24000, 1080, 1920; BASE = '/home/claude/film_ad'; D = BASE + '/build'; os.makedirs(D + '/tts', exist_ok=True); SH = lambda n: Image.open(f'{BASE}/shots/{n}.png').convert('RGB'); BOX = json.load(open(BASE + '/box.json'))
SAY = {'hook': "An app for every lamp? One is enough. Scan and Control.",
       'scan': "Tap Scan. There they are: your Shelly and Tasmota switches.",
       'tap': "Tap. Light on!",
       'all': "Hue, IKEA and Tapo too. All in one list.",
       'mood': "One tap, and the whole room is in the mood.",
       'sun': "On after sunset, off at eleven. By itself.",
       'end': "Free. No cloud, no account, no ads. Try the live demo, in your browser."}
ORDER = list(SAY); LEAD = {'hook': .1}; TAIL = {'scan': .5, 'tap': 1.3, 'mood': 1.3, 'end': 1.5}
ease = lambda x: 0 if x <= 0 else 1 if x >= 1 else x * x * (3 - 2 * x)
def pop(x): return 0 if x <= 0 else 1 if x >= 1 else 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2   # a little over, then still
mix = lambda a, b, t: tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
def rnd(im, r):
    m = Image.new('L', (im.width * 2, im.height * 2), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width * 2 - 1, im.height * 2 - 1), r * 2, fill=255); return m.resize(im.size, Image.LANCZOS)
_g = {}
def glow(im, x, y, r, col, a):
    if r not in _g: n = np.hypot(*np.mgrid[-1:1:200j, -1:1:200j]); _g[r] = Image.fromarray((np.clip(1 - n, 0, 1) ** 2 * 255).astype(np.uint8)).resize((2 * r, 2 * r), Image.BICUBIC)
    if a > 0: im.paste(Image.new('RGB', (2 * r, 2 * r), col), (int(x - r), int(y - r)), _g[r].point(lambda v: int(v * min(a, 1))))
def words(im, lines, t, y=260, size=112, step=.16, sh=0):
    for i, (s, c) in enumerate(lines):
        k = ease((t - i * step) / .25)
        if k > 0:
            f = font('ExtraBold', size); d = ImageDraw.Draw(im)
            while d.textlength(s, font=f) > 960: f = f.font_variant(size=f.size - 2)
            if sh and k == 1: d.text(((W - d.textlength(s, font=f)) / 2, y + 5), s, font=f, fill=(70, 46, 22), stroke_width=5, stroke_fill=(70, 46, 22))
            d.text(((W - d.textlength(s, font=f)) / 2, y + (1 - k) * 40), s, font=f, fill=mix(im.getpixel((40, y)), c, k), stroke_width=0)
        y += int(size * 1.16)
def bg(): im = Image.new('RGB', (W, H), NIGHT); glow(im, 540, 1150, 900, (38, 54, 92), .8); return im
BG = bg()
def phone(im, scr, y, w=760):   # a phone with this picture on its screen
    h = scr.height * w // scr.width; s = scr.resize((w, h), Image.LANCZOS); x = (W - w) // 2; d = ImageDraw.Draw(im)
    d.rounded_rectangle((x - 16, y - 16, x + w + 16, y + h + 16), 74, fill=(44, 52, 70)); d.rounded_rectangle((x - 12, y - 12, x + w + 12, y + h + 12), 70, fill=(4, 6, 10)); im.paste(s, (x, y), rnd(s, 58)); return x, w / scr.width
def ring(im, x, y, k):   # a finger: comes, presses, goes
    if not 0 < k < 1: return
    a = math.sin(math.pi * k); r = int(74 - 20 * a); o = Image.new('RGBA', (200, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(o); d.ellipse((100 - r, 100 - r, 100 + r, 100 + r), fill=(255, 190, 60, int(110 * a)), outline=(255, 190, 60, int(255 * a)), width=9); im.paste(o, (int(x - 100), int(y - 100)), o)
def bulb(d, x, y, s, c, base=(150, 158, 175)):
    d.ellipse((x - 95 * s, y - 120 * s, x + 95 * s, y + 70 * s), fill=c); d.polygon([(x - 62 * s, y + 30 * s), (x + 62 * s, y + 30 * s), (x + 44 * s, y + 100 * s), (x - 44 * s, y + 100 * s)], fill=c)
    for k in range(2): d.rounded_rectangle((x - 42 * s, y + (112 + k * 26) * s, x + 42 * s, y + (128 + k * 26) * s), 8 * s, fill=base)

# ---- 1. six apps become one
APPS = [((86, 120, 214), 'sq'), ((203, 84, 112), 'tri'), ((72, 168, 140), 'ring'), ((150, 104, 204), 'bar'), ((214, 126, 62), 'dot'), ((96, 150, 190), 'zig')]
def icon(c, k, s=250):
    im = Image.new('RGB', (s * 2, s * 2), c); d = ImageDraw.Draw(im); u = s * 2 / 100; L = (245, 247, 250); w = int(8 * u)
    if k == 'sq': d.rounded_rectangle((28 * u, 28 * u, 72 * u, 72 * u), 9 * u, outline=L, width=w)
    if k == 'tri': d.polygon([(50 * u, 26 * u), (76 * u, 72 * u), (24 * u, 72 * u)], fill=L)
    if k == 'ring': d.ellipse((26 * u, 26 * u, 74 * u, 74 * u), outline=L, width=w)
    if k == 'bar': [d.rounded_rectangle(((28 + 17 * i) * u, (60 - 16 * i) * u, (38 + 17 * i) * u, 74 * u), 3 * u, fill=L) for i in range(3)]
    if k == 'dot': [d.ellipse(((27 + 26 * i) * u, (27 + 26 * j) * u, (47 + 26 * i) * u, (47 + 26 * j) * u), fill=L) for i in (0, 1) for j in (0, 1)]
    if k == 'zig': d.line([(24 * u, 62 * u), (40 * u, 36 * u), (58 * u, 62 * u), (76 * u, 36 * u)], fill=L, width=w, joint='curve')
    return im.resize((s, s), Image.LANCZOS)
IC = [icon(*a) for a in APPS]
def hook(t, T):
    im = BG.copy(); c0 = T * .36; k = ease((t - c0) / .45); cx, cy = 540, 1010
    if k < 1:
        for i, ic in enumerate(IC):
            s = pop((t + .25 - i * .07) / .3); x = 540 + (i % 3 - 1) * 310; y = 850 + i // 3 * 330; sh = math.sin(t * 17 + i * 2) * 5 * (1 - k)
            x += (cx - x) * k + sh; y += (cy - y) * k; n = int(250 * max(s, 0) * (1 - .75 * k))
            if n > 4: j = ic.resize((n, n), Image.LANCZOS); im.paste(j, (int(x - n / 2), int(y - n / 2)), rnd(j, max(n // 5, 1)))
        if k == 0: words(im, [('An app for', WHITE), ('every lamp!?', WHITE)], t + .5)
    k2 = pop((t - c0 - .3) / .4)
    if k2 > 0:
        glow(im, cx, cy, 620, AMBER, .5 * min(k2, 1)); n = int(430 * k2); j = Image.new('RGB', (430, 430), (26, 34, 54)); bulb(ImageDraw.Draw(j), 215, 205, 1.25, AMBER); j = j.resize((n, n), Image.LANCZOS); im.paste(j, (int(cx - n / 2), int(cy - n / 2)), rnd(j, n // 5)); words(im, [('One is', WHITE), ('enough.', WHITE)], t - c0 - .3); words(im, [('Scan & Control', AMBER)], t - T * .6, 1290, 124)
    return im
# ---- 2. scan
S0, S1, FO = SH('scan0'), SH('scan1'), SH('found')
def scan(t, T):
    im = BG.copy(); tap = T * .36; fnd = T * .52
    words(im, [('Tap Scan.', WHITE)], t, 250, 120) if t < fnd else words(im, [('There they are!', AMBER)], t - fnd, 250, 120)
    if t < tap: s = S0
    elif t < fnd: s = S1
    else: s = FO.crop((0, int(ease((t - fnd - .5) / 1.5) * 760), FO.width, int(ease((t - fnd - .5) / 1.5) * 760) + S0.height))
    y = 470 + int((1 - ease(t / .4)) * 500); x, k = phone(im, s, y, 790); b = BOX['scan']; ring(im, x + (b[0] + b[2] / 2) * 2.6 * k, y + (b[1] + b[3] / 2) * 2.6 * k, (t - tap + .45) / .8)
    if tap < t < fnd:   # searching: waves
        d = ImageDraw.Draw(im)
        for i in range(3):
            q = ((t - tap) * 1.3 + i / 3) % 1; r = 60 + 420 * q; d.ellipse((540 - r, 1240 - r, 540 + r, 1240 + r), outline=mix((18, 18, 18), AMBER, (1 - q) * .9), width=8)
    return im
# ---- 3. tap: the room lights up
def room(on):
    w = mix((23, 29, 47), (122, 92, 58), on); im = Image.new('RGB', (W, H), w)
    fl = 1120; glow(im, 800, 640, 900, (255, 205, 120), on * .85); d = ImageDraw.Draw(im); d.rectangle((0, fl, W, H), fill=mix((16, 20, 33), (74, 52, 36), on))
    d.rectangle((96, 560, 336, 800), fill=mix((10, 14, 28), (24, 34, 66), on), outline=mix((48, 56, 78), (214, 188, 150), on), width=12); d.line((216, 560, 216, 800), fill=mix((48, 56, 78), (214, 188, 150), on), width=8); d.ellipse((250, 590, 296, 636), fill=(226, 230, 240))
    sf = mix((40, 50, 76), (92, 122, 168), on); sd = mix((32, 41, 64), (74, 101, 146), on)
    d.rounded_rectangle((90, 830, 640, 1080), 50, fill=sd); d.rounded_rectangle((120, 960, 610, 1090), 30, fill=sf); d.rounded_rectangle((60, 920, 170, 1120), 40, fill=sf); d.rounded_rectangle((560, 920, 670, 1120), 40, fill=sf)
    for x in (110, 590): d.rectangle((x, 1115, x + 24, 1150), fill=(30, 24, 22))
    p = mix((70, 76, 92), (176, 150, 112), on); d.rectangle((823, 720, 837, 1140), fill=p); d.rounded_rectangle((750, 1130, 910, 1154), 10, fill=p); d.polygon([(760, 560), (900, 560), (960, 730), (700, 730)], fill=mix((74, 80, 98), (255, 222, 150), on)); glow(im, 830, 740, 330, (255, 232, 170), on * .7); return im
ROOM = [room(i / 12) for i in range(13)]; COFF, CON = (SH('card_' + n).resize((960, 347), Image.LANCZOS) for n in ('off', 'on'))
def tap(t, T):
    t0 = T * .30; on = ease((t - t0) / .25); im = ROOM[round(on * 12)].copy()
    if t < t0: words(im, [('Tap.', WHITE)], t + .1, 270, 150)
    else: words(im, [('Light on!', WHITE)], t - t0, 270, 150, sh=1)
    c = CON if t >= t0 else COFF; s = 1 + .03 * math.sin(math.pi * min(max((t - t0) / .35, 0), 1)); c = c.resize((int(960 * s), int(347 * s)), Image.LANCZOS); y = 1180 + int((1 - ease(t / .3)) * 160); x = (W - c.width) // 2
    glow(im, 540, y + 170, 620, (255, 190, 80), on * .35); d = ImageDraw.Draw(im); im.paste(c, (x, y), rnd(c, 40)); d.rounded_rectangle((x, y, x + c.width - 1, y + c.height - 1), 40, outline=mix((70, 78, 98), AMBER, on), width=5)
    b, q = BOX['card'], BOX['pow']; ring(im, 60 + (q[0] + q[2] / 2 - b[0]) / b[2] * 960, y + (q[1] + q[3] / 2 - b[1]) / b[3] * 347, (t - t0 + .4) / .75); return im
# ---- 4. all brands in one list
AL = SH('all'); _a = AL.resize((790, AL.height * 790 // AL.width), Image.LANCZOS); HH = S0.height * 790 // S0.width; P0, P1 = [int(v * _a.height) for v in (.315, .70)]
BR = ['Philips Hue', 'IKEA', 'Tapo']
def alls(t, T):
    im = BG.copy(); words(im, [('All in one list.', WHITE)], t, 250, 112); y0 = P0 + int((P1 - P0) * ease(t / (T * 1.02))); phone(im, _a.crop((0, y0, 790, y0 + HH)), 560, 790); d = ImageDraw.Draw(im); f = font('Bold', 46); ws = [d.textlength(b, font=f) + 56 for b in BR]; x = (W - sum(ws) - 36) / 2
    for i, b in enumerate(BR):
        k = pop((t - .15 - i * .32) / .3)
        if k > .05: d.rounded_rectangle((x, 424 + (1 - k) * 30, x + ws[i], 498 + (1 - k) * 30), 37, fill=mix(NIGHT, AMBER, min(k, 1))); d.text((x + 28, 434 + (1 - k) * 30), b, font=f, fill=mix(NIGHT, (24, 16, 4), min(k, 1)))
        x += ws[i] + 18
    return im
# ---- 4b. scenes with moods: each tap = another room
def mood(c1, c2, b):   # lamp, light strip behind the sofa, how bright
    a = np.asarray(room(.62)).astype(np.float32); g = a @ np.array([.3, .59, .11], np.float32); t = np.array(c1, np.float32) * .55 + np.array(c2, np.float32) * .45; im = Image.fromarray(np.clip(a * (1 - .8) * b + g[..., None] * t / 150 * .8 * b, 0, 255).astype(np.uint8))
    glow(im, 365, 860, 620, c2, .62); glow(im, 830, 700, 560, c1, .75); d = ImageDraw.Draw(im); d.polygon([(760, 560), (900, 560), (960, 730), (700, 730)], fill=mix(c1, WHITE, .45)); m = Image.new('L', (W, H), 0); e = ImageDraw.Draw(m)   # the sofa in front of its light
    for q in ((90, 830, 640, 1080, 50), (60, 920, 170, 1120, 40), (560, 920, 670, 1120, 40)): e.rounded_rectangle(q[:4], q[4], fill=150)
    im.paste(Image.fromarray((np.asarray(room(.3)) * .9).astype(np.uint8)), (0, 0), m); return im
MOOD = [mood((255, 170, 70), (255, 110, 50), .9), mood((120, 84, 255), (40, 110, 255), .62), mood((255, 70, 160), (40, 220, 200), .85)]; SC = [SH('sc_' + k) for k in 'abc']; SC = [x.resize((304, x.height * 304 // x.width), Image.LANCZOS) for x in SC]; SCC = [(240, 166, 48), (167, 139, 250), (244, 114, 182)]
def moods(t, T):
    ts = [T * q for q in (.13, .42, .70)]; cur = sum(t >= q for q in ts) - 1
    im = ROOM[3].copy() if cur < 0 else Image.blend(MOOD[cur - 1] if cur else ROOM[3], MOOD[cur], ease((t - ts[cur]) / .3)); words(im, [('One tap,', WHITE), ('a whole mood.', WHITE)], t + .2, 250, 116, sh=1); d = ImageDraw.Draw(im)
    for i, c in enumerate(SC):
        x = 54 + i * 334; y = 1200; on = i == cur
        if on: glow(im, x + 152, y + c.height // 2, 260, SCC[i], .7)
        im.paste(c, (x, y), rnd(c, 42)); ImageDraw.Draw(im).rounded_rectangle((x, y, x + 303, y + c.height - 1), 42, outline=SCC[i] if on else (74, 82, 102), width=7 if on else 3); ring(im, x + 190, y + c.height * .55, (t - ts[i] + .35) / .65)
    return im
# ---- 5. sunset: a house by itself
def sun(t, T):
    k = ease(t / (T * .3)); sky0 = mix((255, 158, 84), (16, 22, 46), k); sky1 = mix((255, 214, 140), (38, 44, 84), k); g = np.linspace(0, 1, 1400)[:, None] * (np.array(sky1) - sky0) + sky0; im = Image.new('RGB', (W, H), mix((52, 60, 44), (11, 16, 26), k)); im.paste(Image.fromarray(np.repeat(g[:, None].astype(np.uint8), W, 1)), (0, 0)); sy = 860 + 640 * k; glow(im, 800, sy, 420, (255, 236, 170), .9 * (1 - k)); d = ImageDraw.Draw(im); d.ellipse((800 - 95, sy - 95, 800 + 95, sy + 95), fill=mix((255, 238, 176), (255, 120, 60), k))
    if k > .6: [d.ellipse((x, y, x + 6, y + 6), fill=mix(sky0, WHITE, (k - .6) * 2.5)) for x, y in ((120, 620), (310, 560), (520, 690), (700, 590), (930, 640), (980, 820), (90, 860), (620, 820))]
    d.rectangle((0, 1400, W, H), fill=mix((58, 82, 52), (13, 22, 27), k)); wl = mix((214, 190, 160), (52, 56, 80), k); d.rectangle((250, 1060, 830, 1420), fill=wl); d.polygon([(190, 1070), (540, 800), (890, 1070)], fill=mix((126, 62, 48), (34, 32, 50), k)); d.rectangle((500, 1210, 620, 1420), fill=mix((96, 62, 42), (28, 28, 42), k))
    off = t > T * .47
    for i, x in enumerate((300, 680)):
        on = 0 if off else ease((t - T * .2 - i * .1) / .15); glow(im, x + 50, 1200, 260, (255, 200, 100), on * .8); ImageDraw.Draw(im).rectangle((x, 1140, x + 110, 1260), fill=mix(mix((120, 140, 160), (20, 24, 40), k), (255, 214, 120), on), outline=mix((240, 236, 228), (70, 74, 98), k), width=8)
    ImageDraw.Draw(im).rectangle((250, 1062, 830, 1068), fill=wl)
    if off: words(im, [('Off at 23:00.', WHITE), ('By itself.', AMBER)], t - T * .47, 260, 120)
    else: words(im, [('On after', WHITE), ('sunset.', WHITE)], t + .2, 260, 120)
    return im
# ---- 6. end
def end(t, T):
    im = BG.copy(); glow(im, 540, 400, 420, AMBER, .5 * ease(t / .4)); bulb(ImageDraw.Draw(im), 540, 380, .95, AMBER); d = ImageDraw.Draw(im); f = font('ExtraBold', 92); s = 'Scan & Control'; d.text(((W - d.textlength(s, font=f)) / 2, 530), s, font=f, fill=WHITE); f = font('Medium', 40); s = 'for Shelly, Tasmota, Hue, IKEA and Tapo'; d.text(((W - d.textlength(s, font=f)) / 2, 646), s, font=f, fill=GREY)
    for i, (s, a) in enumerate((('Free', .0), ('No cloud', .13), ('No account', .21), ('No ads', .29))):
        k = pop((t - .1 - a * T) / .3); f = font('Bold', 64)
        if k > .05: x = 300 - (1 - k) * 60; y = 770 + i * 92; c = mix(NIGHT, GREEN, min(k, 1)); d.line([(x, y + 42), (x + 20, y + 62), (x + 58, y + 16)], fill=c, width=13, joint='curve'); d.text((x + 92, y), s, font=f, fill=mix(NIGHT, WHITE, min(k, 1)))
    k = pop((t - T * .45) / .35)
    if k > .05: w = 440 * k; d.rounded_rectangle((540 - w, 1172, 540 + w, 1290), 59, fill=AMBER); f = font('ExtraBold', int(60 * min(k, 1)) or 1); s = 'Try the live demo'; d.text(((W - d.textlength(s, font=f)) / 2, 1194), s, font=f, fill=(24, 16, 4))
    k = ease((t - T * .52) / .3)
    if k == 0: return im
    f = font('SemiBold', 42); s = 'ldijkman.github.io/Tasmota-android-test/demo'; d.text(((W - d.textlength(s, font=f.font_variant(size=40))) / 2, 1322), s, font=f.font_variant(size=40), fill=mix(NIGHT, WHITE, k)); s = 'by Lubèrth Dijkman, together with Claude'; f = font('Medium', 36); d.text(((W - d.textlength(s, font=f)) / 2, 1400), s, font=f, fill=mix(NIGHT, GREY, k)); return im
DRAW = {'hook': hook, 'scan': scan, 'tap': tap, 'all': alls, 'mood': moods, 'sun': sun, 'end': end}

import kokoro_tts
def voice(s):
    f = D + '/tts/' + hashlib.sha1(('0.98|' + s).encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f, kokoro_tts.speak(s, speed=.98).astype(np.float32))
    x = np.load(f); q = np.flatnonzero(np.abs(x) > .012); return x[max(q[0] - 500, 0):q[-1] + 1400]   # without the silence round it
def note(f, n, a, dec): x = np.arange(int(SR * n)) / SR; return (np.sin(2 * np.pi * f * x) + .3 * np.sin(4 * np.pi * f * x)) * np.exp(-x * dec) * np.minimum(x * 200, 1) * a
aud, T = [], {}
for n in ORDER:
    ss = [voice(x) for x in re.split(r'(?<=[.!?:])\s+', SAY[n])]; a = np.concatenate([np.concatenate([x, np.zeros(int(SR * .12), np.float32)]) for x in ss]); L = LEAD.get(n, .25); T[n] = round((L + len(a) / SR + TAIL.get(n, .35)) * FPS) / FPS; b = np.zeros(round(T[n] * SR)); b[int(L * SR):int(L * SR) + len(a)] = a; print(n, round(T[n], 2), [round(len(x) / SR, 2) for x in ss])
    def add(t, x): i = int(t * SR); m = min(len(x), len(b) - i); b[i:i + m] += x[:m]
    if n == 'hook': add(T[n] * .36 + .3, note(523, .9, .09, 5)); add(T[n] * .36 + .38, note(784, .9, .09, 5))
    if n == 'scan': add(T[n] * .36, note(1400, .05, .12, 90)); [add(T[n] * .52 + i * .07, note(f, .6, .06, 7)) for i, f in enumerate((659, 784, 988))]
    if n == 'tap': add(T[n] * .30, note(1400, .05, .16, 90)); add(T[n] * .30 + .04, note(523, 1.4, .1, 3)); add(T[n] * .30 + .1, note(659, 1.3, .08, 3)); add(T[n] * .30 + .16, note(1047, 1.2, .06, 3))
    if n == 'mood': [(add(T[n] * q, note(1400, .05, .14, 90)), add(T[n] * q + .04, note(f, .9, .08, 4)), add(T[n] * q + .1, note(f * 1.5, .8, .05, 4))) for q, f in ((.13, 440), (.42, 523), (.70, 659))]
    aud.append(b)
print('total', sum(T.values()))
if os.environ.get('STILLS'):
    os.makedirs('/tmp/adst', exist_ok=True)
    for n in ORDER: [DRAW[n](T[n] * q, T[n]).resize((432, 768)).save(f'/tmp/adst/{n}_{int(q * 100):02d}.png') for q in (.0, .2, .45, .62, .95)]
    sys.exit()
kokoro_tts.save(D + '/voice.wav', np.concatenate(aud).astype(np.float32)); parts = []
for n in ORDER:
    o = f'{D}/{n}.mp4'; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', o + '.tmp.mp4'], stdin=subprocess.PIPE)
    for i in range(round(T[n] * FPS)): p.stdin.write(DRAW[n](i / FPS, T[n]).tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(o + '.tmp.mp4', o); parts.append(o); print('done', n, flush=True)
open(D + '/all.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts)); out = BASE + '/scan-control-ad.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', D + '/all.txt', '-i', D + '/voice.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', '48000', '-movflags', '+faststart', out + '.tmp.mp4'], check=True); os.replace(out + '.tmp.mp4', out); print('ok', out)
