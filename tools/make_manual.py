#!/usr/bin/env python3
"""Builds site/manual.html ("How it works"). Texts: tools/manual/topics.py. Pictures: python3 tools/manual/shots.py (from the live demo).
Style, header and terminals come out of tools/works/works.html, video posters and lengths out of site/index.html.
Run it after changing one of those:  python3 tools/make_manual.py"""
import html, json, os, re, sys
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools/manual')

def fresh(h):
    """theme.js -> theme.js?v=<its own number>: a browser that kept the old file gets the new one with the new page"""
    import zlib
    return re.sub(r'src="(theme|feedback|copycmd|player)\.js"', lambda m: 'src="%s.js?v=%08x"' % (m.group(1), zlib.crc32(open(R + '/site/%s.js' % m.group(1), 'rb').read())), h)

from topics import SECTIONS, TOPICS, BRANDS
W = open(R + '/tools/works/works.html', encoding='utf-8').read(); M = json.load(open(R + '/tools/manual/marks.json')); esc = lambda s: html.escape(s, quote=True)
txt = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
VID = {}
for m in re.finditer(r'<button class="vcard" data-v="([^"]+)\.mp4".*?</button>', open(R + '/site/index.html', encoding='utf-8').read(), re.S):
    b = m.group(0); p = re.search(r'src="img/([^"]+)"', b); n = re.search(r'class="len">([^<]*)', b)
    VID[m.group(1)] = (p.group(1) if p else '', re.sub(r'^(New( today| 13 December)?|Update|Start here): ?', '', txt(re.search(r'<b>(.*?)</b>', b, re.S).group(1))), n.group(1) if n else '')
ids = [t['id'] for t in TOPICS]; by = {t['id']: t for t in TOPICS}; assert len(ids) == len(set(ids))
DEMO = open(R + '/demo/demo-bridge.js', encoding='utf-8').read(); bad = []


def pic(n): f = 'img/' + n[1:] if n[0] == '@' else f'img/man/{n}.webp'; w, h = Image.open(R + '/site/' + f).size; return f, w, h


def figure(n, t, first):
    f, w, h = pic(n); mk = ''
    if first and t.get('marks'):
        P = M[n]; assert len(P) == len(t['marks']), (n, len(P), len(t['marks']))
        mk = ''.join(f'<i style="left:{min(max(x,4),96)}%;top:{min(max(y,3),97)}%">{k}</i>' for k, (x, y) in enumerate(P, 1))
    return f'<figure class="{"wide" if w > h * 1.15 else "tall"}"><button type="button" class="pb" aria-label="Larger picture: {esc(t["title"])}"><img src="{f}" width="{w}" height="{h}" alt="{esc(t["title"])}: {esc(t["short"])}" loading="lazy">{mk}</button></figure>'


def brands():
    C = {'yes': '<td class="y">✓</td>', 'no': '<td class="no" aria-label="not yet">✕</td>', '?': '<td class="q" aria-label="not sure, not tested">?</td>', '': '<td class="na" aria-label="does not apply">–</td>'}
    return ('<p>Swipe the table sideways on a phone.</p><div class="tbl"><table><thead><tr><th scope="col">Brand</th><th scope="col">Schedules are kept in</th><th scope="col">Auto-off</th><th scope="col">Dim and colour</th><th scope="col">Watts</th><th scope="col">Tiles</th><th scope="col">Android</th><th scope="col">PC, Pi, iPhone</th></tr></thead><tbody>'
            + ''.join(f'<tr><th scope="row">{r[0]}</th>' + (f'<td>{r[1]}</td>' if r[1] != 'no' else C['no']) + ''.join(C[x] for x in r[2:]) + '</tr>' for r in BRANDS)
            + '</tbody></table></div><p>✓ yes · ✕ not yet · ? we do not know, not tested · – not for this brand. Dim, colour and watts only when the device itself has it. Groups, scenes and rules work with every brand, but rules cannot switch Govee and Sonoff with eWeLink firmware yet.</p>'
            '<p class="note">Hue, IKEA, WiZ, TP-Link, Govee, LSC / Tuya and Sonoff are marked “test” in the App. They work, but not every model was tried.</p>')


def article(t, prev, nxt):
    P = t['pics']; h = [f'<article class="art" id="{t["id"]}" data-s="{t["sec"]}"><a class="back" href="#all">← All topics</a><h1 tabindex="-1">{t["title"]}</h1><p class="lead">{t["short"]}</p>']
    if t.get('only'): h.append(f'<p class="only">📱 {t["only"]}</p>')
    h.append(f'<div class="body{"" if P else " nopic"}"><div class="words">')
    if t.get('marks'): h.append('<ol class="marks">' + ''.join(f'<li><span>{m}</span></li>' for m in t['marks']) + '</ol>')
    if t.get('steps'): h.append('<ol class="do">' + ''.join(f'<li><span>{m}</span></li>' for m in t['steps']) + '</ol>')
    h.append(brands() if t['text'] == '@BRANDS' else t['text'])
    if 'demo' in t:
        d = t['demo']
        if d.startswith('#open-') and not re.search(r"['\s{]%s['\s:]" % d[6:], DEMO): bad.append('demo ' + d)
        h.append(f'<p class="btns"><a class="btn" href="demo/{d}" target="_blank" rel="noopener">▶ Try it in the live demo</a></p>')
    h.append('</div>')
    if P: h.append('<div class="pics">' + ''.join(figure(n, t, k == 0) for k, n in enumerate(P)) + '</div>')
    h.append('</div>')
    if t.get('v'):
        h.append('<h2 class="sub">Videos</h2><div class="vcs">' if len(t['v']) > 1 else '<h2 class="sub">Video</h2><div class="vcs">')
        for v in t['v']:
            if v not in VID: bad.append('video ' + v); continue
            p, n, l = VID[v]; h.append(f'<a class="vc" href="./#video-{v}" data-t="{esc(n)}"><span class="vp"><img src="img/{p}" alt="" loading="lazy"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3v18l16-9z"/></svg></span><span class="vt">{esc(n)}<small>{l}</small></span></a>')
        h.append('</div>')
    if t.get('more'): h.append('<h2 class="sub">More about it</h2><ul class="links">' + ''.join(f'<li><a href="{u}"{" target=_blank rel=noopener" if u.startswith("http") else ""}>{x}</a></li>' for x, u in t['more']) + '</ul>')
    if t.get('see'):
        for s in t['see']:
            if s not in by: bad.append('see ' + s)
        h.append('<h2 class="sub">See also</h2><ul class="links chips">' + ''.join(f'<li><a href="#{s}">{by[s]["title"]}</a></li>' for s in t['see'] if s in by) + '</ul>')
    h.append('<nav class="pn" aria-label="Previous and next topic">' + (f'<a href="#{prev["id"]}"><small>← Previous</small>{prev["title"]}</a>' if prev else '<span></span>') + (f'<a class="n" href="#{nxt["id"]}"><small>Next →</small>{nxt["title"]}</a>' if nxt else '') + '</nav></article>')
    return '\n'.join(h)


ICON = {'howto': '✔', 'help': '?', 'menu': '☰', 'phone': '▯', 'cards': '▤', 'screens': '▦'}
def tile(t):
    p = t['pics'][0] if t['pics'] else ''; v = VID.get((t.get('v') or [''])[0])
    if p: f, w, h = pic(p); im = f'<span class="th{" c" if w > h * 1.15 else ""}"><img src="{f}" alt="" loading="lazy"></span>'
    elif v and v[0]: im = f'<span class="th"><img src="img/{v[0]}" alt="" loading="lazy"></span>'
    else: im = f'<span class="th i" aria-hidden="true">{ICON[t["sec"]]}</span>'
    q = txt(' '.join([t['title'], t['short'], t.get('k', ''), t['text'] if t['text'] != '@BRANDS' else ' '.join(b[0] for b in BRANDS), ' '.join(t.get('steps', []) + t.get('marks', []))])).lower()
    return f'<li data-q="{esc(q)}" data-n="{esc((t["title"] + " " + t.get("k", "")).lower())}"><a href="#{t["id"]}">{im}<span class="tx"><b>{t["title"]}</b><small>{t["short"]}</small>{"<em>🎬 video</em>" if t.get("v") else ""}</span></a></li>'


secs = ''.join(f'<section class="sec" id="s-{k}" data-k="{k}"><h2>{n}</h2><p>{d}</p><ul class="tiles">' + ''.join(tile(t) for t in TOPICS if t['sec'] == k) + '</ul></section>' for k, n, d in SECTIONS)
arts = '\n'.join(article(t, TOPICS[i - 1] if i else None, TOPICS[i + 1] if i + 1 < len(TOPICS) else None) for i, t in enumerate(TOPICS))
for h in re.findall(r'href="#([\w-]+)"', arts):
    if h not in by and h != 'all': bad.append('link #' + h)
style = re.search(r'<style>\n(.*?)</style>', W, re.S).group(1)
share = re.search(r'<button class="shbtn szbtn".*?</button>\n<div id="shToast" role="status"></div>', W, re.S).group(0)
terms = W[W.index('let tw = null;'):W.index('draw(); route();')].replace("addEventListener('click', e => { const a = e.target.closest('#chg li", "addEventListener('click', e => { const a = e.target.closest('#chg li")
fill = {'STYLE': style, 'SHARE': share, 'TERMS': terms, 'SECS': secs, 'ARTS': arts, 'N': str(len(TOPICS)), 'KINDS': '<button type="button" data-k="" aria-pressed="true">All <i>%d</i></button>' % len(TOPICS) + ''.join(f'<button type="button" data-k="{k}" aria-pressed="false">{n} <i>{sum(t["sec"] == k for t in TOPICS)}</i></button>' for k, n, _ in SECTIONS)}
page = open(R + '/tools/manual/manual.html', encoding='utf-8').read()
page = re.sub(r'<!--@(\w+)-->|/\*@(\w+)\*/', lambda m: fill[m.group(1) or m.group(2)], page)
used = {n for t in TOPICS for n in t['pics'] if n[0] != '@'}; have = {f[:-5] for f in os.listdir(R + '/site/img/man')}
print(len(TOPICS), 'topics,', len(used), 'pictures,', 'not used:', sorted(have - used))
assert not bad, bad
open(R + '/site/manual.html', 'w', encoding='utf-8').write(fresh(page))
