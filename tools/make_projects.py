#!/usr/bin/env python3
"""Builds site/projects.html ("Build it yourself"): the items of tools/projects/items.html (the old nerd page), one page per item, in the look of works.html.
The texts are NOT copied: they come out of that file every time. Here are only the cards (ITEMS), groups and labels; page frame: tools/projects/projects.html.
Style, header and terminals come out of tools/works/works.html.  Run it after changing one of those:  python3 tools/make_projects.py"""
import html, json, os, re, sys, zlib, colorsys
from bs4 import BeautifulSoup, NavigableString
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); rd = lambda p: open(R + '/' + p, encoding='utf-8').read(); esc = lambda s: html.escape(s, quote=True)
N, W = rd('tools/projects/items.html'), rd('tools/works/works.html'); bad = []
txt = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()

GROUPS = [('heat', '🌡️ Heating', 'A thermostat for about 30 euro, sensors, and a chart of the temperature.'),
          ('house', '🏠 House server', 'One PC, Raspberry Pi or old phone at home. Every other device opens the App in its browser.'),
          ('cam', '📷 Cameras', 'A live picture in the App, without a cloud.'),
          ('flash', '🔧 Flash it, or keep it', 'Cheap Wi-Fi plugs and lamps: with new firmware, or just as they are.'),
          ('brand', '💡 Brands, the long story', 'How it works inside, what was tested, and what went wrong first.'),
          ('idea', '🧪 Ideas, not built yet', 'What we are thinking about. Nothing to install here.')]
LAB = {'ok': ('Tested', 'Tested by Lubèrth on at least one real device'), 'try': ('Test', 'It works in tests. Not every part was tried on real devices'), 'idea': ('Idea', 'Not built yet'), 'info': ('Explained', 'Only an explanation')}
# id, group, label, title, short, picture, search words.  The text = from h3#id to the next h3 in items.html, or between two marks (FROM)
ITEMS = [
 ('thermostat', 'heat', 'ok', 'The 30 euro thermostat', 'A Shelly 1 Gen3 with a temperature sensor. The thermostat runs in the Shelly itself.', 'shelly-thermostat-hardware.jpg', 'boiler central heating comfort eco script kvs schedule airco cooling frost tablet wall wiring ds18b20 hysteresis'),
 ('chart', 'heat', 'ok', 'Temperature chart', 'The Shelly writes to your own Google Sheet. See a live chart of my living room.', 'thermostat-history-chart.jpg', 'history google sheet form graph log woodstove csv live'),
 ('shelly-addon', 'heat', 'ok', 'Sensors on a Shelly', 'The Shelly Sensor Add-on: which sensor goes on which wire.', 'dht22-otronic.jpg', 'add-on addon dht22 ds18b20 ntc ldr potentiometer humidity analog wiring'),
 ('log-columns', 'heat', 'info', 'Which sensor in which column', 'The table: what each sensor becomes in the Google Sheet.', 'addon-log-columns.jpg', 'sheet columns csv add-on'),
 ('tasmota-thermostat', 'heat', 'try', 'A thermostat in Tasmota', 'No script and no cloud: a few lines in the Console of a Tasmota.', 'tt-d1-parts.jpg', 'rules wemos d1 mini esp8266 mem1 mem2 console bme280 bmp180 flash'),
 ('pc-version', 'house', 'ok', 'The App on your PC', 'One small file for Windows, Linux or Mac. Free, and no cloud.', 'pc-linux-switches.jpg', 'windows linux mac python exe download win7 computer laptop'),
 ('pc-house-server', 'house', 'ok', 'Your PC as house server', 'Also for iPhone, iPad and very old phones: they open the App in the browser.', 'hs-ipad5-groups.jpg', 'ipad iphone ios browser pin qr lan old phone wall panel'),
 ('raspberry-pi', 'house', 'ok', 'Raspberry Pi as house server', 'Always on, for a few watts. And your way in when you are not at home.', 'pi-house-server.jpg', 'pi 400 tailscale subnet router systemd service sd card 64-bit linux'),
 ('house-server-flow', 'house', 'info', 'How the traffic flows', 'Three drawings: at home, away from home, and with a router that does it.', 'house-server-flow.svg', 'network tailscale router glinet openwrt diagram ports'),
 ('house-log', 'house', 'ok', 'House log', 'Graphs of watts and temperatures, without Google. The house server keeps them.', 'house-log-demo.jpg', 'graph energy kwh watts temperature sqlite csv history'),
 ('esp32-cam', 'cam', 'ok', 'ESP32-S3 camera', 'A camera board of about 10 euro. From the box to your phone in one evening.', 'esp32-s3-cam-board.jpg', 'mjpeg rtsp flash webcam ov2640 snapshot'),
 ('old-phone-cam', 'cam', 'ok', 'Old phone as camera', '🦴 Stone age, Flintstone era: an Android phone as camera server.', 'cam-oldphone-day.jpg', 'camera stream baby ip webcam android mjpeg cameraserve s3 mini'),
 ('lsc-tuya', 'flash', 'ok', 'LSC / Tuya, as they are', 'Plugs and lamps from Action. No flashing: log in once for the key.', 'lsc-cards.jpg', 'action smart life smart connect home assistant localtuya datapoints local key'),
 ('sonoff-ewelink', 'flash', 'try', 'Sonoff with eWeLink firmware', 'Keep the original firmware. You need a PC once, for the key.', 'sonoff-basic-r4.jpg', 'basic r4 r3 diy mode key itead'),
 ('openbeken', 'flash', 'try', 'OpenBeken on LSC devices', 'Free firmware for the Beken chip. No Tuya account at all.', 'poster-openbeken-schedules.jpg', 'bk7231 cloudcutter flash uart tuya action elektroda'),
 ('philips-hue', 'brand', 'ok', 'Philips Hue', 'The Bridge, its own API, and bulbs of other brands on it.', 'hue-innr-card.jpg', 'zigbee bridge innr api lamps pairing'),
 ('ikea', 'brand', 'ok', 'IKEA DIRIGERA', 'KAJPLATS lamps, plugs, buttons and sensors on the IKEA hub.', 'ikea-bilresa-cards.jpg', 'matter thread bilresa button timmerflotte grillplats hub api tradfri'),
 ('wiz', 'brand', 'ok', 'WiZ lamps', 'They work, but the lamp cannot keep our schedules. Here is why.', 'wiz-', 'philips smart led signify udp key schedules'),
 ('tapo', 'brand', 'ok', 'TP-Link Tapo and Kasa', 'Plugs and lamps on your own Wi-Fi: login, watts and schedules.', 'poster-tapo.jpg', 'p100 p115 l530 klap tplink wifi vpn'),
 ('opentherm', 'idea', 'idea', 'OpenTherm', 'For boilers that can burn on a small flame. What it would take.', '', 'boiler modulating ebus heat pump adapter esphome'),
 ('doorbell', 'idea', 'idea', 'Doorbell camera', 'Somebody rings, and every phone shows who is there. Five ways.', '', 'bell ring button reolink shelly uni telegram'),
 ('motion-ideas', 'idea', 'idea', 'Motion detection', 'A free Linux program can already watch the cameras. Our ideas for the App.', '', 'motion frigate person alarm linux'),
 ('mqtt-idea', 'idea', 'idea', 'MQTT on the house server', 'A broker for your Tasmotas, without extra software.', '', 'broker mosquitto home assistant')]
EXT = [('house', 'House server on an old phone', 'No PC needed. Explained step by step in How it works.', 'img/man/house.webp', 'manual.html#houseserver', 'android phone server'),
       ('house', 'Start by itself after a restart', 'What happens on Linux, Windows, Mac and the Pi.', '', 'works.html#autostart', 'autostart boot power cut systemd'),
       ('brand', 'All Shelly devices', 'The list with pictures: which ones work.', 'img/brand/shelly.png', 'works.html#shelly', 'shelly list models gen1 gen2 gen3 gen4'),
       ('brand', 'All TP-Link devices', 'The Tapo and Kasa list: which ones work.', '', 'works.html#tplink', 'tapo kasa list models')]
GONE = {'shelly-products': 'works.html#shelly', 'tapo-products': 'works.html#tplink'}   # these lists are on works.html

L = N[N.index('<h2 id="brain-h">'):N.index('<span id="nfTap"')]; L = L[:L.rindex('</div>\n</section>')]
H = [(m.start(), m.end(), m.group(1)) for m in re.finditer(r'<h3 class="ao-head"(?: id="([^"]+)")?[^>]*>.*?</h3>', L, re.S)]
SRC = {(h[2] or 'shelly-addon'): L[h[1]:H[i + 1][0] if i + 1 < len(H) else len(L)] for i, h in enumerate(H)}
a = L.index('<div class="vgrid">'); b = L.index('<p class="nerd-next">'); SRC['thermostat'] = L[a:b]; SRC['chart'] = L[b:H[0][0]]
left = set(SRC) - {i[0] for i in ITEMS} - set(GONE); assert not left, 'new item in items.html without a card here: %s' % left
HOME = {}   # every id inside an item -> that item
for k in [i[0] for i in ITEMS]:
    HOME[k] = k
    for x in re.findall(r'\bid="([^"]+)"', SRC[k]): HOME[x] = k


def link(u):   # nerd.html = old links in the texts
    m = re.match(r'(?:https://ldijkman\.github\.io)?(?:/Tasmota-android-test/|\./)?(?:nerd\.html|projects\.html)?#([\w-]+)$', u)
    if not m: return re.sub(r'^/Tasmota-android-test/(?=[\w.#])', lambda _: './' if u.endswith(('test/',)) or '/#' in u else '', u)
    x = m.group(1); nerd = 'nerd.html' in u or u.startswith('#')
    if x.startswith('video-'): return './#' + x
    return GONE[x] if x in GONE else '#' + x if x in HOME else ('projects.html#' + x if nerd else './#' + x)


def fold(d, head, rest):
    f = S.new_tag('details'); f['class'] = 'jf'; s = S.new_tag('summary'); f.append(s)
    for c in list(head.children): s.append(c)
    for r in rest: f.append(r.extract())
    return f


def article(k, title, short, lab, prev, nxt):
    global S
    S = BeautifulSoup('<div>' + SRC[k] + '</div>', 'lxml'); B = S.body.div
    for c in B.find_all(string=lambda t: type(t).__name__ == 'Comment'): c.extract()
    for c in B.select('.rshare,[hidden][aria-hidden],.tlog-fold'): c.decompose()
    for c in B.select('button.vcard'):   # a video: plays in the window of this page
        im, n, l = c.img, txt(str(c.b)), txt(str(c.select_one('.len') or '')); n = re.sub(r'^(New( today| 13 December)?|Update|Start here): ?', '', n)
        v = S.new_tag('a', href='./#video-' + c['data-v'][:-4]); v['class'] = 'vc'; v['data-t'] = n
        v.append(BeautifulSoup(f'<span class="vp"><img src="{im["src"]}" alt="" loading="lazy"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3v18l16-9z"/></svg></span><span class="vt">{esc(n)}<small>{esc(l)}</small></span>', 'lxml').body); v.body.unwrap(); c.replace_with(v)
    for c in B.select('.vgrid'): c['class'] = 'vcs'
    for c in B.find_all('a', href=True):
        c['href'] = link(c['href'])
        if c['href'].startswith('#'): [c.attrs.pop(x, None) for x in ('target', 'rel')]
        if '#video-' in c['href'] and not c.get('data-t'): c['data-t'] = re.sub(r'^[^\w]+|^Video: ', '', txt(str(c)))[:70]
    for c in B.select('[onclick^=imgPop]'):   # pictures: one way for all of them (below)
        del c['onclick']; c.name = 'span'; [c.attrs.pop(x, None) for x in ('type', 'style', 'aria-label')]; c['class'] = 'tdt'
    for c in B.select('.tdtap'): c.decompose()
    for c in B.find_all('figure'):   # links to one picture (the old share buttons): #shot-<file>
        x = c.img and 'shot-' + re.sub(r'.*/|\.\w+(\?.*)?$', '', c.img['src'])
        if x and x not in HOME and not c.get('id'): c['id'] = x; HOME[x] = k
    for c in B.find_all('img'):
        c['loading'] = 'lazy'
        if not c.find_parent('a') and not (c.get('width', '999').isdigit() and int(c.get('width', '999')) < 100): c['class'] = (c.get('class') or []) + ['zi']; c['tabindex'] = '0'; c['role'] = 'button'
    for c in B.select('.jsbox'):   # long scripts fold; safety text and the wiring drawing stay in sight
        h = c.select_one(':scope > .jsbox-h'); r = [x for x in c.find_all(recursive=False) if set(x.get('class') or []) & {'jswrap', 'jsbox-a'}]; f = fold(c, h, r); h.decompose(); c.append(f); c['class'] = 'jsb'
    i = 0; toc = []
    for c in B.find_all(['h4', 'p', 'div']):
        t = ''
        if c.name == 'h4': t = txt(str(c)); c.name = 'h2'; c['class'] = (c.get('class') or []) + ['sh']
        elif c.name == 'p' and not c.find_parent(['li', 'figure', 'details', 'td']) and c.contents:
            f = next((x for x in c.contents if not (isinstance(x, NavigableString) and not x.strip())), None)
            if getattr(f, 'name', '') == 'b' and 3 < len(txt(str(f))) < 58: t = txt(str(f))
        t = re.sub(r'[\s.:,]+$', '', re.sub(r'^[^\w“(]+', '', t))
        if len(t) > 3: i += 1; c['id'] = c.get('id') or f'{k}-{i}'; HOME[c['id']] = k; toc.append((c['id'], t))
    body = B.decode_contents(); g, tip = LAB[lab]
    if len(toc) > 4: body = '<details class="toc"%s><summary>On this page</summary><ul>' % (' open' if len(toc) < 12 else '') + ''.join(f'<li><a href="#{x}">{esc(t)}</a></li>' for x, t in toc) + '</ul></details>' + body
    nv = '<nav class="pn" aria-label="Previous and next project">' + (f'<a href="#{prev[0]}"><small>← Previous</small>{prev[3]}</a>' if prev else '<span></span>') + (f'<a class="n" href="#{nxt[0]}"><small>Next →</small>{nxt[3]}</a>' if nxt else '') + '</nav>'
    return f'<article class="art" id="{k}"><a class="back" href="#all">← All projects</a><h1 tabindex="-1">{title}</h1><p class="lead">{short}</p><p class="lab {lab}" title="{tip}">{g}<small>{tip}</small></p><div class="nb">{body}</div>{nv}<a class="back end" href="#all">← All projects</a></article>'


def tile(u, lab, title, short, pic, words, text=''):
    w = f'<span class="th"><img src="{pic}" alt="" loading="lazy"></span>' if pic else '<span class="th i" aria-hidden="true">%s</span>' % {'idea': '💡'}.get(lab, '→')
    q = ' '.join([title, short, words, text]).lower(); g = f'<em class="lab {lab}">{LAB[lab][0]}</em>' if lab else '<em class="lab ext">Other page</em>'
    return f'<li data-q="{esc(q)}" data-n="{esc((title + " " + words).lower())}" data-l="{lab}"><a href="{u}">{w}<span class="tx"><b>{title}</b><small>{short}</small>{g}</span></a></li>'


def picture(p, k):
    if p.endswith('-'): m = [x for x in re.findall(r'img/([\w.-]+)', SRC[k]) if x.startswith(p)]; p = m[0] if m else ''
    if not p: return ''
    if not os.path.exists(R + '/site/img/' + p): bad.append('picture ' + p)
    return 'img/' + p


arts = '\n'.join(article(i[0], i[3], i[4], i[2], ITEMS[n - 1] if n else None, ITEMS[n + 1] if n + 1 < len(ITEMS) else None) for n, i in enumerate(ITEMS))
secs = ''
for g, n, d in GROUPS:
    t = ''.join(tile('#' + i[0], i[2], i[3], i[4], picture(i[5], i[0]), i[6], re.sub(r'[^\w.+/-]+', ' ', txt(re.sub(r'<pre.*?</pre>|<script.*?</script>', ' ', SRC[i[0]], flags=re.S)))) for i in ITEMS if i[1] == g)
    t += ''.join(tile(e[4], '', e[1], e[2], e[3] if e[3] and os.path.exists(R + '/site/' + e[3]) else '', e[5]) for e in EXT if e[0] == g)
    secs += f'<section class="sec" id="s-{g}" data-k="{g}"><h2>{n}</h2><p>{d}</p><ul class="tiles">{t}</ul></section>'
for h in set(re.findall(r'href="#([\w-]+)"', arts)):
    if h not in HOME and h != 'all': bad.append('link #' + h)

# ---- style of the texts: only the rules of items.html that are used here, all inside .nb
css = re.sub(r'/\*.*?\*/', '', '\n'.join(re.findall(r'<style>(.*?)</style>', N[N.index('<style>'):N.index('</style>') + 8] + L + re.search(r'<style>\.tdfig.*?</style>', N, re.S).group(0), re.S)), flags=re.S)
have = set(x for m in re.findall(r'class="([^"]+)"', arts) for x in m.split()) | {'strip-wrap', 'snav', 'prev', 'next', 'drag-ok', 'dragging', 'on', 'dizzy', 'nb'}; ids = set(re.findall(r'\bid="([^"]+)"', arts))
DROP = re.compile(r'rshare|vsh|fsh|nerd-fold|nf-|#imgpop|#brainstorm|\.vids|vcard|vgrid|:root|^\*|^(html|body|nav|header|footer|section|main|h1|h2|h3|dialog|button|img|a|p)\b')


def rules(s):
    o = []; i = 0
    while True:
        m = re.compile(r'\s*([^{}]+)\{').match(s, i)
        if not m: return o
        d = 1; j = m.end()
        while d: d += {'{': 1, '}': -1}.get(s[j], 0); j += 1
        o.append((m.group(1).strip(), s[m.end():j - 1])); i = j


def use(R_):
    out = ''
    for sel, body in R_:
        if sel.startswith('@keyframes'): out += f'{sel}{{{body}}}' if sel.split()[-1] in css.replace(sel, '') else ''; continue
        if sel.startswith('@media'): x = use(rules(body)); out += f'{sel}{{{x}}}\n' if x else ''; continue
        if sel.startswith('@'): continue
        ok = []
        for p in re.split(r',(?![^()]*\))', sel):
            p = p.strip(); q = re.sub(r':not\([^)]*\)', '', p)
            if DROP.search(p) or not (re.findall(r'[.#][\w-]+', q)): continue
            if all(c in have for c in re.findall(r'\.([a-zA-Z][\w-]*)', q)) and all(c in ids for c in re.findall(r'#([a-zA-Z][\w-]*)', q)): ok.append('.nb ' + p)
        if ok: out += ','.join(ok) + '{' + body + '}\n'
    return out


nbcss = use(rules(css))
# ---- colours written in the texts: a variable each, with a value for the light page too
VARS = {}
def lum(h): r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)); return .2126 * r ** 2.2 + .7152 * g ** 2.2 + .0722 * b ** 2.2
def light(h, bg):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)); H_, l, s = colorsys.rgb_to_hls(r, g, b)
    if bg: l = .95; s = min(s, .45)
    else:
        while True:
            x = ''.join('%02x' % round(c * 255) for c in colorsys.hls_to_rgb(H_, l, s))
            if (1.05) / (lum(x) + .05) >= 5.4 or l < .05: return x
            l -= .02
    return ''.join('%02x' % round(c * 255) for c in colorsys.hls_to_rgb(H_, l, s))
def decl(s):
    """one list of declarations: text on a coloured label of its own keeps its colours"""
    m = re.search(r'(?<![\w-])background(?:-color)?:\s*#([0-9a-fA-F]{3,6})\b', s); own = m and m.group(1); full = lambda h: (''.join(c * 2 for c in h) if len(h) == 3 else h).lower()
    if own and len(own) in (3, 6) and lum(full(own)) > .06: return s
    def f(m):
        p, h = m.group(1), full(m.group(3))
        if len(h) != 6: return m.group(0)
        bg = p.startswith('background'); L_ = lum(h)
        if (bg and L_ > .06) or (not bg and p == 'color' and L_ < .1) or (p != 'color' and not bg and L_ > .1): return m.group(0)
        n = ('b' if bg or p != 'color' else 'c') + h; VARS[n] = (h, light(h, 1) if n[0] == 'b' and bg else 'd3dbe3' if n[0] == 'b' else light(h, 0)); return f'{p}:{m.group(2)}var(--{n})'
    return re.sub(r'(?<![\w-])(color|background(?:-color)?|border(?:-\w+)?(?:-color)?):((?:[^;#"}]*?\s)?)#([0-9a-fA-F]{3,6})\b', f, s)
DARK = re.compile(r'\.(js|jc|jk|jf|jn|jl|lu|ll|lh|lw|lt|jslog|jscode|jswrap|jsin|jsgrip|tth-code|tux)\b')   # code windows stay dark
nbcss = re.sub(r'([^{}]+)\{([^{}]*)\}', lambda m: m.group(0) if DARK.search(m.group(1)) else f'{m.group(1)}{{{decl(m.group(2))}}}', nbcss)
arts = re.sub(r'style="([^"]*)"', lambda m: 'style="%s"' % decl(m.group(1)), arts)
D_, L_ = (';'.join(f'--{k}:#{v[n]}' for k, v in sorted(VARS.items())) for n in (0, 1))
vcss = '.nb{%s}\n[data-theme=light] .nb{%s;--amber:#0269a6}\n' % (D_, L_)
# dark pieces on the light page: code windows, captions on a video picture, the blue IKEA box
vcss += '[data-theme=light] .nb :is(pre:not(.tth-tpl),.jsin,.pcv-vid,.pcv-thumb,.pcv-cap,[style*="#0058a3"]){%s;--ink:#e8e4da;--mut:#a9b2c5;--muted:#a9b2c5;--amber:#f0a630;--link:#ffd48a;--line:#2b3b5f;color:var(--ink)}\n' % D_
vcss += '.nb .pcv,.nb .pcv-idea,.nb .tth{border:0!important;background:none!important;padding:0!important;margin:0!important;max-width:none!important}.nb .lu{color:#8593b0!important}.nb [style*="background:#e5484d"]{background:#cf3339!important}[data-theme=light] .nb .tlog-pcbox a.tlog-pc{color:#fff!important}\n'

# ---- small programs of the items, taken out of items.html
def cut(a, b, end=''): i = N.index(a); return N[i:N.index(b, i)] + end
js = [cut("{ const tb = document.getElementById('tthCopy')", '// nerd items: foldable'),
      cut("(() => {\n  const CSV_URL", "(() => { const h = location.hash.slice(1); if (!h.startsWith('shot-')"),
      cut('// Pc: pijlknoppen naast de schermafdrukken', '</script>'), cut('(() => { // code- en logvenster', '</script>'), cut('// 19 Dec 2026: Action links open', '</script>')]
fill = {'STYLE': re.search(r'<style>\n(.*?)</style>', W, re.S).group(1), 'SHARE': re.search(r'<button class="shbtn szbtn".*?</button>\n<div id="shToast" role="status"></div>', W, re.S).group(0),
        'MSTYLE': re.search(r'/\*@STYLE\*/\n(.*?)</style>', rd('tools/manual/manual.html'), re.S).group(1), 'NBCSS': nbcss + vcss, 'TERMS': W[W.index('let tw = null;'):W.index('draw(); route();')], 'SECS': secs, 'ARTS': arts, 'N': str(len(ITEMS)), 'JS': '\n'.join(js), 'GONE': json.dumps(GONE),
        'KINDS': '<button type="button" data-k="" aria-pressed="true">All <i>%d</i></button>' % (len(ITEMS) + len(EXT)) + ''.join(f'<button type="button" data-k="{k}" aria-pressed="false">{n} <i>{sum(i[1] == k for i in ITEMS) + sum(e[0] == k for e in EXT)}</i></button>' for k, n, _ in GROUPS)}
page = re.sub(r'<!--@(\w+)-->|/\*@(\w+)\*/', lambda m: fill[m.group(1) or m.group(2)], rd('tools/projects/projects.html'))
page = re.sub(r'src="(theme|feedback|copycmd|player)\.js"', lambda m: 'src="%s.js?v=%08x"' % (m.group(1), zlib.crc32(open(R + '/site/%s.js' % m.group(1), 'rb').read())), page)
print(len(ITEMS), 'projects,', len(page) // 1024, 'KB,', len(VARS), 'colours'); assert not bad, bad
open(R + '/site/projects.html', 'w', encoding='utf-8').write(page)
