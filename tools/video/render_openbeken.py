import json, os, re, subprocess, sys, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts   # Kokoro v1.0 (af_heart) on onnxruntime

# Voice + frames + mp4 for "OpenBeken schedules" (app 28.79). Shots + data come from film_openbeken.py.
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
AMBER, WHITE, GREY = (240, 166, 48), (240, 240, 240), (185, 185, 185)
FPS, SR = 30, 24000
BASE = '/home/claude/film_obk'
D = BASE + '/build'
os.makedirs(D, exist_ok=True)
M = json.load(open(BASE + '/manifest.json')); DATA = json.load(open(BASE + '/data.json'))

V = {
 'intro': "Tasmota and Shelly Scan and Control, by Loo-bairt Dike-mun. New in version twenty-eight seventy-nine: schedules for OpenBeken.",
 'what': "OpenBeken is free firmware for cheap Wi-Fi plugs and lamps, like the LSC plugs from Action. No cloud. Everything stays on your own Wi-Fi.",
 'card': "The app sees that the plug runs OpenBeken, and shows its version on the card. Tap the clock to open the schedules.",
 'make': "It is the same schedule screen as for Tasmota and Shelly. On at seven, off at half past eight, Monday to Friday. And on fifteen minutes before sunset, off at eleven, every day.",
 'save': "Tap Save. The app writes your schedules into the plug's own start-up file, autoexec dot bat, at the top. Your own lines in that file stay as they are.",
 'cut': "Now pull the plug out, and put it back in. OpenBeken reads the file when it starts, so the schedules are back. They run on the plug itself, so your phone can be off.",
 'time': "Summer time and winter time are handled too. And when the plug has no time from the internet yet, the app tells you.",
 'testers': "I tested this on a simulated plug. Do you have an OpenBeken plug? Please try it, and tell me how it went, on GitHub Discussions.",
 'outro': "Try it yourself in the live demo on the website. The app is free: no cloud, no ads. Made by Loo-bairt Dike-mun. Built together with Claude, by Anthropic.",
}
ORDER = ['intro', 'what', 'card', 'make', 'save', 'cut', 'time', 'testers', 'outro']
CAP = {
 'card': ("OpenBeken on the card", "its version on the card  ·  tap the clock"),
 'make': ("Same schedule screen", "fixed times, sunrise, sunset, days"),
 'save': ("Saved in the plug", "its own start-up file: autoexec.bat"),
 'cut': ("Power cut? Still there", "OpenBeken runs autoexec.bat at start"),
 'time': ("Summer and winter time", "and a warning when the plug has no time"),
}


def fit(d, text, f, w=1000):
    while d.textlength(text, font=f) > w and f.size > 20: f = f.font_variant(size=f.size - 2)
    return f


def centered(d, y, text, f, fill):
    f = fit(d, text, f); w = d.textlength(text, font=f)
    d.text(((1080 - w) / 2, y), text, font=f, fill=fill)


def card(lines, path):
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    hs = [(f.getbbox(t)[3] if t else 0) + g for t, f, c, g in lines]
    y = (1920 - sum(hs)) / 2 - 40
    for (t, f, c, g), h in zip(lines, hs):
        y += g
        if t: centered(d, y, t, f, c)
        y += h - g
    im.save(path, quality=95)


B, S, Rg = font('Bold', 84), font('SemiBold', 58), font('Medium', 50)
card([("Tasmota & Shelly", B, AMBER, 0), ("Scan & Control", B, AMBER, 22),
      ("New: OpenBeken schedules", font('Bold', 64), WHITE, 120), ("app 28.79", Rg, GREY, 30),
      ("by Lubèrth Dijkman", font('SemiBold', 50), AMBER, 110)], f'{D}/intro.jpg')
card([("OpenBeken", B, AMBER, 0), ("free firmware for cheap", S, WHITE, 90), ("Wi-Fi plugs and lamps", S, WHITE, 18),
      ("like the LSC plugs from Action", Rg, GREY, 80), ("no cloud", Rg, GREY, 70), ("everything stays on your own Wi-Fi", Rg, GREY, 22)], f'{D}/what.jpg')
card([("Testers wanted", B, AMBER, 0), ("tested on a simulated plug", Rg, GREY, 60),
      ("Have an OpenBeken plug?", S, WHITE, 100), ("Please try it and tell me", S, WHITE, 22),
      ("GitHub Discussions", Rg, GREY, 100), ("github.com/ldijkman/", S, WHITE, 18), ("Tasmota-android-test", S, WHITE, 16)], f'{D}/testers.jpg')
card([("Free · no cloud · no ads", font('Bold', 66), AMBER, 0),
      ("Website", Rg, GREY, 110), ("ldijkman.github.io/", S, WHITE, 18), ("Tasmota-android-test", S, WHITE, 16),
      ("Live demo", Rg, GREY, 80), (".../Tasmota-android-test/demo", S, WHITE, 18), ("has an LSC plug with OpenBeken", Rg, GREY, 18),
      ("Made by Lubèrth Dijkman", S, WHITE, 100),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')


# ---- terminal pictures (Linux Mint look), same size as a screenshot: 1080 x 1680
def term(title, rows, path):
    """rows: (text, colour); long lines wrap"""
    im = Image.new('RGB', (1080, 1680), (14, 21, 37)); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 30, 60, 1050, 1620
    d.rounded_rectangle([x0, y0, x1, y1], 18, fill=(30, 30, 30), outline=(70, 70, 70), width=2)
    d.rounded_rectangle([x0, y0, x1, y0 + 64], 18, fill=(47, 47, 47)); d.rectangle([x0, y0 + 40, x1, y0 + 64], fill=(47, 47, 47))
    tf = font('SemiBold', 30); w = d.textlength(title, font=tf); d.text(((1080 - w) / 2, y0 + 15), title, font=tf, fill=(225, 225, 225))
    d.ellipse([x1 - 52, y0 + 17, x1 - 22, y0 + 47], fill=(74, 143, 224))
    mf = ImageFont.truetype(MONO, 31); cw = d.textlength('M', font=mf); per = int((x1 - x0 - 50) / cw)
    y = y0 + 92
    for text, col in rows:
        first, rest = text[:per], text[per:]
        d.text((x0 + 25, y), first, font=mf, fill=col); y += 44
        while rest:   # wrapped part, indented by 2
            d.text((x0 + 25 + cw * 2, y), rest[:per - 2], font=mf, fill=col); rest = rest[per - 2:]; y += 44
    im.save(path, quality=95)

G, Wt, Gy, Y, BL = (138, 226, 52), (225, 225, 225), (140, 140, 140), (240, 198, 116), (114, 159, 207)
def colour(l):
    return Gy if l.startswith('//') else G if l.startswith('addClockEvent') else Wt
P = 'lubèrth@lsc-plug:~$ '
rows = [(P + 'cat autoexec.bat', BL)] + [(l, colour(l)) for l in DATA['autoexec'].strip().split('\n')] + [('', Wt), ('// your own lines stay below', Y)]
term('lsc-plug: ~/autoexec.bat', rows, f'{D}/TERM_AUTOEXEC.jpg')
term('lsc-plug: power cut', [('# plug out ... OpenBeken forgets its clock events', Y), (P + 'listClockEvents', BL), ('0 events', Wt)], f'{D}/TERM_EMPTY.jpg')
term('lsc-plug: started again', [('# plug in: OpenBeken runs autoexec.bat', Y), (P + 'listClockEvents', BL)] + [(e, G) for e in DATA['after']]
     + [('', Wt), ('# the schedules are back, on the plug itself', Y)], f'{D}/TERM_BACK.jpg')

CT, CS = font('Bold', 60), font('Medium', 40)
def framed(shot, cap, out):
    t, s = cap
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, t, CT, AMBER); centered(d, 150, s, CS, GREY)
    src = f'{D}/{shot}.jpg' if shot.startswith('TERM_') else shot
    im.paste(Image.open(src).convert('RGB').resize((1080, 1680)), (0, 240))
    d.rectangle([0, 236, 1080, 241], fill=AMBER)
    im.save(out, quality=92)

# ---- voice
LEAD, TAIL, GAP = 0.35, 0.65, 0.18
os.makedirs(D + '/tts', exist_ok=True)
def say(sent):
    f = D + '/tts/' + hashlib.sha1(('0.9|' + sent).encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f, kokoro_tts.speak(sent, speed=0.9).astype(np.float32))
    return np.load(f)
audio, durs = [], {}
for name in ORDER:
    lead = 0.15 if name == 'intro' else LEAD
    ss = [say(x) for x in re.split(r'(?<=[.!?])\s+', V[name].strip())]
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
    if name in ('intro', 'what', 'testers', 'outro'):
        items = [(f'{D}/{name}.jpg', dur)]
    else:
        shots = M[name]; tw = sum(w for _, w in shots); items = []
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
final = BASE + '/shelly-tasmota-openbeken-schedules.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/video_only.mp4', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8),
                '-shortest', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final)
# poster: top 1080x1350 of the schedule screen (no tap ring) -> 432x540
framed(M['poster'], ("OpenBeken schedules", "like Tasmota and Shelly, kept in the plug"), f'{D}/poster_src.jpg')
Image.open(f'{D}/poster_src.jpg').crop((0, 0, 1080, 1350)).resize((432, 540), Image.LANCZOS).save(BASE + '/poster-openbeken-schedules.jpg', quality=88)
print('ok', final)
