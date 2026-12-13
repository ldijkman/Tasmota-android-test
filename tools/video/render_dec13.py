import json, os, subprocess, sys
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from kokoro_onnx import Kokoro

F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY, RED = (240, 166, 48), (240, 240, 240), (185, 185, 185), (235, 80, 70)
FPS, SR = 30, 24000
D = '/home/claude/film_dec13/build'
os.makedirs(D, exist_ok=True)
M = json.load(open('/home/claude/film_dec13/manifest.json'))

V = {
 'intro': "Tasmota and Shelly Scan and Control, by Loo-bairt Dike-mun. What is new on the thirteenth of December: swipe between the screens, and more for your IKEA lamps and sensors.",
 'swipe': "Swipe left on the main list, and you go to Tiles. Swipe again for Scenes, and again for Heating. Swipe right to go back. The dots at the bottom show where you are. Sliders and the screen edges keep working as before.",
 'timers': "Open the menu, then IKEA. Timers on the hub shows every timer stored on the hub: the ones from this app, and the ones you made in the IKEA app. You see the time, or sunrise and sunset, the days, and what it switches.",
 'autooff': "Auto-off is now also on the lamp screen. Pick a time, for example one minute. Switch the lamp on in the app, and the card counts down, to the second. Note: auto-off only starts when you switch on with this app. Not with a remote, or the IKEA app.",
 'list': "The auto-off times are now the same for IKEA, Philips Hue, Tasmota and Shelly. One minute to three hours, or Other, for your own number of minutes.",
 'sensor': "The TIMMERFLOTTE sensor card now shows when the hub last heard from it. It turns red when that is more than three hours ago. The battery stays on the card too. Hold the pencil to choose what you see.",
 'outro': "Try it yourself in the live demo on the website. The app is free: no cloud, no ads. Made by Loo-bairt Dike-mun. Built together with Claude, by Anthropic.",
}
CAP = {
 'swipe': ("Swipe between screens", "list, Tiles, Scenes, Heating", AMBER),
 'timers': ("Timers on the IKEA hub", "menu  ›  IKEA  ›  Timers on the hub", AMBER),
 'autooff': ("Auto-off on the lamp screen", "counts down to the second", AMBER),
 'list': ("Same auto-off times", "IKEA, Hue, Tasmota and Shelly", AMBER),
 'sensor': ("IKEA sensor: updated", "red after three hours", AMBER),
}
ORDER = ['intro', 'swipe', 'timers', 'autooff', 'list', 'sensor', 'outro']


def centered(d, y, text, f, fill):
    w = d.textlength(text, font=f)
    d.text(((1080 - w) / 2, y), text, font=f, fill=fill)


def card(lines, path):
    """lines: (text, font, colour, gap_before)"""
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    hs = [(f.getbbox(t)[3] if t else 0) + g for t, f, c, g in lines]
    y = (1920 - sum(hs)) / 2 - 40
    for (t, f, c, g), h in zip(lines, hs):
        y += g
        if t: centered(d, y, t, f, c)
        y += h - g
    im.save(path, quality=95)


B, S, R = font('Bold', 84), font('SemiBold', 58), font('Medium', 50)
card([("Tasmota & Shelly", B, AMBER, 0), ("Scan & Control", B, AMBER, 22),
      ("New: 13 December", font('Bold', 66), WHITE, 120),
      ("Swipe between screens", R, GREY, 50), ("More for IKEA lamps", R, GREY, 22), ("and sensors", R, GREY, 22),
      ("by Lubèrth Dijkman", font('SemiBold', 50), AMBER, 110)], f'{D}/intro.jpg')
card([("Free · no cloud · no ads", font('Bold', 66), AMBER, 0),
      ("Website", R, GREY, 110), ("ldijkman.github.io/", S, WHITE, 18), ("Tasmota-android-test", S, WHITE, 16),
      ("Live demo", R, GREY, 80), (".../Tasmota-android-test/demo", S, WHITE, 18),
      ("Made by Lubèrth Dijkman", S, WHITE, 110),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')

CT, CS = font('Bold', 60), font('Medium', 40)
def framed(shot, cap, out):
    t, s, c = cap
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, t, CT, c); centered(d, 150, s, CS, GREY)
    im.paste(Image.open(shot).convert('RGB').resize((1080, 1680)), (0, 240))
    d.rectangle([0, 236, 1080, 241], fill=c)
    im.save(out, quality=92)

# ---- voice
k = Kokoro('/home/claude/tts/kokoro-v1.0.int8.onnx', '/home/claude/tts/voices-v1.0.bin')
LEAD, TAIL = 0.35, 0.65
audio, durs = [], {}
for name in ORDER:
    a, sr = k.create(V[name], voice='af_heart', speed=0.9, lang='en-us'); assert sr == SR
    dur = round((LEAD + len(a) / SR + TAIL) * FPS) / FPS
    if name == 'outro': dur = round((dur + 1.5) * FPS) / FPS
    buf = np.zeros(int(round(dur * SR)), dtype=np.float32); s0 = int(LEAD * SR); buf[s0:s0 + len(a)] = a
    audio.append(buf); durs[name] = dur
sf.write(f'{D}/voice.wav', np.concatenate(audio), SR)
print({k2: round(v, 1) for k2, v in durs.items()}, 'total', round(sum(durs.values()), 1))

# ---- scenes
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
    # frame-exact durations
    fr = [max(1, round(x * FPS)) for _, x in items]; fr[-1] += round(dur * FPS) - sum(fr)
    lst = f'{D}/{name}.txt'
    with open(lst, 'w') as fh:
        for (f, _), n in zip(items, fr): fh.write(f"file '{f}'\nduration {n / FPS:.6f}\n")
        fh.write(f"file '{items[-1][0]}'\n")
    vf = 'fps=30,format=yuv420p'
    if i == 0: vf += ',fade=in:st=0:d=0.5'
    if name == 'outro': vf += f',fade=out:st={dur - 0.8:.3f}:d=0.8'
    tmp, out = f'{D}/{name}.tmp.mp4', f'{D}/{i:02d}_{name}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', vf, '-t', f'{dur:.4f}'] + ENC + [tmp], check=True)
    os.replace(tmp, out); parts.append(out)

with open(f'{D}/all.txt', 'w') as fh:
    for p in parts: fh.write(f"file '{p}'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/all.txt', '-c', 'copy', f'{D}/video_only.mp4'], check=True)
final = '/home/claude/film_dec13/shelly-tasmota-new-13-december.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/video_only.mp4', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8),
                '-shortest', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final)
print('ok', final)
