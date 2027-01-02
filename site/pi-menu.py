#!/usr/bin/python3 -I
"""The menu of the house server on the Raspberry Pi: arrow keys, numbers or the mouse. Only Python itself, nothing to install.
Every line runs one command: scan-control <name>."""
import curses, locale, os, re, shutil, signal, socket, subprocess, sys, termios, threading, time

CMD = '/usr/local/bin/scan-control'
PROG = '/opt/scan-control/scan-control.py'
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
    ('q', '', 'Close this menu', 'the house server keeps running', '', ''),
    ('f', 'fact', 'Fun fact: Python', 'who made it, and how old is it?', '', ''),
]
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


def look():
    """what the top of the screen shows"""
    s = {'on': ask('systemctl', 'is-active', 'scan-control').strip() == 'active', 'v': '', 'web': [], 'pi': []}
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
    try: d = shutil.disk_usage('/'); s['pi'].append('SD-card %.1f of %.0f GB' % (d.free / 1e9, d.total / 1e9))
    except Exception: pass
    return s


class Menu:
    def __init__(self):
        self.i, self.rows, self.st, self.new, self.end = 0, {}, None, threading.Event(), False

    def watch(self):
        while not self.end:
            s = look()
            if s != self.st: self.st = s
            self.new.wait(4); self.new.clear()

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
        self.pairs, self.next = {}, 40; curses.mouseinterval(0); curses.mousemask(curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION); self.mouse(True); self.w.timeout(400)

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
        """6 lines of half blocks: 2 pixels in every letter"""
        many = curses.has_colors() and curses.COLORS >= 256 and curses.COLOR_PAIRS > 80; C = LIGHT if on else DARK
        for r in range(0, len(LAMP), 2):
            for c, (t, b) in enumerate(zip(LAMP[r], LAMP[r + 1])):
                if t == b == '.': continue
                ch = '▀' if t != '.' else '▄'
                if many:
                    k = (C[t] if t != '.' else C[b], C[b] if t != '.' and b != '.' else -1)
                    if k not in self.pairs: curses.init_pair(self.next, *k); self.pairs[k] = curses.color_pair(self.next); self.next += 1
                    a = self.pairs[k]
                else: ch = '█' if t != '.' and b != '.' else ch; a = self.col.get('amber' if on and r < 8 else 'grey', 0)
                self.put(y + r // 2, x + c, ch, a)

    def draw(self):
        self.w.erase(); H, W = self.w.getmaxyx(); n = len(ITEMS); x, y = 2, 1; B = curses.A_BOLD; lamp = W >= 64 and H >= n + 9; need = n + 9; big = False
        if W >= 102 and H >= need + 8: self.art(y, x, SCAN, range(0, 12, 2)); self.put(y + 2, x + 36, '&', self.col.get('amber', 0) | B); self.art(y, x + 39, CONTROL, range(0, 12, 2)); y += 7; big = True
        elif W >= 66 and H >= need + 13: self.art(y, x, SCAN, range(6)); self.put(y + 2, x + 36, '&', self.col.get('amber', 0) | B); self.art(y + 6, x, CONTROL, range(6, 12)); y += 13; big = True
        elif (not lamp and H < n + 7) or H < n + 11: y = 0
        s = self.st; a = x; side = y; q = qr(s['web'][1] + '/') if s and s['on'] and W >= 118 and len(s['web']) > 1 else []
        if H < side + len(q) + 3: q = []
        if lamp: self.lamp(y, x, not s or s['on']); a = x + 14; end = y + 7; y += 0 if not big else 1
        if not big and (lamp or H >= n + 7): self.put(y, a, 'SCAN & CONTROL', self.col.get('amber', 0) | B); self.put(y, a + 16, 'house server on a Raspberry Pi', 'grey'); y += 2
        if lamp or H >= n + 4:
            if not s: self.put(y, a, 'Looking …', 'grey')
            else:
                self.put(y, a, (ON if s['on'] else OFF) + ' ', 'green' if s['on'] else 'red'); self.put(y, a + 2, 'House server is running' if s['on'] else 'House server is not running', self.col.get('green' if s['on'] else 'red', 0) | B)
                if s['v']: self.put(y, a + 31, 'PC ' + s['v'], 'grey')
                self.put(y + 1, a + 2, '   '.join(w for k, w in enumerate(s['web']) if len('   '.join(s['web'][:k + 1])) <= (82 if q else W) - a - 3)); self.put(y + 2, a + 2, ' · '.join(s['pi']), 'grey')
            y += 4
        if lamp: y = end
        room = max(1, H - y - 2); top = min(max(0, self.i - room + 1), max(0, n - room)); self.rows = {}; w = min(W - 4, 78)
        for k in range(top, min(n, top + room)):
            key, c, name, what, _, _ = ITEMS[k]; self.rows[y] = k; line = ' %s  %-26s' % (key, name)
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
        _, c, name, _, q, end = ITEMS[k]
        if not c: return False
        if c in ('qr', 'fact'): (self.phone if c == 'qr' else self.fact)(); return True
        if q and not self.sure(q): return True
        self.stop(); sys.stdout.write('\033[H\033[2J\033[1m  %s\033[0m\n\n' % name); sys.stdout.flush()
        old = signal.signal(signal.SIGINT, lambda *a: None)      # Ctrl+C stops the command, not this menu
        try: r = subprocess.call([CMD, c])
        except OSError as e: r = 1; print('  ' + str(e)); end = 'enter'
        if end == 'bye' and not r: print('\n  Bye. This window loses the connection now.\n'); return False
        if end or r not in (0, 130, -2):
            try: termios.tcflush(sys.stdin, termios.TCIFLUSH)
            except Exception: pass
            sys.stdout.write('\n  \033[1mPress Enter to go back to the menu \033[0m'); sys.stdout.flush()
            try: sys.stdin.readline()
            except Exception: pass
        signal.signal(signal.SIGINT, old); self.start(); self.w.clear(); self.new.set(); return True

    def go(self):
        threading.Thread(target=self.watch, daemon=True).start(); self.start(); n = len(ITEMS)
        try:
            while True:
                self.draw(); c = self.key(); do = None
                if c == -1: continue
                if c in (curses.KEY_UP, ord('k')): self.i = (self.i - 1) % n
                elif c in (curses.KEY_DOWN, 9): self.i = (self.i + 1) % n
                elif c == curses.KEY_HOME: self.i = 0
                elif c == curses.KEY_END: self.i = n - 1
                elif c in (10, 13, curses.KEY_ENTER, 32): do = self.i
                elif c == 27: break
                elif c == curses.KEY_MOUSE:
                    m = self.at()
                    if m and m[2] in ('up', 'down'): self.i = max(0, min(n - 1, self.i + (1 if m[2] == 'down' else -1)))
                    elif m and m[1] in self.rows and 2 <= m[0] < 82:
                        self.i = self.rows[m[1]]
                        if m[2] == 'click': do = self.i
                elif 0 < c < 256:
                    for k, it in enumerate(ITEMS):
                        if it[0] == chr(c).lower(): self.i = do = k
                if do is not None and not self.run(do): break
        finally: self.end = True; self.new.set(); self.stop()


def main():
    global CMD
    for l in ('', 'C.UTF-8', 'en_US.UTF-8'):      # an ssh window can bring a language that this Pi does not have
        try: locale.setlocale(locale.LC_ALL, l)
        except locale.Error: continue
        if 'utf' in locale.nl_langinfo(locale.CODESET).lower(): break
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]): CMD = sys.argv[1]      # for the test
    Menu().go()


if __name__ == '__main__': main()
