#!/usr/bin/env python3
"""Builds site/works.html ("What works?") from tools/works/works.html.
The model lists come out of site/nerd.html (Shelly, TP-Link, IKEA, Hue), so they are kept in one place only.
Run it after changing one of those lists or tools/works/works.html:  python3 tools/make_works.py"""
import html, json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
nerd = open(R + '/site/nerd.html', encoding='utf-8').read()
txt = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()

def item(i):
    a = nerd.index('id="%s"' % i); b = nerd.find('class="ao-head"', a)
    return nerd[a:b if b > 0 else len(nerd)]

def cards(i, plain):
    """-> [name, what it is, t(ested) s(hould work) n(ot tested) x (not in the app), link]"""
    out = []
    for m in re.finditer(r'<(a|div|span)\b([^>]*)class="ikp"([^>]*)>(.*?)</\1>(?=\s*(?:<(?:a|div|span)\b[^>]*class="ikp"|</div>|<))', item(i), re.S):
        at, b = m.group(2) + m.group(3), m.group(4)
        if '<b>' not in b: continue
        sm = [txt(x) for x in re.findall(r'<small[^>]*>(.*?)</small>', b, re.S)]
        st = 't' if 'ikp-ok' in b else 'x' if any('not in the app' in x for x in sm) else 'n' if any('not tested' in x for x in sm) else plain
        href = re.search(r'href="([^"]+)"', at)
        out.append([txt(re.search(r'<b>(.*?)</b>', b, re.S).group(1)), sm[0] if sm else '', st, html.unescape(href.group(1)) if href else ''])
    return out

def tplink():
    out = []
    for m in re.finditer(r'<div class="tpk (\w)">.*?<b>(.*?)</b><small>(.*?)</small>.*?<ul>(.*?)</ul>', item('tapo-products'), re.S):
        k, group = m.group(1), txt(m.group(2))
<<<<<<< HEAD
        for li in re.findall(r'<li>(.*?)</li>', m.group(4), re.S):
            name = txt(re.search(r'<b>(.*?)</b>', li, re.S).group(1)); more = txt(li)[len(name):].strip()
            more = {'⚡': 'power meter', '🌈': 'colour', '☀️': 'warm to cool', '🔆': 'dimmer'}.get(more, more.replace('🌈', 'colour,').strip())
            brand = 'Kasa ' if '+Kasa+' in li else 'Tapo '
            out.append([brand + name, group.replace('Tapo ', '').replace('Kasa ', '').capitalize() + (', ' + more if more else ''), {'a': 's', 'b': 'l', 'c': 'x'}[k], html.unescape(re.search(r'href="([^"]+)"', li).group(1))])
=======
        for ok, li in re.findall(r'<li( class="tk")?>(.*?)</li>', m.group(4), re.S):   # class tk = tested on a real one
            name = txt(re.search(r'<b>(.*?)</b>', li, re.S).group(1)); more = txt(li)[len(name):].strip()
            more = {'⚡': 'power meter', '🌈': 'colour', '☀️': 'warm to cool', '🔆': 'dimmer'}.get(more, more.replace('🌈', 'colour,').strip())
            brand = 'Kasa ' if '+Kasa+' in li else 'Tapo '
            out.append([brand + name, group.replace('Tapo ', '').replace('Kasa ', '').capitalize() + (', ' + more if more else ''), 't' if ok else {'a': 's', 'b': 'l', 'c': 'x'}[k], html.unescape(re.search(r'href="([^"]+)"', li).group(1))])
>>>>>>> origin/main
    return out

M = {'shelly': cards('shelly-products', 's'), 'ikea': cards('ikea', 'n'), 'hue': cards('philips-hue', 's'), 'tplink': tplink()}
print({k: len(v) for k, v in M.items()})
assert len(M['shelly']) > 80 and len(M['tplink']) > 100 and len(M['ikea']) > 12 and len(M['hue']) > 10
page = open(R + '/tools/works/works.html', encoding='utf-8').read()
assert page.count('/*MODELS*/{}') == 1
data = json.dumps(M, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
<<<<<<< HEAD
=======
# videos: poster + length of every card in the video list of the main page
V = {}
for m in re.finditer(r'<button class="vcard" data-v="([^"]+)\.mp4".*?</button>', open(R + '/site/index.html', encoding='utf-8').read(), re.S):
    p, n = re.search(r'src="img/([^"]+)"', m.group(0)), re.search(r'<span class="len">(.*?)</span>', m.group(0), re.S)
    if p: V[m.group(1)] = [p.group(1), txt(n.group(1)) if n else '']
used = set(re.findall(r"'\./#video-([^']+)'", page))
assert not used - set(V), used - set(V)
assert page.count('/*VIDS*/{}') == 1
page = page.replace('/*VIDS*/{}', json.dumps({k: V[k] for k in sorted(used)}, ensure_ascii=False, separators=(',', ':')))
>>>>>>> origin/main
open(R + '/site/works.html', 'w', encoding='utf-8').write(page.replace('/*MODELS*/{}', data))
