import os, sys, subprocess
# Short version of the Raspberry Pi video, only for X (free accounts: at most 140 seconds). Uses the stills of render_pi.py (/home/claude/film_pi/build) + 3 new ones, faster voice.
# His wish, 2 Jan 2027 14:02. Not on the website. First render_pi.py (STILLS=1), then this.
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render_pi.py'), encoding='utf-8').read(); exec(src.split('def stills():')[0])
SPEED, GAP, LEAD, TAIL, MAX = 1.06, .36, .25, .9, 138; OUT = B + '/scan-control-raspberry-pi-for-x.mp4'
big2 = lambda t, s='': big(1660, t, s)
NEW = {
 'x_intro': intro(0).replace('Step by step, and not too fast', 'All five steps in 2 minutes').replace('Too fast? Press pause', 'The long, calm video: our website').replace(' class="off"', ''),
 'x_page0': SC['page'][0][0][2].replace('About 60 Linux commands', 'Over 100 Linux commands'),
 'x_page3': SC['page'][0][3][2].replace('About 60 Linux commands', 'Over 100 Linux commands'),
 'x_out': f'<div class="card"><p style="font-size:84px;line-height:1.15;color:{AM};font-weight:800">The long, calm video<br>and every step:</p><p style="margin-top:70px;font-size:52px">ldijkman.github.io/<br>Tasmota-android-test/<br>works.html#pi</p><p style="margin-top:90px;color:{GR};font-size:62px">Free · no ads</p><p style="margin-top:110px">Made by Lubèrth Dijkman</p><p style="margin-top:50px;color:{AM};font-size:54px">Built together with Claude,<br>by Anthropic</p></div>'}
ty = lambda n, a, z, t, cps: [(f'{n}_{i}', t + (i - a) / cps, 1) for i in range(a, z + 1)]
# sentence, stills [(name, seconds after its start[, at once])], taps [(seconds, x, y)]
S_ = [
 ('A house server for all your lamps, on one small card.', [('x_intro', 0)], []),
 ('Every phone at home opens our app from it, and your rules run day and night.', [('why_2', 0), ('why_3', 2.4)], []),
 ('After a power cut, it starts again by itself.', [('why_4', 0)], []),
 ('You need a Raspberry Pi, an SD card, a good power supply, and a PC with a card reader.', [('need_1', 0), ('need_2', 1.4), ('need_3', 2.4), ('need_4', 3.5)], []),
 ('Step one. Download the file from our website.', [('down_1', 0), ('down_2', 1.6)], [(2.3, SC['down'][1][0][2], SC['down'][1][0][3])]),
 ('Do not unpack it.', [('down_4', 0)], []),
 ('Step two. Write the card, with the free program Raspberry Pi Imager.', [('imager_3', 0)], []),
 ('Everything on the card will be erased.', [('imager_5', 0)], []),
 ('Choose your Pi.', [('choose_1', 0)], [(.5, 540, 560)]),
 ('Then the last one, use custom, and pick the file.', [('choose_5', 0), ('choose_6', 1.7)], [(1.0, 540, 1130), (2.1, 540, 690)]),
 ('Choose your SD card.', [('choose_8', 0)], [(.7, 540, 560)]),
 ('Extra settings? Say no.', [('choose_9', 0)], [(1.0, 640, 1080)]),
 ('And click Write.', [('choose_11', 0)], [(.5, 540, 1000)]),
 ('At ninety-nine percent, it can wait for some minutes. Do not stop it.', [('write_3', 0), ('write_4', 2.9)], []),
 ('Write Successful. Your card is ready.', [('write_6', 0)], []),
 ('Step three. Take the card out, and put it in again.', [('bootfs_2', 0)], []),
 ('Does Windows ask to format it? Click Cancel.', [('bootfs_4', 0)], [(1.9, 690, 1290)]),
 ('Open boot F S, and then, scan control, dot text.', [('bootfs_3', 0), ('bootfs_9', 1.2)], []),
 ('Type the name of your Wi-Fi, and the password, behind the equals signs.', [('txt1_4', 0)] + ty('txt1', 5, 14, .5, 7) + [('txt1_16', 2.0)] + ty('txt1', 17, 32, 2.2, 11), []),
 ('Choose a PIN for your phones.', [('txt2_1', 0)] + ty('txt2', 2, 5, .6, 5), []),
 ('The login password must have eight characters, or more.', [('txt2_9', 0)] + ty('txt2', 10, 21, .6, 7), []),
 ('Save the file, and eject the card.', [('save_0', 0), ('save_1', .9)], []),
 ('Step four. Put the card in the Pi, and switch it on.', [('start_1', 0), ('start_3', 1.9)], []),
 ('The first start takes a few minutes. Just let it work.', [('start_6', 0)], []),
 ('Is there a screen on the Pi? Then you see the address, and a QR code.', [('screen_1', 0), ('screen_3', 1.4), ('screen_4', 2.7)], []),
 ('Step five. Your phone must be on the same Wi-Fi.', [('open_1', 0)], []),
 ('Scan that code with your phone.', [('open_2', 0)], []),
 ('No screen? Type, scan control, dot local, and then, eighty-eight hundred.', [('open_3', 0), ('open_4', 2.0)], []),
 ('Fill in your PIN, and there is our app.', [('pin_2', 0), ('app_0', 1.3)], [(.7, SC['pin'][1][2][2], SC['pin'][1][2][3])]),
 ('Tap Scan network. And there they are, all your switches and lamps.', [('app_1', .9), ('app_2', 1.5)], [(.3, SC['app'][1][0][2], SC['app'][1][0][3]), (3.0, SC['app'][1][1][2], SC['app'][1][1][3])]),
 ('Want to know more? Log in from your PC, with S S H.', [('ssh2_3', 0)] + ty('ssh2', 4, 28, .7, 11), []),
 ('Type, scan control, to see everything that it can do.', [('ssh3_3', 0)], []),
 ('And use power off, before you pull the plug.', [('ssh3_10', 0)], []),
 ('New to Linux? We have more than a hundred commands, with a Copy button.', [('x_page0', 0), ('x_page3', 1.9)], [(3.0, SC['page'][1][0][2], SC['page'][1][0][3])]),
 ('The long, calm video, and every step, are on our website.', [('x_out', 0)], []),
 ('Free, and no ads.', [], []),
 ('Made by Loo-bairt Dike-mun. Built together with Claude, by Anthropic.', [], [])]
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); g = b.new_page(viewport={'width': 1080, 'height': 1920})
    for n, h in NEW.items(): g.set_content(f'<style>{CSS}</style>{h}'); g.wait_for_timeout(60); g.screenshot(path=f'{D}/{n}.png')
    b.close()
for s in S_:
    for k in s[1]: assert os.path.exists(f'{D}/{k[0]}.png'), k
import kokoro_tts
def say(s):
    f = D + '/tts/' + hashlib.sha1((s + str(SPEED)).encode()).hexdigest()[:16] + '.npy'
    if not os.path.exists(f): np.save(f, kokoro_tts.speak(s, speed=SPEED).astype(np.float32))
    x = np.load(f); k = np.flatnonzero(np.abs(x) > .01); return x[max(0, k[0] - 480):k[-1] + 1900]   # no silence round a sentence
def note(f, n, a, dec): x = np.arange(int(SR * n)) / SR; return (np.sin(2 * np.pi * f * x) * np.exp(-x * dec) * np.minimum(x * 200, 1) * a).astype(np.float32)
t, st, mv_, au = LEAD, [], [], []
for s, pics, taps in S_:
    x = say(s); L = len(x) / SR; stp = s.startswith('Step ') or s.startswith('Want'); t += .25 if stp else 0
    for k in pics: st.append((0 if not st else t + k[1], k[0], len(k) > 2)); (k[1] < L + .1 or print('LATE', s, k, round(L, 2)))
    for o, a, b in taps: mv_.append((t + o, a, b)); au.append((t + o + .2, note(1400, .05, .09, 90))); (o < L or print('LATE tap', s, o, round(L, 2)))
    au.append((t, x)); print(f'{t:6.1f} {L:4.1f} {s}'); t += L + GAP
TOT = round((t - GAP + TAIL) * FPS) / FPS; print('total', TOT, 'words', sum(len(s[0].split()) for s in S_)); assert TOT <= MAX
if os.environ.get('VOICE'): sys.exit()
w = np.zeros(round(TOT * SR), np.float32)
for a, x in au: i = int(a * SR); w[i:i + len(x)] += x[:len(w) - i]
kokoro_tts.save(D + '/voice_x.wav', w)
def sprite(r, f): y, x = np.mgrid[-r:r, -r:r] + .5; d = np.hypot(x, y) / r; a = np.zeros((2 * r, 2 * r, 4), np.uint8); f(a, d); return Image.fromarray(a)
def ring(a, d): a[..., :3] = (255, 179, 0); a[..., 3] = np.where(d < .84, 80, np.where(d < .98, 255, 0))
RING = sprite(76, ring); ease = lambda x: 0 if x <= 0 else 1 if x >= 1 else x * x * (3 - 2 * x); load = lambda n: Image.open(f'{D}/{n}.png').convert('RGB')
tmp = OUT[:-4] + '.tmp.mp4'
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-i', D + '/voice_x.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000', '-t', str(TOT), '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
cur = old = last = raw = None; q = -1
for f in range(round(TOT * FPS)):
    t = f / FPS; z = max(k for k, s in enumerate(st) if s[0] <= t + 1e-6)
    if z != q: old, cur, q = cur, load(st[z][1]), z
    k = 1 if not z or st[z][2] else ease((t - st[z][0]) / .25); mv = [(x, y, max(0, min(1, a / .1, (.6 - a) / .15))) for b, x, y in mv_ for a in [t - b] if 0 <= a <= .6]
    if mv or k < 1 or last != z:
        im = cur.copy() if k >= 1 else Image.blend(old, cur, k)
        for x, y, a in mv: im.paste(RING, (int(x - 76), int(y - 76)), RING.getchannel('A').point(lambda v: int(v * a)))
        raw = im.tobytes(); last = z if not mv and k >= 1 else None
    ff.stdin.write(raw)
ff.stdin.close(); assert ff.wait() == 0; os.replace(tmp, OUT); print('ok', OUT)
