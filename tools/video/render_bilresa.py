import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts   # Kokoro v1.0 (af_heart) on onnxruntime; used when the kokoro_onnx package is not installable

F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY = (240, 166, 48), (240, 240, 240), (185, 185, 185)
FPS, SR = 30, 24000
D = '/home/claude/film_bilresa/build'
os.makedirs(D, exist_ok=True)
M = json.load(open('/home/claude/film_bilresa/manifest.json'))

V = {
 'intro': "One IKEA button. It now switches your Tasmota, Shelly, Hue and IKEA lights. Here is how.",
 'need': "You need an IKEA DIRIGERA hub, an IKEA BILRESA button, and Scan and Control, version twenty-eight point fifty-seven or newer.",
 'card': "After pairing your hub, the BILRESA shows up as a card. You see the battery, and a button: Button actions.",
 'hub': "Choose what press once, press twice and hold do. Turn on, turn off, or a colour and white with brightness. This is saved on the hub, so it also works with your phone off.",
 'px': "New: Via this app. Now the button can also switch Tasmota, Shelly and Philips Hue. Tick a switch and choose toggle, on or off.",
 'both': "Hold both buttons at the same time, for one more action. The hub sends two holds, and the app turns them into one.",
 'works': "Press the button, and the Tasmota lamp toggles. Loo-bairt tested it on his real hub, with his own ceiling lamp.",
 'keep': "This part works while the app is open. Tip: an old Android phone on the wall, running the app as house server, does it all day. With Tailscale, it is also your way in from anywhere.",
 'listen': "Curious what the hub says? Listen to the hub shows every press, for sixty seconds. That is how we found out how both buttons work.",
 'innr': "And a bonus: an old Innr bulb from a drawer joined the Hue Bridge, straight from our app.",
 'outro': "Free, no cloud, no account. Website and live demo: see the links. Made by Loo-bairt Dike-mun. Built together with Claude, by Anthropic.",
}
CAP = {
 'card': ("The button card", "battery and Button actions"),
 'hub': ("On the hub", "press once, press twice, hold"),
 'px': ("Via this app", "Tasmota, Shelly and Philips Hue"),
 'both': ("Both buttons", "hold both = one more action"),
 'works': ("It works", "press = the Tasmota lamp toggles"),
 'listen': ("Sniff the hub", "menu  ›  IKEA  ›  Listen to the hub"),
 'innr': ("Other brands too", "Innr bulb on the Hue Bridge"),
}
ORDER = ['intro', 'need', 'card', 'hub', 'px', 'both', 'works', 'keep', 'listen', 'innr', 'outro']


def centered(d, y, text, f, fill):
    w = d.textlength(text, font=f)
    d.text(((1080 - w) / 2, y), text, font=f, fill=fill)


def card(lines, path, extra=None):
    """lines: (text, font, colour, gap_before)"""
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
card([("IKEA buttons", B, AMBER, 0), ("switch everything", font('Bold', 66), WHITE, 30),
      ("BILRESA  ›  Tasmota,", R, GREY, 90), ("Shelly, Hue and IKEA", R, GREY, 22),
      ("Tasmota & Shelly Scan & Control", font('SemiBold', 46), AMBER, 110), ("by Lubèrth Dijkman", font('SemiBold', 46), AMBER, 20)], f'{D}/intro.jpg')
card([("What you need", B, AMBER, 0),
      ("IKEA DIRIGERA hub", S, WHITE, 110), ("IKEA BILRESA button", S, WHITE, 50),
      ("Scan & Control", S, WHITE, 50), ("version 28.57 or newer", R, GREY, 18),
      ("Android app, free", R, GREY, 90)], f'{D}/need.jpg')


def phone(d):   # a simple phone on the wall, drawn (no picture needed)
    x0, y0 = 390, 1330
    d.rounded_rectangle([x0, y0, x0 + 300, y0 + 520], 38, outline=AMBER, width=8)
    d.rounded_rectangle([x0 + 22, y0 + 50, x0 + 278, y0 + 470], 10, fill=(40, 34, 20))
    for i in range(4):
        d.rounded_rectangle([x0 + 40, y0 + 72 + i * 96, x0 + 260, y0 + 148 + i * 96], 12, fill=(70, 58, 30))
        d.ellipse([x0 + 210, y0 + 92 + i * 96, x0 + 246, y0 + 128 + i * 96], fill=AMBER if i % 2 == 0 else GREY)
    d.line([x0 + 150, y0 - 60, x0 + 150, y0], fill=GREY, width=4)
    d.ellipse([x0 + 140, y0 - 72, x0 + 160, y0 - 52], fill=GREY)
card([("Keep it open", B, AMBER, 0),
      ("Via this app works while", R, WHITE, 80), ("the app is open", R, WHITE, 18),
      ("Tip: an old Android phone", S, AMBER, 80), ("on the wall, as house server", R, GREY, 22), ("does it all day", R, GREY, 18),
      ("+ Tailscale: your way in", S, AMBER, 60), ("from anywhere", R, GREY, 18),
      ("", R, GREY, 560)], f'{D}/keep.jpg', phone)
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

# ---- voice: Kokoro af_heart, speed 0.9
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

# ---- scenes (no fade-in from black: the first frame is the title card)
ENC = ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS)]
parts = []
for i, name in enumerate(ORDER):
    dur = durs[name]
    if name in ('intro', 'need', 'keep', 'outro'):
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
final = '/home/claude/film_bilresa/shelly-tasmota-ikea-buttons.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/video_only.mp4', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8),
                '-shortest', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final)
# poster: top 1080x1350 of a framed shot (no tap ring) -> 432x540
Image.open(f'{D}/px_03.jpg').crop((0, 0, 1080, 1350)).resize((432, 540), Image.LANCZOS).save('/home/claude/film_bilresa/poster-ikea-buttons.jpg', quality=88)
print('ok', final)
