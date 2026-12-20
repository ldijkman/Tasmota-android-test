import hashlib, json, math, os, random, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts   # Kokoro v1.0 (af_heart) on onnxruntime

# Voice + frames + mp4 for "Camera Stream" (an old phone as a live camera). Voice text: script_camerastream.md.
# App shots from film_camerastream.py; drawn phone, diagrams and animations here; Lubèrth's real screenshots
# site/img/cam-oldphone-screen.jpg + cam-oldphone-tile.jpg; the old phone's real picture /home/claude/film_phone/phone.jpg.
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(os.path.dirname(HERE))
IMG = R + '/site/img/'
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
def mono(s, bold=False): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono%s.ttf' % ('-Bold' if bold else ''), s)
def djv(s): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
AMBER, WHITE, GREY, GREEN, RED = (240, 166, 48), (240, 240, 240), (185, 185, 185), (61, 220, 132), (255, 105, 105)
APPG = (61, 220, 132)   # the info text colour in the Camera Stream app (#3ddc84)
NAVY = (13, 27, 42)
FPS, SR = 30, 24000
BASE = '/home/claude/film_phone'
D = BASE + '/build'
os.makedirs(D, exist_ok=True)
M = json.load(open(BASE + '/manifest.json'))
PIC = Image.open(BASE + '/phone.jpg').convert('RGB')
IP = '10.10.100.118'

V = {}
for line in open(HERE + '/script_camerastream.md', encoding='utf-8'):
    if re.match(r'\| \d+ \|', line):
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        V[c[1]] = c[3]
ORDER = ['intro', 'drawer', 'how', 'screen', 'browser', 'add', 'cards', 'real', 'smart', 'old', 'safe', 'tips', 'build', 'thanks', 'outro']
assert all(k in V for k in ORDER), [k for k in ORDER if k not in V]


def fit(d, text, f, w=1000):
    while d.textlength(text, font=f) > w and f.size > 20: f = f.font_variant(size=f.size - 2)
    return f


def centered(d, y, text, f, fill, cx=540, w=1000):
    f = fit(d, text, f, w); tw = d.textlength(text, font=f)
    d.text((cx - tw / 2, y), text, font=f, fill=fill)


def card(lines, path=None, extra=None, bg='black', top=None):
    im = Image.new('RGB', (1080, 1920), bg); d = ImageDraw.Draw(im)
    hs = [(f.getbbox(t)[3] if t else 0) + g for t, f, c, g in lines]
    y = (1920 - sum(hs)) / 2 - 40 if top is None else top
    for (t, f, c, g), h in zip(lines, hs):
        y += g
        if t: centered(d, y, t, f, c)
        y += h - g
    if extra: extra(im, d)
    if path: im.save(path, quality=95)
    return im


def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    r = img.resize((math.ceil(img.width * s), math.ceil(img.height * s)), Image.LANCZOS)
    x, y = (r.width - w) // 2, (r.height - h) // 2
    return r.crop((x, y, x + w, y + h))


def rmask(size, rad):
    m = Image.new('L', size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), rad, fill=255); return m


# ---------- the old phone running Camera Stream (landscape), drawn like the app's own screen
def phone(W, watch='Nobody watching', dim=1.0, glow=False):
    H = round(W * 0.5)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), round(H * 0.12), fill=(30, 30, 34), outline=(88, 88, 96), width=max(3, W // 220))
    sx, sy = round(W * 0.075), round(H * 0.07); sw, sh = W - 2 * sx, H - 2 * sy
    d.ellipse((round(W * 0.03) - 6, H // 2 - 6, round(W * 0.03) + 6, H // 2 + 6), fill=(60, 60, 66))    # camera dot
    d.rounded_rectangle((W - round(W * 0.045), H // 2 - round(H * 0.16), W - round(W * 0.03), H // 2 + round(H * 0.16)), 6, fill=(52, 52, 58))
    scr = cover(PIC, sw, sh).convert('RGBA'); sd = ImageDraw.Draw(scr, 'RGBA')
    fs = max(12, round(sw / 44)); f = mono(fs, True); pad = round(fs * 0.55)
    lines = [f'Live:     http://{IP}:8080/stream', f'Picture:  http://{IP}:8080/snapshot.jpg', watch]
    tw = max(sd.textlength(t, font=f) for t in lines); lh = round(fs * 1.35)
    bx, by = round(fs * 0.7), round(fs * 0.7)
    sd.rectangle((bx, by, bx + tw + 2 * pad, by + 3 * lh + 2 * pad - (lh - fs)), fill=(0, 0, 0, 170))
    if glow: sd.rectangle((bx - 4, by - 4, bx + tw + 2 * pad + 4, by + 3 * lh + 2 * pad - (lh - fs) + 4), outline=AMBER + (255,), width=5)
    for i, t in enumerate(lines): sd.text((bx + pad, by + pad + i * lh), t, font=f, fill=APPG)
    b = round(sh * 0.16); m = round(sh * 0.05)
    for x0, sym in ((m, '\u2699'), (sw - m - b, '\u21bb')):
        sd.rectangle((x0, sh - m - b, x0 + b, sh - m), fill=(0, 0, 0, 170))
        g = djv(round(b * 0.62)); w = sd.textlength(sym, font=g)
        sd.text((x0 + (b - w) / 2, sh - m - b + b * 0.12), sym, font=g, fill=(225, 225, 225))
    if dim < 1: scr = Image.alpha_composite(scr, Image.new('RGBA', scr.size, (0, 0, 0, round(255 * (1 - dim)))))
    im.paste(scr, (sx, sy), rmask(scr.size, round(sh * 0.04)))
    return im


def thumb(w=120):
    t = PIC.resize((w, round(w * PIC.height / PIC.width)), Image.LANCZOS)
    p = Image.new('RGB', (t.width + 8, t.height + 8), WHITE); p.paste(t, (4, 4)); return p


TH = thumb(118); THS = thumb(84)


def router(d, cx, cy, s=1.0):
    w, h = 300 * s, 92 * s
    for ax in (cx - w * 0.32, cx + w * 0.32):
        d.rounded_rectangle((ax - 7 * s, cy - h / 2 - 85 * s, ax + 7 * s, cy - h / 2 + 4), 6, fill=(150, 150, 160))
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 22 * s, fill=(42, 52, 66), outline=(120, 135, 155), width=3)
    for i in range(4): d.ellipse((cx - 70 * s + i * 40 * s - 8, cy - 8, cx - 70 * s + i * 40 * s + 8, cy + 8), fill=GREEN if i < 3 else AMBER)
    for r in (60, 100, 140):   # Wi-Fi arcs
        d.arc((cx - r * s, cy - h / 2 - 105 * s - r * s, cx + r * s, cy - h / 2 - 105 * s + r * s), 225, 315, fill=AMBER, width=round(9 * s))


def cloud(d, cx, cy, crossed=True):
    for x, y, r in ((-70, 10, 55), (-10, -25, 70), (60, 5, 58), (0, 30, 60)):
        d.ellipse((cx + x - r, cy + y - r, cx + x + r, cy + y + r), fill=(70, 78, 92))
    centered(d, cy - 12, 'internet', font('SemiBold', 40), WHITE, cx=cx, w=260)
    if crossed:
        d.line((cx - 120, cy - 90, cx + 120, cy + 90), fill=RED, width=16); d.line((cx - 120, cy + 90, cx + 120, cy - 90), fill=RED, width=16)


def browser(w, h, url=f'http://{IP}:8080/'):
    im = Image.new('RGB', (w, h), (225, 228, 235)); d = ImageDraw.Draw(im)
    tb = round(h * 0.13)
    for i, c in enumerate(((255, 95, 87), (255, 189, 46), (40, 200, 64))):
        d.ellipse((tb * 0.4 + i * tb * 0.55, tb * 0.32, tb * 0.4 + i * tb * 0.55 + tb * 0.36, tb * 0.68), fill=c)
    d.rounded_rectangle((tb * 2.2, tb * 0.18, w - tb * 0.4, tb * 0.82), tb * 0.3, fill=WHITE)
    d.text((tb * 2.5, tb * 0.26), url, font=font('Medium', round(tb * 0.42)), fill=(50, 50, 60))
    d.rectangle((0, tb, w, h), fill=(11, 18, 32))
    pw = round(w * 0.72); ph = round(pw * 0.75); pic = cover(PIC, pw, ph)
    px, py = (w - pw) // 2, tb + round((h - tb) * 0.06); im.paste(pic, (px, py))
    fs = max(12, round(w / 32)); y = py + ph + fs * 0.7
    t1 = 'Live: /stream  ·  Picture: /snapshot.jpg'; tw = d.textlength(t1, font=font('Medium', fs))
    d.text(((w - tw) / 2, y), t1, font=font('Medium', fs), fill=(240, 166, 48))
    t2 = 'Camera Stream 2.0 · an old phone as camera, no cloud'; f2 = font('Regular', round(fs * 0.82)); tw = d.textlength(t2, font=f2)
    d.text(((w - tw) / 2, y + fs * 1.6), t2, font=f2, fill=(150, 160, 175))
    return im


def paste_c(im, sub, cx, cy):
    if sub.mode == 'RGBA': im.paste(sub, (round(cx - sub.width / 2), round(cy - sub.height / 2)), sub)
    else: im.paste(sub, (round(cx - sub.width / 2), round(cy - sub.height / 2)))


B, S, Rg = font('Bold', 84), font('SemiBold', 58), font('Medium', 50)

# ---------- static cards
P900 = phone(900)
def intro_x(im, d): paste_c(im, P900, 540, 900)
card([("Camera Stream", font('Bold', 104), AMBER, 0), ("an old phone as a live camera", font('Bold', 58), WHITE, 34),
      ("", Rg, GREY, 600),
      ("free · no cloud · no account · no ads", Rg, GREY, 0),
      ("for Shelly & Tasmota Scan & Control", font('SemiBold', 46), AMBER, 120), ("by Lubèrth Dijkman", font('SemiBold', 46), AMBER, 20)],
     f'{D}/intro.jpg', intro_x)

DR = [("That old phone", B, AMBER, 0), ("in the drawer", B, AMBER, 10),
      ("too slow for today's apps", Rg, GREY, 110), ("tired battery", Rg, GREY, 22),
      ("but it still has", S, WHITE, 110), ("a good camera", S, GREEN, 30), ("Wi-Fi", S, GREEN, 22), ("a charger", S, GREEN, 22),
      ("= all a camera needs", S, AMBER, 100)]
for k, n in enumerate((4, 4, 8, 9)):
    card([(t if i < n else '', f, c, g) for i, (t, f, c, g) in enumerate(DR)], f'{D}/drawer_{k}.jpg')
STEPS = {'drawer': [1, 1, 1, 1]}


# screen: the app's own screen, the address box lights up, then the rows
P1000g = phone(1000, glow=True); P1000 = phone(1000)
SR_ROWS = [("/stream", "the live picture"), ("/snapshot.jpg", "one photo"), (":8080", "the port")]
for k in range(5):
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 120, "On the old phone", B, AMBER); centered(d, 240, "open Camera Stream", Rg, GREY)
    paste_c(im, P1000g if k >= 1 else P1000, 540, 660)
    y = 1060
    for i, (a, b) in enumerate(SR_ROWS):
        if k >= i + 2:
            d.text((90, y), a, font=mono(64, True), fill=APPG); d.text((90, y + 84), b, font=font('Medium', 50), fill=WHITE)
        y += 220
    im.save(f'{D}/screen_{k}.jpg', quality=93)
STEPS['screen'] = [1, 1, 1, 1, 1]

# browser
im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
centered(d, 110, "In any browser", B, AMBER); centered(d, 230, "on your home network", Rg, GREY)
bw = browser(960, 820); im.paste(bw, (60, 380), rmask(bw.size, 26))
centered(d, 1300, "The stream also works in", Rg, GREY)
for i, t in enumerate(("VLC", "Home Assistant", "Frigate", "Motion")):
    centered(d, 1400 + i * 92, t, S, WHITE)
im.save(f'{D}/browser.jpg', quality=93)

# real: Lubèrth's own screenshots, big
for k, (f, t, s) in enumerate((('cam-oldphone-screen.jpg', "This is real", "2 ESP32 cameras + the old phone (bottom)"),
                               ('cam-oldphone-tile.jpg', "This is real", "the old phone as a tile"))):
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 60, t, font('Bold', 72), AMBER); centered(d, 160, s, font('Medium', 44), GREY)
    p = Image.open(IMG + f).convert('RGB'); sc = min(1000 / p.width, 1600 / p.height)
    p = p.resize((round(p.width * sc), round(p.height * sc)), Image.LANCZOS)
    im.paste(p, ((1080 - p.width) // 2, 260 + (1620 - p.height) // 2), rmask(p.size, 24))
    centered(d, 1880 - 20, "Lubèrth's PC, 20 Dec 2026", font('Medium', 36), (130, 130, 130))
    im.save(f'{D}/real_{k}.jpg', quality=93)
STEPS['real'] = [2, 1]

# old: 2010 → 2026
def old_img(k):
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 200, "Old phones welcome", B, AMBER)
    x0, x1, y = 130, 950, 880
    d.rounded_rectangle((x0, y - 14, x1, y + 14), 14, fill=(60, 60, 66))
    d.rounded_rectangle((x0, y - 14, x0 + (x1 - x0) * (0.12 if k == 0 else 0.45 if k == 1 else 1.0), y + 14), 14, fill=AMBER)
    for yr in range(2010, 2027, 2):
        x = x0 + (x1 - x0) * (yr - 2010) / 16; d.line((x, y + 26, x, y + 46), fill=GREY, width=3)
        centered(d, y + 58, str(yr), font('Medium', 30), GREY, cx=x, w=120)
    def ph(cx, h, col):
        w = h * 0.52; d.rounded_rectangle((cx - w / 2, y - 80 - h, cx + w / 2, y - 80), w * 0.18, fill=(36, 36, 40), outline=col, width=5)
        d.rounded_rectangle((cx - w / 2 + 10, y - 80 - h + 18, cx + w / 2 - 10, y - 80 - 18), 6, fill=(20, 40, 30))
    ph(x0 + 20, 150, AMBER)
    centered(d, y + 140, "Android 2.3", S, WHITE, cx=280, w=380); centered(d, y + 220, "2010", Rg, GREY, cx=280, w=380)
    if k >= 1: centered(d, 520, "phones from 2010!", S, GREEN)
    if k >= 2:
        ph(x1 - 30, 260, GREEN)
        centered(d, y + 140, "Android 14", S, WHITE, cx=800, w=380); centered(d, y + 220, "today", Rg, GREY, cx=800, w=380)
    if k >= 3:
        centered(d, 1380, "54 KB", font('Bold', 190), AMBER); centered(d, 1610, "the whole app", S, WHITE)
    im.save(f'{D}/old_{k}.jpg', quality=93)
for k in range(4): old_img(k)
STEPS['old'] = [1, 1, 1, 1]


def checkrow(d, y, ok, t, sub):
    cx, cy = 150, y + 34
    d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=GREEN if ok else RED)
    if ok: d.line((cx - 18, cy + 2, cx - 4, cy + 16, cx + 20, cy - 14), fill='black', width=9, joint='curve')
    else: d.line((cx - 15, cy - 15, cx + 15, cy + 15), fill='black', width=9); d.line((cx - 15, cy + 15, cx + 15, cy - 15), fill='black', width=9)
    d.text((220, y), t, font=S, fill=WHITE); d.text((220, y + 78), sub, font=font('Medium', 42), fill=GREY)


im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
centered(d, 300, "Who can watch?", B, AMBER)
checkrow(d, 600, True, "Your home network", "phones, PCs, your app")
checkrow(d, 850, True, "Tailscale, away", "your own VPN, still no cloud")
checkrow(d, 1100, False, "Open port on the router", "never: there is no password")
im.save(f'{D}/safe.jpg', quality=93)

card([("Tips", B, AMBER, 0),
      ("keep the app open on screen", S, WHITE, 110), ("it films while it is open", Rg, GREY, 16),
      ("on the charger, out of the sun", S, WHITE, 80), ("check the battery: old ones can swell", Rg, GREY, 16),
      ("Settings", S, WHITE, 80), ("camera · resolution · quality · rotation", Rg, GREY, 16)], f'{D}/tips.jpg')


def build_x(im, d):
    y = 900
    for i, (t, s) in enumerate((("push", "a change on GitHub"), ("GitHub Actions", "builds the APK"), ("signed", "with our own key"), ("Releases", "CameraStream.apk · 54 KB"))):
        yy = y + i * 220
        d.rounded_rectangle((170, yy, 910, yy + 150), 26, fill=(28, 36, 48), outline=AMBER if i == 3 else (80, 95, 115), width=4)
        centered(d, yy + 22, t, S, AMBER if i == 3 else WHITE); centered(d, yy + 92, s, font('Medium', 40), GREY)
        if i < 3: d.polygon(((540, yy + 200), (515, yy + 165), (565, yy + 165)), fill=GREY)
card([("Open source", B, AMBER, 0), ("github.com/ldijkman/camerastream", font('SemiBold', 50), WHITE, 60), ("", Rg, GREY, 960)],
     f'{D}/build.jpg', build_x, top=330)

card([("Thank you, Sasha!", B, AMBER, 0),
      ("Camera Serve (2016)", S, WHITE, 100), ("by Sasha Kotlyar · ISC license", Rg, GREY, 20), ("github.com/arktronic/cameraserve", Rg, GREY, 16),
      ("our fork adds", S, WHITE, 110), ("a new build for today's Android", Rg, GREEN, 24), ("/stream and /snapshot.jpg", Rg, GREEN, 16),
      ("the address on screen · dimming", Rg, GREEN, 16), ("photos only when watched", Rg, GREEN, 16), ("made for our app", Rg, GREEN, 16)], f'{D}/thanks.jpg')

card([("Download", font('Bold', 74), AMBER, 0), ("github.com/ldijkman/camerastream", font('SemiBold', 52), WHITE, 40),
      ("Releases  ›  CameraStream.apk", Rg, GREY, 20),
      ("Free · no cloud · no ads", S, GREEN, 90),
      ("Website and live demo", Rg, GREY, 90), ("ldijkman.github.io/Tasmota-android-test", font('SemiBold', 46), WHITE, 18),
      ("Made by Lubèrth Dijkman", S, WHITE, 100),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')

# ---------- app shots
CT, CS = font('Bold', 60), font('Medium', 40)
def framed(shot, cap, out):
    t, s = cap
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, t, CT, AMBER); centered(d, 150, s, CS, GREY)
    im.paste(Image.open(shot).convert('RGB').resize((1080, 1680)), (0, 240))
    d.rectangle([0, 236, 1080, 241], fill=AMBER)
    im.save(out, quality=92)
CAP = {'add': ("In our app", "menu  ›  Cameras  ›  Add by address"), 'cards': ("Card, live, tile", "in the Garden group")}

# ---------- voice: Kokoro af_heart, speed 0.9, cached per sentence
LEAD, TAIL, GAP = 0.35, 0.65, 0.18
os.makedirs(D + '/tts', exist_ok=True)
def say(sent):
    f = D + '/tts/' + hashlib.sha1(('0.9|' + sent).encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f, kokoro_tts.speak(sent, speed=0.9).astype(np.float32))
    return np.load(f)
audio, durs, sents, starts = [], {}, {}, {}
for name in ([] if os.environ.get('STILLS') else ORDER):
    lead = 0.15 if name == 'intro' else LEAD
    ss = [say(x) for x in re.split(r'(?<=[.!?])\s+', V[name].strip())]
    sents[name] = [len(x) / SR for x in ss]
    st, t = [], lead
    for x in ss: st.append(t); t += len(x) / SR + GAP
    starts[name] = st
    a = np.concatenate([np.concatenate([x, np.zeros(int(SR * GAP), np.float32)]) for x in ss])[:-int(SR * GAP)]
    dur = round((lead + len(a) / SR + TAIL) * FPS) / FPS
    if name == 'outro': dur = round((dur + 1.5) * FPS) / FPS
    buf = np.zeros(int(round(dur * SR)), dtype=np.float32); s0 = int(lead * SR); buf[s0:s0 + len(a)] = a
    audio.append(buf); durs[name] = dur
    print(name, round(dur, 1), len(ss), flush=True)
if audio: kokoro_tts.save(f'{D}/voice.wav', np.concatenate(audio))
print('total', round(sum(durs.values()), 1))

ENC = ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS)]


def pipe(out, frames):
    tmp = out + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-'] + ENC + [tmp], stdin=subprocess.PIPE)
    for fr in frames: p.stdin.write(fr.tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out)


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


# ---------- animated: how it works
def how_frames(dur, st):
    PH = phone(600, '3 watching'); base = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(base)
    centered(d, 70, "How it works", B, AMBER)
    paste_c(base, PH, 540, 350); centered(d, 525, "old phone + Camera Stream", font('Medium', 38), GREY)
    router(d, 540, 1060, 0.9); centered(d, 1035, "your own", font('SemiBold', 40), WHITE, cx=190, w=300); centered(d, 1085, "Wi-Fi", font('SemiBold', 40), WHITE, cx=190, w=300)
    VX = (190, 540, 890); VY = 1450
    tile = Image.open(IMG + 'cam-oldphone-tile.jpg').convert('RGB').crop((14, 236, 290, 470)).resize((230, 194), Image.LANCZOS)
    pv = Image.new('RGB', (250, 300), (36, 36, 40)); pv.paste(tile, (10, 50)); pv = pv.convert('RGBA'); pv.putalpha(rmask(pv.size, 30))
    ImageDraw.Draw(pv).rounded_rectangle((0, 0, 249, 299), 30, outline=(110, 110, 120), width=4)
    bw = browser(300, 250, f'{IP}:8080')
    vb = Image.new('RGB', (290, 250), (28, 36, 48)); vd = ImageDraw.Draw(vb)
    for i, t in enumerate(("VLC", "Home Assistant", "Frigate · Motion")): centered(vd, 40 + i * 64, t, font('SemiBold', 36), WHITE, cx=145, w=270)
    paste_c(base, pv, VX[0], VY); paste_c(base, bw, VX[1], VY); paste_c(base, vb, VX[2], VY)
    for x, t in zip(VX, ("our app", "any browser", "and more")): centered(d, VY + 175, t, font('SemiBold', 40), WHITE, cx=x, w=330)
    lab = Image.new('RGBA', (1080, 200), (0, 0, 0, 0)); ld = ImageDraw.Draw(lab)
    centered(ld, 0, "MJPEG = photo, photo, photo …", font('Bold', 54), AMBER); centered(ld, 80, "like a flip book", font('Medium', 46), GREY)
    cl = Image.new('RGBA', (300, 330), (0, 0, 0, 0)); cd_ = ImageDraw.Draw(cl); cloud(cd_, 150, 130); centered(cd_, 262, 'not used', font('Bold', 44), RED, cx=150, w=290)
    A, Bp, C = (540, 640), (540, 745), [(x, VY - 150) for x in VX]
    for i in range(round(dur * FPS)):
        t = i / FPS; im = base.copy()
        if t >= st[1]:
            for k in range(40):
                t0 = st[1] + k * 0.38; u = (t - t0) / 0.6
                if 0 <= u < 1:
                    e = ease(u); paste_c(im, TH, A[0] + (Bp[0] - A[0]) * e, A[1] + (Bp[1] - A[1]) * e)
                elif 1 <= u < 2.1:
                    e = ease((u - 1) / 1.1) if u < 2.1 else 1
                    for cx, cy in C: paste_c(im, THS, Bp[0] + (cx - Bp[0]) * e, 1140 + (cy - 1140) * e)
        if t >= st[3]:
            a = ease((t - st[3]) / 0.5); l2 = lab.copy(); l2.putalpha(l2.getchannel('A').point(lambda v: round(v * a)))
            im.paste(l2, (0, 1705), l2)
        if t >= st[5]:
            a = ease((t - st[5]) / 0.4); c2 = cl.copy(); c2.putalpha(c2.getchannel('A').point(lambda v: round(v * a)))
            im.paste(c2, (790, 760), c2)
        yield im


# ---------- animated: careful with old phones
def smart_frames(dur, st):
    on = phone(940, '1 watching'); off = phone(940, 'Nobody watching')
    offd = [phone(940, 'Nobody watching', dim=1 - 0.85 * k / 8) for k in range(9)]
    base = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(base)
    centered(d, 70, "Careful with old phones", font('Bold', 74), AMBER)
    def eye(dr, cx, cy, open_):
        if open_:
            dr.ellipse((cx - 90, cy - 45, cx + 90, cy + 45), outline=WHITE, width=8); dr.ellipse((cx - 28, cy - 28, cx + 28, cy + 28), fill=AMBER)
        else:
            dr.arc((cx - 90, cy - 70, cx + 90, cy + 40), 20, 160, fill=GREY, width=8)
    for i in range(round(dur * FPS)):
        t = i / FPS; im = base.copy(); dr = ImageDraw.Draw(im)
        watching = t < st[2]   # st: 0 slow, 1 only when watched, 2 nobody?, 3 rests, 4 dims, 5 tap
        if watching: ph = on
        elif t < st[4]: ph = off
        elif t < st[5]: ph = offd[min(8, int(8 * ease((t - st[4]) / 1.4)))]
        else:
            u = t - st[5]; ph = offd[8] if u < 0.7 else offd[max(0, 8 - int(8 * ease((u - 0.7) / 0.4)))]
        paste_c(im, ph, 540, 470)
        if watching:
            for k in range(60):
                u = (t - k * 0.3) / 0.9
                if 0 <= u < 1: e = ease(u); paste_c(im, TH, 540, 730 + (1150 - 730) * e)
            eye(dr, 540, 1260, True); centered(dr, 1350, "1 watching", S, WHITE)
            centered(dr, 1560, "making photos", S, GREEN); centered(dr, 1640, "only now", Rg, GREY)
        else:
            eye(dr, 540, 1260, False); centered(dr, 1350, "nobody watching", S, GREY)
            centered(dr, 1560, "resting: no photos", S, AMBER); centered(dr, 1640, "less heat, less power", Rg, GREY)
            if t >= st[4]: centered(dr, 1760, "screen dims after 30 s · tap to wake", font('Medium', 44), WHITE)
            if st[2] <= t:
                zz = (t - st[2]) % 2.0
                for j in range(3):
                    a = (zz - j * 0.4)
                    if 0 <= a < 1.2: dr.text((800 + j * 40, 760 - j * 50 - a * 30), 'z', font=font('Bold', 50 + j * 12), fill=GREY)
        if t >= st[5] and t - st[5] < 0.9:
            u = (t - st[5]) / 0.9; r = 30 + 40 * u
            dr.ellipse((540 - r, 470 - r, 540 + r, 470 + r), outline=AMBER, width=8)
        yield im


ANIM = {'how': how_frames, 'smart': smart_frames}
if os.environ.get('STILLS'):
    for k, fr in enumerate(how_frames(14, [0, 1, 4, 7, 9, 11])):
        if k in (60, 200, 400): fr.save(f'{D}/t_how{k}.jpg')
    for k, fr in enumerate(smart_frames(12, [0, 1, 4, 5, 7, 10])):
        if k in (60, 160, 260, 310): fr.save(f'{D}/t_smart{k}.jpg')
    sys.exit()
parts = []
for i, name in enumerate(ORDER):
    dur = durs[name]; out = f'{D}/{i:02d}_{name}.mp4'
    if os.environ.get('REDO') and name not in os.environ['REDO'].split(',') and os.path.exists(out): parts.append(out); continue
    if name in ANIM:
        pipe(out, ANIM[name](dur, starts[name])); parts.append(out); continue
    if name in STEPS:
        st, items = starts[name], []
        assert sum(STEPS[name]) == len(st), (name, len(st))
        n0, bounds = 0, []
        for c in STEPS[name]: bounds.append(st[n0] if n0 else 0.0); n0 += c
        bounds.append(dur)
        for k in range(len(STEPS[name])): items.append((f'{D}/{name}_{k}.jpg', bounds[k + 1] - bounds[k]))
    elif name in M:
        shots = M[name]; tw = sum(w for _, w in shots); items = []
        for j, (f, w) in enumerate(shots):
            o = f'{D}/{name}_{j:02d}.jpg'; framed(f, CAP[name], o); items.append((o, dur * w / tw))
    else:
        items = [(f'{D}/{name}.jpg', dur)]
    fr = [max(1, round(x * FPS)) for _, x in items]; fr[-1] += round(dur * FPS) - sum(fr)
    lst = f'{D}/{name}.txt'
    with open(lst, 'w') as fh:
        for (f, _), n in zip(items, fr): fh.write(f"file '{f}'\nduration {n / FPS:.6f}\n")
        fh.write(f"file '{items[-1][0]}'\n")
    vf = 'fps=30,format=yuv420p'
    if name == 'outro': vf += f',fade=out:st={dur - 0.8:.3f}:d=0.8'
    tmp = f'{D}/{name}.tmp.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', vf, '-t', f'{dur:.4f}'] + ENC + [tmp], check=True)
    os.replace(tmp, out); parts.append(out)

with open(f'{D}/all.txt', 'w') as fh:
    for p in parts: fh.write(f"file '{p}'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-c', 'copy', f'{D}/video_only.mp4'], check=True)
final = BASE + '/shelly-tasmota-camera-stream.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/video_only.mp4', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8),
                '-shortest', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final)
Image.open(f'{D}/intro.jpg').crop((0, 0, 1080, 1350)).resize((432, 540), Image.LANCZOS).save(BASE + '/poster-camera-stream.jpg', quality=88)
print('ok', final)
