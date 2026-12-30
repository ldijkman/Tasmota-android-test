import hashlib, json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts

# Voice + frames + mp4 for "Start by itself". Shots: film_autostart.py + own drawings; voice text: script_autostart.md. STILLS=1: pictures only. REDO=scene: only that scene again.
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(HERE))
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY, GREEN = (240, 166, 48), (240, 240, 240), (185, 185, 185), (61, 220, 132)
FPS, SR = 30, 24000
BASE = '/home/claude/film_autostart'; D = BASE + '/build'; os.makedirs(D + '/tts', exist_ok=True)
M = json.load(open(BASE + '/manifest.json'))
V = {}
for line in open(HERE + '/script_autostart.md', encoding='utf-8'):
    if re.match(r'\| \d+ \|', line):
        c = [x.strip() for x in line.strip().strip('|').split('|')]; V[c[1]] = c[3]
ORDER = ['intro', 'off', 'phone', 'restart', 'pc', 'when', 'know', 'nerd', 'outro']
assert set(ORDER) == set(V), set(ORDER) ^ set(V)
CAP = {
 'off': ("House server off?", "then this is what your phone shows"),
 'phone': ("One tick on the phone", "menu, House server"),
 'restart': ("Another phone switches", "nobody opened the app"),
 'pc': ("The same tick on a PC", "Linux, Windows and Mac"),
}
M['restart'] = M.pop('couch')


def fit(d, text, f, w=1000):
    while d.textlength(text, font=f) > w and f.size > 20: f = f.font_variant(size=f.size - 2)
    return f


def centered(d, y, text, f, fill):
    f = fit(d, text, f); d.text(((1080 - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)


def card(lines, path, extra=None, upto=None):
    im = Image.new('RGB', (1080, 1920), (14, 21, 37)); d = ImageDraw.Draw(im)
    hs = [(f.getbbox(t)[3] if t else 0) + g for t, f, c, g in lines]; y = (1920 - sum(hs)) / 2 - 40
    for i, ((t, f, c, g), h) in enumerate(zip(lines, hs)):
        y += g
        if t: centered(d, y, t, f, c if upto is None or i < upto else (52, 62, 86))   # lines light up with the voice
        y += h - g
    if extra: extra(d)
    im.save(path, quality=95)


B, S, Rg = font('Bold', 92), font('SemiBold', 58), font('Medium', 48)


STEPS = {'intro': [1, 1, 1, 2], 'when': [1, 1, 1, 2], 'know': [1, 2, 2, 2], 'nerd': [1, 1, 1, 1, 1]}
NIGHT, DIM = (14, 21, 37), (52, 62, 86)


def house(k, path):   # 0 dark, 1 light, 2 who?, 3 the server is on
    im = Image.new('RGB', (2160, 3840), NIGHT if k else (6, 9, 18)); d = ImageDraw.Draw(im); lit = k > 0
    for x, y, r in ((260, 300, 7), (700, 180, 5), (1500, 260, 6), (1900, 520, 8), (420, 760, 5), (1750, 860, 5)): d.ellipse([x - r, y - r, x + r, y + r], fill=(150, 160, 190))
    d.rectangle([0, 3080, 2160, 3840], fill=(10, 15, 27) if lit else (4, 6, 12))
    wall, roof = ((42, 55, 88), (120, 66, 52)) if lit else ((20, 27, 45), (45, 28, 26))
    d.rectangle([430, 1950, 1730, 3100], fill=wall); d.polygon([(300, 1980), (1080, 1330), (1860, 1980)], fill=roof)
    win = (255, 205, 96) if lit else (9, 13, 24)
    for x, y in ((560, 2130), (1270, 2130), (560, 2600)):
        if lit: d.rounded_rectangle([x - 26, y - 26, x + 356, y + 326], 40, fill=(96, 84, 66))
        d.rounded_rectangle([x, y, x + 330, y + 300], 18, fill=win); d.rectangle([x + 157, y, x + 173, y + 300], fill=wall); d.rectangle([x, y + 142, x + 330, y + 158], fill=wall)
    d.rounded_rectangle([1290, 2570, 1610, 3100], 18, fill=(104, 62, 40) if lit else (30, 20, 18)); d.ellipse([1545, 2830, 1580, 2865], fill=(230, 190, 90) if lit else (60, 50, 40))
    if k == 0: d.polygon([(1130, 700), (900, 1130), (1060, 1130), (980, 1500), (1290, 1010), (1110, 1010), (1230, 700)], fill=(255, 214, 90))
    if k >= 2:   # the server under the roof
        c = (39, 174, 96) if k == 3 else (110, 120, 145); d.ellipse([920, 1590, 1240, 1910], fill=c, outline=(255, 255, 255), width=12)
        if k == 3: d.polygon([(1080, 1650), (985, 1740), (1015, 1740), (1015, 1840), (1145, 1840), (1145, 1740), (1175, 1740)], fill='white')
        else: f = font('Bold', 230); d.text((1080 - d.textlength('?', font=f) / 2, 1610), '?', font=f, fill='white')
    im = im.resize((1080, 1920), Image.LANCZOS); d = ImageDraw.Draw(im)
    t = [("The power", "was out"), ("Now it", "is back"), ("Who turns the", "house server on?"), ("Nobody has to:", "it starts by itself")][k]
    centered(d, 90, t[0], font('Bold', 104), AMBER if k < 3 else GREEN); centered(d, 215, t[1], font('Bold', 104), AMBER if k < 3 else GREEN)
    centered(d, 1700, "Shelly & Tasmota Scan & Control", font('SemiBold', 50), GREY if k < 3 else AMBER)
    im.save(path, quality=95)


def handset(k, path):   # the server phone: 0 off and charging, 1 starts, 2 lock screen, 3 notification
    S2 = 2; im = Image.new('RGB', (2160, 3840), NIGHT); d = ImageDraw.Draw(im)
    d.rounded_rectangle([460, 860, 1700, 3480], 150, fill=(200, 206, 218)); d.rounded_rectangle([500, 900, 1660, 3440], 120, fill=(8, 10, 16) if k < 2 else (24, 38, 70))
    d.rounded_rectangle([1040, 3480, 1120, 3840], 20, fill=(235, 235, 235)); d.rounded_rectangle([1000, 3470, 1160, 3580], 24, fill=(235, 235, 235))
    def mid(y, t, f, c): d.text((1080 - d.textlength(t, font=f) / 2, y), t, font=f, fill=c)
    if k == 0:
        d.rounded_rectangle([930, 1900, 1230, 2420], 40, outline=(200, 210, 225), width=16); d.rectangle([1020, 1850, 1140, 1900], fill=(200, 210, 225)); d.rounded_rectangle([960, 2240, 1200, 2390], 20, fill=(61, 220, 132))
        d.polygon([(1110, 1960), (1000, 2160), (1070, 2160), (1040, 2330), (1170, 2110), (1090, 2110), (1150, 1960)], fill=(255, 214, 90))
    if k == 1:
        for a in range(12):
            import math; x, y = 1080 + 170 * math.cos(a * math.pi / 6), 2050 + 170 * math.sin(a * math.pi / 6); v = 60 + a * 16; d.ellipse([x - 26, y - 26, x + 26, y + 26], fill=(v, v, v))
        mid(2330, "Starting…", font('Medium', 110), (225, 230, 240))
    if k == 2:
        mid(1240, "19:12", font('Medium', 330), 'white'); mid(1640, "Wednesday 30 December", font('Medium', 84), (205, 214, 232))
        d.arc([940, 2480, 1220, 2800], 180, 360, fill='white', width=36); d.rounded_rectangle([900, 2640, 1260, 2920], 40, fill='white'); d.ellipse([1050, 2740, 1110, 2800], fill=(24, 38, 70))
        mid(3010, "Unlock it once", font('SemiBold', 104), (255, 190, 80))
    if k == 3:
        d.text((600, 970), "19:12", font=font('SemiBold', 74), fill='white')
        d.rounded_rectangle([560, 1130, 1600, 1530], 70, fill=(245, 246, 250), outline=(255, 179, 0), width=16); d.ellipse([620, 1230, 800, 1410], fill=(39, 174, 96)); d.polygon([(710, 1262), (650, 1318), (670, 1318), (670, 1378), (750, 1378), (750, 1318), (770, 1318)], fill='white')
        d.text((850, 1215), "House server on", font=font('Bold', 88), fill=(20, 24, 34)); d.text((850, 1335), "http://10.10.100.118:8800", font=font('Medium', 58), fill=(80, 86, 100))
        for y in (2350, 2720):
            for x in range(4): d.rounded_rectangle([620 + x * 250, y, 790 + x * 250, y + 170], 46, fill=[(82, 110, 168), (140, 100, 160), (70, 140, 120), (170, 120, 80)][(x + y // 370) % 4])
    im = im.resize((1080, 1920), Image.LANCZOS); d = ImageDraw.Draw(im)
    t = [("The power is back", "the phone charges again"), ("The phone starts", "that takes a minute"), ("Unlock it once", "a phone without a lock skips this"), ("House server on", "nobody opened the app")][k]
    centered(d, 110, t[0], font('Bold', 92), GREEN if k == 3 else AMBER); centered(d, 240, t[1], font('Medium', 48), GREY)
    im.save(path, quality=95)


for k in range(4): house(k, f'{D}/intro_{k}.jpg'); handset(k, f'{D}/hs_{k}.jpg')
WHEN = [("When does it start?", font('Bold', 88), AMBER, 0),
        ("Android phone", S, WHITE, 90), ("when you unlock it once", S, GREEN, 14),
        ("Windows, Mac, Linux", S, WHITE, 90), ("when you log in", S, GREEN, 14),
        ("Raspberry Pi", S, WHITE, 90), ("as soon as it has power", S, GREEN, 14)]
for k, u in enumerate((1, 3, 5, None)): card(WHEN, f'{D}/when_{k}.jpg', upto=u)
KNOW = [("Good to know", B, AMBER, 0),
        ("A PC that sleeps?", S, WHITE, 100), ("no house server: switch sleep off", S, GREEN, 16),
        ("PC off after a power cut?", S, WHITE, 90), ("BIOS: Restore on AC Power Loss", S, GREEN, 16),
        ("You turned it off yourself?", S, WHITE, 90), ("then it stays off", S, GREEN, 16)]
for k, u in enumerate((1, 3, 5, None)): card(KNOW, f'{D}/know_{k}.jpg', upto=u)


def term(k, path):
    im = Image.new('RGB', (1080, 1920), NIGHT); d = ImageDraw.Draw(im); mono = lambda n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', n)
    centered(d, 130, "For the terminal", font('Bold', 96), AMBER); centered(d, 260, "Linux and Mac; Windows is almost the same", font('Medium', 44), GREY)
    d.rounded_rectangle([40, 420, 1040, 1330], 22, fill=(30, 30, 30)); d.rounded_rectangle([40, 420, 1040, 490], 22, fill=(62, 62, 62)); d.rectangle([40, 465, 1040, 490], fill=(62, 62, 62)); d.text((400, 436), "lubèrth@mint: ~", font=mono(28), fill=(225, 225, 225))
    L = [(1, '$ python3 scan-control.py \\', WHITE), (1, '      --autostart on', (255, 205, 96)), (2, 'Start by itself: ON, when you log in', GREEN), (2, '', WHITE), (3, '$ python3 scan-control.py \\', WHITE), (3, '      --stop', (255, 205, 96)), (3, 'Stopped.', GREEN), (3, '', WHITE)]
    y = 540
    for n, t, c in L:
        if k >= n: d.text((76, y), t, font=mono(40), fill=c); y += 78
    if k < 3: d.rectangle([76, y + 4, 100, y + 50], fill=WHITE)
    if k == 4: centered(d, 1430, "All commands, every system:", S, WHITE); centered(d, 1530, "What works? page", font('Bold', 76), GREEN); centered(d, 1650, "House server: start by itself", font('SemiBold', 54), GREEN)
    im.save(path, quality=95)


for k in range(5): term(k, f'{D}/nerd_{k}.jpg')
card([("Try it: live demo", font('Bold', 84), AMBER, 0), ("ldijkman.github.io/", S, WHITE, 40), ("Tasmota-android-test", S, WHITE, 16),
      ("Free · no ads · no cloud", font('Bold', 62), GREEN, 110), ("app 29.67 · PC 1.43 or newer", Rg, GREY, 24),
      ("Made by Lubèrth Dijkman", S, WHITE, 120),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')


def framed(shot, cap, out):
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, cap[0], font('Bold', 60), AMBER); centered(d, 150, cap[1], font('Medium', 40), GREY)
    im.paste(Image.open(shot).convert('RGB').resize((1080, 1680)), (0, 240)); d.rectangle([0, 236, 1080, 241], fill=AMBER)
    im.save(out, quality=92)


# poster: the lit house with the green server
im = Image.new('RGB', (1080, 1350), NIGHT); d = ImageDraw.Draw(im); im.paste(Image.open(f'{D}/intro_3.jpg').crop((0, 560, 1080, 1560)), (0, 400))
centered(d, 50, "House server", font('Bold', 120), AMBER); centered(d, 190, "starts by itself", font('Bold', 120), GREEN); centered(d, 345, "after a restart or a power cut", font('SemiBold', 56), WHITE)
im.resize((432, 540), Image.LANCZOS).save(BASE + '/poster-house-server-autostart.jpg', quality=90); im.save(f'{D}/poster_src.jpg')
if os.environ.get('STILLS'): [framed(f, CAP[n], f'{D}/{n}_{j:02d}.jpg') for n in CAP for j, (f, _) in enumerate(M[n])]; sys.exit()

LEAD, TAIL, GAP = 0.35, 0.65, 0.18
def say(sent):
    f = D + '/tts/' + hashlib.sha1(('full0.92|' + sent).encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f, kokoro_tts.speak(sent, speed=0.92).astype(np.float32))
    return np.load(f)
audio, durs, sents = [], {}, {}
for name in ORDER:
    lead = LEAD
    ss = [say(x) for x in re.split(r'(?<=[.!?])\s+', V[name].strip())]; sents[name] = [len(x) / SR for x in ss]
    a = np.concatenate([np.concatenate([x, np.zeros(int(SR * GAP), np.float32)]) for x in ss])[:-int(SR * GAP)]
    dur = round((lead + len(a) / SR + TAIL + (1.5 if name == 'outro' else 0)) * FPS) / FPS
    buf = np.zeros(int(round(dur * SR)), dtype=np.float32); s0 = int(lead * SR); buf[s0:s0 + len(a)] = a
    audio.append(buf); durs[name] = dur; print(name, round(dur, 1), [round(x, 1) for x in sents[name]], flush=True)
kokoro_tts.save(f'{D}/voice.wav', np.concatenate(audio)); print('total', round(sum(durs.values()), 1))

ENC = ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS)]
parts = []
for i, name in enumerate(ORDER):
    dur = durs[name]
    if os.environ.get('REDO') and name not in os.environ['REDO'].split(',') and os.path.exists(f'{D}/{i:02d}_{name}.mp4'): parts.append(f'{D}/{i:02d}_{name}.mp4'); continue
    if name in STEPS:
        st, n0, items = sents[name], 0, []
        assert sum(STEPS[name]) == len(st), (name, len(st))
        for k, c in enumerate(STEPS[name]):
            items.append((f'{D}/{name}_{k}.jpg', sum(st[n0:n0 + c]) + GAP * c + (LEAD if k == 0 else 0))); n0 += c
        items[-1] = (items[-1][0], dur - sum(t for _, t in items[:-1]))
    elif name in ('intro', 'outro'): items = [(f'{D}/{name}.jpg', dur)]
    else:
        # CUES: shot number (in the scene) that starts with sentence k; the shots in between share that time by weight
        shots, items, cue = M[name], [], CUES.get(name) if (CUES := json.load(open(HERE + '/cues_autostart.json'))) else None
        out = []
        for j, (f, w) in enumerate(shots): o = f'{D}/{name}_{j:02d}.jpg'; framed(f, CAP[name], o); out.append((o, w))
        if name == 'restart': out = [(f'{D}/hs_{k}.jpg', 1) for k in range(4)] + out   # drawings first
        cue = cue or {'0': 0}; ks = sorted((int(k), v) for k, v in cue.items())
        t_at = lambda s: 0 if s == 0 else LEAD + sum(sents[name][:s]) + GAP * s
        for q, (k, v) in enumerate(ks):
            t0 = t_at(k); t1 = t_at(ks[q + 1][0]) if q + 1 < len(ks) else dur; seg = out[v:ks[q + 1][1] if q + 1 < len(ks) else None]
            tw = sum(w for _, w in seg); items += [(o, (t1 - t0) * w / tw) for o, w in seg]
    fr = [max(1, round(x * FPS)) for _, x in items]; fr[-1] += round(dur * FPS) - sum(fr); assert min(fr) > 0, name
    lst = f'{D}/{name}.txt'
    with open(lst, 'w') as fh:
        for (f, _), n in zip(items, fr): fh.write(f"file '{f}'\nduration {n / FPS:.6f}\n")
        fh.write(f"file '{items[-1][0]}'\n")
    vf = 'fps=30,format=yuv420p' + (f',fade=out:st={dur - 0.8:.3f}:d=0.8' if name == 'outro' else '')
    tmp, o = f'{D}/{name}.tmp.mp4', f'{D}/{i:02d}_{name}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', vf, '-t', f'{dur:.4f}'] + ENC + [tmp], check=True)
    os.replace(tmp, o); parts.append(o)
with open(f'{D}/all.txt', 'w') as fh:
    for p in parts: fh.write(f"file '{p}'\n")
final = BASE + '/shelly-tasmota-house-server-autostart.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8), '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final); print('ok', final)
