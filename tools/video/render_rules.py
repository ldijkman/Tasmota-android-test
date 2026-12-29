import hashlib, json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts

# Voice + frames + mp4 for the Rules video. Shots: film_rules.py; voice text: script_rules.md. STILLS=1: pictures only. REDO=scene: only that scene again.
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(HERE))
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY, GREEN = (240, 166, 48), (240, 240, 240), (185, 185, 185), (61, 220, 132)
FPS, SR = 30, 24000
BASE = '/home/claude/film_rules'; D = BASE + '/build'; os.makedirs(D + '/tts', exist_ok=True)
M = json.load(open(BASE + '/manifest.json'))
V = {}
for line in open(HERE + '/script_rules.md', encoding='utf-8'):
    if re.match(r'\| \d+ \|', line):
        c = [x.strip() for x in line.strip().strip('|').split('|')]; V[c[1]] = c[3]
ORDER = ['intro', 'what', 'sunset', 'wash', 'bath', 'garden', 'list', 'server', 'know', 'outro']
assert set(ORDER) == set(V), set(ORDER) ^ set(V)
CAP = {
 'what': ("When this, then that", "the new Rules screen"),
 'sunset': ("Cosy evening light", "15 minutes after sunset, every day"),
 'wash': ("The laundry is ready", "power use below 5 watts for 3 minutes"),
 'bath': ("Bathroom too damp?", "fan on for 20 minutes"),
 'garden': ("Forgotten garden lights", "on for 2 hours? then off"),
 'list': ("Five small rules", "and the house takes care of itself"),
 'server': ("The house server runs them", "old Android phone, PC or Raspberry Pi"),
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


INTRO = [("What if your house", B, AMBER, 0), ("just did it by itself?", B, AMBER, 16),
         ("Lights on after sunset", S, WHITE, 120), ("A lamp says: laundry is ready", S, WHITE, 50), ("At night, everything off", S, WHITE, 50),
         ("New: Rules", font('Bold', 84), GREEN, 120), ("Tasmota & Shelly Scan & Control", font('SemiBold', 46), AMBER, 30)]


def lit(lines, on, path):   # only these lines are lit
    card([(t, f, c if i in on else (52, 62, 86), g) for i, (t, f, c, g) in enumerate(lines)], path)


for k, n in enumerate((2, 3, 4, 7)): lit(INTRO, set(range(n)) | {5, 6}, f'{D}/intro_{k}.jpg')
STEPS = {'intro': [1, 1, 1, 1], 'know': [2, 2, 2, 1]}
KNOW = [("Good to know", B, AMBER, 0),
        ("Tasmota, Shelly, Hue, IKEA ...", S, WHITE, 100), ("all brands together in one rule", S, GREEN, 16),
        ("Not for heating or frost", S, WHITE, 90), ("a thermostat does that better", S, GREEN, 16),
        ("First real test at home", S, WHITE, 90), ("all off, right on the second", S, GREEN, 16),
        ("Brand new: tell us how it works", S, AMBER, 100)]
for k, u in enumerate((3, 5, 7, None)): card(KNOW, f'{D}/know_{k}.jpg', upto=u)
card([("Try it: live demo", font('Bold', 84), AMBER, 0), ("ldijkman.github.io/", S, WHITE, 40), ("Tasmota-android-test", S, WHITE, 16),
      ("Free · no ads · no cloud", font('Bold', 62), GREEN, 110), ("app 29.57 or newer", Rg, GREY, 24),
      ("Made by Lubèrth Dijkman", S, WHITE, 120),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')


def framed(shot, cap, out):
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, cap[0], font('Bold', 60), AMBER); centered(d, 150, cap[1], font('Medium', 40), GREY)
    im.paste(Image.open(shot).convert('RGB').resize((1080, 1680)), (0, 240)); d.rectangle([0, 236, 1080, 241], fill=AMBER)
    im.save(out, quality=92)


# poster: title + the list with rules
im = Image.new('RGB', (1080, 1350), (14, 21, 37)); d = ImageDraw.Draw(im)
centered(d, 50, "Rules", font('Bold', 150), AMBER); centered(d, 240, "your house does it by itself", font('SemiBold', 64), WHITE)
p = Image.open(M['list'][0][0]).convert('RGB').crop((0, 390, 1080, 1420)); im.paste(p, (0, 350)); d.rectangle([0, 344, 1080, 350], fill=AMBER)
im.resize((432, 540), Image.LANCZOS).save(BASE + '/poster-rules.jpg', quality=90); im.save(f'{D}/poster_src.jpg')
if os.environ.get('STILLS'): framed(M['wash'][4][0], CAP['wash'], f'{D}/chk0.jpg'); sys.exit()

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
        shots, items, cue = M[name], [], CUES.get(name) if (CUES := json.load(open(HERE + '/cues_rules.json'))) else None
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
final = BASE + '/shelly-tasmota-rules.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8), '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final); print('ok', final)
