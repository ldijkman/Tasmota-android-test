import hashlib, json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts

# Voice + frames + mp4 for the LSC / Tuya how-to. Shots: film_lsc.py; voice text: script_lsc.md; real lamp screenshots: BASE/real/lamp*.png. STILLS=1: pictures only.
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(HERE))
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY, GREEN = (240, 166, 48), (240, 240, 240), (185, 185, 185), (61, 220, 132)
FPS, SR = 30, 24000
BASE = '/home/claude/film_lsc'; D = BASE + '/build'; os.makedirs(D + '/tts', exist_ok=True)
M = json.load(open(BASE + '/manifest.json'))
V = {}
for line in open(HERE + '/script_lsc.md', encoding='utf-8'):
    if re.match(r'\| \d+ \|', line):
        c = [x.strip() for x in line.strip().strip('|').split('|')]; V[c[1]] = c[3]
ORDER = ['intro', 'need', 'lscapp', 'code', 'paste', 'scan', 'add', 'use', 'sched', 'real', 'know', 'outro']
assert set(ORDER) == set(V), set(ORDER) ^ set(V)
CAP = {
 'lscapp': ("1. First in the LSC app", "+  ›  Add device"),
 'code': ("2. Get your User Code", "Profile  ›  gear  ›  Account and Security"),
 'paste': ("3. Our app: LSC / Tuya", "menu  ›  LSC / Tuya  ›  paste the code"),
 'scan': ("4. Scan the QR code", "with the LSC app:  +  ›  Scan QR code"),
 'add': ("5. Add", "the key comes from Tuya, only once"),
 'use': ("A card like all the others", "over your own Wi-Fi, no cloud"),
 'sched': ("Schedules", "kept inside the plug or lamp"),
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


card([("", Rg, GREY, 420), ("LSC Smart Connect", font('Bold', 104), AMBER, 0), ("from Action, in our free app", S, WHITE, 40), ("how to, step by step", S, WHITE, 14),
      ("plugs · lamps · also Tuya", Rg, GREY, 80),
      ("Tasmota & Shelly Scan & Control", font('SemiBold', 46), AMBER, 90), ("free, by Lubèrth Dijkman", font('SemiBold', 46), AMBER, 16)], f'{D}/intro.jpg', lamp)
STEPS = {'need': [2, 1, 1, 2], 'real': [2, 1, 2], 'know': [3, 2, 1, 1, 2]}
NEED = [("What do you need?", B, AMBER, 0),
        ("Plug or lamp from Action", S, WHITE, 100), ("with Wi-Fi on the box", S, GREEN, 16),
        ("LSC Smart Connect app", S, WHITE, 90), ("to set it up", S, WHITE, 16),
        ("Our free Android app", S, WHITE, 90), ("version 29.32 or newer", S, GREEN, 16),
        ("Tuya Smart or Smart Life app:", Rg, GREY, 90), ("the same steps", Rg, GREY, 16)]
for k, u in enumerate((3, 5, 7, None)): card(NEED, f'{D}/need_{k}.jpg', upto=u)
KNOW = [("Good to know", B, AMBER, 0),
        ("Internet: only to add a device", S, WHITE, 90), ("after that: your own Wi-Fi", S, GREEN, 16),
        ("Set up again in the LSC app?", S, WHITE, 80), ("Add it here again: new key", S, GREEN, 16),
        ("Zigbee, Bluetooth: not possible", S, WHITE, 80),
        ("LSC cameras: need the cloud", S, WHITE, 80),
        ("It is a test:", S, (255, 110, 90), 80), ("use it at your own risk", S, (255, 110, 90), 16)]
for k, u in enumerate((3, 5, 6, 7, None)): card(KNOW, f'{D}/know_{k}.jpg', upto=u)
for k in range(3):   # the real lamp, 3 screenshots of Lubèrth
    im = Image.new('RGB', (1080, 1920), (14, 21, 37)); d = ImageDraw.Draw(im)
    centered(d, 70, "Real: my own LSC lamp", font('Bold', 72), AMBER); centered(d, 170, "Off time 01:10, kept in the lamp", font('Medium', 44), GREY)
    for q, (t, u) in enumerate((("01:10:06", "still on, 100 %"), ("01:10:16", "1 %"), ("01:15:40", "off"))):
        if q > k: continue
        y = 270 + q * 535; d.text((60, y), t, font=font('Bold', 56), fill=AMBER); d.text((1020 - d.textlength(u, font=font('SemiBold', 50)), y + 4), u, font=font('SemiBold', 50), fill=WHITE)
        p = Image.open(f'{BASE}/real/lamp{q}.png').convert('RGB'); im.paste(p.resize((840, round(p.height * 840 / p.width)), Image.LANCZOS), (120, y + 78))
    im.save(f'{D}/real_{k}.jpg', quality=95)
card([("Free · no ads · no account with us", font('Bold', 62), AMBER, 0),
      ("Website", Rg, GREY, 110), ("ldijkman.github.io/", S, WHITE, 18), ("Tasmota-android-test", S, WHITE, 16),
      ("Live demo: try everything", Rg, GREY, 80), (".../Tasmota-android-test/demo", S, WHITE, 18),
      ("Made by Lubèrth Dijkman", S, WHITE, 120),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')


def framed(shot, cap, out):
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, cap[0], font('Bold', 60), AMBER); centered(d, 150, cap[1], font('Medium', 40), GREY)
    im.paste(Image.open(shot).convert('RGB').resize((1080, 1680)), (0, 240)); d.rectangle([0, 236, 1080, 241], fill=AMBER)
    im.save(out, quality=92)


# poster: title + the two real cards
im = Image.new('RGB', (1080, 1350), (14, 21, 37)); d = ImageDraw.Draw(im)
centered(d, 60, "LSC Smart Connect", font('Bold', 100), AMBER); centered(d, 190, "from Action, in our free app", font('SemiBold', 56), WHITE); centered(d, 270, "how to, step by step", font('Medium', 46), GREY)
y = 370
for n in ('plug', 'lamp0'):
    p = Image.open(f'{BASE}/real/{n}.png').convert('RGB'); p = p.resize((960, round(p.height * 960 / p.width)), Image.LANCZOS); im.paste(p, (60, y)); y += p.height + 30
im.resize((432, 540), Image.LANCZOS).save(BASE + '/poster-lsc-howto.jpg', quality=90); im.save(f'{D}/poster_src.jpg')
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
        shots, items, cue = M[name], [], CUES.get(name) if (CUES := json.load(open(HERE + '/cues_lsc.json'))) else None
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
final = BASE + '/shelly-tasmota-lsc-action.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8), '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final); print('ok', final)
