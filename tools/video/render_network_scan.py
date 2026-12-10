import json, os, subprocess, sys
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from kokoro_onnx import Kokoro

F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY, RED = (240, 166, 48), (240, 240, 240), (185, 185, 185), (235, 80, 70)
FPS, SR = 30, 24000
D = '/home/claude/film/build_net'
os.makedirs(D, exist_ok=True)
M = json.load(open('/home/claude/film/manifest_net.json'))

V = {
 'intro': "Tasmota and Shelly Scan and Control, by Loo-bairt Dike-mun. New in the app: Network scan. See every device on your Wi-Fi, in one list.",
 'need': "It finds your Tasmota and Shelly switches, your Philips Hue Bridge, and also your router, printer, TV, phones and computers. The names come from the device itself, or from your router.",
 'menu': "Open the menu, and tap Network scan.",
 'scan': "Keep your phone's own network, or pick a range, and tap Scan. In a few seconds, everything that answers shows up.",
 'list': "Every row shows the address, what kind of device it is, its name, and details like the model and the MAC address. Your Hue Bridge, and the switches already in your list, get a green check mark. Tap an address to open the device's own web page.",
 'add': "Found a Tasmota or Shelly that is not in your list yet? Tap Add to my list. Done!",
 'range': "Switches on another network? Choose a range from the list: it knows the common routers, like the FRITZ!Box. Or type your own range, and scan only that part.",
 'copy': "Copy list puts the whole list on the clipboard, handy to paste in a message when you ask for help.",
 'safe': "The scan only looks at home network addresses, and it never sends a password. It is in the Android app. The PC version does not have it yet.",
 'outro': "Try it yourself in the live demo on the website. The app is free: no cloud, no ads. Made by Loo-bairt Dike-mun. Built together with Claude, by Anthropic.",
}
CAP = {
 'menu': ("Menu  ›  Network scan", "all devices on your Wi-Fi", AMBER),
 'scan': ("Tap Scan", "results in a few seconds", AMBER),
 'list': ("Everything that answers", "address, kind, name, details", AMBER),
 'add': ("Add to my list", "one tap for a new switch", AMBER),
 'range': ("Pick a range", "or type your own", AMBER),
 'copy': ("Copy list", "paste it when you ask for help", AMBER),
}
ORDER = ['intro', 'need', 'menu', 'scan', 'list', 'add', 'range', 'copy', 'safe', 'outro']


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
GREEN = (61, 220, 132)
card([("Tasmota & Shelly", B, AMBER, 0), ("Scan & Control", B, AMBER, 22),
      ("New: Network scan", font('Bold', 66), WHITE, 120),
      ("Every device on your Wi-Fi", R, GREY, 50), ("in one list", R, GREY, 22),
      ("by Lubèrth Dijkman", font('SemiBold', 50), AMBER, 110)], f'{D}/intro.jpg')
card([("What it finds", B, AMBER, 0),
      ("Tasmota and Shelly switches", S, WHITE, 110), ("Your Philips Hue Bridge", S, WHITE, 50),
      ("Router, printer, TV", S, WHITE, 50), ("Phones and computers", S, WHITE, 50),
      ("Names from the device", R, GREY, 90), ("or from your router", R, GREY, 18)], f'{D}/need.jpg')
card([("Safe", B, GREEN, 0),
      ("Only home network addresses", S, WHITE, 110), ("10.x  ·  172.16–31.x  ·  192.168.x", R, GREY, 30),
      ("Never sends a password", S, WHITE, 80),
      ("In the Android app", S, WHITE, 80), ("Not in the PC version yet", R, GREY, 30)], f'{D}/safe.jpg')
card([("Free · no cloud · no ads", font('Bold', 66), AMBER, 0),
      ("Website", R, GREY, 110), ("ldijkman.github.io/", S, WHITE, 18), ("Tasmota-android-test", S, WHITE, 16),
      ("Live demo", R, GREY, 80), (".../Tasmota-android-test/demo", S, WHITE, 18),
      ("try the Network scan there", R, GREY, 18),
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
    if name in ('intro', 'need', 'safe', 'outro'):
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
final = '/home/claude/film/shelly-tasmota-network-scan.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/video_only.mp4', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8),
                '-shortest', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final)
print('ok', final)
