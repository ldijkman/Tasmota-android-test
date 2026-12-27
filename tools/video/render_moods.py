import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts   # Kokoro v1.0 (af_heart) on onnxruntime

F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY = (240, 166, 48), (240, 240, 240), (185, 185, 185)
FPS, SR = 30, 24000
D = '/home/claude/film_moods/build'
os.makedirs(D, exist_ok=True)
M = json.load(open('/home/claude/film_moods/manifest.json'))

V = {
 'intro': "A scene used to just switch lights on or off. Now a scene sets a whole mood: brightness, colour, and warm or cool white.",
 'scenes': "Open Scenes. Each tile sets many lights at once, across every brand you have.",
 'edit': "Edit a scene, and for each lamp you choose how bright, a colour, or a warm to cool white. Plain plugs stay simple on and off.",
 'run': "Tap the scene, and one touch sets the whole room: the right colour, the right white, the right brightness.",
 'bilresa': "Even better: an IKEA BILRESA button can run a scene. Open its button actions, Via this app, and tick the scene.",
 'press': "Now one press of the button sets the mood, across Tasmota, Shelly, Hue, IKEA and more. It works while the app or your house server is open.",
 'outro': "Free, no cloud, no account. Website and live demo: see the links. Made by Loo-bairt Dike-mun. Built together with Claude, by Anthropic.",
}
CAP = {
 'scenes': ("Scenes", "many lights, every brand"),
 'edit': ("A mood per lamp", "brightness, colour, warm/cool white"),
 'run': ("One tap", "sets the whole room"),
 'bilresa': ("A button runs it", "Via this app  ›  tick the scene"),
 'press': ("One press", "the mood, across every brand"),
}
ORDER = ['intro', 'scenes', 'edit', 'run', 'bilresa', 'press', 'outro']


def centered(d, y, text, f, fill):
    w = d.textlength(text, font=f)
    d.text(((1080 - w) / 2, y), text, font=f, fill=fill)


def card(lines, path, extra=None):
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    hs = [(f.getbbox(t)[3] if t else 0) + g for t, f, c, g in lines]
    y = (1920 - sum(hs)) / 2 - 40
    for (t, f, c, g), h in zip(lines, hs):
        y += g
        if t: centered(d, y, t, f, c)
        y += h - g
    if extra: extra(d)
    im.save(path, quality=95)


B, S, R = font('Bold', 84), font('SemiBold', 58), font('Medium', 50)


def swatches(d):   # a little row of colour + warm/cool chips under the title
    cols = [(255, 143, 31), (58, 107, 255), (255, 77, 42), (122, 60, 255)]
    x = 540 - (len(cols) * 86 + 120) // 2; y = 1430
    for c in cols:
        d.rounded_rectangle([x, y, x + 72, y + 72], 18, fill=c); x += 86
    x += 24
    for i in range(1):
        d.rounded_rectangle([x, y, x + 120, y + 72], 18, fill=None, outline=GREY, width=4)
        for k in range(120):
            t = k / 119; col = (int(219 + (255 - 219) * t), int(233 - (233 - 159) * t), int(255 - (255 - 67) * t))
            d.line([x + 4 + k * 112 // 120, y + 6, x + 4 + k * 112 // 120, y + 66], fill=col)


card([("Scenes with moods", B, AMBER, 0), ("colour + warm/cool white", font('Bold', 60), WHITE, 30),
      ("Hue · IKEA · WiZ · Tapo · Govee", R, GREY, 90), ("LSC · Tasmota · Shelly", R, GREY, 22),
      ("Tasmota & Shelly Scan & Control", font('SemiBold', 46), AMBER, 150), ("by Lubèrth Dijkman", font('SemiBold', 46), AMBER, 20)],
     f'{D}/intro.jpg', swatches)
card([("Free · no cloud · no account", font('Bold', 62), AMBER, 0),
      ("Website", R, GREY, 110), ("ldijkman.github.io/", S, WHITE, 18), ("Tasmota-android-test", S, WHITE, 16),
      ("Live demo", R, GREY, 80), (".../Tasmota-android-test/demo", S, WHITE, 18),
      ("Made by Lubèrth Dijkman", S, WHITE, 110),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')

CT, CS = font('Bold', 60), font('Medium', 40)
def framed(shot, cap, out):
    t, s = cap
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, t, CT, AMBER); centered(d, 150, s, CS, GREY)
    im.paste(Image.open(shot).convert('RGB').resize((1080, 1680)), (0, 240))
    d.rectangle([0, 236, 1080, 241], fill=AMBER)
    im.save(out, quality=92)

# ---- voice
LEAD, TAIL = 0.35, 0.65
audio, durs = [], {}
for name in ORDER:
    lead = 0.15 if name == 'intro' else LEAD
    a = kokoro_tts.speak(V[name], speed=0.9)
    dur = round((lead + len(a) / SR + TAIL) * FPS) / FPS
    if name == 'outro': dur = round((dur + 1.5) * FPS) / FPS
    buf = np.zeros(int(round(dur * SR)), dtype=np.float32); s0 = int(lead * SR); buf[s0:s0 + len(a)] = a
    audio.append(buf); durs[name] = dur
    print(name, round(dur, 1), flush=True)
kokoro_tts.save(f'{D}/voice.wav', np.concatenate(audio))
print('total', round(sum(durs.values()), 1))

# ---- scenes (no fade-in from black: first frame is the title card)
ENC = ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS)]
parts = []
for i, name in enumerate(ORDER):
    dur = durs[name]
    if name in ('intro', 'outro'):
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
final = '/home/claude/film_moods/shelly-tasmota-scenes-moods.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/video_only.mp4', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8),
                '-shortest', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final)
# poster: top 1080x1350 of the edit shot (moods) -> 432x540
Image.open(f'{D}/edit_01.jpg').crop((0, 0, 1080, 1350)).resize((432, 540), Image.LANCZOS).save('/home/claude/film_moods/poster-scenes-moods.jpg', quality=88)
print('ok', final)
