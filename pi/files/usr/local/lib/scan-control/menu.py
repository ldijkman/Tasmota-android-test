#!/usr/bin/python3 -I
"""The menu of the house server on the Raspberry Pi: arrow keys, numbers or the mouse. Only Python itself, nothing to install.
Every line runs one command: scan-control <name>."""
import curses, ipaddress, json, locale, math, os, re, shutil, signal, socket, subprocess, sys, tempfile, termios, threading, time, urllib.request

CMD = '/usr/local/bin/scan-control'
PROG = '/opt/scan-control/scan-control.py'
TXT = '/boot/firmware/scan-control.txt'
HOME = '/var/lib/scan-control'
ME = os.path.abspath(__file__)
# key, command, name, what it does, question (asked first), how it ends: 'enter' = read it and press Enter, '' = straight back, 'bye' = the Pi goes off
ITEMS = [
    ('c', 'qr', 'QR code', 'open the house server on your phone', '', ''),
    ('1', 'restart', 'Restart the house server', 'takes a few seconds', '', 'enter'),
    ('2', 'stop', 'Stop the house server', 'until the next start of the Pi', 'Stop the house server? Rules and schedules on it stop too.', 'enter'),
    ('3', 'start', 'Start the house server', 'when you stopped it', '', 'enter'),
    ('4', 'pin', 'New PIN', 'for your phones and PC', '', 'enter'),
    ('5', 'update', 'Update the house server', 'get the newest version now', '', 'enter'),
    ('6', 'log', 'Log', 'what it says now. Ctrl+C = back to this menu', '', ''),
    ('7', 'wifi', 'Wi-Fi', 'choose another network', '', ''),
    ('8', 'system', 'Update Raspberry Pi OS', 'asks your login password, takes some minutes', '', 'enter'),
    ('9', 'reboot', 'Restart the Pi', 'back in about a minute', 'Restart the Raspberry Pi now?', 'bye'),
    ('0', 'poweroff', 'Switch the Pi off', 'wait for the green light to stop, then unplug', 'Switch the Raspberry Pi off? You need to unplug it and plug it in to start it again.', 'bye'),
    ('m', 'more', 'More tools', 'scenes, a health check, files, Tailscale', '', ''),
    ('q', '', 'Close this menu', 'the house server keeps running', '', ''),
    ('f', 'fact', 'Fun fact: Python', 'who made it, and how old is it?', '', ''),
]
MORE = [
    ('1', 'scenes', 'Scenes', 'choose one and it runs', '', ''),
    ('2', '#check', 'Is everything OK?', 'power, temperature, SD-card, network', '', 'enter'),
    ('3', '#settings', 'Settings file', 'change scan-control.txt: Wi-Fi, PIN, login', '', 'enter'),
    ('4', '#tailscale', 'Tailscale', 'your lamps from anywhere, with a QR code', '', 'enter'),
    ('5', '#files', 'Files', 'two lists, with the mouse. F10 = back', '', ''),
    ('b', 'back', 'Back', 'to the first menu', '', ''),
]      # '#' = a tool in this file: menu.py --tool NAME
SCAN = ["███████╗ ██████╗ █████╗ ███╗   ██╗", "██╔════╝██╔════╝██╔══██╗████╗  ██║", "███████╗██║     ███████║██╔██╗ ██║",
        "╚════██║██║     ██╔══██║██║╚██╗██║", "███████║╚██████╗██║  ██║██║ ╚████║", "╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═══╝"]
CONTROL = [" ██████╗ ██████╗ ███╗   ██╗████████╗██████╗  ██████╗ ██╗", "██╔════╝██╔═══██╗████╗  ██║╚══██╔══╝██╔══██╗██╔═══██╗██║",
           "██║     ██║   ██║██╔██╗ ██║   ██║   ██████╔╝██║   ██║██║", "██║     ██║   ██║██║╚██╗██║   ██║   ██╔══██╗██║   ██║██║",
           "╚██████╗╚██████╔╝██║ ╚████║   ██║   ██║  ██║╚██████╔╝███████╗", " ╚═════╝ ╚═════╝ ╚═╝  ╚═══╝   ╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚══════╝"]
LAMP = ["....yyy....", "..yyyyyyy..", ".yyyywyyyy.", ".yyywwwyyy.", "yyyyywyyyyy", "yyyyyyyyyyy",
        ".yyyyyyyyy.", "..yyyyyyy..", "...ooooo...", "...ggggg...", "...ooooo...", "....ggg...."]      # as in the PC version
LIGHT, DARK = {'y': 221, 'w': 230, 'o': 172, 'g': 245}, {'y': 240, 'w': 243, 'o': 238, 'g': 245}      # the lamp is on when the house server runs
def fact():
    """this menu and the house server are written in Python: who made it, and the ages of today"""
    t = time.localtime(); age = lambda y, m, d: t.tm_year - y - ((t.tm_mon, t.tm_mday) < (m, d))
    return [('FUN FACT: PYTHON', 'amber'), ('', ''),
            ('Who made it    Guido van Rossum, from the Netherlands', ''), ('               born 31 January 1956, now %d years old' % age(1956, 1, 31), 'grey'), ('', ''),
            ('Where          Amsterdam, at CWI', ''), ('               he began around Christmas 1989, %d years ago' % age(1989, 12, 25), 'grey'), ('', ''),
            ('First release  20 February 1991', ''), ('               so Python is now %d years old' % age(1991, 2, 20), 'grey'), ('', ''),
            ('The name       not the snake: Monty Python\'s Flying Circus', ''), ('', ''),
            ('On this Pi     Python %s, it runs this menu and the house server' % sys.version.split()[0], ''), ('', ''),
            ('Lubèrth never liked it. Now his programs rely on it ;-)', 'amber')]
FADE = [221, 221, 221, 214, 214, 214, 214, 208, 208, 208, 202, 202]      # from light to dark amber, as in the PC version
PLAIN = os.environ.get('TERM', '') == 'linux'      # the Pi's own screen: 16 colours, its own letters, no mouse
ON, OFF, BOX = ('*', '*', '┌┐└┘') if PLAIN else ('●', '○', '╭╮╰╯')
WHEEL_UP, WHEEL_DOWN = getattr(curses, 'BUTTON4_PRESSED', 0x80000), getattr(curses, 'BUTTON5_PRESSED', 0x200000)


QR = {}
def qr(url):
    """the address as lines of half blocks (light = drawn), made by the encoder of the program itself"""
    if url not in QR:
        QR[url] = []
        try:
            if 'f' not in QR:
                g = {}; exec(re.search(r'^def qr_matrix\(.*?(?=^\S)', open(PROG, encoding='utf-8').read(), re.M | re.S).group(0), g); QR['f'] = g['qr_matrix']
            m = QR['f'](url); n = len(m) + 4; g = [[0] * n] * 2 + [[0, 0] + [int(bool(v)) for v in l] + [0, 0] for l in m] + [[0] * n] * 2
            if len(g) % 2: g.append([0] * n)
            QR[url] = [''.join(' ▀▄█'[(not a) + 2 * (not b)] for a, b in zip(g[i], g[i + 1])) for i in range(0, len(g), 2)]
        except Exception: pass
    return QR[url]


def ask(*a):
    try: return subprocess.run(a, capture_output=True, text=True, timeout=8).stdout
    except Exception: return ''


def answers(wait=5):
    """does the house server really answer? A program that hangs is still "active" for Linux"""
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:8800/manifest.json', timeout=wait) as r: return b'Scan & Control' in r.read(9000)
    except Exception: return False


def long(t, sec=True):
    """1 d 2 h 05 min 09 s; without the seconds: only the two largest, 1 d 2 h"""
    t = max(0, int(t)); d, h, m, s = t // 86400, t // 3600 % 24, t // 60 % 60, t % 60
    L = (['%d d' % d] if d else []) + (['%d h' % h] if d or h else []) + (['%02d min' % m if d or h else '%d min' % m] if t >= 60 or not sec else []) + (['%02d s' % s if t >= 60 else '%d s' % s] if sec else [])
    return ' '.join(L if sec else L[:2])


def board():
    """which Pi, 32 or 64-bit, which Linux"""
    L = []
    try: L.append(re.sub(r' Plus\b', '+', re.sub(r' Rev .*', '', open('/proc/device-tree/model', encoding='utf-8', errors='replace').read().strip('\0 \n'))))
    except OSError: pass
    L.append('64-bit' if sys.maxsize > 2 ** 32 else '32-bit')
    try: o = open('/etc/os-release', encoding='utf-8').read(); L.append(('Debian' if re.search(r'(?m)^ID="?(debian|raspbian)', o) else re.search(r'(?m)^NAME="?([^"\n]+)', o).group(1)) + ' ' + re.search(r'(?m)^VERSION_ID="?([\d.]+)', o).group(1))
    except Exception: pass
    return [x for x in L if x]


def look():
    """what the top of the screen shows"""
    u = dict(l.split('=', 1) for l in ask('systemctl', 'show', 'scan-control', '-p', 'ActiveState', '-p', 'ActiveEnterTimestampMonotonic').splitlines() if '=' in l)
    s = {'on': u.get('ActiveState') == 'active', 'since': int(u.get('ActiveEnterTimestampMonotonic') or 0) / 1e6, 'v': '', 'web': [], 'pi': [], 'board': board()}
    try: s['v'] = re.search(r"^VERSION = '([0-9.]+)'", open(PROG, encoding='utf-8').read(6000), re.M).group(1)
    except Exception: pass
    s['web'] = ['http://%s.local:8800' % socket.gethostname().split('.')[0]]
    for l in ask('ip', '-4', '-o', 'addr', 'show', 'scope', 'global').splitlines():
        p = l.split()
        if len(p) > 3 and not re.match(r'(docker|br-|veth|virbr)', p[1]) and not p[3].startswith('169.254.'): s['web'].append('http://%s:8800' % p[3].split('/')[0])
    try:
        with open('/sys/class/thermal/thermal_zone0/temp') as f: s['pi'].append('%d °C' % round(int(f.read()) / 1000))
    except Exception: pass
    try:
        m = dict(re.findall(r'^(MemTotal|MemAvailable):\s+(\d+)', open('/proc/meminfo').read(), re.M)); s['pi'].append('free: memory %d of %d MB' % (int(m['MemAvailable']) // 1024, int(m['MemTotal']) // 1024))
    except Exception: pass
    try: s['up'] = long(float(open('/proc/uptime').read().split()[0]), False)
    except Exception: s['up'] = ''
    try: d = shutil.disk_usage('/'); s['pi'].append('SD-card %.1f of %.0f GB' % (d.free / 1e9, d.total / 1e9))
    except Exception: pass
    return s


class Menu:
    def __init__(self):
        self.i, self.rows, self.st, self.new, self.end = 0, {}, None, threading.Event(), False; self.items, self.up = ITEMS, []; self.beat, self.asked = None, False

    def watch(self):
        while not self.end:
            s = look()
            if s != self.st: self.st = s
            self.new.wait(4); self.new.clear()

    def pulse(self):
        """asks the house server every 4 seconds: every answer is one calm beat of the lamp"""
        while not self.end:
            ok = answers()
            if ok: self.beat = time.monotonic()
            self.asked = True; time.sleep(4 if ok else 2)

    def life(self):
        """(on | start | stuck | off, seconds)"""
        s, t = self.st, time.monotonic()
        if not s['on']: return 'off', 0
        if self.beat and t - self.beat < 12: return 'on', t - s['since']
        return ('start' if t - s['since'] < 60 else 'stuck'), t - max(self.beat or 0, s['since'])

    def glow(self):
        """0 .. 1 .. 0 in the 3 seconds after an answer"""
        t = time.monotonic() - self.beat if self.beat else 9
        return math.sin(math.pi * t / 3) ** 2 if t < 3 else 0

    def start(self):
        self.w = curses.initscr(); curses.noecho(); curses.cbreak(); self.w.keypad(True)
        if hasattr(curses, 'set_escdelay'): curses.set_escdelay(40)
        try: curses.curs_set(0)
        except curses.error: pass
        self.col = {}
        if curses.has_colors():
            curses.start_color(); curses.use_default_colors(); many = curses.COLORS >= 256
            amber, grey = (214, 245) if many else (curses.COLOR_YELLOW, -1)
            for n, (name, f, b) in enumerate([('amber', amber, -1), ('grey', grey, -1), ('green', 77 if many else curses.COLOR_GREEN, -1), ('red', 203 if many else curses.COLOR_RED, -1), ('sel', 16 if many else curses.COLOR_BLACK, amber),
                                              ('qr', 231 if many else curses.COLOR_WHITE, 16 if many else curses.COLOR_BLACK), ('edge', 94 if many else curses.COLOR_YELLOW, -1)] + [('f%d' % k, c if many else amber, -1) for k, c in enumerate(FADE)], 1):
                curses.init_pair(n, f, b); self.col[name] = curses.color_pair(n) | (0 if many or name in ('sel', 'grey') else curses.A_BOLD)
        self.pairs, self.next = {}, 40; curses.mouseinterval(0); curses.mousemask(curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION); self.mouse(True); self.w.timeout(200)

    def mouse(self, on):      # 1003 = also tell where the mouse is without a click, so the line under it lights up
        if not PLAIN: sys.stdout.write('\033[?1003h\033[?1006h' if on else '\033[?1003l\033[?1006l'); sys.stdout.flush()

    def stop(self):
        self.mouse(False)
        try: self.w.keypad(False); curses.echo(); curses.nocbreak(); curses.endwin()
        except curses.error: pass

    def put(self, y, x, t, how=''):
        H, W = self.w.getmaxyx(); a = self.col.get(how, 0) if isinstance(how, str) else how
        if 0 <= y < H and x < W - 1:
            try: self.w.addstr(y, x, t[:W - 1 - x], a)
            except curses.error: pass

    def art(self, y, x, lines, fade):
        for k, l in enumerate(lines):
            for m in re.finditer(r'█+|[╗╔╝╚║═]+', l): self.put(y + k, x + m.start(), m.group(), 'f%d' % fade[k] if m.group()[0] == '█' else 'edge')

    def lamp(self, y, x, on):
        """6 lines of half blocks: 2 pixels in every letter. The light grows from the middle at every answer of the house server"""
        many = curses.has_colors() and curses.COLORS >= 256 and curses.COLOR_PAIRS > 80; C = LIGHT if on else DARK; R = 1 + 5.5 * self.glow() if on else 0
        def c_(r, c):
            p = LAMP[r][c]; d = math.hypot(c - 5, r - 4)
            return C[p] if not on or p not in 'yw' else 230 if d <= R * .6 else 228 if d <= R else LIGHT['y']
        for r in range(0, len(LAMP), 2):
            for c, (t, b) in enumerate(zip(LAMP[r], LAMP[r + 1])):
                if t == b == '.': continue
                ch = '▀' if t != '.' else '▄'
                if many:
                    k = (c_(r, c) if t != '.' else c_(r + 1, c), c_(r + 1, c) if t != '.' and b != '.' else -1)
                    if k not in self.pairs: curses.init_pair(self.next, *k); self.pairs[k] = curses.color_pair(self.next); self.next += 1
                    a = self.pairs[k]
                else: ch = '█' if t != '.' and b != '.' else ch; a = self.col.get('amber' if on and r < 8 else 'grey', 0) | (curses.A_BOLD if on and r < 8 and self.glow() > .4 else 0)
                self.put(y + r // 2, x + c, ch, a)

    def draw(self):
        self.w.erase(); H, W = self.w.getmaxyx(); n = len(self.items); x, y = 2, 1; B = curses.A_BOLD; lamp = W >= 64 and H >= len(ITEMS) + 9; need = len(ITEMS) + 9; big = False
        if W >= 102 and H >= need + 8: self.art(y, x, SCAN, range(0, 12, 2)); self.put(y + 2, x + 36, '&', self.col.get('amber', 0) | B); self.art(y, x + 39, CONTROL, range(0, 12, 2)); y += 7; big = True
        elif W >= 66 and H >= need + 13: self.art(y, x, SCAN, range(6)); self.put(y + 2, x + 36, '&', self.col.get('amber', 0) | B); self.art(y + 6, x, CONTROL, range(6, 12)); y += 13; big = True
        elif (not lamp and H < len(ITEMS) + 7) or H < len(ITEMS) + 11: y = 0
        s = self.st; a = x; side = y; q = qr(s['web'][1] + '/') if s and s['on'] and W >= 118 and len(s['web']) > 1 else []
        if H < side + len(q) + 3: q = []
        if lamp: self.lamp(y, x, not s or not self.asked or self.life()[0] == 'on'); a = x + 14; end = y + 7; y += 0 if not big else 1
        if not big and (lamp or H >= len(ITEMS) + 7): self.put(y, a, 'SCAN & CONTROL', self.col.get('amber', 0) | B); self.put(y, a + 16, 'house server on a Raspberry Pi', 'grey'); y += 2
        if lamp or H >= len(ITEMS) + 4:
            more = lamp or H >= len(ITEMS) + 9
            if not s or not self.asked: self.put(y, a, 'Looking …', 'grey')
            else:
                how, t = self.life(); c, text = {'on': ('green', 'House server is running'), 'start': ('amber', 'House server is starting'), 'stuck': ('red', 'House server does not answer'), 'off': ('red', 'House server is not running')}[how]; end_ = a + 3 + len(text)
                self.put(y, a, (ON if how == 'on' else OFF) + ' ', self.col.get(c, 0) | (B if how != 'on' or self.glow() > .4 else 0)); self.put(y, a + 2, text, self.col.get(c, 0) | B)
                if how != 'off': self.put(y, end_ + 1, long(t) if how == 'on' else 'for ' + long(t), 'grey')
                if s['v'] and a + 58 < W: self.put(y, a + 51, 'PC ' + s['v'], 'grey')
                if how == 'stuck': self.put(y + 1, a + 2, 'It hangs, or it is very busy. Choose 1: restart the house server', 'amber')
                else: self.put(y + 1, a + 2, '   '.join(w for k, w in enumerate(s['web']) if len('   '.join(s['web'][:k + 1])) <= (82 if q else W) - a - 3))
                self.put(y + 2, a + 2, ' · '.join(s['pi']), 'grey')
                if more: self.put(y + 3, a + 2, ' · '.join(s['board'] + (['on for ' + s['up']] if s['up'] else [])), 'grey')
            y += 5 if more else 4
        if lamp: y = end
        room = max(1, H - y - 2); top = min(max(0, self.i - room + 1), max(0, n - room)); self.rows = {}; w = min(W - 4, 78)
        for k in range(top, min(n, top + room)):
            key, c, name, what, _, _ = self.items[k]; self.rows[y] = k; line = ' %s  %-26s' % (key, name)
            if k == self.i: self.put(y, x, (line + what)[:w].ljust(w), self.col.get('sel', curses.A_REVERSE) | B)
            else: self.put(y, x, line[:3], 'amber'); self.put(y, x + 3, line[3:], B); self.put(y, x + len(line), what, 'grey')
            y += 1
        if q:       # a wide window: the code is always there
            for k, l in enumerate(q): self.put(side + k, 84, l, 'qr')
            self.put(side + len(q), 84, 'Scan it with your phone', 'amber')
        self.put(H - 1, x, '↑ ↓ and Enter, or a number' + ('' if PLAIN else ', or click with the mouse') + ('   (copy text: hold Shift)' if W >= 82 and not PLAIN else ''), 'grey'); self.w.refresh()

    def phone(self):
        """the QR code, large in the middle; left / right = another address of this Pi"""
        k = 0
        while True:
            self.w.erase(); H, W = self.w.getmaxyx(); web = (self.st or {}).get('web', []); web = web[1:] or web; B = curses.A_BOLD
            if web:
                k %= len(web); L = qr(web[k] + '/'); h = len(L)
                if not L: self.put(1, 2, 'No QR code here. Type this address on your phone:', B)
                elif H < h + 3 or W < len(L[0]) + 2: self.put(1, 2, 'Make this window larger for the QR code.', B)
                else:
                    y = max(0, (H - h - 4) // 2); mid = lambda t: max(0, (W - len(t)) // 2)
                    if y: self.put(y - 1, mid('Scan it with your phone, on the same Wi-Fi'), 'Scan it with your phone, on the same Wi-Fi', self.col.get('amber', 0) | B)
                    for i, l in enumerate(L): self.put(y + i, mid(l), l, 'qr')
                    self.put(y + h, mid(web[k]), web[k], B); self.put(y + h + 2, mid('x' * 30), ('← →  another address     ' if len(web) > 1 else '') + 'Enter = back', 'grey')
                if not L or H < h + 3 or W < len(L[0]) + 2: self.put(3, 2, web[k], 'amber'); self.put(5, 2, 'Enter = back', 'grey')
            else: self.put(1, 2, 'No network yet.', B)
            self.w.refresh(); c = self.key()
            if c == curses.KEY_RIGHT: k += 1
            elif c == curses.KEY_LEFT: k -= 1
            elif c == curses.KEY_MOUSE:
                m = self.at()
                if m and m[2] == 'click': return
            elif c not in (-1, curses.KEY_RESIZE): return

    def fact(self):
        while True:
            self.w.erase(); H, W = self.w.getmaxyx(); L = fact(); y = 1
            if H < len(L) + 3: L = [l for l in L if l[0]]; y = 0      # a small window: without the empty lines
            for l, c in L: self.put(y, 2, l, c); y += 1
            self.put(H - 1, 2, 'Enter = back', 'grey'); self.w.refresh(); c = self.key()
            if c == curses.KEY_MOUSE:
                m = self.at()
                if m and m[2] == 'click': return
            elif c not in (-1, curses.KEY_RESIZE): return

    def sure(self, q):
        """Yes / No, in the middle of the screen"""
        yes = False
        while True:
            self.draw(); H, W = self.w.getmaxyx(); w = min(W - 4, 60); L = []
            for word in q.split():
                if L and len(L[-1]) + 1 + len(word) <= w - 6: L[-1] += ' ' + word
                else: L.append(word)
            h = len(L) + 5; y, x = max(0, (H - h) // 2), max(0, (W - w) // 2); self.put(y, x, BOX[0] + '─' * (w - 2) + BOX[1], 'amber')
            for k in range(1, h - 1): self.put(y + k, x, '│' + ' ' * (w - 2) + '│', 'amber')
            self.put(y + h - 1, x, BOX[2] + '─' * (w - 2) + BOX[3], 'amber')
            for k, l in enumerate(L): self.put(y + 1 + k, x + 3, l, curses.A_BOLD)
            by = y + h - 3 + (1 if h > 5 else 0); bx = {True: (x + 3, '   Yes   '), False: (x + 15, '   No   ')}
            for v, (c, t) in bx.items(): self.put(by, c, t, self.col.get('sel', curses.A_REVERSE) | curses.A_BOLD if v == yes else 'amber')
            self.w.refresh(); c = self.key()
            if c in (curses.KEY_LEFT, curses.KEY_RIGHT, 9, curses.KEY_UP, curses.KEY_DOWN): yes = not yes
            elif c in (ord('y'), ord('Y'), ord('j'), ord('J')): return True
            elif c in (ord('n'), ord('N'), ord('q'), 27): return False
            elif c in (10, 13, curses.KEY_ENTER): return yes
            elif c == curses.KEY_MOUSE:
                m = self.at()
                if m:
                    for v, (c, t) in bx.items():
                        if m[1] == by and c <= m[0] < c + len(t):
                            yes = v
                            if m[2] == 'click': return v

    def key(self):
        try: return self.w.getch()
        except KeyboardInterrupt: return ord('q')

    def at(self):
        """the mouse: (column, row, 'click' | 'up' | 'down' | '')"""
        try: _, x, y, _, b = curses.getmouse()
        except curses.error: return None
        return x, y, 'click' if b & (curses.BUTTON1_PRESSED | curses.BUTTON1_CLICKED | curses.BUTTON1_DOUBLE_CLICKED) else 'up' if b & WHEEL_UP else 'down' if b & WHEEL_DOWN else ''

    def run(self, k):
        """False = the menu closes"""
        _, c, name, _, q, end = self.items[k]
        if not c: return False
        if c == 'more': self.open(MORE); return True
        if c == 'back': self.back(); return True
        if c == 'scenes': self.scenes(); return True
        if c in ('qr', 'fact'): (self.phone if c == 'qr' else self.fact)(); return True
        if q and not self.sure(q): return True
        self.stop(); sys.stdout.write('\033[H\033[2J\033[1m  %s\033[0m\n\n' % name); sys.stdout.flush()
        old = signal.signal(signal.SIGINT, lambda *a: None)      # Ctrl+C stops the command, not this menu
        try: r = subprocess.call([sys.executable, '-I', ME, '--tool', c[1:]] if c[0] == '#' else scene(c[6:]) if c[:6] == 'scene:' else [CMD, c])
        except OSError as e: r = 1; print('  ' + str(e)); end = 'enter'
        if end == 'bye' and not r: print('\n  Bye. This window loses the connection now.\n'); return False
        if end or r not in (0, 130, -2):
            try: termios.tcflush(sys.stdin, termios.TCIFLUSH)
            except Exception: pass
            sys.stdout.write('\n  \033[1mPress Enter to go back to the menu \033[0m'); sys.stdout.flush()
            try: sys.stdin.readline()
            except Exception: pass
        signal.signal(signal.SIGINT, old); self.start(); self.w.clear(); self.new.set(); return True

    def open(self, items): self.up.append((self.items, self.i)); self.items, self.i = items, 0

    def back(self):
        if self.up: self.items, self.i = self.up.pop()
        return bool(self.items)

    def scenes(self):
        """the scenes of the App, as a menu"""
        ask_it = not ours()
        if ask_it: self.stop(); print('\n  Your scenes belong to the house server: this asks your login password.\n')
        L = scene_names()
        if ask_it: self.start(); self.w.clear()
        rows = [(k, 'scene:' + n, n if len(n) < 60 else n[:59] + '…', '', '', 'enter') for k, n in zip('123456789acdefghijlmnoprstuvwxyz' + ' ' * 200, L or [])]
        self.open(rows + [('b', 'back', 'Back', '' if rows else 'no scenes yet: make one in the App, under Scenes' if L is not None else 'could not read the scenes', '', '')])

    def go(self):
        threading.Thread(target=self.watch, daemon=True).start(); threading.Thread(target=self.pulse, daemon=True).start(); self.start()
        try:
            while True:
                n = len(self.items); self.draw(); c = self.key(); do = None
                if c == -1: continue
                if c in (curses.KEY_UP, ord('k')): self.i = (self.i - 1) % n
                elif c in (curses.KEY_DOWN, 9): self.i = (self.i + 1) % n
                elif c == curses.KEY_HOME: self.i = 0
                elif c == curses.KEY_END: self.i = n - 1
                elif c in (10, 13, curses.KEY_ENTER, 32): do = self.i
                elif c in (27, ord('q'), curses.KEY_BACKSPACE, 127) and self.up: self.back()
                elif c == 27: break
                elif c == curses.KEY_MOUSE:
                    m = self.at()
                    if m and m[2] in ('up', 'down'): self.i = max(0, min(n - 1, self.i + (1 if m[2] == 'down' else -1)))
                    elif m and m[1] in self.rows and 2 <= m[0] < 82:
                        self.i = self.rows[m[1]]
                        if m[2] == 'click': do = self.i
                elif 0 < c < 256:
                    for k, it in enumerate(self.items):
                        if it[0] == chr(c).lower() and it[0] != ' ': self.i = do = k; break
                if do is not None and not self.run(do): break
        finally: self.end = True; self.new.set(); self.stop()


# ---- the tools of the second page; scan-control check | files | settings | tailscale runs them too
def colour(c, t): return '\033[%sm%s\033[0m' % (c, t) if sys.stdout.isatty() else t
def yes(q, no=True):
    a = input('  %s [%s] ' % (q, 'y/N' if no else 'Y/n')).strip().lower()
    return a[:1] in ('y', 'j') if a else not no


def ours():
    """a card whose command knows scenes: no password needed for them"""
    try: return "'scenes'" in open(CMD, encoding='utf-8').read()
    except OSError: return False


AS = ['-u', 'scan-control', 'env', 'HOME=' + HOME, 'PYTHONDONTWRITEBYTECODE=1']
def scene(n): return [CMD, 'scene', n] if ours() else ['sudo'] + AS + ['/usr/bin/python3', PROG, '--scene=' + n]


def scene_names():
    """names of the scenes, or None when they can not be read"""
    try:
        r = subprocess.run([CMD, 'scenes'] if ours() else ['sudo'] + AS + ['/usr/bin/python3', '-Ic', SCENES, HOME], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL if ours() else None, text=True, timeout=90)
        return [l for l in r.stdout.splitlines() if l.strip()] if r.returncode == 0 else None
    except Exception: return None


SCENES = """import json, sys
try: d = json.load(open(sys.argv[1] + '/.scan-control/shared-setup.json', encoding='utf-8'))
except FileNotFoundError: sys.exit(0)
s = d.get('tas_scenes') or []; s = json.loads(s) if isinstance(s, str) else s
for x in s:
    if isinstance(x, dict) and x.get('id'): print(' '.join(str(x.get('name') or x['id']).split()))"""


def check():
    """Is everything OK? One line for each thing, with what to do when it is not"""
    bad = [0, 0]
    def line(st, name, text, tip=''):
        bad[0] += st == 'bad'; bad[1] += st == 'hm'
        print('  %s  %-15s %s' % (colour(*{'ok': ('1;32', 'OK'), 'hm': ('1;33', '! '), 'bad': ('1;31', 'NO')}[st]), name, text))
        if tip: print('      ' + colour('0;37', tip))
    def part(f):
        try: f()
        except Exception as e: line('hm', f.__name__.replace('_', ' ').strip().capitalize(), 'could not be measured (%s)' % type(e).__name__)
    def house_server():
        on = ask('systemctl', 'is-active', 'scan-control').strip() == 'active'
        up = answers(8)
        line('ok' if on and up else 'bad', 'House server', 'running' if on and up else 'starting, or it does not answer' if on else 'not running', '' if on and up else 'Restart the house server. Still not? Look in the Log')
    def power_supply():
        v = int(ask('vcgencmd', 'get_throttled').strip().split('=')[1], 16)
        if v & 1: line('bad', 'Power', 'too weak right now', 'Use the official power supply for this Pi. A weak one can damage the SD-card')
        elif v & 0x10000: line('hm', 'Power', 'was too weak, some time since the last start', 'Use the official power supply for this Pi')
        else: line('ok', 'Power', 'good')
    def temperature():
        t = int(open('/sys/class/thermal/thermal_zone0/temp').read()) / 1000
        line('ok' if t < 70 else 'hm' if t < 80 else 'bad', 'Temperature', '%.0f °C' % t, '' if t < 70 else 'Give it some air, or a heat sink. From 80 °C the Pi slows down')
    def memory():
        m = dict(re.findall(r'^(MemTotal|MemAvailable):\s+(\d+)', open('/proc/meminfo').read(), re.M)); a, t = int(m['MemAvailable']) // 1024, int(m['MemTotal']) // 1024
        line('ok' if a > max(60, t * .1) else 'hm', 'Memory', '%d of %d MB free' % (a, t), '' if a > max(60, t * .1) else 'Restart the Pi')
    def SD_card():
        d = shutil.disk_usage('/'); few = d.free < 1e9
        line('hm' if few else 'ok', 'SD-card', '%.1f of %.0f GB free' % (d.free / 1e9, d.total / 1e9), 'Nearly full' if few else '')
        o = [l.split() for l in open('/proc/mounts')]; ro = any(l[1] == '/' and l[2] not in ('overlay',) and 'ro' in l[3].split(',') for l in o)
        e = len(re.findall(r'mmcblk\S*.*(?:I/O error|error -\d+)|EXT4-fs error|Buffer I/O error', ask('journalctl', '-k', '-b', '--no-pager', '-q')))
        if ro or e: line('bad', 'SD-card health', 'it can not be written any more' if ro else '%d errors since the last start' % e, 'The card is wearing out: write a new one')
        else: line('ok', 'SD-card health', 'no errors since the last start')
    def network():
        g = re.search(r'default via (\S+) dev (\S+)', ask('ip', '-4', 'route', 'show', 'default'))
        if not g: line('bad', 'Network', 'no network', 'Cable in? Or choose Wi-Fi in the first menu'); return
        gw, dev = g.groups(); ip = re.search(r'inet ([\d.]+)', ask('ip', '-4', '-o', 'addr', 'show', 'dev', dev)); wl = dev[:2] == 'wl'
        line('ok', 'Network', '%s, %s' % ('Wi-Fi' if wl else 'cable', ip.group(1) if ip else dev))
        if wl:
            m = re.search(r'%s:\s+\S+\s+\S+\s+(-?\d+)' % re.escape(dev), open('/proc/net/wireless').read()); q = int(m.group(1)); q -= 256 if q > 0 else 0
            line('ok' if q > -68 else 'hm', 'Wi-Fi signal', '%s (%d dBm)' % ('good' if q > -60 else 'fair' if q > -68 else 'weak' if q > -78 else 'very weak', q), '' if q > -68 else 'Put the Pi closer to the router, or use a cable')
        r = subprocess.run(['ping', '-c', '2', '-W', '2', gw], capture_output=True).returncode
        line('hm' if r else 'ok', 'Router', '%s %s' % (gw, 'does not answer a ping (some never do)' if r else 'answers'))
    def internet():
        try: socket.create_connection(('github.com', 443), 6).close(); line('ok', 'Internet', 'works')
        except OSError: line('hm', 'Internet', 'GitHub does not answer', 'Your lamps at home work without it. New versions do not come')
    def clock():
        k = ask('timedatectl', 'show', '-p', 'NTPSynchronized', '--value').strip() == 'yes'; z = ask('timedatectl', 'show', '-p', 'Timezone', '--value').strip()
        try: cc = re.search(r'(?m)^[ \t]*WIFI_COUNTRY[ \t]*=[ \t]*(\w*)', open(TXT, encoding='utf-8', errors='replace').read()).group(1).upper()
        except Exception: cc = ''
        if k and z == 'Europe/London' and cc not in ('GB', 'UK', ''): line('hm', 'Clock', time.strftime('%d-%m-%Y %H:%M, ') + z, 'London time. Not right? Fill in TIME_ZONE in the Settings file'); return
        line('ok' if k else 'hm', 'Clock', time.strftime('%d-%m-%Y %H:%M, ') + (ask('timedatectl', 'show', '-p', 'Timezone', '--value').strip() or '?'), '' if k else 'Not set by the internet yet. Schedules and Rules use this clock')
    def services():
        f = [l.split()[0] for l in ask('systemctl', '--failed', '--no-legend', '--plain').splitlines() if l.strip() and 'rpi-eeprom' not in l]
        line('hm' if f else 'ok', 'Services', 'not running: ' + ', '.join(f) if f else 'all running', 'Restart the Pi. Still there? Ask for help with this name' if f else '')
    for f in (house_server, power_supply, temperature, memory, SD_card, network, internet, clock, services): part(f)
    print('\n  ' + (colour('1;31', 'Something needs your help: see the red NO.') if bad[0] else colour('1;33', 'It works. Look at the yellow ! when you have time.') if bad[1] else colour('1;32', 'Everything is OK.')))
    return 0


def have(*names):
    """are these programs here? If not: ask, and install them"""
    miss = [n for n in names if not shutil.which(n)]
    if not miss: return True
    print('  This needs %s, a free program from Debian. It is not on this card yet.\n' % ' and '.join(miss))
    if not yes('Install it now? It can ask your login password.', False): return False
    print(); subprocess.call(['sudo', 'apt-get', 'update', '-q']); subprocess.call(['sudo', 'apt-get', 'install', '-y', '-q', '--no-install-recommends'] + miss)
    return all(shutil.which(n) for n in names)


def files():
    if not have('mc'): return 1
    e = dict(os.environ); e.update(EDITOR='micro') if shutil.which('micro') else None
    return subprocess.call(['mc', os.path.expanduser('~'), os.path.dirname(TXT)], env=e)


def wrong(t):
    """what the Pi would not use, said before it is saved"""
    v = lambda k: (re.findall(r'(?m)^[ \t]*%s[ \t]*=(.*)$' % k, t) or [''])[0].strip(); L = []
    if v('PIN') and not re.fullmatch(r'[0-9]{4,8}', v('PIN')): L.append('PIN: 4 to 8 digits')
    p = v('WIFI_PASSWORD')
    if p and not v('WIFI_NAME'): L.append('WIFI_PASSWORD without a WIFI_NAME')
    elif p and not (8 <= len(p) <= 63 or re.fullmatch(r'[0-9A-Fa-f]{64}', p)): L.append('WIFI_PASSWORD: 8 to 63 characters, yours has %d' % len(p))
    p = v('TIME_ZONE')
    if p and ('..' in p or not os.path.isfile('/usr/share/zoneinfo/' + p)): L.append('TIME_ZONE: write it like Europe/Amsterdam')
    p = v('LOGIN_PASSWORD')
    if p and len(p) < 8: L.append('LOGIN_PASSWORD: 8 characters or more, yours has %d' % len(p))
    return L


def settings():
    """scan-control.txt in an easy editor. A copy in a closed folder, which goes away after it"""
    if not have('micro'): return 1
    try: old = open(TXT, encoding='utf-8', errors='replace', newline='').read().replace('\r\n', '\n')
    except OSError as e: print('  Can not read %s: %s' % (TXT, e.strerror)); return 1
    with tempfile.TemporaryDirectory(prefix='scan-control-', dir='/dev/shm' if os.access('/dev/shm', os.W_OK) else None) as d:
        os.mkdir(d + '/micro', 0o700); f = d + '/scan-control.txt'; fd = os.open(f, os.O_WRONLY | os.O_CREAT, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as o: o.write(old)
        while True:
            # no backup or history of it anywhere: there can be a password in it
            subprocess.call(['micro', '-config-dir', d + '/micro', '-backup', 'false', '-savehistory', 'false', '-keymenu', 'true', '-mouse', 'false' if PLAIN else 'true', f])
            new = open(f, encoding='utf-8', errors='replace').read()
            if new == old: print('  Nothing changed.'); return 0
            L = wrong(new)
            if not L: break
            print('  The Pi will not use this:\n\n    ' + '\n    '.join(L) + '\n')
            if not yes('Change it?', False): break
    print('  Saving it on the SD-card. This can ask your login password.')
    if subprocess.run(['sudo', sys.executable, '-I', ME, '--save'], input=new, text=True).returncode: print('  Not saved.'); return 1
    print('  Saved. The Pi uses it at its next start, and then takes the passwords and the PIN out of the file.\n')
    if yes('Restart the Pi now?'): subprocess.call([CMD, 'reboot']); print('\n  Bye. This window loses the connection now.')
    return 0


def save():
    """as root, with the password: the new text over the old one, so that nothing stays behind on the card"""
    t = sys.stdin.read(20000)
    if len(t) >= 20000 or '\0' in t or not all(re.search(r'(?m)^[ \t]*%s[ \t]*=' % k, t) for k in ('WIFI_NAME', 'PIN')): print('  This is not the settings file any more: WIFI_NAME= and PIN= must stay in it.'); return 1
    b = '\r\n'.join(t.splitlines()).encode('utf-8') + b'\r\n'
    try:
        with open(TXT, 'r+b') as f:
            n = os.fstat(f.fileno()).st_size; f.write(b + b' ' * max(0, n - len(b))); f.flush(); os.fsync(f.fileno()); f.truncate(len(b)); os.fsync(f.fileno())
    except OSError as e: print('  %s: %s' % (TXT, e.strerror)); return 1
    return 0


def tailscale():
    """Tailscale on this Pi: install, sign in with a QR code, and share the home network when somebody wants that"""
    ts = lambda *a: ask('tailscale', *a)
    def state():
        try: return json.loads(ts('status', '--json')).get('BackendState') or ''
        except ValueError: return ''
    if not shutil.which('tailscale'):
        print('  Tailscale is a free, private tunnel to your own Pi. No open ports in your router.\n  It is not on this card yet. You need a Tailscale account (free), on your phone too.\n')
        if not yes('Install it now? It asks your login password.', False): return 0
        with tempfile.TemporaryDirectory() as d:      # the official way, from tailscale.com
            if subprocess.call(['curl', '-fsSL', '--proto', '=https', '-o', d + '/install.sh', 'https://tailscale.com/install.sh']): print('\n  tailscale.com does not answer. Does the internet work?'); return 1
            if subprocess.call(['sudo', 'sh', d + '/install.sh']) or not shutil.which('tailscale'): print('\n  That did not work. See the lines above.'); return 1
        print()
    s = state()
    if s != 'Running':
        if s != 'Stopped': print('  Scan this QR code with your phone and sign in. Or open the link. (Stop: Ctrl+C)\n')
        if subprocess.call(['sudo', 'tailscale', 'up'] + (['--qr'] if s != 'Stopped' else [])) or state() != 'Running': print('\n  Tailscale is not on.'); return 1
        print()
    ip = ts('ip', '-4').split(); print('  %s\n' % colour('1;32', 'Tailscale is on.'))
    if ip: print('  Away from home, with Tailscale on your phone, open:\n\n     %s\n' % colour('1;37', 'http://%s:8800' % ip[0]))
    print('  One time, on https://login.tailscale.com/admin/machines\n  › this Pi › ... › Disable key expiry. Otherwise it drops off after 180 days.\n')
    try: shared = json.loads(ts('debug', 'prefs')).get('AdvertiseRoutes') or []
    except ValueError: shared = []
    if shared: print('  This Pi shares your home network: %s' % ', '.join(shared)); return 0
    print('  The page above works now. The Android App itself talks to your lamps directly:\n  for that, one device at home must share your whole home network.\n  Does your router or an old phone do that already? Then choose No.\n')
    if not yes('Share your home network with this Pi?'): return 0
    m = re.search(r'default .*?dev (\S+)', ask('ip', '-4', 'route', 'show', 'default')); a = m and re.search(r'inet (\S+)', ask('ip', '-4', '-o', 'addr', 'show', 'dev', m.group(1)))
    if not a: print('  No home network found.'); return 1
    net = ipaddress.ip_interface(a.group(1)).network
    if not net.is_private or net.prefixlen < 16: print('  %s does not look like a home network: not shared.' % net); return 1
    if subprocess.run(['sudo', 'tee', '/etc/sysctl.d/99-tailscale.conf'], input='net.ipv4.ip_forward = 1\n', text=True, stdout=subprocess.DEVNULL).returncode or subprocess.call(['sudo', 'sysctl', '-q', '-p', '/etc/sysctl.d/99-tailscale.conf']) or subprocess.call(['sudo', 'tailscale', 'set', '--advertise-routes=%s' % net]): print('  That did not work.'); return 1
    print('\n  Shared: %s. Now say yes to it, one time, on the same web page:\n  › this Pi › Subnets › Review › tick %s › Save' % (net, net)); return 0


TOOLS = {'check': check, 'files': files, 'settings': settings, 'tailscale': tailscale}


def main():
    global CMD
    for l in ('', 'C.UTF-8', 'en_US.UTF-8'):      # an ssh window can bring a language that this Pi does not have
        try: locale.setlocale(locale.LC_ALL, l)
        except locale.Error: continue
        if 'utf' in locale.nl_langinfo(locale.CODESET).lower(): break
    if sys.argv[1:2] == ['--save']: sys.exit(save())
    if len(sys.argv) > 2 and sys.argv[1] == '--tool' and sys.argv[2] in TOOLS:
        signal.signal(signal.SIGINT, signal.default_int_handler)
        try: sys.exit(TOOLS[sys.argv[2]]())
        except (KeyboardInterrupt, EOFError): print('\n  Stopped.'); sys.exit(1)
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]): CMD = sys.argv[1]      # for the test
    Menu().go()


if __name__ == '__main__': main()
