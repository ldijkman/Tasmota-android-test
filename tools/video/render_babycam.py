import hashlib, json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts   # Kokoro v1.0 (af_heart) on onnxruntime
import babycam_art as A

# Voice + frames + mp4 for "Camera Stream as a baby camera". Voice text: script_babycam.md.
# Drawings: babycam_art.py (baby room, the app's camera screen, phones). Filmed pages: film_babycam.py.
# Lubèrth's real screenshots: /home/claude/film_baby/shot_221.jpg (A40, Sound on; label green + 2.21 like the
# release) and shot_page.png (the baby page on his PC).
# STILLS=1 saves test frames only; REDO=scene,scene re-renders those scenes.
kokoro_tts.OWN['record'] = 'ɹəkˈɔɹd'          # the verb here ("may record audio")
HERE = os.path.dirname(os.path.abspath(__file__))
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
def mono(s, bold=False): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono%s.ttf' % ('-Bold' if bold else ''), s)
AMBER, WHITE, GREY, GREEN, RED, ORANGE = (240, 166, 48), (240, 240, 240), (185, 185, 185), (61, 220, 132), (255, 107, 107), (245, 166, 35)
DIMW = (110, 110, 118)
FPS, SR = 30, 24000
BASE = '/home/claude/film_baby'
SH = BASE + '/shots/'
D = BASE + '/build'
os.makedirs(D, exist_ok=True)
MAN = json.load(open(SH + 'manifest.json'))
IP, TSIP = A.IP, A.TSIP

V = {}
for line in open(HERE + '/script_babycam.md', encoding='utf-8'):
    if re.match(r'\| \d+ \|', line):
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        V[c[1]] = c[3]
ORDER = ['intro', 'need', 'install', 'sound', 'screen', 'scan', 'listen', 'count', 'echo', 'away', 'stream', 'safety', 'privacy', 'tips', 'real', 'outro']
assert all(k in V for k in ORDER), [k for k in ORDER if k not in V]


# ---------------------------------------------------------------- helpers
def fit(d, text, f, w=1000):
    while d.textlength(text, font=f) > w and f.size > 20: f = f.font_variant(size=f.size - 2)
    return f


def centered(d, y, text, f, fill, cx=540, w=1000):
    f = fit(d, text, f, w); tw = d.textlength(text, font=f)
    d.text((cx - tw / 2, y), text, font=f, fill=fill)


def rich(d, y, parts, cx=540):
    """One centred line in several colours: [(text, font, colour), ...]."""
    tw = sum(d.textlength(t, font=f) for t, f, c in parts); x = cx - tw / 2
    for t, f, c in parts: d.text((x, y), t, font=f, fill=c); x += d.textlength(t, font=f)


def header(d, title, sub=None):
    centered(d, 64, title, font('Bold', 80), AMBER)
    if sub: centered(d, 168, sub, font('Medium', 44), GREY)


def blank(): im = Image.new('RGB', (1080, 1920), 'black'); return im, ImageDraw.Draw(im)


def rmask(size, rad):
    m = Image.new('L', size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), rad, fill=255); return m


def paste_c(im, sub, cx, cy):
    x, y = round(cx - sub.width / 2), round(cy - sub.height / 2)
    if sub.mode == 'RGBA': im.paste(sub, (x, y), sub)
    else: im.paste(sub, (x, y))
    return x, y


def ring(im, x, y, r=46, a=1.0):
    """The amber tap ring of our videos."""
    o = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    for k in range(6, 0, -1): d.ellipse((x - r - 4 * k, y - r - 4 * k, x + r + 4 * k, y + r + 4 * k), outline=(255, 179, 0, round(22 * a)), width=4)
    d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 179, 0, round(70 * a)), outline=(255, 179, 0, round(255 * a)), width=8)
    im.paste(Image.alpha_composite(im.convert('RGBA'), o).convert('RGB'))


def hilite(d, box, col=AMBER, w=7, r=16):
    d.rounded_rectangle(box, r, outline=col, width=w)


def fade(img, a):
    if a >= 1: return img
    o = img.copy(); o.putalpha(img.getchannel('A').point(lambda v: round(v * max(0, a))))
    return o


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def checkrow(d, y, kind, t, sub, x0=110):
    cx, cy = x0 + 40, y + 34
    col = {'ok': GREEN, 'no': RED, 'warn': AMBER}[kind]
    d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=col)
    if kind == 'ok': d.line((cx - 18, cy + 2, cx - 4, cy + 16, cx + 20, cy - 14), fill='black', width=9, joint='curve')
    elif kind == 'no': d.line((cx - 15, cy - 15, cx + 15, cy + 15), fill='black', width=9); d.line((cx - 15, cy + 15, cx + 15, cy - 15), fill='black', width=9)
    else: d.rectangle((cx - 5, cy - 22, cx + 5, cy + 6), fill='black'); d.ellipse((cx - 6, cy + 12, cx + 6, cy + 24), fill='black')
    f = fit(d, t, font('SemiBold', 54), 1080 - x0 - 140 - 40); d.text((x0 + 110, y), t, font=f, fill=WHITE)
    if sub:
        for i, s in enumerate(sub if isinstance(sub, (list, tuple)) else [sub]):
            fs = fit(d, s, font('Medium', 42), 1080 - x0 - 140 - 40); d.text((x0 + 110, y + 76 + i * 56), s, font=fs, fill=GREY)


# ---------------------------------------------------------------- devices
SCREEN_K = 0.5                      # camscreen at 1170 x 540
def cam(**o): o.setdefault('k', SCREEN_K); return A.camscreen(**o)


def old_phone(W=1000, **o):
    return A.land_phone(cam(**o), W)


def scr_pt(W, x, y, k=SCREEN_K):
    """Screen point (px at k = 1) -> point inside land_phone(W)."""
    sw, sh = round(2340 * k), round(1080 * k)
    bx, by, s = A.land_screen_box(W, sw, sh)
    return bx + x * k * s, by + y * k * s


def page_screen(shot, url=f'{IP}:8080', crop_h=1250):
    """The other phone's screen: Chrome address bar + the filmed page (top part)."""
    p = Image.open(SH + shot).convert('RGB'); p = p.resize((1080, round(p.height * 1080 / p.width)), Image.LANCZOS).crop((0, 0, 1080, crop_h))
    bar = A.chrome_bar(1080, url)
    im = Image.new('RGB', (1080, bar.height + p.height), (11, 18, 32)); im.paste(bar, (0, 0)); im.paste(p, (0, bar.height))
    return im, bar.height


# ---------------------------------------------------------------- voice: Kokoro af_heart, speed 0.9, cached per sentence
LEAD, TAIL, GAP = 0.35, 0.7, 0.2
os.makedirs(D + '/tts', exist_ok=True)
def say(sent):
    f = D + '/tts/' + hashlib.sha1(('0.9|' + sent).encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f, kokoro_tts.speak(sent, speed=0.9).astype(np.float32))
    return np.load(f)
audio, durs, sdur, starts = [], {}, {}, {}
for name in ORDER:
    lead = 0.25 if name == 'intro' else LEAD
    ss = [say(x) for x in re.split(r'(?<=[.!?])\s+', V[name].strip())]
    sdur[name] = [len(x) / SR for x in ss]
    st, t = [], lead
    for x in ss: st.append(t); t += len(x) / SR + GAP
    starts[name] = st
    a = np.concatenate([np.concatenate([x, np.zeros(int(SR * GAP), np.float32)]) for x in ss])[:-int(SR * GAP)]
    dur = round((lead + len(a) / SR + TAIL) * FPS) / FPS
    if name == 'outro': dur = round((dur + 2.0) * FPS) / FPS
    buf = np.zeros(int(round(dur * SR)), dtype=np.float32); s0 = int(lead * SR); buf[s0:s0 + len(a)] = a
    audio.append(buf); durs[name] = dur
    print(name, round(dur, 1), len(ss), flush=True)
if not os.environ.get('STILLS'): kokoro_tts.save(f'{D}/voice.wav', np.concatenate(audio))
print('total', round(sum(durs.values()), 1), flush=True)


def at(name, i, frac=0.0):
    return starts[name][i] + frac * sdur[name][i]


# ================================================================= scenes (each a frame generator: yields PIL RGB 1080x1920)
def still(img, n):
    for _ in range(n): yield img


def timeline(name, items):
    """items = [(image, start seconds)], each image shown until the next one starts."""
    dur = durs[name]; items = sorted(items, key=lambda x: x[1])
    n_total = round(dur * FPS); fr = 0
    for j, (img, t0) in enumerate(items):
        t1 = items[j + 1][1] if j + 1 < len(items) else dur
        n = min(n_total, round(t1 * FPS)) - fr
        yield from still(img, n); fr += n


# ---- 1 intro (animated: the baby breathes, z z z; the other phone listens)
def s_intro(dur, st, sd):
    base, d = blank()
    centered(d, 80, "Baby camera", font('Bold', 124), AMBER)
    centered(d, 236, "with an old phone", font('Bold', 66), WHITE)
    for j, (t_, f_, c_) in enumerate((("picture", font('Bold', 74), GREEN), ("+ sound", font('Bold', 74), GREEN))):
        centered(d, 1010 + j * 92, t_, f_, c_, cx=300, w=500)
    for j, t_ in enumerate(("free", "no cloud", "no account", "no ads")):
        centered(d, 1250 + j * 66, t_, font('SemiBold', 48), WHITE if j == 0 else GREY, cx=300, w=500)
    centered(d, 1700, "Camera Stream", font('Bold', 74), AMBER)
    centered(d, 1795, "by Lubèrth Dijkman", font('SemiBold', 48), WHITE)
    sc, bh = page_screen('pg_quiet.jpg', f'{IP}:8080', 1180)
    pp = A.port_phone(sc, 430)
    base.paste(pp, (760 - pp.width // 2, 980), pp)
    d = ImageDraw.Draw(base)
    for r in (34, 60, 86):                                                         # Wi-Fi waves between the phones
        d.arc((760 - r, 930 - r, 760 + r, 930 + r), 60, 120, fill=AMBER, width=8)
    for i in range(round(dur * FPS)):
        t = i / FPS; im = base.copy()
        lv = 18 + 10 * math.sin(t * 2.3) + 6 * math.sin(t * 5.1)
        paste_c(im, old_phone(1000, t=t, lvl=lv, ts=True), 540, 600)
        yield im


# ---- 2 what you need (rows appear with the voice)
def icon_phone(d, cx, cy, s=1.0, col=AMBER):
    w, h = 64 * s, 110 * s
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 12 * s, outline=col, width=round(7 * s))
    d.ellipse((cx - 6 * s, cy - h / 2 + 10 * s, cx + 6 * s, cy - h / 2 + 22 * s), fill=col)


def icon_plug(d, cx, cy, col=AMBER):
    d.rounded_rectangle((cx - 34, cy - 30, cx + 34, cy + 34), 12, outline=col, width=7)
    d.rectangle((cx - 20, cy - 56, cx - 10, cy - 30), fill=col); d.rectangle((cx + 10, cy - 56, cx + 20, cy - 30), fill=col)
    d.line((cx, cy + 34, cx, cy + 60), fill=col, width=7)


def icon_wifi(d, cx, cy, col=AMBER):
    for r in (22, 46, 70): d.arc((cx - r, cy + 30 - r, cx + r, cy + 30 + r), 225, 315, fill=col, width=9)
    d.ellipse((cx - 8, cy + 22, cx + 8, cy + 38), fill=col)


def icon_screens(d, cx, cy, col=AMBER):
    icon_phone(d, cx - 58, cy + 10, 0.62, col)
    d.rounded_rectangle((cx - 30, cy - 30, cx + 34, cy + 46), 10, outline=col, width=6)            # tablet
    d.rounded_rectangle((cx - 2, cy - 58, cx + 70, cy - 4), 6, outline=col, width=6)              # pc screen
    d.line((cx + 34, cy - 4, cx + 34, cy + 10), fill=col, width=6)


NEED = [(icon_phone, "An old Android phone", "with a camera and a microphone"), (icon_plug, "Its charger", "it stays plugged in"),
        (icon_wifi, "Your home Wi-Fi", None), (icon_screens, "A second phone, tablet or PC", "to watch and listen")]
def need_img(k):
    im, d = blank(); header(d, "What you need")
    for i, (ic, t, s) in enumerate(NEED[:k]):
        y = 400 + i * 340
        d.rounded_rectangle((70, y - 20, 1010, y + 230), 30, fill=(22, 28, 38))
        ic(d, 170, y + 105) if ic is not icon_phone else icon_phone(d, 170, y + 105, 1.15)
        f = fit(d, t, font('SemiBold', 58), 720); d.text((270, y + (40 if s else 75)), t, font=f, fill=WHITE)
        if s: d.text((270, y + 122), s, font=font('Medium', 44), fill=GREY)
    return im
def s_need(dur, st, sd):
    return timeline('need', [(need_img(k), 0 if k == 0 else st[k]) for k in range(5)])


# ---- 3 install
def install_imgs():
    sc, bh = page_screen('dl_top.jpg', 'ldijkman.github.io/camerastream', 1520)
    W = 800; ph = A.port_phone(sc, W)
    s = (W - 2 * round(W * 0.045)) / 1080; ox, oy = round(W * 0.045), round(W * 0.09)
    out = []
    for k in range(3):
        im, d = blank(); header(d, "Install it", "on the old phone")
        x, y = paste_c(im, ph, 540, 260 + ph.height / 2)
        if k == 1:
            bx, by = MAN['dl_tap']; ring(im, x + ox + bx * s, y + oy + (by + bh) * s, 52)
        if k == 2:
            o = Image.new('RGBA', im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(o)
            sx0, sy0, sx1, sy1 = x + ox, y + oy, x + W - ox, y + oy + sc.height * s
            od.rectangle((sx0, sy0, sx1, sy1), fill=(0, 0, 0, 150))
            bx0, by0, bx1, by1 = sx0 + 40, sy0 + 440, sx1 - 40, sy0 + 840
            od.rounded_rectangle((bx0, by0, bx1, by1), 28, fill=(40, 42, 46))
            od.rounded_rectangle((bx0 + 40, by0 + 44, bx0 + 120, by0 + 124), 18, fill=(11, 18, 32), outline=GREEN, width=4)
            od.ellipse((bx0 + 62, by0 + 66, bx0 + 98, by0 + 102), outline=GREEN, width=6)
            od.text((bx0 + 145, by0 + 58), "Camera Stream", font=font('SemiBold', 40), fill=WHITE)
            od.text((bx0 + 40, by0 + 160), "Do you want to install", font=font('Regular', 36), fill=(220, 220, 220))
            od.text((bx0 + 40, by0 + 206), "this app?", font=font('Regular', 36), fill=(220, 220, 220))
            od.text((bx1 - 360, by0 + 310), "Cancel", font=font('SemiBold', 38), fill=(130, 180, 255))
            od.text((bx1 - 170, by0 + 310), "Install", font=font('SemiBold', 38), fill=(130, 180, 255))
            im.paste(Image.alpha_composite(im.convert('RGBA'), o).convert('RGB'))
            ring(im, bx1 - 110, by0 + 333, 74)
            d = ImageDraw.Draw(im)
            centered(d, 1700, "Allow installs from your browser", font('SemiBold', 50), WHITE)
            centered(d, 1775, "when Android asks (only once)", font('Medium', 42), GREY)
        out.append(im)
    im, d = blank(); header(d, "Tiny")
    centered(d, 520, "81 KB", font('Bold', 230), AMBER); centered(d, 800, "the whole app, with sound", font('SemiBold', 56), WHITE)
    centered(d, 1080, "Android 2.3 and newer", font('SemiBold', 60), GREEN); centered(d, 1170, "phones from 2010 up to today", font('Medium', 46), GREY)
    centered(d, 1420, "Updates: Settings › About ›", font('Medium', 44), GREY); centered(d, 1485, "Check for updates", font('SemiBold', 48), GREEN)
    out.append(im)
    return out
def s_install(dur, st, sd):
    im = install_imgs()
    return timeline('install', [(im[0], 0), (im[1], st[1]), (im[2], st[2]), (im[3], st[3])])


# ---- 4 switch on Sound (animated): the phone on top, a magnified part under it
def zoom_panel(img, box, w=960):
    c = img.crop(box); s = w / c.width; c = c.resize((w, round(c.height * s)), Image.LANCZOS)
    p = Image.new('RGB', (w + 16, c.height + 16), (70, 70, 78)); p.paste(c, (8, 8))
    return p, s


def s_sound(dur, st, sd):
    W = 1040
    base, d = blank(); header(d, "Switch on Sound", "on the old phone")
    tap1 = st[1] + 1.4                 # tap Sound
    t_perm = st[2] + 0.2               # the question
    tap2 = st[3] + 0.25                # tap Allow
    t_on = tap2 + 0.45
    sx, sy = scr_pt(W, 425, 1000, 1.0); ax, ay = scr_pt(W, *A.ALLOW, 1.0)
    SB = (150, 925, 700, 1080); DB = (640, 290, 1700, 790)
    for i in range(round(dur * FPS)):
        t = i / FPS; im = base.copy()
        on = t >= t_on
        lv = 0
        if on:
            u = t - t_on
            lv = 26 + 9 * math.sin(u * 3.1) + 6 * math.sin(u * 7.3)
            if t > st[4] + 1.2: lv += 30 * ease((t - st[4] - 1.2) / 0.5) * (1 - ease((t - st[4] - 2.6) / 0.5))
            if t > st[4] + 3.0: lv += 60 * ease((t - st[4] - 3.0) / 0.4) * (1 - ease((t - st[4] - 4.4) / 0.5))
        perm = 0.0
        if t_perm <= t < t_on: perm = ease((t - t_perm) / 0.3) * (1 - ease((t - tap2 - 0.15) / 0.3))
        press = 0 if tap1 <= t < tap1 + 0.5 else None
        full = A.camscreen(t=t, sound=on, lvl=lv, ts=True, perm=perm, press=press, k=1.0)
        x, y = paste_c(im, A.land_phone(full, W), 540, 560)
        if tap1 - 0.6 <= t < tap1 + 0.5: ring(im, x + sx, y + sy, 40, ease((t - tap1 + 0.6) / 0.3))
        if tap2 - 0.5 <= t < tap2 + 0.35: ring(im, x + ax, y + ay, 34, ease((t - tap2 + 0.5) / 0.3))
        dd = ImageDraw.Draw(im)
        if t < st[1]: cap = [("Open Camera Stream", font('SemiBold', 60), WHITE)]
        elif t < t_perm: cap = [("Tap ", font('SemiBold', 60), WHITE), ("Sound", font('Bold', 60), AMBER), (" in the bar", font('SemiBold', 60), WHITE)]
        elif t < t_on: cap = [("Allow the microphone", font('SemiBold', 60), WHITE)]
        else: cap = [("Sound is on", font('SemiBold', 60), GREEN)]
        rich(dd, 880, cap)
        if t_perm <= t < t_on and perm > 0.6:
            zp, zs = zoom_panel(full, DB); px, py = paste_c(im, zp, 540, 1300)
            centered(ImageDraw.Draw(im), 1600, "Android asks only once", font('Medium', 46), GREY)
            if tap2 - 0.5 <= t < tap2 + 0.35: ring(im, px + 8 + (A.ALLOW[0] - DB[0]) * zs, py + 8 + (A.ALLOW[1] - DB[1]) * zs, 70, ease((t - tap2 + 0.5) / 0.3))
        elif t >= st[1] - 0.3:
            zp, zs = zoom_panel(full, SB); px, py = paste_c(im, zp, 540, 1250)
            if tap1 - 0.6 <= t < tap1 + 0.5: ring(im, px + 8 + (425 - SB[0]) * zs, py + 8 + (990 - SB[1]) * zs, 80, ease((t - tap1 + 0.6) / 0.3))
            dd = ImageDraw.Draw(im)
            if not on and t < t_perm: centered(dd, 1460, "Sound OFF = grey", font('Medium', 46), GREY)
            if on and t >= st[4]:
                rich(dd, 1530, [("green ", font('SemiBold', 50), GREEN), ("quiet  ·  ", font('Medium', 50), GREY), ("orange ", font('SemiBold', 50), ORANGE),
                                ("sound  ·  ", font('Medium', 50), GREY), ("red ", font('SemiBold', 50), RED), ("loud", font('Medium', 50), GREY)])
                centered(dd, 1625, "how loud it is in the room", font('Medium', 46), GREY)
        yield im


# ---- 5 the camera screen, explained
def screen_imgs():
    W = 1000; ph = old_phone(W, t=1.5, sound=True, lvl=22, ts=True)
    out = []
    QB = [('Baby', ORANGE, f'http://{IP}:8080/', "home Wi-Fi", "picture + sound"),
          ('Stream', WHITE, f'http://{IP}:8080/stream', "picture only", "no sound"),
          ('Baby away', GREEN, f'http://{TSIP}:8080/', "away from home", "with Tailscale")]
    for k in range(6):
        im, d = blank(); header(d, "Sound is on", "the camera screen")
        x, y = paste_c(im, ph, 540, 560)
        d = ImageDraw.Draw(im)
        if k in (0, 1):
            x0, y0 = scr_pt(W, 114, 30); x1, y1 = scr_pt(W, 1600, 83)
            hilite(d, (x + x0 - 6, y + y0 - 6, x + x1 + 6, y + y1 + 6), ORANGE, 6, 8)
            d.rounded_rectangle((60, 940, 1020, 1300), 26, fill=(14, 14, 16), outline=(70, 70, 76), width=3)
            d.text((100, 990), "Baby:", font=mono(56, True), fill=ORANGE)
            d.text((100, 1075), f"http://{IP}:8080/", font=mono(56, True), fill=ORANGE)
            d.text((100, 1160), "picture + sound", font=mono(56, True), fill=ORANGE)
            if k == 1:
                centered(d, 1400, "= the baby page", font('Bold', 70), WHITE)
                centered(d, 1500, "live picture  +  live sound", font('SemiBold', 54), GREEN)
                centered(d, 1590, "in any browser", font('Medium', 46), GREY)
        else:
            x0, y0 = scr_pt(W, 866, 634); x1, y1 = scr_pt(W, 1556, 888)
            hilite(d, (x + x0 - 8, y + y0 - 8, x + x1 + 8, y + y1 + 8), AMBER, 6, 10)
            bw = 300
            for j, (lab, col, url, a1, a2) in enumerate(QB):
                cx = 540 + (j - 1) * 340; on = k >= 3 + j; cur = k == 3 + j
                bx = cx - bw // 2
                d.rectangle((bx, 940, bx + bw, 1000), fill=(30, 30, 34)); centered(d, 948, lab, font('Bold', 44), col, cx=cx, w=bw - 10)
                q = A.qr_img(url, bw - 24, border=2); im.paste((255, 255, 255), (bx, 1000, bx + bw, 1000 + bw)); im.paste(q, (bx + 12, 1012))
                d = ImageDraw.Draw(im)
                if on:
                    centered(d, 1340, a1, font('SemiBold', 44), col, cx=cx, w=296); centered(d, 1400, a2, font('Medium', 40), GREY, cx=cx, w=296)
                if cur:
                    hilite(d, (bx - 14, 926, bx + bw + 14, 1460), col, 7, 18)
                    centered(d, 1560, url, mono(46, True), col, w=1000)
                elif k >= 3 and not on:
                    o = Image.new('RGBA', (bw + 2, bw + 62), (0, 0, 0, 150)); im.paste(Image.alpha_composite(im.crop((bx, 940, bx + bw + 2, 1002 + bw)).convert('RGBA'), o).convert('RGB'), (bx, 940)); d = ImageDraw.Draw(im)
            if k == 2: centered(d, 1400, "three QR codes", font('Bold', 64), WHITE)
        out.append(im)
    return out
def s_screen(dur, st, sd):
    im = screen_imgs()
    return timeline('screen', [(im[k], 0 if k == 0 else st[k]) for k in range(6)])


# ---- 6 scan the Baby code with the other phone (animated)
def s_scan(dur, st, sd):
    W = 980
    base, d = blank(); header(d, "Scan the Baby code", "with the other phone")
    tap = st[0] + 0.6; t_big = tap + 0.35
    t_view = st[1]; t_chip = st[2] + 0.1; tap2 = st[2] + 1.0; t_page = st[3]
    bxy = scr_pt(W, 971, 760)
    big_scr = cam(t=2.0, sound=True, lvl=18, ts=True, big='baby')
    pg, bh = page_screen('pg_phone.jpg' if os.path.exists(SH + 'pg_phone.jpg') else 'pg_listen.jpg', f'{IP}:8080', 1250)
    PW = 600
    # viewfinder content: the old phone's big QR seen through a camera
    qr_crop = big_scr.crop((385, 20, 785, 420)).resize((600, 600), Image.LANCZOS)
    for i in range(round(dur * FPS)):
        t = i / FPS; im = base.copy()
        bigv = 0.0 if t < t_big else ease((t - t_big) / 0.3)
        scr = cam(t=t, sound=True, lvl=18 + 6 * math.sin(t * 3), ts=True)
        if bigv > 0: scr = Image.blend(scr, big_scr, bigv)
        ph = A.land_phone(scr, W); x, y = paste_c(im, ph, 540, 540)
        if tap - 0.6 <= t < tap + 0.35: ring(im, x + bxy[0], y + bxy[1], 40, ease((t - tap + 0.6) / 0.3))
        # the other phone
        rise = ease((t - t_view + 0.5) / 0.7) if t >= t_view - 0.5 else 0
        if rise <= 0:
            dd = ImageDraw.Draw(im)
            centered(dd, 1000, "tap the Baby code:", font('SemiBold', 56), WHITE); centered(dd, 1080, "it gets big", font('SemiBold', 56), AMBER)
            yield im; continue
        if t < t_page:
            vf = Image.new('RGB', pg.size, (8, 8, 10)); vd = ImageDraw.Draw(vf)
            if t >= t_view - 0.4:
                sway = 6 * math.sin(t * 2.2)
                q = qr_crop.rotate(4 * math.sin(t * 1.3), resample=Image.BICUBIC, fillcolor=(18, 18, 20))
                vf.paste(q, (240 + round(sway), 520))
                g = 0.5 + 0.5 * math.sin(t * 6)
                for (cx, cy, sx_, sy_) in ((200, 480, 1, 1), (880, 480, -1, 1), (200, 1160, 1, -1), (880, 1160, -1, -1)):
                    vd.line((cx, cy, cx + 90 * sx_, cy), fill=(255, 214, 0), width=12); vd.line((cx, cy, cx, cy + 90 * sy_), fill=(255, 214, 0), width=12)
                vd.text((330, 1230), "Point at the QR code", font=font('Medium', 46), fill=(230, 230, 230))
            if t >= t_chip:
                a = ease((t - t_chip) / 0.3)
                chip = Image.new('RGBA', (820, 130), (0, 0, 0, 0)); cd = ImageDraw.Draw(chip)
                cd.rounded_rectangle((0, 0, 819, 129), 65, fill=(255, 255, 255, round(245 * a)))
                cd.ellipse((30, 30, 100, 100), outline=(26, 115, 232, round(255 * a)), width=7)
                cd.text((130, 34), f"{IP}:8080", font=font('SemiBold', 50), fill=(26, 26, 26, round(255 * a)))
                vf.paste(chip, (130, pg.height - 230), chip)
        else:
            vf = pg
            if t < t_page + 0.35:
                vf = Image.blend(Image.new('RGB', pg.size, (8, 8, 10)), pg, ease((t - t_page) / 0.35))
        pp = A.port_phone(vf, PW)
        cy = 1960 - 640 * rise
        px, py = paste_c(im, pp, 540, cy + pp.height / 2 - 380)
        if tap2 - 0.5 <= t < tap2 + 0.35:
            s = (PW - 2 * round(PW * 0.045)) / 1080
            ring(im, px + round(PW * 0.045) + 540 * s, py + round(PW * 0.09) + (pg.height - 165) * s, 46, ease((t - tap2 + 0.5) / 0.3))
        dd = ImageDraw.Draw(im)
        if t >= t_page: cap = "the baby page opens"
        elif t >= st[2]: cap = "tap the link"
        else: cap = "point the camera at it"
        dd.rectangle((0, 1800, 1080, 1920), fill='black'); centered(dd, 1815, cap, font('SemiBold', 56), WHITE)
        if bigv > 0 and t < t_page:
            # dashed line: the QR code goes to the other phone's camera
            for j in range(10):
                yy = 840 + j * 38 + (t * 60) % 38
                if yy < py + 40: dd.line((540, yy, 540, yy + 18), fill=AMBER, width=6)
        yield im


# ---- 7 Listen (the filmed baby page in the other phone)
def listen_img(shot, ringpt=None, caption=None, hl=None):
    sc, bh = page_screen(shot, f'{IP}:8080', 1180)
    W = 880; ph = A.port_phone(sc, W)
    im, d = blank(); header(d, "Listen", "on the other phone")
    x, y = paste_c(im, ph, 540, 280 + ph.height / 2)
    s = (W - 2 * round(W * 0.045)) / 1080; ox, oy = round(W * 0.045), round(W * 0.09)
    d = ImageDraw.Draw(im)
    if hl: hilite(d, (x + ox + hl[0] * s, y + oy + (hl[1] + bh) * s, x + ox + hl[2] * s, y + oy + (hl[3] + bh) * s), AMBER, 6, 12)
    if ringpt: ring(im, x + ox + ringpt[0] * s, y + oy + (ringpt[1] + bh) * s, 50)
    d = ImageDraw.Draw(im)
    if caption:
        for j, c in enumerate(caption):
            rich(d, 1640 + j * 84, c) if isinstance(c, list) else centered(d, 1640 + j * 84, c, font('SemiBold', 54), WHITE)
    return im
def s_listen(dur, st, sd):
    f = lambda w, s=54: font(w, s)
    i0 = listen_img('pg_listen.jpg', MAN['pg_listen'], ["Tap Listen"])
    i1 = listen_img('pg_quiet.jpg', None, ["You hear the baby's room"])
    i2 = listen_img('pg_quiet.jpg', None, ["The sound is a moment", "behind the picture"], hl=(30, 1048, 1050, 1142))
    i3 = listen_img('pg_quiet.jpg', None, [[("green", f('Bold'), GREEN), (" = quiet", f('SemiBold'), WHITE)]], hl=(196, 982, 884, 1038))
    i4 = listen_img('pg_some.jpg', None, [[("orange", f('Bold'), ORANGE), (" = some sound", f('SemiBold'), WHITE)]], hl=(196, 982, 884, 1038))
    i5 = listen_img('pg_loud.jpg', None, [[("red", f('Bold'), RED), (" = loud", f('SemiBold'), WHITE)]], hl=(196, 982, 884, 1038))
    i6 = listen_img('pg_stopq.jpg', MAN['pg_stop'], ["Tap Stop listening", "when you are done"])
    i7 = listen_img('pg_after.jpg', None, ["Tap Stop listening", "when you are done"])
    return timeline('listen', [(i0, 0), (i1, st[1]), (i2, st[2]), (i3, st[3]), (i4, at('listen', 3, 0.52)), (i5, at('listen', 3, 0.78)),
                               (i6, st[4]), (i7, st[4] + sd[4] * 0.75)])


# ---- 8 who is there
def count_img():
    im, d = blank(); header(d, "Who is there?", "on the old phone")
    W = 1000; ph = old_phone(W, t=2.0, sound=True, lvl=20, ts=True, watch=1, listen=1); x, y = paste_c(im, ph, 540, 560)
    d = ImageDraw.Draw(im)
    x0, y0 = scr_pt(W, 114, 30 + 24 + 4 * 53); x1, y1 = scr_pt(W, 1050, 30 + 24 + 5 * 53)
    hilite(d, (x + x0 - 6, y + y0 - 4, x + x1 + 6, y + y1 + 6), AMBER, 6, 8)
    d.rounded_rectangle((60, 960, 1020, 1160), 26, fill=(14, 14, 16), outline=(70, 70, 76), width=3)
    centered(d, 1020, "1 watching, 1 listening", mono(62), GREEN, w=900)
    centered(d, 1320, "you always see", font('SemiBold', 58), WHITE)
    centered(d, 1410, "who is watching and listening", font('Medium', 48), GREY)
    return im
def s_count(dur, st, sd): return timeline('count', [(count_img(), 0)])


# ---- 9 echo (animated)
ROOM = A.nursery(640, 480, t=0.5, clock=None)
def sofa_room(w, h):
    im = Image.new('RGB', (w, h), (36, 40, 58)); d = ImageDraw.Draw(im)
    d.rectangle((0, h * 0.78, w, h), fill=(60, 46, 40))
    d.rounded_rectangle((w * 0.12, h * 0.48, w * 0.88, h * 0.80), 30, fill=(150, 90, 70))
    d.rounded_rectangle((w * 0.08, h * 0.56, w * 0.22, h * 0.84), 22, fill=(130, 78, 60)); d.rounded_rectangle((w * 0.78, h * 0.56, w * 0.92, h * 0.84), 22, fill=(130, 78, 60))
    d.rectangle((w * 0.6, h * 0.12, w * 0.85, h * 0.36), fill=(80, 90, 110), outline=(200, 190, 170), width=6)
    return im
LIVING = sofa_room(640, 480)


def mini_phone(w, h, col=(20, 20, 24), scr=(40, 120, 90)):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), w // 6, fill=col, outline=(150, 150, 160), width=3)
    d.rounded_rectangle((6, 10, w - 7, h - 11), w // 9, fill=scr)
    return im


def arrow(d, pts, col, w=8):
    d.line(pts, fill=col, width=w, joint='curve')
    (x0, y0), (x1, y1) = pts[-2], pts[-1]; a = math.atan2(y1 - y0, x1 - x0)
    d.polygon(((x1, y1), (x1 - 30 * math.cos(a - 0.45), y1 - 30 * math.sin(a - 0.45)), (x1 - 30 * math.cos(a + 0.45), y1 - 30 * math.sin(a + 0.45))), fill=col)


def s_echo(dur, st, sd):
    base, d = blank(); header(d, "Not in the same room", "or you hear an echo")
    top = ROOM.resize((960, 720), Image.LANCZOS)
    t_sep = st[3]
    OP = (790, 470); VP = (850, 820)                                                 # old phone on the wall shelf, other phone by the dresser
    for i in range(round(dur * FPS)):
        t = i / FPS; im = base.copy(); d = ImageDraw.Draw(im)
        if t < t_sep:
            im.paste(top, (60, 280)); d = ImageDraw.Draw(im)
            d.rectangle((OP[0] - 10, OP[1] + 84, OP[0] + 170, OP[1] + 98), fill=(150, 120, 90))
            op = mini_phone(160, 90, scr=(60, 80, 110)); im.paste(op, OP, op)
            vp = mini_phone(92, 164, scr=(30, 160, 110)); im.paste(vp, VP, vp)
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((OP[0] - 4, OP[1] - 52, OP[0] + 164, OP[1] - 8), 12, fill=(0, 0, 0)); centered(d, OP[1] - 50, "old phone", font('SemiBold', 30), WHITE, cx=OP[0] + 80, w=160)
            d.rounded_rectangle((VP[0] - 60, VP[1] + 172, VP[0] + 152, VP[1] + 214), 12, fill=(0, 0, 0)); centered(d, VP[1] + 174, "other phone", font('SemiBold', 30), WHITE, cx=VP[0] + 46, w=200)
            if t >= st[1]:
                u = (t - st[1]) * 3
                for kk in range(3):                                                  # sound from the other phone's speaker
                    r = 26 + kk * 26 + (u % 1.0) * 26
                    d.arc((VP[0] + 46 - r, VP[1] - r, VP[0] + 46 + r, VP[1] + r), 220, 320, fill=RED if t >= st[2] else AMBER, width=7)
                arrow(d, [(VP[0] + 20, VP[1] - 70), (VP[0] - 30, VP[1] - 170), (OP[0] + 40, OP[1] + 120)], RED if t >= st[2] else AMBER)
            if t >= st[2]:
                arrow(d, [(OP[0] + 150, OP[1] + 120), (OP[0] + 200, OP[1] + 230), (VP[0] + 120, VP[1] - 40)], RED)
                u = ease((t - st[2]) / 2.0)
                pts = [(120 + j * 12, 1160 + (60 * u + 10) * math.sin(j * 1.9 + t * 30) * (0.6 + 0.4 * math.sin(j * 0.31))) for j in range(71)]
                d.line(pts, fill=RED, width=8, joint='curve')
                centered(d, 1300, "squeal!", font('Bold', 96), RED)
                centered(d, 1450, "the microphone hears", font('SemiBold', 50), WHITE); centered(d, 1520, "the other phone's speaker", font('SemiBold', 50), WHITE)
            elif t >= st[1]:
                centered(d, 1100, "the microphone hears", font('SemiBold', 56), WHITE)
                centered(d, 1180, "the other phone's speaker", font('SemiBold', 56), WHITE)
            else:
                centered(d, 1100, "baby's room", font('SemiBold', 56), GREY)
        else:
            a = ease((t - t_sep) / 0.5)
            l = ROOM.resize((480, 360), Image.LANCZOS); r = LIVING.resize((480, 360), Image.LANCZOS)
            im.paste(l, (50, 380)); im.paste(r, (550, 380))
            d.rectangle((530, 360, 550, 760), fill=(200, 200, 205))
            op = mini_phone(110, 62, scr=(60, 80, 110)); im.paste(op, (395, 450), op)
            vp = mini_phone(80, 140, scr=(30, 160, 110)); im.paste(vp, (750, 560), vp)
            d = ImageDraw.Draw(im)
            centered(d, 790, "baby's room", font('SemiBold', 46), GREY, cx=290, w=460); centered(d, 790, "another room", font('SemiBold', 46), GREY, cx=790, w=460)
            pts = [(120 + j * 12, 1060 + 14 * math.sin(j * 0.5 + t * 3)) for j in range(71)]
            d.line(pts, fill=GREEN, width=8, joint='curve')
            centered(d, 1180, "all calm", font('Bold', 96), GREEN)
            centered(d, 1340, "take the other phone", font('SemiBold', 50), WHITE); centered(d, 1410, "to another room", font('SemiBold', 50), WHITE)
            if a < 1: im = Image.alpha_composite(im.convert('RGBA'), Image.new('RGBA', (1080, 1920), (0, 0, 0, round(255 * (1 - a))))).convert('RGB')
        yield im


# ---- 10 away from home (animated)
def house(d, cx, cy, s=1.0):
    d.polygon(((cx - 170 * s, cy - 20 * s), (cx, cy - 170 * s), (cx + 170 * s, cy - 20 * s)), fill=(70, 80, 100))
    d.rectangle((cx - 140 * s, cy - 20 * s, cx + 140 * s, cy + 170 * s), fill=(44, 52, 68))
    d.rectangle((cx - 40 * s, cy + 70 * s, cx + 40 * s, cy + 170 * s), fill=(90, 70, 55))


def lock(d, cx, cy, col=AMBER):
    d.arc((cx - 24, cy - 52, cx + 24, cy - 4), 180, 360, fill=col, width=9)
    d.rounded_rectangle((cx - 36, cy - 26, cx + 36, cy + 36), 10, fill=col)
    d.ellipse((cx - 7, cy - 4, cx + 7, cy + 10), fill='black')


_fs, _ = page_screen('pg_quiet.jpg', f'{TSIP}:8080', 1180)
FAR = A.port_phone(_fs, 150)


def s_away(dur, st, sd):
    W = 1000
    base, d = blank(); header(d, "Away from home", "with Tailscale")
    tap = st[2] + 1.6; t_on = tap + 0.35
    tsx, tsy = scr_pt(W, 818.5, 1000)
    for i in range(round(dur * FPS)):
        t = i / FPS; im = base.copy()
        on = t >= t_on
        press = 1 if tap <= t < tap + 0.4 else None
        ph = old_phone(W, t=t, sound=True, lvl=16 + 6 * math.sin(t * 3), ts=on, press=press)
        x, y = paste_c(im, ph, 540, 520)
        if tap - 0.6 <= t < tap + 0.35: ring(im, x + tsx, y + tsy, 44, ease((t - tap + 0.6) / 0.3))
        d = ImageDraw.Draw(im)
        if t >= st[3] and t < st[4]:
            x0, y0 = scr_pt(W, 1346, 634); x1, y1 = scr_pt(W, 1556, 888)
            hilite(d, (x + x0 - 8, y + y0 - 8, x + x1 + 8, y + y1 + 8), GREEN, 7, 10)
        # under the phone: a magnified part, or a note
        if st[2] <= t < st[3]:
            full = A.camscreen(t=t, sound=True, lvl=20, ts=on, press=press, k=1.0)
            zp, zs = zoom_panel(full, (610, 925, 1030, 1080), 620); zx, zy = paste_c(im, zp, 540, 950)
            if tap - 0.6 <= t < tap + 0.35: ring(im, zx + 8 + (818.5 - 610) * zs, zy + 8 + 65 * zs, 56, ease((t - tap + 0.6) / 0.3))
        elif st[3] <= t < st[4]:
            full = A.camscreen(t=t, sound=True, lvl=20, ts=True, k=1.0)
            zp, zs = zoom_panel(full, (840, 625, 1580, 895), 620); zx, zy = paste_c(im, zp, 540, 960)
            ImageDraw.Draw(im).rounded_rectangle((zx + 8 + (1346 - 840) * zs - 6, zy + 8 + (634 - 625) * zs - 6, zx + 8 + (1556 - 840) * zs + 6, zy + 8 + (888 - 625) * zs + 6), 8, outline=GREEN, width=6)
        d = ImageDraw.Draw(im)
        if t < st[1]: centered(d, 900, "the baby page only works at home", font('SemiBold', 48), RED)
        # the map: home on the left, the other phone far away on the right
        house(d, 230, 1260, 0.9)
        op = mini_phone(120, 68, scr=(60, 80, 110)); im.paste(op, (170, 1320), op)
        im.paste(FAR, (855 - FAR.width // 2, 1150), FAR)
        d = ImageDraw.Draw(im)
        centered(d, 1460, "home", font('SemiBold', 44), GREY, cx=230, w=360); centered(d, 1460, "anywhere", font('SemiBold', 44), GREY, cx=855, w=360)
        if t >= st[1]:
            for cx_ in (230, 855):
                d.rounded_rectangle((cx_ - 120, 1530, cx_ + 120, 1590), 30, fill=(28, 36, 48), outline=(120, 140, 170), width=3)
                centered(d, 1540, "Tailscale", font('SemiBold', 36), WHITE, cx=cx_, w=220)
        if t < st[1]:
            d.line((420, 1260, 680, 1260), fill=(90, 90, 96), width=8)
            d.line((520, 1210, 580, 1310), fill=RED, width=12); d.line((520, 1310, 580, 1210), fill=RED, width=12)
        elif on and t >= st[4]:
            off = (t * 120) % 60
            for xx in range(0, 300, 60):
                x0_ = 400 + xx + off
                if x0_ + 30 < 720: d.line((x0_, 1260, x0_ + 30, 1260), fill=GREEN, width=12)
            lock(d, 560, 1200, GREEN)
            centered(d, 1660, "picture + sound, encrypted", font('SemiBold', 50), GREEN)
            centered(d, 1740, "through your own private network", font('Medium', 44), GREY)
        else:
            d.line((420, 1260, 680, 1260), fill=(70, 70, 76), width=8)
        if st[2] <= t < st[3]:
            centered(d, 1660, "tap Tailscale: ON", font('SemiBold', 54), GREEN if on else WHITE)
        if st[3] <= t < st[4]:
            centered(d, 1660, "the Baby away code appears", font('SemiBold', 54), GREEN)
        if t < st[2]:
            centered(d, 1660, "free app, on both phones", font('SemiBold', 50), WHITE)
            centered(d, 1740, "same account · Android 8 or newer", font('Medium', 44), GREY)
        yield im


# ---- 11 the Stream code: picture only (our app, VLC)
def framed(shot, title, sub):
    im, d = blank()
    centered(d, 58, title, font('Bold', 60), AMBER); centered(d, 150, sub, font('Medium', 40), GREY)
    im.paste(Image.open(SH + shot).convert('RGB').resize((1080, 1680)), (0, 240))
    d.rectangle([0, 236, 1080, 241], fill=AMBER)
    return im


def stream_imgs():
    im0, d = blank(); header(d, "The Stream code", "picture only, no sound")
    bw = 520; bx = 540 - bw // 2
    d.rectangle((bx, 360, bx + bw, 440), fill=(30, 30, 34)); centered(d, 372, "Stream", font('Bold', 56), WHITE)
    im0.paste((255, 255, 255), (bx, 440, bx + bw, 440 + bw)); im0.paste(A.qr_img(f'http://{IP}:8080/stream', bw - 40, 2), (bx + 20, 460))
    d = ImageDraw.Draw(im0)
    centered(d, 1040, f"http://{IP}:8080/stream", mono(48, True), GREEN)
    centered(d, 1200, "for our app, VLC,", font('SemiBold', 54), WHITE); centered(d, 1280, "Home Assistant and more", font('SemiBold', 54), WHITE)
    i1 = framed('app_card.jpg', "In our free app", "Shelly & Tasmota Scan & Control")
    i2 = framed('app_tile.jpg', "A card and a tile", "next to your lamps and switches")
    im3, d = blank(); header(d, "In VLC", "Media › Open Network Stream")
    for j, (u, w) in enumerate(((f"http://{IP}:8080/stream", "the picture"), (f"http://{IP}:8080/audio.wav", "the sound"))):
        y = 520 + j * 420
        d.rounded_rectangle((60, y, 1020, y + 300), 26, fill=(22, 28, 38))
        centered(d, y + 50, u, mono(46, True), GREEN, w=900); centered(d, y + 160, w, font('SemiBold', 60), WHITE)
    centered(d, 1460, "(open both for picture + sound)", font('Medium', 42), GREY)
    return [im0, i1, i2, im3]
def s_stream(dur, st, sd):
    im = stream_imgs()
    return timeline('stream', [(im[0], 0), (im[1], st[1]), (im[2], st[2]), (im[3], st[3])])


# ---- 12 safety
def crib_diagram(d, y):
    # crib, a 1 metre arrow, the phone on a shelf
    x0 = 150
    d.rounded_rectangle((x0, y + 60, x0 + 300, y + 230), 12, outline=(230, 220, 200), width=7)
    for j in range(9): d.line((x0 + 30 + j * 30, y + 70, x0 + 30 + j * 30, y + 222), fill=(230, 220, 200), width=5)
    d.line((x0 - 10, y + 230, x0 - 10, y + 270), fill=(230, 220, 200), width=7); d.line((x0 + 310, y + 230, x0 + 310, y + 270), fill=(230, 220, 200), width=7)
    d.rectangle((800, y + 20, 960, y + 34), fill=(150, 120, 90))                     # shelf
    d.rounded_rectangle((830, y - 50, 930, y + 20), 10, fill=(28, 28, 32), outline=(160, 160, 170), width=3)
    d.line((880, y + 34, 880, y + 120), fill=(160, 160, 170), width=4)               # cable along the wall, away from the crib
    d.line((480, y + 150, 790, y + 150), fill=AMBER, width=8)
    d.polygon(((470, y + 150), (500, y + 134), (500, y + 166)), fill=AMBER); d.polygon(((800, y + 150), (770, y + 134), (770, y + 166)), fill=AMBER)
    centered(d, y + 170, "at least 1 m", font('Bold', 46), AMBER, cx=635, w=320)


def safety_img(k):
    im, d = blank(); header(d, "Safety first")
    if k >= 1:
        crib_diagram(d, 340)
        checkrow(d, 700, 'ok', "Phone and cable: 1 metre away", "from the crib, out of reach")
    if k >= 2: checkrow(d, 930, 'ok', "On the charger, out of the sun", "check the old battery now and then")
    if k >= 3: checkrow(d, 1160, 'warn', "Not a medical baby monitor", "no alarm if the Wi-Fi drops" if k >= 4 else None)
    if k >= 5:
        d.rounded_rectangle((90, 1440, 990, 1600), 30, fill=(40, 30, 16), outline=AMBER, width=4)
        centered(d, 1482, "Keep checking on your baby", font('Bold', 58), AMBER)
    return im
def s_safety(dur, st, sd):
    return timeline('safety', [(safety_img(0), 0), (safety_img(1), st[1]), (safety_img(2), st[2]), (safety_img(3), st[3]),
                               (safety_img(4), st[4]), (safety_img(5), st[5])])


# ---- 13 who can watch and listen
def cloud(d, cx, cy):
    for x, y, r in ((-70, 10, 55), (-10, -25, 70), (60, 5, 58), (0, 30, 60)):
        d.ellipse((cx + x - r, cy + y - r, cx + x + r, cy + y + r), fill=(70, 78, 92))
    centered(d, cy - 12, 'cloud', font('SemiBold', 40), WHITE, cx=cx, w=260)
    d.line((cx - 120, cy - 90, cx + 120, cy + 90), fill=RED, width=16); d.line((cx - 120, cy + 90, cx + 120, cy - 90), fill=RED, width=16)


def privacy_img(k):
    im, d = blank(); header(d, "Who can watch and listen?")
    if k >= 1:
        checkrow(d, 330, 'ok', "Your home Wi-Fi", "phones, tablets, PCs")
        checkrow(d, 540, 'ok', "Your Tailscale devices", "away, encrypted")
    if k >= 2:
        d.rounded_rectangle((90, 790, 990, 950), 26, fill=(22, 28, 38))
        centered(d, 815, "No password in the app", font('SemiBold', 52), WHITE); centered(d, 885, "so:", font('Medium', 40), GREY)
    if k >= 3:
        checkrow(d, 1000, 'ok', "Keep your Wi-Fi password private", None)
        checkrow(d, 1180, 'no', "Never open the port on your router", "8080 stays inside your home")
    if k >= 4:
        cloud(d, 540, 1560)
        centered(d, 1700, "nothing goes to a cloud", font('SemiBold', 52), GREEN)
    return im
def s_privacy(dur, st, sd):
    return timeline('privacy', [(privacy_img(0), 0), (privacy_img(1), st[1]), (privacy_img(2), st[2]), (privacy_img(3), st[3]), (privacy_img(4), st[4])])


# ---- 14 tips
def tips_img(k):
    im, d = blank(); header(d, "Tips")
    if k >= 1: checkrow(d, 290, 'ok', "Keep the app open on the screen", "camera + microphone only work then")
    if k >= 2: checkrow(d, 520, 'ok', "The screen dims after 30 s", "tap it to wake it up")
    if k >= 3: checkrow(d, 750, 'ok', "Settings › Which camera", ["front or back", "Camera name: Baby room"])
    if k >= 4:
        p = A.nursery(880, 660, t=1.0, name='Baby room', clock='21/12/2026 23:42:05')
        im.paste(p, (100, 1080), rmask(p.size, 24)); d = ImageDraw.Draw(im)
        centered(d, 1770, "name and time in the picture", font('SemiBold', 50), WHITE)
    return im
def s_tips(dur, st, sd):
    return timeline('tips', [(tips_img(0), 0), (tips_img(1), st[1]), (tips_img(2), st[2]), (tips_img(3), st[3]), (tips_img(4), st[4])])


# ---- 15 real
def real_imgs():
    a = Image.open(BASE + '/shot_221.jpg').convert('RGB'); a = a.resize((1040, round(1040 * a.height / a.width)), Image.LANCZOS)
    b = Image.open(BASE + '/shot_page.png').convert('RGB').crop((248, 0, 776, 490)); b = b.resize((round(b.width * 1.72), round(b.height * 1.72)), Image.LANCZOS)
    out = []
    for k in range(4):
        im, d = blank(); header(d, "This is real", "Lubèrth, 21 December 2026")
        if k >= 1:
            im.paste(a, (20, 290), rmask(a.size, 20)); d = ImageDraw.Draw(im)
            centered(d, 290 + a.height + 16, "his Samsung as the baby camera · Sound on", font('Medium', 40), GREY)
        if k >= 2:
            im.paste(b, ((1080 - b.width) // 2, 900), rmask(b.size, 20)); d = ImageDraw.Draw(im)
            centered(d, 900 + b.height + 16, "the baby page on his PC · listening", font('Medium', 40), GREY)
        if k >= 3:
            centered(d, 1830, "picture in a picture!", font('Bold', 52), AMBER)
        out.append(im)
    return out
def s_real(dur, st, sd):
    im = real_imgs()
    return timeline('real', [(im[0], 0), (im[1], st[0] + sd[0] * 0.7), (im[2], st[2]), (im[3], st[3])])


# ---- 16 outro
def outro_img():
    im, d = blank()
    centered(d, 120, "Get Camera Stream", font('Bold', 80), AMBER)
    q = A.qr_img('https://ldijkman.github.io/camerastream/', 420, 2); im.paste(q, (330, 250))
    centered(d, 700, "ldijkman.github.io/camerastream", font('SemiBold', 52), WHITE)
    centered(d, 790, "free · no cloud · no ads · 81 KB", font('SemiBold', 50), GREEN)
    centered(d, 950, "Our app and its live demo", font('Medium', 46), GREY)
    centered(d, 1020, "ldijkman.github.io/Tasmota-android-test", font('SemiBold', 46), WHITE)
    centered(d, 1220, "Made by Lubèrth Dijkman", font('SemiBold', 58), WHITE)
    centered(d, 1420, "Built together with Claude,", font('SemiBold', 58), AMBER)
    centered(d, 1500, "by Anthropic", font('SemiBold', 58), AMBER)
    return im
def s_outro(dur, st, sd): return timeline('outro', [(outro_img(), 0)])


SCENES = {'intro': s_intro, 'need': s_need, 'install': s_install, 'sound': s_sound, 'screen': s_screen, 'scan': s_scan, 'listen': s_listen,
          'count': s_count, 'echo': s_echo, 'away': s_away, 'stream': s_stream, 'safety': s_safety, 'privacy': s_privacy, 'tips': s_tips,
          'real': s_real, 'outro': s_outro}

ENC = ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS)]


def pipe(out, frames, vf=None):
    tmp = out + '.tmp.mp4'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-']
    if vf: cmd += ['-vf', vf]
    p = subprocess.Popen(cmd + ENC + [tmp], stdin=subprocess.PIPE)
    last = None
    for fr in frames:
        if fr is not last: b = fr.tobytes(); last = fr
        p.stdin.write(b)
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out)


if os.environ.get('STILLS'):
    want = os.environ['STILLS'].split(',') if os.environ['STILLS'] != '1' else ORDER
    for name in want:
        dur, st, sd = durs[name], starts[name], sdur[name]
        times = sorted(set([0.1] + [x + 0.6 for x in st] + [x + y * 0.9 for x, y in zip(st, sd)] + [dur - 0.1]))
        idx = {round(x * FPS) for x in times}
        for k, fr in enumerate(SCENES[name](dur, st, sd)):
            if k in idx: fr.save(f'{D}/t_{name}_{k:04d}.jpg', quality=88)
    sys.exit()

parts = []
for i, name in enumerate(ORDER):
    out = f'{D}/{i:02d}_{name}.mp4'
    if os.environ.get('REDO') and name not in os.environ['REDO'].split(',') and os.path.exists(out): parts.append(out); continue
    dur = durs[name]
    vf = f'fade=out:st={dur - 1.0:.3f}:d=1.0' if name == 'outro' else None
    print('render', name, flush=True)
    pipe(out, SCENES[name](dur, starts[name], sdur[name]), vf); parts.append(out)

with open(f'{D}/all.txt', 'w') as fh:
    for p in parts: fh.write(f"file '{p}'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-c', 'copy', f'{D}/video_only.mp4'], check=True)
final = BASE + '/shelly-tasmota-baby-camera.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/video_only.mp4', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=1.0' % (sum(durs.values()) - 1.0),
                '-shortest', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final)
print('ok', final)
