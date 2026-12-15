import json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts   # Kokoro v1.0 (af_heart) on onnxruntime; used when the kokoro_onnx package is not installable

# Voice + frames + mp4 for the House log video. Shots come from film_houselog.py; voice text from script_houselog.md.
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(os.path.dirname(HERE))
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY = (240, 166, 48), (240, 240, 240), (185, 185, 185)
NAVY = (14, 21, 37)   # background of site/img/house-log-how.jpg
FPS, SR = 30, 24000
BASE = '/home/claude/film_houselog'
D = BASE + '/build'
os.makedirs(D, exist_ok=True)
M = json.load(open(BASE + '/manifest.json'))

V = {}
for line in open(HERE + '/script_houselog.md', encoding='utf-8'):
    if re.match(r'\| \d+ \|', line):
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        V[c[1]] = c[3]
ORDER = ['intro', 'how', 'need', 'server', 'open', 'temp', 'watts', 'time', 'names', 'kwh', 'phone', 'good', 'outro']
assert all(k in V for k in ORDER), [k for k in ORDER if k not in V]
CAP = {
 'server': ("The house server", "old phone: menu  ›  House server on this phone"),
 'open': ("Open the house log", "menu  ›  House log"),
 'temp': ("Temperatures", "dashed line = the temperature you asked for"),
 'watts': ("Power", "watts of every device"),
 'time': ("Back in time", "a day, a week, a month"),
 'names': ("Show or hide a line", "tap a name"),
 'kwh': ("Energy used", "today, yesterday, 7 days, 30 days"),
 'phone': ("On your own phone", "address and PIN of the old phone, once"),
}


def fit(d, text, f, w=1000):   # smaller font when a line is too wide
    while d.textlength(text, font=f) > w and f.size > 20: f = f.font_variant(size=f.size - 2)
    return f


def centered(d, y, text, f, fill):
    f = fit(d, text, f); w = d.textlength(text, font=f)
    d.text(((1080 - w) / 2, y), text, font=f, fill=fill)


def card(lines, path, extra=None, bg='black', upto=None):
    """lines: (text, font, colour, gap_before); upto = draw only the first lines (the rest appear later, space kept)"""
    im = Image.new('RGB', (1080, 1920), bg); d = ImageDraw.Draw(im)
    hs = [(f.getbbox(t)[3] if t else 0) + g for t, f, c, g in lines]
    y = (1920 - sum(hs)) / 2 - 40
    for i, ((t, f, c, g), h) in enumerate(zip(lines, hs)):
        y += g
        if t and (upto is None or i < upto): centered(d, y, t, f, c)
        y += h - g
    if extra: extra(im, d)
    im.save(path, quality=95)


B, S, Rg = font('Bold', 84), font('SemiBold', 58), font('Medium', 50)


def diary(im, d):   # a little notebook with a graph line: "the house keeps a diary" (drawn, no picture needed)
    x0, y0 = 340, 1330
    d.rounded_rectangle([x0, y0, x0 + 400, y0 + 300], 26, outline=AMBER, width=8)
    for i in range(5): d.ellipse([x0 + 40 + i * 76, y0 - 18, x0 + 64 + i * 76, y0 + 18], outline=AMBER, width=6)
    pts = [(x0 + 40 + i * 32, y0 + 170 - 70 * np.sin(i / 2.2)) for i in range(11)]
    d.line(pts, fill=(91, 155, 255), width=8, joint='curve')
    for x in (x0 + 110, x0 + 250): d.rounded_rectangle([x, y0 + 230, x + 60, y0 + 250], 6, fill=(108, 195, 108))


card([("House log", B, AMBER, 0), ("your house keeps a diary", font('Bold', 64), WHITE, 34),
      ("temperature · power · on / off", Rg, GREY, 80), ("every minute, without Google", Rg, GREY, 22),
      ("Tasmota & Shelly Scan & Control", font('SemiBold', 46), AMBER, 100), ("by Lubèrth Dijkman", font('SemiBold', 46), AMBER, 20),
      ("", Rg, GREY, 420)], f'{D}/intro.jpg', diary)
# STEPS: per scene, how many spoken sentences each picture stays (the picture changes when the next sentence starts)
STEPS = {'how': [1, 1, 1, 1, 2], 'need': [2, 1, 1], 'good': [2, 2, 1]}
PIC = Image.open(R + '/site/img/house-log-how.jpg').convert('RGB')
for k in range(5):   # 0 = whole picture, 1-3 = that step lights up (others dimmed), 4 = "No Google, no cloud"
    im = Image.new('RGB', (1080, 1920), NAVY); p = PIC.copy()
    if 1 <= k <= 3:
        dim = Image.new('RGBA', p.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(dim)
        for j, y in enumerate((190, 550, 910)):
            if j != k - 1: dd.rounded_rectangle((70, y, 1010, y + 260), 34, fill=(0, 0, 0, 120))
        p = Image.alpha_composite(p.convert('RGBA'), dim).convert('RGB')
        y = (190, 550, 910)[k - 1]; ImageDraw.Draw(p).rounded_rectangle((62, y - 8, 1018, y + 268), 40, outline=AMBER, width=8)
    if k == 4: ImageDraw.Draw(p).rounded_rectangle((110, 1212, 970, 1288), 22, outline=AMBER, width=6)
    im.paste(p, (0, 285)); im.save(f'{D}/how_{k}.jpg', quality=95)
NEED = [("What you need", B, AMBER, 0), ("One helper that stays on", S, WHITE, 90),
        ("an old Android phone", S, WHITE, 100), ("on a charger", Rg, GREY, 18), ("app 28.65 or newer", Rg, GREY, 18),
        ("or", font('Bold', 56), AMBER, 70),
        ("your PC", S, WHITE, 70), ("PC version 1.17 or newer", Rg, GREY, 18), ("Windows, Linux or Mac", Rg, GREY, 18)]
for k, u in enumerate((2, 5, None)): card(NEED, f'{D}/need_{k}.jpg', upto=u)
GOOD = [("Good to know", B, AMBER, 0),
        ("It writes while the", S, WHITE, 100), ("house server is on", S, WHITE, 18),
        ("every minute: kept 7 days", Rg, GREY, 90), ("10-minute averages: for years", Rg, GREY, 22), ("about 50 MB a year", Rg, GREY, 22),
        ("Tasmota · Shelly · IKEA", S, AMBER, 90), ("plugs and sensors", Rg, GREY, 18)]
for k, u in enumerate((3, 6, None)): card(GOOD, f'{D}/good_{k}.jpg', upto=u)
card([("Free · no cloud · no account", font('Bold', 62), AMBER, 0),
      ("Website", Rg, GREY, 110), ("ldijkman.github.io/", S, WHITE, 18), ("Tasmota-android-test", S, WHITE, 16),
      ("Live demo", Rg, GREY, 80), (".../Tasmota-android-test/demo", S, WHITE, 18), ("menu  ›  House log", Rg, GREY, 18),
      ("Made by Lubèrth Dijkman", S, WHITE, 100),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')

CT, CS = font('Bold', 60), font('Medium', 40)
def framed(shot, cap, out):
    t, s = cap
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, t, CT, AMBER); centered(d, 150, s, CS, GREY)
    im.paste(Image.open(shot).convert('RGB').resize((1080, 1680)), (0, 240))
    d.rectangle([0, 236, 1080, 241], fill=AMBER)
    im.save(out, quality=92)

# ---- voice: Kokoro af_heart, speed 0.9
LEAD, TAIL, GAP = 0.35, 0.65, 0.18   # GAP = pause between sentences, as kokoro_tts.speak
os.makedirs(D + '/tts', exist_ok=True)
def say(sent):   # one sentence, cached by its text (a re-render only speaks the changed sentences)
    import hashlib
    f = D + '/tts/' + hashlib.sha1(('0.9|' + sent).encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f, kokoro_tts.speak(sent, speed=0.9).astype(np.float32))
    return np.load(f)
audio, durs, sents = [], {}, {}
for name in ORDER:
    lead = 0.15 if name == 'intro' else LEAD
    ss = [say(x) for x in re.split(r'(?<=[.!?])\s+', V[name].strip())]
    sents[name] = [len(x) / SR for x in ss]
    a = np.concatenate([np.concatenate([x, np.zeros(int(SR * GAP), np.float32)]) for x in ss])[:-int(SR * GAP)]
    dur = round((lead + len(a) / SR + TAIL) * FPS) / FPS
    if name == 'outro': dur = round((dur + 1.5) * FPS) / FPS
    buf = np.zeros(int(round(dur * SR)), dtype=np.float32); s0 = int(lead * SR); buf[s0:s0 + len(a)] = a
    audio.append(buf); durs[name] = dur
    print(name, round(dur, 1), flush=True)
kokoro_tts.save(f'{D}/voice.wav', np.concatenate(audio))
print('total', round(sum(durs.values()), 1))

# ---- scenes (no fade-in from black: the first frame is the title card)
ENC = ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS)]
parts = []
for i, name in enumerate(ORDER):
    dur = durs[name]
    if name in STEPS:   # picture k stays while its sentences are spoken
        st, n0, items = sents[name], 0, []
        assert sum(STEPS[name]) == len(st), (name, len(st))
        for k, c in enumerate(STEPS[name]):
            t = sum(st[n0:n0 + c]) + GAP * c + ((0.15 if name == 'intro' else LEAD) if k == 0 else 0); n0 += c
            items.append((f'{D}/{name}_{k}.jpg', t))
        items[-1] = (items[-1][0], dur - sum(t for _, t in items[:-1]))
    elif name in ('intro', 'outro'):
        items = [(f'{D}/{name}.jpg', dur)]
    else:
        shots = M[name]; tw = sum(w for _, w in shots)
        items = []
        for j, (f, w) in enumerate(shots):
            o = f'{D}/{name}_{j:02d}.jpg'; framed(f, CAP[name], o); items.append((o, dur * w / tw))
    fr = [max(1, round(x * FPS)) for _, x in items]; fr[-1] += round(dur * FPS) - sum(fr)
    lst = f'{D}/{name}.txt'
    with open(lst, 'w') as fh:
        for (f, _), n in zip(items, fr): fh.write(f"file '{f}'\nduration {n / FPS:.6f}\n")
        fh.write(f"file '{items[-1][0]}'\n")
    vf = 'fps=30,format=yuv420p'
    if name == 'outro': vf += f',fade=out:st={dur - 0.8:.3f}:d=0.8'
    tmp, out = f'{D}/{name}.tmp.mp4', f'{D}/{i:02d}_{name}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', vf, '-t', f'{dur:.4f}'] + ENC + [tmp], check=True)
    os.replace(tmp, out); parts.append(out)

with open(f'{D}/all.txt', 'w') as fh:
    for p in parts: fh.write(f"file '{p}'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-c', 'copy', f'{D}/video_only.mp4'], check=True)
final = BASE + '/shelly-tasmota-house-log.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/video_only.mp4', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8),
                '-shortest', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final)
# poster: top 1080x1350 of a framed shot (own title, no tap ring) -> 432x540
framed(M['poster'], ("House log", "graphs of your house, without Google"), f'{D}/poster_src.jpg')
Image.open(f'{D}/poster_src.jpg').crop((0, 0, 1080, 1350)).resize((432, 540), Image.LANCZOS).save(BASE + '/poster-house-log.jpg', quality=88)
print('ok', final)
