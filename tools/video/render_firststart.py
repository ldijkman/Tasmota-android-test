import hashlib, json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts

# Voice + frames + mp4 for the First start video. Shots: film_firststart.py; voice text: script_firststart.md. STILLS=1: pictures only.
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(HERE))
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY, GREEN = (240, 166, 48), (240, 240, 240), (185, 185, 185), (61, 220, 132)
FPS, SR = 30, 24000
BASE = '/home/claude/film_first'; D = BASE + '/build'; os.makedirs(D + '/tts', exist_ok=True)
M = json.load(open(BASE + '/manifest.json'))
V = {}
for line in open(HERE + '/script_firststart.md', encoding='utf-8'):
    if re.match(r'\| \d+ \|', line):
        c = [x.strip() for x in line.strip().strip('|').split('|')]; V[c[1]] = c[3]
ORDER = ['intro', 'need', 'wifi', 'scan', 'switch', 'name', 'group', 'swipe', 'sched', 'new', 'hue', 'ikea', 'help', 'outro']
assert set(ORDER) == set(V), set(ORDER) ^ set(V)
CAP = {
 'wifi': ("1. Your Wi-Fi", "tap it to choose another one"),
 'scan': ("2. Scan network", "about 10 seconds, only once"),
 'switch': ("3. Switch your lamps", "orange pencil = more or less text"),
 'name': ("4. Give it a name", "pencil  ›  small pencil on the card"),
 'group': ("5. A group for every room", "+ New group, then drag the six dots"),
 'swipe': ("6. Swipe", "list  ·  tiles  ·  scenes"),
 'sched': ("7. Schedules", "the switch keeps them itself"),
 'new': ("A brand-new switch?", "menu  ›  Find new devices"),
 'hue': ("Philips Hue", "menu  ›  Philips Hue"),
 'ikea': ("IKEA", "menu  ›  IKEA DIRIGERA"),
 'help': ("Need help?", "menu  ›  Tips"),
}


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


def lamp(d):   # our amber lamp, lit
    x, y = 540, 470
    for r, a in ((230, 26), (190, 40), (150, 60)): d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(n + (AMBER[i] - n) * a / 255) for i, n in enumerate((14, 21, 37))))
    d.ellipse([x - 95, y - 120, x + 95, y + 70], fill=AMBER); d.polygon([(x - 62, y + 30), (x + 62, y + 30), (x + 44, y + 100), (x - 44, y + 100)], fill=AMBER)
    for k in range(2): d.rounded_rectangle([x - 42, y + 112 + k * 26, x + 42, y + 128 + k * 26], 8, fill=GREY)


card([("", Rg, GREY, 420), ("First start", font('Bold', 116), AMBER, 0), ("your lamps in the app,", S, WHITE, 50), ("step by step", S, WHITE, 14),
      ("Tasmota · Shelly", Rg, GREY, 80), ("Philips Hue · IKEA", Rg, GREY, 14),
      ("Tasmota & Shelly Scan & Control", font('SemiBold', 46), AMBER, 90), ("free, by Lubèrth Dijkman", font('SemiBold', 46), AMBER, 16)], f'{D}/intro.jpg', lamp)
STEPS = {'need': [2, 1, 1]}
NEED = [("Before you start", B, AMBER, 0),
        ("Phone and switches", S, WHITE, 100), ("on the same Wi-Fi", S, GREEN, 16),
        ("not on the guest network", S, WHITE, 90), ("not on mobile data", S, WHITE, 16),
        ("no account", S, WHITE, 90), ("no password for the app", S, WHITE, 16)]
for k, u in enumerate((3, 5, None)): card(NEED, f'{D}/need_{k}.jpg', upto=u)
card([("Free · no cloud · no account", font('Bold', 62), AMBER, 0),
      ("Website", Rg, GREY, 110), ("ldijkman.github.io/", S, WHITE, 18), ("Tasmota-android-test", S, WHITE, 16),
      ("Live demo: try everything", Rg, GREY, 80), (".../Tasmota-android-test/demo", S, WHITE, 18),
      ("Made by Lubèrth Dijkman", S, WHITE, 120),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')


def framed(shot, cap, out):
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, cap[0], font('Bold', 60), AMBER); centered(d, 150, cap[1], font('Medium', 40), GREY)
    im.paste(Image.open(shot).convert('RGB').resize((1080, 1680)), (0, 240)); d.rectangle([0, 236, 1080, 241], fill=AMBER)
    im.save(out, quality=92)


framed(M['poster'][0][0], ("First start", "scan · groups · Hue · IKEA"), f'{D}/poster_src.jpg')
Image.open(f'{D}/poster_src.jpg').crop((0, 0, 1080, 1350)).resize((432, 540), Image.LANCZOS).save(BASE + '/poster-first-start.jpg', quality=88)
if os.environ.get('STILLS'): sys.exit()

LEAD, TAIL, GAP = 0.35, 0.65, 0.18
def say(sent):
    f = D + '/tts/' + hashlib.sha1(('0.9|' + sent).encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f, kokoro_tts.speak(sent, speed=0.9).astype(np.float32))
    return np.load(f)
audio, durs, sents = [], {}, {}
for name in ORDER:
    lead = 0.15 if name == 'intro' else LEAD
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
    if name in STEPS:
        st, n0, items = sents[name], 0, []
        assert sum(STEPS[name]) == len(st), (name, len(st))
        for k, c in enumerate(STEPS[name]):
            items.append((f'{D}/{name}_{k}.jpg', sum(st[n0:n0 + c]) + GAP * c + (LEAD if k == 0 else 0))); n0 += c
        items[-1] = (items[-1][0], dur - sum(t for _, t in items[:-1]))
    elif name in ('intro', 'outro'): items = [(f'{D}/{name}.jpg', dur)]
    else:
        # CUES: shot number (in the scene) that starts with sentence k; the shots in between share that time by weight
        shots, items, cue = M[name], [], CUES.get(name) if (CUES := json.load(open(HERE + '/cues_firststart.json'))) else None
        out = []
        for j, (f, w) in enumerate(shots): o = f'{D}/{name}_{j:02d}.jpg'; framed(f, CAP[name], o); out.append((o, w))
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
final = BASE + '/shelly-tasmota-first-start.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8), '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final); print('ok', final)
