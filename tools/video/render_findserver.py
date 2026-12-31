import hashlib, json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts

# Voice + frames + mp4 for "Find your house server". Shots: film_findserver.py + his screenshots (real/); voice text: script_findserver.md. STILLS=1: pictures only. REDO=scene: only that scene again.
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(HERE))
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY, GREEN = (240, 166, 48), (240, 240, 240), (185, 185, 185), (61, 220, 132)
FPS, SR = 30, 24000
BASE = '/home/claude/film_findserver'; D = BASE + '/build'; os.makedirs(D + '/tts', exist_ok=True)
M = json.load(open(BASE + '/manifest.json'))
V = {}
for line in open(HERE + '/script_findserver.md', encoding='utf-8'):
    if re.match(r'\| \d+ \|', line):
        c = [x.strip() for x in line.strip().strip('|').split('|')]; V[c[1]] = c[3]
ORDER = ['intro', 'why', 'scan', 'found', 'open', 'who', 'rules', 'icon', 'cams', 'know', 'outro']
assert set(ORDER) == set(V), set(ORDER) ^ set(V)
CAP = {
 'why': ("The rules run on the PC", "but what was its address?"),
 'scan': ("Network scan", "menu, Network scan, Scan"),
 'found': ("Found: House server", "Lubèrth's real phone"),
 'open': ("Open it, type the PIN", "only once on this phone"),
 'who': ("Who shows this page?", "look at the small text, top left"),
 'rules': ("The rules on the PC", "seen and changed on your phone"),
 'icon': ("Its own icon", "on your Android home screen"),
 'cams': ("Finds cameras too", "old phones with Camera Stream"),
}
# his own screenshots: name, first row of the 1680 px window, box, tap
def real(name, y, w, box=None, tap=None, _n=[0]):
    im = Image.open(f'{BASE}/real/{name}.jpg').convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
    if box: d.rounded_rectangle(box, 18, outline=(255, 179, 0), width=8)
    if tap: x, t = tap; d.ellipse([x - 72, t - 72, x + 72, t + 72], fill=(255, 179, 0, 72), outline=(255, 179, 0, 255), width=10)
    _n[0] += 1; f = f'{D}/real_{_n[0]:02d}.jpg'; im.crop((0, y, 1080, y + 1680)).save(f, quality=95); return [f, w]
M['found'] = [real('scan1', 330, 1), real('scan1', 330, 1, (445, 806, 985, 1250)), real('scan2', 600, 1, (445, 1430, 985, 1860))]
M['open'] = [real('scan1', 330, 1, None, (716, 1056)), real('pin', 90, 1), real('pin', 90, 1), real('page', 90, 1.1)]
M['who'] = [real('page', 90, 1), real('page', 90, 1, (34, 394, 760, 450))] + M['who']
def zoom(shot, box, n):   # the small text, large in the middle
    im = Image.open(shot[0]).convert('RGB').resize((1080, 1680)); c = im.crop(box); k = min(960 / c.width, 3); c = c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS)
    x, y = (1080 - c.width) // 2, 640; d = ImageDraw.Draw(im); d.rounded_rectangle([x - 28, y - 44, x + c.width + 28, y + c.height + 44], 26, fill=(17, 17, 17), outline=(255, 179, 0), width=8); im.paste(c, (x, y))
    f = f'{D}/zoom_{n}.jpg'; im.save(f, quality=95); return [f, shot[1]]
M['who'][1:] = [zoom(M['who'][1], (44, 315, 750, 347), 0), zoom(M['who'][2], (44, 134, 250, 164), 1), zoom(M['who'][3], (44, 134, 457, 164), 2)]
M['rules'] = [real('page', 90, 1), real('page', 90, 1, None, (672, 340)), real('rules', 90, 1), real('rules', 90, 1, (38, 744, 1042, 1232)), real('rules', 90, 1, (38, 1254, 1042, 1430)), real('rules', 90, 1, (38, 494, 1042, 722))]
M['icon'] += [real('home', 440, 1, (560, 895, 770, 1205)), real('home', 440, .8, None, (665, 1000)), real('page', 90, 1.2)]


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


INTRO = [("Your house server", B, AMBER, 0), ("runs at home", B, AMBER, 16),
         ("But what was", S, WHITE, 120), ("its address again?", S, WHITE, 16),
         ("Your phone finds it", font('Bold', 84), GREEN, 120), ("Tasmota & Shelly Scan & Control", font('SemiBold', 46), AMBER, 60)]


def lit(lines, on, path):   # only these lines are lit
    card([(t, f, c if i in on else (52, 62, 86), g) for i, (t, f, c, g) in enumerate(lines)], path)


for k, n in enumerate((2, 4, 6)): lit(INTRO, set(range(n)) | {4, 5}, f'{D}/intro_{k}.jpg')
STEPS = {'intro': [1, 1, 2], 'know': [2, 2, 2]}
KNOW = [("Good to know", B, AMBER, 0),
        ("Keep the house server on", S, WHITE, 100), ("off = the rules wait", S, GREEN, 16),
        ("Two house servers?", S, WHITE, 90), ("each rule on only one", S, GREEN, 16),
        ("Not at home? Tailscale", S, WHITE, 90), ("+ one device that shares your network", S, GREEN, 16)]
for k, u in enumerate((3, 5, None)): card(KNOW, f'{D}/know_{k}.jpg', upto=u)
card([("Try it: live demo", font('Bold', 84), AMBER, 0), ("ldijkman.github.io/", S, WHITE, 40), ("Tasmota-android-test", S, WHITE, 16),
      ("Free · no ads · no cloud", font('Bold', 62), GREEN, 110), ("app 29.62 · PC 1.39 or newer", Rg, GREY, 24),
      ("Made by Lubèrth Dijkman", S, WHITE, 120),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')


def framed(shot, cap, out):
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, cap[0], font('Bold', 60), AMBER); centered(d, 150, cap[1], font('Medium', 40), GREY)
    im.paste(Image.open(shot).convert('RGB').resize((1080, 1680)), (0, 240)); d.rectangle([0, 236, 1080, 241], fill=AMBER)
    im.save(out, quality=92)


# poster: title + the found house server
im = Image.new('RGB', (1080, 1350), (14, 21, 37)); d = ImageDraw.Draw(im)
centered(d, 50, "Find your", font('Bold', 120), AMBER); centered(d, 190, "house server", font('Bold', 120), AMBER); centered(d, 350, "forgot the address? just scan", font('SemiBold', 56), WHITE)
p = Image.open(M['found'][1][0]).convert('RGB').crop((0, 370, 1080, 1270)); im.paste(p, (0, 450)); d.rectangle([0, 444, 1080, 450], fill=AMBER)
im.resize((432, 540), Image.LANCZOS).save(BASE + '/poster-find-house-server.jpg', quality=90); im.save(f'{D}/poster_src.jpg')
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
        shots, items, cue = M[name], [], CUES.get(name) if (CUES := json.load(open(HERE + '/cues_findserver.json'))) else None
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
final = BASE + '/shelly-tasmota-find-house-server.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8), '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final); print('ok', final)
