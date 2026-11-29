#!/usr/bin/env python3
"""Colour site/shelly-thermostat-example.js and site/shelly-temperature-log.js and put them in their code boxes of site/index.html."""
import re, html, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
KW = {'let', 'function', 'if', 'else', 'return', 'true', 'false', 'null', 'for', 'typeof', 'undefined', 'in', 'new', 'var', 'while', 'continue'}
OBJ = {'Shelly', 'Timer', 'HTTPServer', 'JSON', 'Math', 'Number', 'String', 'console'}
tok = re.compile(r'(//[^\n]*)|("(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\')|(\b\d+(?:\.\d+)?\b)|([A-Za-z_$][\w$]*)|([\s\S])')
def colour(src):
    out = []
    e = lambda t: html.escape(t, quote=True)
    for m in tok.finditer(src):
        c, s, n, w, o = m.groups()
        if c: out.append(f'<span class="jc">{e(c)}</span>')
        elif s: out.append(f'<span class="js">{e(s)}</span>')
        elif n: out.append(f'<span class="jn">{n}</span>')
        elif w: out.append(f'<span class="jk">{w}</span>' if w in KW else f'<span class="jf">{w}</span>' if w in OBJ else w)
        else: out.append(e(o))
    return ''.join(out).rstrip('\n')
p = root / 'site/index.html'; s = p.read_text()
for file, pre in [('site/shelly-thermostat-example.js', '<pre class="jscode" lang="en" translate="no"><code>'),
                  ('site/shelly-temperature-log.js', '<pre class="jscode jslogscript" lang="en" translate="no"><code>')]:
    src = (root / file).read_text()
    a = s.index(pre) + len(pre); b = s.index('</code></pre>', a)
    s = s[:a] + colour(src) + s[b:]
    print(file, 'in its code box,', src.count('\n') + 1, 'lines')
p.write_text(s)
