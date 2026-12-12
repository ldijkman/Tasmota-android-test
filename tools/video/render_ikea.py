import json, os, subprocess, sys
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from kokoro_onnx import Kokoro

F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY, RED = (240, 166, 48), (240, 240, 240), (185, 185, 185), (235, 80, 70)
FPS, SR = 30, 24000
D = '/home/claude/film_ikea/build'
os.makedirs(D, exist_ok=True)
M = json.load(open('/home/claude/film_ikea/manifest.json'))

V = {
 'intro': "Tasmota and Shelly Scan and Control, by Loo-bairt Dike-mun. New in the app: IKEA. Your IKEA lamps and plugs now sit right next to your Tasmota and Shelly switches.",
 'need': "What you need: an IKEA DIRIGERA hub, IKEA lamps or plugs that are already on the hub, and your phone on the same Wi-Fi. No IKEA account needed. The app talks straight to the hub in your house.",
 'menu': "Open the menu, and tap IKEA DIRIGERA.",
 'pair': "Tap Find DIRIGERA hub. The app searches your Wi-Fi and finds the hub by itself. Tap Pair, then turn the hub over, and press the small button underneath within sixty seconds. Paired! The app remembers this hub, and trusts no other.",
 'cards': "On the main screen, every IKEA lamp and plug gets its own card, just like your switches. Tap the icon to switch it on or off. Slide to set the brightness.",
 'light': "Tap the percentage to open the light screen. Pick a colour, slide through the rainbow, choose a preset, or set a cool or warm white. White bulbs only show the white slider.",
 'sched': "Schedules work just like for your Tasmota switches: fixed clock times, or sunrise and sunset. They are stored on the IKEA hub itself, so they also run when your phone is off.",
 'edit': "Tap the pencil to edit: the name on the hub, the icon, the on colour, and auto-off. Tick another lamp under Switch together with, and one tap switches both.",
 'tiles': "IKEA lamps and plugs also show up in Tiles and in your Scenes. Tap a tile to switch it.",
 'add': "Sorry: new IKEA lamps and plugs must be added to the hub with the IKEA Home smart app, once. The swearing while you do that, I leave to you. After that, they show up here, and you can forget the IKEA app.",
 'caution': "One word of caution. IKEA never published an API for this hub. The app uses the same unofficial local API as open source projects. A hub update can break it. So use it at your own risk.",
 'outro': "Try it yourself in the live demo on the website. It has a pretend IKEA hub. The app is free: no cloud, no ads. Made by Loo-bairt Dike-mun. Built together with Claude, by Anthropic.",
}
CAP = {
 'menu': ("Menu  ›  IKEA DIRIGERA", "find it in the menu", AMBER),
 'pair': ("Find and pair the hub", "press the button under the hub", AMBER),
 'cards': ("IKEA cards", "tap to switch, slide to dim", AMBER),
 'light': ("Light screen", "colour, presets and white", AMBER),
 'sched': ("Schedules on the hub", "they run with the phone off", AMBER),
 'edit': ("Edit and link", "name, icon, auto-off, linked cards", AMBER),
 'tiles': ("Tiles and Scenes", "IKEA next to your switches", AMBER),
 'add': ("Adding new devices", "sorry: once with the IKEA app", AMBER),
 'caution': ("Use at your own risk", "unofficial API, still a test", RED),
}
ORDER = ['intro', 'need', 'menu', 'pair', 'cards', 'light', 'sched', 'edit', 'tiles', 'add', 'caution', 'outro']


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
      ("New: IKEA", font('Bold', 66), WHITE, 120),
      ("IKEA lamps and plugs", R, GREY, 50), ("next to your switches", R, GREY, 22),
      ("by Lubèrth Dijkman", font('SemiBold', 50), AMBER, 110)], f'{D}/intro.jpg')
card([("What you need", B, AMBER, 0),
      ("An IKEA DIRIGERA hub", S, WHITE, 110), ("IKEA lamps or plugs on the hub", S, WHITE, 50),
      ("Your phone on the same Wi-Fi", S, WHITE, 50),
      ("No IKEA account", R, GREY, 90), ("The app talks straight", R, GREY, 50), ("to the hub", R, GREY, 18)], f'{D}/need.jpg')
card([("Free · no cloud · no ads", font('Bold', 66), AMBER, 0),
      ("Website", R, GREY, 110), ("ldijkman.github.io/", S, WHITE, 18), ("Tasmota-android-test", S, WHITE, 16),
      ("Live demo", R, GREY, 80), (".../Tasmota-android-test/demo", S, WHITE, 18),
      ("with a pretend IKEA hub", R, GREY, 18),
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
    if name in ('intro', 'need', 'outro'):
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
final = '/home/claude/film_ikea/shelly-tasmota-ikea.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/video_only.mp4', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8),
                '-shortest', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final)
print('ok', final)
