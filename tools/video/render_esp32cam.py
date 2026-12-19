import hashlib, json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kokoro_tts   # Kokoro v1.0 (af_heart) on onnxruntime

# Voice + frames + mp4 for "ESP32-S3 camera". App shots from film_esp32cam.py; voice from script_esp32cam.md;
# installer screenshots site/img/camflash-*.jpg; board photo site/img/esp32-s3-cam-board.jpg.
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(os.path.dirname(HERE))
IMG = R + '/site/img/'
F = '/usr/share/fonts/opentype/inter/'
def font(w, s): return ImageFont.truetype(F + f'Inter-{w}.otf', s)
AMBER, WHITE, GREY, GREEN = (240, 166, 48), (240, 240, 240), (185, 185, 185), (61, 220, 132)
NAVY = (13, 27, 42)   # the flash page background
FPS, SR = 30, 24000
BASE = '/home/claude/film_cam'
D = BASE + '/build'
os.makedirs(D, exist_ok=True)
M = json.load(open(BASE + '/manifest.json'))

V = {}
for line in open(HERE + '/script_esp32cam.md', encoding='utf-8'):
    if re.match(r'\| \d+ \|', line):
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        V[c[1]] = c[3]
ORDER = ['intro', 'why', 'buy', 'page', 'port', 'menu', 'erase', 'confirm', 'wifi', 'logs', 'green', 'campage', 'urls',
         'find', 'watch', 'two', 'away', 'lesson', 'thanks', 'outro']
assert all(k in V for k in ORDER), [k for k in ORDER if k not in V]


def fit(d, text, f, w=1000):
    while d.textlength(text, font=f) > w and f.size > 20: f = f.font_variant(size=f.size - 2)
    return f


def centered(d, y, text, f, fill):
    f = fit(d, text, f); w = d.textlength(text, font=f)
    d.text(((1080 - w) / 2, y), text, font=f, fill=fill)


def card(lines, path, extra=None, bg='black'):
    im = Image.new('RGB', (1080, 1920), bg); d = ImageDraw.Draw(im)
    hs = [(f.getbbox(t)[3] if t else 0) + g for t, f, c, g in lines]
    y = (1920 - sum(hs)) / 2 - 40
    for (t, f, c, g), h in zip(lines, hs):
        y += g
        if t: centered(d, y, t, f, c)
        y += h - g
    if extra: extra(im, d)
    im.save(path, quality=95)


B, S, Rg = font('Bold', 84), font('SemiBold', 58), font('Medium', 50)
BOARD = Image.open(IMG + 'esp32-s3-cam-board.jpg').convert('RGB')


def board_at(x, y, w):
    def f(im, d):
        b = BOARD.resize((w, round(w * BOARD.height / BOARD.width)), Image.LANCZOS)
        pad = Image.new('RGB', (b.width + 40, b.height + 40), 'white'); pad.paste(b, (20, 20))
        m = Image.new('L', pad.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, pad.width, pad.height), 36, fill=255)
        im.paste(pad, (x - pad.width // 2, y), m)
    return f


card([("ESP32-S3 camera", B, AMBER, 0), ("live in our app, no cloud", font('Bold', 62), WHITE, 34),
      ("flash it from your browser", Rg, GREY, 60), ("about 10 euro", Rg, GREY, 22),
      ("", Rg, GREY, 560),
      ("Tasmota & Shelly Scan & Control", font('SemiBold', 46), AMBER, 40), ("by Lubèrth Dijkman", font('SemiBold', 46), AMBER, 20)],
     f'{D}/intro.jpg', board_at(540, 820, 420))
card([("Why build your own?", B, AMBER, 0), ("Shop cameras are closed", S, WHITE, 90),
      ("Action LSC indoor camera:", Rg, GREY, 70), ("only the Tuya cloud", Rg, GREY, 18), ("no local stream at all", Rg, GREY, 18),
      ("your pictures leave your house", S, (255, 110, 110), 90)], f'{D}/why.jpg')
card([("What you need", B, AMBER, 0), ("", Rg, GREY, 520),
      ("ESP32-S3 camera board", S, WHITE, 40), ("N16R8 · OV2640 camera", Rg, GREY, 18), ("search: ESP32-S3 CAM", Rg, GREY, 18),
      ("USB data cable", S, WHITE, 60), ("not a charge-only cable", Rg, GREY, 18),
      ("careful with the thin ribbon!", Rg, AMBER, 60)], f'{D}/buy.jpg', board_at(540, 470, 460))
card([("Open the flash page", B, AMBER, 0),
      ("ldijkman.github.io/", S, WHITE, 90), ("Tasmota-android-test/", S, WHITE, 16), ("cam-flash.html", S, WHITE, 16),
      ("Chrome · Edge · Chromium", Rg, GREY, 90), ("on a PC, Mac or Raspberry Pi", Rg, GREY, 18), ("(a phone cannot flash)", Rg, GREY, 18),
      ("pick your board", S, WHITE, 90), ("⚡ Connect and install".replace('⚡ ', ''), S, AMBER, 22)], f'{D}/page.jpg')
card([("Away from home?", B, AMBER, 0), ("Tailscale on your phone", S, WHITE, 100),
      ("+ a house server at home", S, WHITE, 22), ("PC, Raspberry Pi or old phone", Rg, GREY, 22),
      ("the camera works from anywhere", Rg, GREY, 90), ("still no cloud", S, GREEN, 30)], f'{D}/away.jpg')
card([("Lesson from my first try", font('Bold', 74), AMBER, 0),
      ("boot loop:", S, WHITE, 90), ("“Brownout detector", font('Medium', 54), (255, 110, 110), 22), ("was triggered”", font('Medium', 54), (255, 110, 110), 14),
      ("not the power, not the camera", Rg, GREY, 80),
      ("one firmware line for the older chip", Rg, GREY, 50), ("resets an ESP32-S3", Rg, GREY, 18),
      ("our build leaves it out", S, GREEN, 80)], f'{D}/lesson.jpg')
card([("Thank you!", B, AMBER, 0), ("esp32cam-rtsp", S, WHITE, 90), ("open source (GPL-3.0)", Rg, GREY, 22),
      ("by Rene Zeldenthuis (rzeldent)", Rg, GREY, 22), ("github.com/rzeldent/esp32cam-rtsp", Rg, GREY, 22),
      ("Point a camera only", S, WHITE, 110), ("at your own home", S, WHITE, 18)], f'{D}/thanks.jpg')
card([("Free · no cloud · no account", font('Bold', 62), AMBER, 0),
      ("All steps with pictures", Rg, GREY, 100), (".../Tasmota-android-test/", S, WHITE, 18), ("cam-flash.html", S, WHITE, 16),
      ("nerd page", Rg, GREY, 60), (".../nerd.html#esp32-cam", S, WHITE, 18),
      ("Made by Lubèrth Dijkman", S, WHITE, 100),
      ("Built together with Claude,", font('SemiBold', 56), AMBER, 50), ("by Anthropic", font('SemiBold', 56), AMBER, 16)], f'{D}/outro.jpg')

# ---- installer screenshots: title band + the dialog, big, + short notes under it
CT, CS, CN = font('Bold', 60), font('Medium', 40), font('Medium', 46)
SHOT = {
 'port':    ('camflash-01-port', "1  Pick the port", "USB serial · then Connect", ["Linux: permission denied?", "sudo usermod -aG dialout $USER", "No connection? hold BOOT (IO0), tap RST"]),
 'menu':    ('camflash-02-menu', "2  The installer", "new board: Install", ["later: Visit Device", "Change Wi-Fi · Logs & Console"]),
 'erase':   ('camflash-03-erase', "3  Erase device", "the factory firmware is only a demo", ["tick it for a clean start"]),
 'confirm': ('camflash-04-confirm', "4  Install", "1–2 minutes", ["keep the cable in"]),
 'wifi':    ('camflash-05-wifi', "5  Configure Wi-Fi", "right after Install", ["your Wi-Fi (2.4 GHz) + its password", "camera setup password: min. 8", "login of the camera page: admin", "👁 shows what you type".replace('👁 ', 'the eye ')]),
 'green':   ('camflash-green-ip', "Green IP = click", "opens the camera page", ["192.168.4.1 = its own setup Wi-Fi", "10.10.100.x = on your home Wi-Fi"]),
 'campage': ('camflash-08-campage', "The camera's own page", "at its IP address", ["Change settings:", "admin + camera setup password", "picture size and quality"]),
 'urls':    ('camflash-09-urls', "Stream addresses", "live picture, photo, RTSP", ["/stream = live  ·  /snapshot = photo", "rtsp://…:554/mjpeg/1 = VLC, Motion", "VLC black? RTP over RTSP (TCP)"]),
}
LOGS = [('camflash-06-log-ap', "Logs & Console", "own setup Wi-Fi for 30 s", ["finds the OV2640 camera", "AP 192.168.4.1 for 30 seconds"]),
        ('camflash-07-log-wifi', "Logs & Console", "then your home Wi-Fi", ["a few AUTH_EXPIRE lines: normal", "WiFi connected · IP address"])]


def installer(img, title, sub, notes, out):
    im = Image.new('RGB', (1080, 1920), NAVY); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1080, 236], fill='black')
    centered(d, 58, title, CT, AMBER); centered(d, 150, sub, CS, GREY)
    d.rectangle([0, 236, 1080, 241], fill=AMBER)
    p = Image.open(IMG + img + '.jpg').convert('RGB')
    if 'log-' in img: p = p.crop((14, 78, 762, 498))   # only the terminal text, bigger
    s = min(1000 / p.width, 1050 / p.height); p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS)
    m = Image.new('L', p.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, p.width, p.height), 28, fill=255)
    y = 300 + (1050 - p.height) // 3
    im.paste(p, ((1080 - p.width) // 2, y), m)
    y += p.height + 70
    for i, t in enumerate(notes):
        centered(d, y, t, CN, WHITE if i == 0 else GREY); y += 74
    im.save(out, quality=92)


def framed(shot, cap, out):
    t, s = cap
    im = Image.new('RGB', (1080, 1920), 'black'); d = ImageDraw.Draw(im)
    centered(d, 58, t, CT, AMBER); centered(d, 150, s, CS, GREY)
    im.paste(Image.open(shot).convert('RGB').resize((1080, 1680)), (0, 240))
    d.rectangle([0, 236, 1080, 241], fill=AMBER)
    im.save(out, quality=92)


CAP = {'find': ("Add it to the app", "menu  ›  Cameras  (app 28.94+)"), 'watch': ("Watch it", "card · live · Tiles"),
       'two': ("A second camera", "Lubèrth's phone, 19 Dec 2026")}
for k, (img, t, s, n) in SHOT.items(): installer(img, t, s, n, f'{D}/{k}.jpg')
for j, (img, t, s, n) in enumerate(LOGS): installer(img, t, s, n, f'{D}/logs_{j}.jpg')
STEPS = {'logs': [3, 3]}

# ---- voice: Kokoro af_heart, speed 0.9, cached per sentence
LEAD, TAIL, GAP = 0.35, 0.65, 0.18
os.makedirs(D + '/tts', exist_ok=True)
def say(sent):
    f = D + '/tts/' + hashlib.sha1(('0.9|' + sent).encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f, kokoro_tts.speak(sent, speed=0.9).astype(np.float32))
    return np.load(f)
audio, durs, sents = [], {}, {}
for name in ORDER:
    lead = 0.15 if name == 'intro' else LEAD
    ss = [say(x) for x in re.split(r'(?<=[.!?])\s+', V[name].strip())]
    sents[name] = [len(x) / SR for x in ss]
    a = np.concatenate([np.concatenate([x, np.zeros(int(SR * GAP), np.float32)]) for x in ss])[:-int(SR * GAP)]
    dur = round((lead + len(a) / SR + TAIL) * FPS) / FPS
    if name == 'outro': dur = round((dur + 1.5) * FPS) / FPS
    buf = np.zeros(int(round(dur * SR)), dtype=np.float32); s0 = int(lead * SR); buf[s0:s0 + len(a)] = a
    audio.append(buf); durs[name] = dur
    print(name, round(dur, 1), flush=True)
kokoro_tts.save(f'{D}/voice.wav', np.concatenate(audio))
print('total', round(sum(durs.values()), 1))

# ---- scenes (first frame = title card, no fade-in from black)
ENC = ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS)]
parts = []
for i, name in enumerate(ORDER):
    dur = durs[name]
    if name in STEPS:
        st, n0, items = sents[name], 0, []
        assert sum(STEPS[name]) == len(st), (name, len(st))
        for k, c in enumerate(STEPS[name]):
            t = sum(st[n0:n0 + c]) + GAP * c + (LEAD if k == 0 else 0); n0 += c
            items.append((f'{D}/{name}_{k}.jpg', t))
        items[-1] = (items[-1][0], dur - sum(t for _, t in items[:-1]))
    elif name in M:
        shots = M[name]; tw = sum(w for _, w in shots); items = []
        for j, (f, w) in enumerate(shots):
            o = f'{D}/{name}_{j:02d}.jpg'; framed(f, CAP[name], o); items.append((o, dur * w / tw))
    else:
        items = [(f'{D}/{name}.jpg', dur)]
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
final = BASE + '/shelly-tasmota-esp32-camera.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{D}/video_only.mp4', '-i', f'{D}/voice.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-af', 'afade=t=out:st=%.2f:d=0.8' % (sum(durs.values()) - 0.8),
                '-shortest', '-movflags', '+faststart', final + '.tmp.mp4'], check=True)
os.replace(final + '.tmp.mp4', final)
framed(M['poster'], ("ESP32-S3 camera", "live in our app, no cloud"), f'{D}/poster_src.jpg')
Image.open(f'{D}/poster_src.jpg').crop((0, 0, 1080, 1350)).resize((432, 540), Image.LANCZOS).save(BASE + '/poster-esp32-camera.jpg', quality=88)
print('ok', final)
