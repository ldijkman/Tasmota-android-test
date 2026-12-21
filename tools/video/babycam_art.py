"""Drawings for the Camera Stream baby camera video (cairo, antialiased).
nursery(): what the old phone's camera sees (a night room, a baby asleep on its back in a sleep sack,
nothing loose in the crib: safe sleep), plus small helpers to turn cairo surfaces into PIL images."""
import math
import cairocffi as cairo
from PIL import Image

MONO = 'DejaVu Sans Mono'


def to_pil(surf):
    w, h = surf.get_width(), surf.get_height()
    im = Image.frombuffer('RGBA', (w, h), bytes(surf.get_data()), 'raw', 'BGRA', 0, 1)
    return im.copy()


def rgb(c, a=1.0):
    return (c[0] / 255, c[1] / 255, c[2] / 255, a)


def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def star(cr, cx, cy, r, n=5, inner=0.45, rot=-math.pi / 2):
    cr.new_path()
    for i in range(2 * n):
        rr = r if i % 2 == 0 else r * inner
        a = rot + i * math.pi / n
        (cr.move_to if i == 0 else cr.line_to)(cx + rr * math.cos(a), cy + rr * math.sin(a))
    cr.close_path()


def stamp_text(cr, x, y, text, size):
    """The app's 'outline' time stamp: white text with a black outline."""
    cr.select_font_face(MONO, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(size)
    cr.new_path(); cr.move_to(x, y); cr.text_path(text)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_source_rgba(0, 0, 0, 1); cr.set_line_width(size * 0.22); cr.stroke_preserve()
    cr.set_source_rgba(1, 1, 1, 1); cr.fill()


def nursery(W=1280, H=960, t=0.0, clock='21/12/2026 23:41:07', name=None, cry=0.0, shift=0):
    """t = seconds (breathing, twinkling); cry 0..1 = the baby is awake and crying (mouth open).
    The room is drawn 1280 x 960; a wider picture shows more wall left and right (shift moves the room)."""
    s = H / 960.0
    vw = 960.0 * W / H
    dx = (vw - 1280) / 2 + shift
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    cr.scale(s, s)
    w, h = vw, 960
    # wall: night blue, lit warm from the night light (right)
    g = cairo.LinearGradient(0, 0, 0, h)
    g.add_color_stop_rgb(0, 0.10, 0.14, 0.27); g.add_color_stop_rgb(1, 0.07, 0.09, 0.18)
    cr.set_source(g); cr.paint()
    # floor
    cr.rectangle(0, 760, w, 200); cr.set_source_rgb(0.16, 0.12, 0.11); cr.fill()
    for i in range(9):
        cr.move_to(0, 760 + i * 26); cr.line_to(w, 760 + i * 26)
    cr.set_source_rgba(0, 0, 0, 0.18); cr.set_line_width(2); cr.stroke()
    cr.rectangle(0, 752, w, 12); cr.set_source_rgb(0.20, 0.22, 0.32); cr.fill()   # skirting board
    cr.save(); cr.translate(dx, 0)
    # wide pictures: a framed balloon picture on the left wall, a toy box and a plant on the right
    rrect(cr, -330, 250, 200, 250, 8); cr.set_source_rgb(0.85, 0.80, 0.70); cr.fill()
    rrect(cr, -316, 264, 172, 222, 4); cr.set_source_rgb(0.55, 0.70, 0.86); cr.fill()
    cr.new_path(); cr.arc(-230, 350, 46, 0, 2 * math.pi); cr.set_source_rgb(0.95, 0.45, 0.40); cr.fill()
    cr.new_path(); cr.move_to(-266, 380); cr.line_to(-194, 380); cr.line_to(-218, 410); cr.line_to(-242, 410); cr.close_path(); cr.fill()
    rrect(cr, -246, 420, 32, 24, 4); cr.set_source_rgb(0.60, 0.42, 0.30); cr.fill()
    rrect(cr, 1330, 640, 240, 120, 12); cr.set_source_rgb(0.42, 0.62, 0.55); cr.fill()            # toy box
    rrect(cr, 1330, 632, 240, 22, 8); cr.set_source_rgb(0.50, 0.70, 0.62); cr.fill()
    for i, c in enumerate(((0.95, 0.5, 0.45), (0.98, 0.82, 0.4), (0.5, 0.7, 0.95))):
        rrect(cr, 1360 + i * 64, 596, 46, 46, 6); cr.set_source_rgb(*c); cr.fill()
    rrect(cr, 1630, 650, 80, 110, 10); cr.set_source_rgb(0.70, 0.45, 0.32); cr.fill()            # plant
    for a, l in ((-1.2, 150), (-0.6, 190), (0, 210), (0.6, 180), (1.1, 140), (-0.25, 170), (0.3, 200)):
        cr.save(); cr.translate(1670, 650); cr.rotate(a * 0.45)
        cr.new_path(); cr.move_to(0, 0); cr.curve_to(-26, -l * 0.4, -14, -l * 0.8, 0, -l); cr.curve_to(14, -l * 0.8, 26, -l * 0.4, 0, 0)
        cr.set_source_rgb(0.30, 0.55, 0.38); cr.fill(); cr.restore()
    # window with moon and stars
    wx, wy, ww, wh = 90, 120, 300, 340
    rrect(cr, wx - 14, wy - 14, ww + 28, wh + 28, 10); cr.set_source_rgb(0.85, 0.82, 0.76); cr.fill()
    g = cairo.LinearGradient(0, wy, 0, wy + wh)
    g.add_color_stop_rgb(0, 0.04, 0.07, 0.20); g.add_color_stop_rgb(1, 0.10, 0.16, 0.36)
    cr.rectangle(wx, wy, ww, wh); cr.set_source(g); cr.fill()
    for i, (sx, sy, r) in enumerate(((130, 180, 7), (220, 150, 5), (330, 200, 6), (170, 300, 4), (300, 330, 5), (120, 400, 5), (250, 250, 3), (350, 410, 4))):
        a = 0.55 + 0.45 * math.sin(t * 2.1 + i * 1.7)
        star(cr, sx, sy, r * 1.6, 4, 0.35); cr.set_source_rgba(1, 0.96, 0.8, a); cr.fill()
    cr.new_path(); cr.arc(300, 210, 42, 0, 2 * math.pi); cr.set_source_rgb(1, 0.95, 0.78); cr.fill()      # crescent moon
    cr.new_path(); cr.arc(283, 198, 38, 0, 2 * math.pi)
    g = cairo.LinearGradient(0, wy, 0, wy + wh); g.add_color_stop_rgb(0, 0.04, 0.07, 0.20); g.add_color_stop_rgb(1, 0.10, 0.16, 0.36)
    cr.set_source(g); cr.fill()
    cr.rectangle(wx + ww / 2 - 6, wy, 12, wh); cr.rectangle(wx, wy + wh / 2 - 6, ww, 12); cr.set_source_rgb(0.85, 0.82, 0.76); cr.fill()
    # curtains
    for side in (-1, 1):
        x0 = wx - 30 if side < 0 else wx + ww + 30
        cr.new_path(); cr.move_to(x0, wy - 40); cr.line_to(x0 - side * 70, wy - 40)
        cr.curve_to(x0 - side * 40, wy + 150, x0 - side * 100, wy + 300, x0 - side * 55, wy + wh + 60)
        cr.line_to(x0 + side * 10, wy + wh + 60); cr.close_path()
        cr.set_source_rgb(0.42, 0.30, 0.46); cr.fill()
    cr.rectangle(wx - 120, wy - 52, ww + 240, 12); cr.set_source_rgb(0.55, 0.45, 0.35); cr.fill()
    # night light glow + dresser on the right
    g = cairo.RadialGradient(1080, 520, 10, 1080, 520, 520)
    g.add_color_stop_rgba(0, 1.0, 0.78, 0.45, 0.55); g.add_color_stop_rgba(0.35, 1.0, 0.70, 0.40, 0.18); g.add_color_stop_rgba(1, 1.0, 0.6, 0.3, 0)
    cr.rectangle(-dx, 0, w, h); cr.set_source(g); cr.fill()
    rrect(cr, 930, 560, 300, 200, 10); cr.set_source_rgb(0.55, 0.40, 0.30); cr.fill()                  # dresser
    for i in range(2):
        rrect(cr, 950, 585 + i * 85, 260, 70, 8); cr.set_source_rgb(0.62, 0.47, 0.36); cr.fill()
        cr.new_path(); cr.arc(1080, 620 + i * 85, 7, 0, 2 * math.pi); cr.set_source_rgb(0.9, 0.8, 0.6); cr.fill()
    # night light (mushroom lamp)
    rrect(cr, 1066, 500, 28, 60, 6); cr.set_source_rgb(0.95, 0.92, 0.85); cr.fill()
    cr.new_path(); cr.arc(1080, 505, 48, math.pi, 2 * math.pi); cr.close_path(); cr.set_source_rgb(1, 0.85, 0.55); cr.fill()
    # teddy bear on the dresser (not in the crib)
    tb = (0.72, 0.52, 0.34)
    def circ(x, y, r, c, a=1):
        cr.new_path(); cr.arc(x, y, r, 0, 2 * math.pi); cr.set_source_rgba(*rgb(tuple(int(v * 255) for v in c), a)); cr.fill()
    circ(1170, 520, 36, tb); circ(1170, 470, 27, tb); circ(1149, 450, 11, tb); circ(1191, 450, 11, tb)
    circ(1170, 478, 11, (0.88, 0.75, 0.6)); circ(1162, 466, 3.5, (0.1, 0.08, 0.06)); circ(1178, 466, 3.5, (0.1, 0.08, 0.06))
    circ(1146, 548, 13, tb); circ(1194, 548, 13, tb)
    # star mobile, high above the crib (out of reach)
    cr.move_to(640, 0); cr.line_to(640, 120); cr.set_source_rgba(0.85, 0.85, 0.9, 0.8); cr.set_line_width(3); cr.stroke()
    sw_ = math.sin(t * 0.9) * 12
    cr.move_to(560 + sw_, 120); cr.line_to(720 + sw_, 120); cr.stroke()
    for i, (dx, ln, col) in enumerate(((-80, 70, (1, 0.85, 0.4)), (0, 110, (0.6, 0.85, 1)), (80, 80, (1, 0.6, 0.7)))):
        x = 640 + dx + sw_
        cr.move_to(x, 120); cr.line_to(x, 120 + ln); cr.set_source_rgba(0.85, 0.85, 0.9, 0.7); cr.set_line_width(2); cr.stroke()
        star(cr, x, 120 + ln + 18, 20, 5, 0.45, -math.pi / 2 + math.sin(t * 1.3 + i) * 0.3); cr.set_source_rgb(*col); cr.fill()
    # crib, seen a little from above (the camera stands high on a shelf)
    X0, X1 = 310, 970
    wood, wood2, wood3 = (0.94, 0.89, 0.81), (0.78, 0.72, 0.64), (0.86, 0.80, 0.72)
    cr.set_source_rgb(*wood2)
    rrect(cr, 346, 380, 26, 140, 8); cr.fill(); rrect(cr, 908, 380, 26, 140, 8); cr.fill()      # back posts
    rrect(cr, 346, 396, 588, 18, 8); cr.fill()                                                  # back rail
    for i in range(13):
        x = 380 + i * 520 / 12
        rrect(cr, x - 5, 410, 10, 80, 5); cr.fill()                                             # back bars
    # mattress top (fitted sheet)
    cr.new_path(); cr.move_to(352, 486); cr.line_to(928, 486); cr.line_to(958, 602); cr.line_to(322, 602); cr.close_path()
    g = cairo.LinearGradient(0, 486, 0, 602); g.add_color_stop_rgb(0, 0.76, 0.81, 0.90); g.add_color_stop_rgb(1, 0.88, 0.91, 0.97)
    cr.set_source(g); cr.fill()
    # baby asleep on its back, in a sleep sack (no pillow, no loose blanket, no toys: safe sleep)
    br = 1 + 0.04 * math.sin(t * 2 * math.pi / 3.2)                                            # breathing
    cr.save(); cr.translate(700, 548); cr.scale(1, br)
    rrect(cr, -170, -46, 330, 92, 46); cr.set_source_rgb(0.55, 0.72, 0.92); cr.fill()            # sleep sack
    rrect(cr, -170, -46, 330, 92, 46); cr.set_source_rgba(0.35, 0.50, 0.75, 0.5); cr.set_line_width(3); cr.stroke()
    for sx, sy in ((-110, -16), (-30, 18), (40, -20), (110, 12), (-70, 22), (80, -2)):
        star(cr, sx, sy, 10, 5, 0.45); cr.set_source_rgba(1, 1, 1, 0.9); cr.fill()
    cr.restore()
    skin, cheek = (0.98, 0.84, 0.72), (1.0, 0.65, 0.62)
    for hy_ in (512, 586):                                                                       # little hands
        cr.new_path(); cr.arc(560, hy_, 15, 0, 2 * math.pi); cr.set_source_rgb(*skin); cr.fill()
    hx, hy = 480, 546
    cr.new_path(); cr.arc(hx + 40, hy, 22, 0, 2 * math.pi); cr.set_source_rgb(0.55, 0.72, 0.92); cr.fill()   # sack collar
    cr.new_path(); cr.arc(hx, hy, 56, 0, 2 * math.pi); cr.set_source_rgb(*skin); cr.fill()      # head
    cr.new_path(); cr.arc(hx - 50, hy - 4, 12, 1.7, 4.6); cr.set_source_rgb(0.55, 0.38, 0.26); cr.set_line_width(6); cr.stroke()  # hair
    cr.new_path(); cr.arc(hx - 44, hy + 10, 10, 2.0, 3.6); cr.stroke()
    for ey in (-20, 18):                                                                         # eyes (face up: head left, feet right)
        cr.new_path()
        if cry > 0.5:
            cr.move_to(hx - 4, hy + ey - 10); cr.line_to(hx + 8, hy + ey); cr.line_to(hx - 4, hy + ey + 10)
        else:
            cr.arc(hx - 6, hy + ey, 10, -math.pi / 2 + 0.35, math.pi / 2 - 0.35)
        cr.set_source_rgb(0.25, 0.17, 0.14); cr.set_line_width(4); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    for ey in (-34, 32):
        cr.new_path(); cr.arc(hx + 18, hy + ey, 11, 0, 2 * math.pi); cr.set_source_rgba(*cheek, 0.45); cr.fill()
    if cry > 0.5:
        cr.save(); cr.translate(hx + 30, hy); cr.scale(1.25, 1); cr.new_path(); cr.arc(0, 0, 11, 0, 2 * math.pi); cr.restore()
        cr.set_source_rgb(0.55, 0.18, 0.2); cr.fill()
    else:
        cr.new_path(); cr.arc(hx + 28, hy, 8, -math.pi / 2 + 0.4, math.pi / 2 - 0.4); cr.set_source_rgb(0.75, 0.42, 0.4); cr.set_line_width(3.5); cr.stroke()
    # front of the crib: top rail, bars, bottom rail, posts
    cr.set_source_rgb(*wood3)
    for i in range(14):
        x = X0 + 34 + i * (X1 - X0 - 68) / 13
        rrect(cr, x - 7, 610, 14, 118, 7); cr.fill()
    cr.set_source_rgb(*wood)
    rrect(cr, X0 - 6, 594, X1 - X0 + 12, 26, 10); cr.fill()                                     # front top rail
    rrect(cr, X0 - 6, 722, X1 - X0 + 12, 24, 10); cr.fill()                                     # front bottom rail
    rrect(cr, X0 - 22, 560, 34, 228, 10); cr.fill(); rrect(cr, X1 - 12, 560, 34, 228, 10); cr.fill()   # front posts
    hx, hy = 480, 546
    # soft shadow under the crib
    g = cairo.RadialGradient(640, 790, 20, 640, 790, 420)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.35); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.save(); cr.translate(0, 790); cr.scale(1, 0.12); cr.translate(0, -790)
    cr.new_path(); cr.arc(640, 790, 420, 0, 2 * math.pi); cr.set_source(g); cr.fill(); cr.restore()
    if cry > 0:
        for k in range(3):
            r = 70 + k * 34
            cr.new_path(); cr.arc(hx, hy, r, -2.4, -1.1)
            cr.set_source_rgba(1, 0.42, 0.42, 0.9 * cry * (1 - k * 0.25)); cr.set_line_width(7); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    elif t >= 0:
        for k in range(3):                                                                          # z z z
            u = ((t * 0.5 + k / 3.0) % 1.0)
            cr.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(26 + 14 * u)
            cr.move_to(hx + 20 + 50 * u, hy - 80 - 120 * u)
            cr.set_source_rgba(0.85, 0.9, 1.0, math.sin(math.pi * u) * 0.9); cr.show_text('z')
    cr.restore()
    # night camera look: a little vignette
    g = cairo.RadialGradient(w / 2, 480, 300, w / 2, 480, 820 * max(1.0, w / 1280))
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.45)
    cr.rectangle(0, 0, w, h); cr.set_source(g); cr.fill()
    if clock:
        stamp_text(cr, 26, h - 30, clock, 46)
    if name:
        cr.select_font_face(MONO, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(46)
        tw = cr.text_extents(name)[4]
        stamp_text(cr, (w - tw) / 2, 64, name, 46)
    return to_pil(surf).convert('RGB')


if __name__ == '__main__':
    nursery(2340, 1080, clock=None, shift=-120).save('/tmp/nursery_wide.jpg', quality=92)
    nursery().save('/tmp/nursery.jpg', quality=92)
    nursery(t=1.0, cry=1.0, name='Baby room').save('/tmp/nursery_cry.jpg', quality=92)


# ---------------------------------------------------------------- the Camera Stream screen (2.21), drawn 1:1
# Geometry measured on Lubèrth's A40 screenshot (2340 x 1080, 3 px per dp, app window from x = 84).
import os, qrcode
from PIL import ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = '/home/claude/film_baby/'          # icon_mic/map/rot/wrench.png cut from the A40 screenshot (Android's own icons)
IP, TSIP = '10.10.100.124', '100.67.38.94'
GREEN, ORANGE, RED, GREYT = (61, 220, 132), (245, 166, 35), (255, 107, 107), (170, 170, 170)
FI = '/usr/share/fonts/opentype/inter/'


def pfont(w, s): return ImageFont.truetype(FI + f'Inter-{w}.otf', max(6, round(s)))
def pmono(s, bold=False): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono%s.ttf' % ('-Bold' if bold else ''), max(6, round(s)))


_QR = {}
def qr_img(url, px=None, border=2):
    """QR like the app's Qr.java (level M, 2 modules white edge); px = side in pixels (sharp, nearest)."""
    k = (url, px, border)
    if k not in _QR:
        q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=border)
        q.add_data(url); q.make(fit=True)
        im = q.make_image(fill_color='black', back_color='white').convert('RGB')
        if px: im = im.resize((px, px), Image.NEAREST if px >= im.width else Image.LANCZOS)
        _QR[k] = im
    return _QR[k]


_ICON = {}
def icon(name, size):
    k = (name, size)
    if k not in _ICON:
        g = Image.open(ICONS + f'icon_{name}.png').convert('L').resize((size, size), Image.LANCZOS)
        im = Image.new('RGBA', (size, size), (255, 255, 255, 0)); im.putalpha(g); _ICON[k] = im
    return _ICON[k]


def camscreen(t=0.0, sound=True, lvl=15, ts=True, qr=True, watch=0, listen=0, dim=0.0, big=None, cry=0.0,
              press=None, perm=0.0, k=0.5, clock=None, shift=-380, sound_err=False):
    """The phone screen as an RGB image (2340 x 1080 times k). big = 'baby'|'stream'|'away' shows the big QR;
    press = index of the pressed bar item; perm = 0..1 the Android microphone question."""
    W, H = round(2340 * k), round(1080 * k)
    P = lambda v: round(v * k)
    im = nursery(W, H, t=t, clock=None, cry=cry, shift=shift).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    if clock is None:
        s = 7 + int(t); clock = '21/12/2026 23:41:%02d' % (s % 60)
    base = f'http://{IP}:8080'
    baby = sound
    if dim < 1:
        # info box
        lines = []
        if baby: lines.append((f'Baby:     {base}/  picture + sound', ORANGE, True))
        lines += [(f'Live:     {base}/stream', GREEN, False), (f'Picture:  {base}/snapshot.jpg', GREEN, False)]
        if ts: lines.append((f'Away:     http://{TSIP}:8080' + ('/' if baby else '/stream'), GREEN, False))
        wl = 'Nobody watching' if watch == 0 else '1 watching' if watch == 1 else f'{watch} watching'
        if baby: wl += ', nobody listening' if listen == 0 else ', 1 listening' if listen == 1 else f', {listen} listening'
        lines += [(wl, GREEN, False), ('Camera Stream 2.21', GREEN, False)]
        fr, fb = pmono(P(45)), pmono(P(45), True)
        tw = max(d.textlength(s_, font=fb if b else fr) for s_, c, b in lines)
        x0, y0, lh = P(114), P(30), P(53)
        d.rectangle((x0, y0, x0 + tw + P(48), y0 + P(24) * 2 + lh * len(lines) - P(8)), fill=(0, 0, 0, 170))
        for i, (s_, c, b) in enumerate(lines):
            d.text((x0 + P(24), y0 + P(24) + i * lh), s_, font=fb if b else fr, fill=c)
        # time label on the screen, bottom left (Settings > Time position: bottom left)
        ft = pmono(P(45), True); tw2 = d.textlength(clock, font=ft)
        d.rectangle((P(114), P(888) - P(24) - P(53), P(114) + tw2 + P(24), P(888)), fill=(0, 0, 0, 200))
        d.text((P(126), P(888) - P(12) - P(53)), clock, font=ft, fill=(255, 255, 255))
        # QR row
        if qr:
            boxes = ([('Baby', ORANGE, base + '/'), ('Stream', (255, 255, 255), base + '/stream')] if baby else [('Home', (255, 255, 255), base + '/stream')])
            if ts: boxes.append(('Baby away' if baby else 'Away', GREEN, f'http://{TSIP}:8080' + ('/' if baby else '/stream')))
            n = len(boxes); bw, gap = P(210), P(30)
            xs = [P(1211) - (n * bw + (n - 1) * gap) / 2 + i * (bw + gap) for i in range(n)]
            fl = pfont('Bold', P(33))
            for x, (lab, col, url) in zip(xs, boxes):
                x = round(x)
                d.rectangle((x, P(634), x + bw, P(678)), fill=(0, 0, 0, 170))
                lw = d.textlength(lab, font=fl); d.text((x + (bw - lw) / 2, P(638)), lab, font=fl, fill=col)
                d.rectangle((x, P(678), x + bw - 1, P(888)), fill=(255, 255, 255, 255))
                ov.paste(qr_img(url, bw - 2 * P(9), border=2), (x + P(9), P(678) + P(9)))
        # menu bar
        d.rectangle((0, P(925), W, H), fill=(0, 0, 0, 179))
        cxs = [425, 818.5, 1211.5, 1604.5, 1998]
        if press is not None:
            c = cxs[press]; d.rectangle((P(c - 196), P(925), P(c + 196), H), fill=(255, 255, 255, 60))
        fl = pfont('Regular', P(36))
        home = base + ('/' if baby else '/stream')
        labels = []
        if sound and not sound_err:
            nb = round(max(0, lvl) / 20.0); col = RED if lvl > 70 else ORANGE if lvl > 40 else GREEN
            labels.append(('Sound ', col, nb))
        else:
            labels.append(('Sound OFF', GREYT, None))
        labels += [('Tailscale ON' if ts else 'Tailscale OFF', GREEN if ts else RED, None), ('QR' if qr else 'QR hidden', (255, 255, 255) if qr else GREYT, None),
                   ('Flip', (255, 255, 255), None), ('Settings', (255, 255, 255), None)]
        for i, ((lab, col, nb), c) in enumerate(zip(labels, cxs)):
            if i == 2:
                q = qr_img(home, P(78), border=1); ov.paste(q, (round(P(c) - q.width / 2), P(935)))
            else:
                ic = icon(['mic', 'map', None, 'rot', 'wrench'][i], P(78)); ov.paste(ic, (round(P(c) - ic.width / 2), P(935)), ic)
            tw3 = d.textlength(lab, font=fl)
            if nb is not None:
                sq, sg = P(30), P(6); tot = tw3 + 5 * sq + 4 * sg; x = P(c) - tot / 2
                d.text((x, P(1018)), lab, font=fl, fill=col); x += tw3
                for j in range(5):
                    bx = x + j * (sq + sg)
                    if j < nb: d.rectangle((bx, P(1024), bx + sq, P(1024) + sq), fill=col)
                    else: d.rectangle((bx, P(1024), bx + sq, P(1024) + sq), outline=col, width=max(1, P(3)))
            else:
                d.text((P(c) - tw3 / 2, P(1018)), lab, font=fl, fill=col)
    im = Image.alpha_composite(im, ov)
    if big:
        o2 = Image.new('RGBA', (W, H), (0, 0, 0, 238)); d2 = ImageDraw.Draw(o2)
        url = {'baby': base + '/', 'stream': base + '/stream', 'away': f'http://{TSIP}:8080/'}[big]
        title = {'baby': 'Home Wi-Fi: picture + sound', 'stream': 'Stream: live picture, no sound', 'away': 'Baby away (Tailscale): picture + sound'}[big]
        hint = (['Scan it with the camera of the other phone.', 'The page shows the picture: tap Listen for the sound.', 'Tap anywhere to close.'] if big != 'stream'
                else ['Scan it with the camera of the other phone.', 'In Scan & Control: Cameras › Add, paste the address.', 'Tap anywhere to close.'])
        side = P(600); top = P(60)
        q = qr_img(url, side - 2 * P(36), border=0); o2.paste((255, 255, 255, 255), (P(1211) - side // 2, top, P(1211) - side // 2 + side, top + side))
        o2.paste(q, (P(1211) - side // 2 + P(36), top + P(36)))
        fm = pmono(P(51)); y = top + side + P(42)
        for s_ in (title, url):
            tw4 = d2.textlength(s_, font=fm); d2.text((P(1211) - tw4 / 2, y), s_, font=fm, fill=GREEN); y += P(62)
        fh = pfont('Regular', P(42)); y += P(20)
        for s_ in hint:
            tw4 = d2.textlength(s_, font=fh); d2.text((P(1211) - tw4 / 2, y), s_, font=fh, fill=(204, 204, 204)); y += P(54)
        im = Image.alpha_composite(im, o2)
    if perm > 0:
        o3 = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d3 = ImageDraw.Draw(o3)
        d3.rectangle((0, 0, W, H), fill=(0, 0, 0, 140))
        bw, bh = P(1020), P(470); x0, y0 = P(1170) - bw // 2, P(540) - bh // 2
        d3.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), P(28), fill=(250, 250, 250))
        mic = icon('mic', P(84)).copy(); tint = Image.new('RGBA', mic.size, (0, 105, 92, 255)); tint.putalpha(mic.getchannel('A').point(lambda v: min(255, v * 2)))
        o3.paste(tint, (P(1170) - mic.width // 2, y0 + P(34)), tint)
        f1 = pfont('Medium', P(46)); s1 = 'Allow Camera Stream to record audio?'
        tw5 = d3.textlength(s1, font=f1); d3.text((P(1170) - tw5 / 2, y0 + P(140)), s1, font=f1, fill=(33, 33, 33))
        fb2 = pfont('SemiBold', P(42))
        for j, s2 in enumerate(('Allow', 'Deny')):
            yy = y0 + P(250) + j * P(100)
            tw6 = d3.textlength(s2, font=fb2); d3.text((P(1170) - tw6 / 2, yy + P(22)), s2, font=fb2, fill=(0, 121, 107))
        a = round(255 * perm); o3.putalpha(o3.getchannel('A').point(lambda v: v * a // 255))
        im = Image.alpha_composite(im, o3)
    if dim > 0:
        im = Image.alpha_composite(im, Image.new('RGBA', (W, H), (0, 0, 0, round(235 * dim))))
    return im.convert('RGB')


def screen_xy(x, y, k=0.5):
    return x * k, y * k


BAR_X = [425, 818.5, 1211.5, 1604.5, 1998]     # menu bar item centres (screen px at k = 1)
ALLOW = (1170, 540 - 235 + 250 + 45)           # the Allow button centre


def land_phone(screen, W):
    """An old phone lying sideways, with this screen image."""
    H = round(W * 0.505)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), round(H * 0.11), fill=(28, 28, 32), outline=(92, 92, 100), width=max(3, W // 240))
    mx, my = round(W * 0.045), round(H * 0.045)
    sw, sh = W - 2 * mx, H - 2 * my
    scr = screen.resize((sw, round(sw * screen.height / screen.width)), Image.LANCZOS)
    if scr.height > sh: scr = scr.resize((round(sh * screen.width / screen.height), sh), Image.LANCZOS)
    m = Image.new('L', scr.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, scr.width - 1, scr.height - 1), round(scr.height * 0.06), fill=255)
    im.paste(scr, ((W - scr.width) // 2, (H - scr.height) // 2), m)
    d.ellipse((round(W * 0.018) - 5, H // 2 - 5, round(W * 0.018) + 5, H // 2 + 5), fill=(70, 70, 78))
    return im


def land_screen_box(W, screen_w, screen_h):
    """(x, y, scale) of the screen inside land_phone(W)."""
    H = round(W * 0.505); mx, my = round(W * 0.045), round(H * 0.045); sw, sh = W - 2 * mx, H - 2 * my
    s = sw / screen_w
    if screen_h * s > sh: s = sh / screen_h
    return ((W - screen_w * s) / 2, (H - screen_h * s) / 2, s)


def chrome_bar(w, url, k=1.0):
    """Status bar + address bar like Chrome on Android (dark)."""
    sb, ab = round(64 * k), round(150 * k)
    im = Image.new('RGB', (w, sb + ab), (32, 33, 36)); d = ImageDraw.Draw(im)
    f = pfont('Medium', 34 * k)
    d.text((round(36 * k), round(12 * k)), '23:41', font=f, fill=(230, 230, 230))
    for i in range(4):                                                             # signal + battery
        x = w - round(170 * k) + i * round(14 * k); hh = round((10 + i * 7) * k)
        d.rectangle((x, sb - round(14 * k) - hh, x + round(9 * k), sb - round(14 * k)), fill=(230, 230, 230))
    d.rounded_rectangle((w - round(96 * k), round(20 * k), w - round(40 * k), round(44 * k)), round(5 * k), outline=(230, 230, 230), width=max(1, round(3 * k)))
    d.rectangle((w - round(92 * k), round(24 * k), w - round(58 * k), round(40 * k)), fill=(230, 230, 230))
    d.rounded_rectangle((round(28 * k), sb + round(26 * k), w - round(28 * k), sb + ab - round(26 * k)), round(50 * k), fill=(60, 62, 66))
    fu = pfont('Regular', 44 * k); y = sb + (ab - round(56 * k)) // 2
    d.text((round(150 * k), y), url, font=fu, fill=(235, 235, 235))
    # 'not secure' info icon: a small circle with i
    cx, cy = round(92 * k), sb + ab // 2
    d.ellipse((cx - round(20 * k), cy - round(20 * k), cx + round(20 * k), cy + round(20 * k)), outline=(200, 200, 200), width=max(1, round(3 * k)))
    d.text((cx - round(4 * k), cy - round(18 * k)), 'i', font=pfont('Bold', 30 * k), fill=(200, 200, 200))
    return im


def port_phone(screen, W):
    """A phone held upright; screen = an image already width-scaled to any size (it is fitted to the screen)."""
    sw = W - 2 * round(W * 0.045)
    sc = screen.resize((sw, round(sw * screen.height / screen.width)), Image.LANCZOS)
    top, bot = round(W * 0.09), round(W * 0.08)
    H = sc.height + top + bot
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), round(W * 0.12), fill=(24, 24, 28), outline=(96, 96, 104), width=max(3, W // 140))
    m = Image.new('L', sc.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, sc.width - 1, sc.height - 1), round(W * 0.05), fill=255)
    im.paste(sc, ((W - sc.width) // 2, top), m)
    d.ellipse((W // 2 - round(W * 0.016), round(top * 0.42) - round(W * 0.016), W // 2 + round(W * 0.016), round(top * 0.42) + round(W * 0.016)), fill=(60, 60, 68))
    return im
