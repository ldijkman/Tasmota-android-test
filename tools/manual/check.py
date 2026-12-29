#!/usr/bin/env python3
"""Checks site/manual.html: every topic at 3 widths (sideways overflow, broken pictures), search, links, videos, demo links. Screens in /tmp/manual/."""
import functools, http.server, os, re, sys, threading
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); B = '/tmp/manual/www/Tasmota-android-test'
os.makedirs('/tmp/manual/www', exist_ok=True)
if not os.path.islink(B): os.symlink(R + '/site', B)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8773), functools.partial(Q, directory='/tmp/manual/www')); threading.Thread(target=srv.serve_forever, daemon=True).start()
bad = []; h = open(R + '/site/manual.html', encoding='utf-8').read(); y = open(R + '/.github/workflows/pages.yml').read()
for u in sorted(set(re.findall(r'(?:href|src)="([^"#:]+)(?:#[^"]*)?"', h))):
    u = u.split('?')[0]
    if u in ('./', 'demo/') or u.startswith('/'): continue
    if not os.path.exists(R + '/site/' + u): bad.append('no file ' + u)
for u, a in set(re.findall(r'href="(\./|[\w-]+\.html)#([\w-]+)"', h)):
    if a.startswith('video-'):
        if a[6:] + '.mp4' not in y: bad.append('video not on the site ' + a)
        continue
    t = open(R + '/site/' + ('index.html' if u == './' else u), encoding='utf-8').read()
    if f'id="{a}"' not in t and f"id:'{a}'" not in t and a not in ('appchanges', 'webchanges', 'why', 'versions'): bad.append(f'no anchor {u}#{a}')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w, hh in ((360, 740), (412, 900), (1280, 860)):
        c = b.new_context(viewport={'width': w, 'height': hh}, is_mobile=w < 600, has_touch=w < 600); g = c.new_page(); g.on('pageerror', lambda e: bad.append(f'{w} error {e}'))
        g.goto('http://127.0.0.1:8773/Tasmota-android-test/manual.html'); g.wait_for_timeout(700); g.screenshot(path=f'/tmp/manual/index{w}.png')
        ids = g.evaluate("[...document.querySelectorAll('.art')].map(a=>a.id)")
        for i in ['all'] + ids:
            g.evaluate("i=>{location.hash=i}", i); g.wait_for_timeout(60)
            r = g.evaluate("""async i=>{const im=[...document.querySelectorAll(i==='all'?'.tiles img':'.art.cur img')];im.forEach(x=>x.loading='eager');await Promise.all(im.map(x=>x.complete||new Promise(r=>{x.onload=x.onerror=r})));
              return {o:document.documentElement.scrollWidth-innerWidth,b:im.filter(x=>!x.naturalWidth).map(x=>x.src),on:document.querySelectorAll('.art.cur').length,wide:[...document.querySelectorAll('.art.cur .words *, .art.cur h1')].filter(e=>e.getBoundingClientRect().right>innerWidth+1&&!e.closest('.tbl')).map(e=>e.tagName).slice(0,3)}}""", i)
            if r['o'] > 0 or r['b'] or r['wide'] or r['on'] != (i != 'all'): bad.append((w, i, r))
            if i in ('list', 'card', 'brands', 'm-tapo', 'group', 'away', 'card-brands'): g.screenshot(path=f'/tmp/manual/{i}{w}.png')
        g.evaluate("location.hash='all'"); g.wait_for_timeout(100)
        for q in ('sunset', 'washing machine', 'password', 'iphone', 'how do i rename', 'bilresa', 'p110', 'holiday', 'xyzzy'):
            g.fill('#q', q); g.wait_for_timeout(50); n = g.evaluate("[...document.querySelectorAll('.sec:not([hidden]) .tiles>li:not([hidden]) b')].map(x=>x.textContent)")
            if w == 1280: print(q, len(n), n[:5])
            if (q == 'xyzzy') != (not n): bad.append((w, 'search', q))
        g.fill('#q', ''); g.click('#kinds button[data-k=howto]'); 
        if g.evaluate("document.querySelectorAll('.sec:not([hidden])').length") != 1: bad.append('filter')
        g.evaluate("location.hash='rules'"); g.wait_for_timeout(200); g.click('.art.cur .pb'); g.wait_for_timeout(300)
        if not g.evaluate("document.getElementById('pd').open"): bad.append('picture'); 
        g.go_back(); g.wait_for_timeout(300)
        if g.evaluate("document.getElementById('pd').open") or not g.url.endswith('#rules'): bad.append((w, 'back closes the picture', g.url))
        g.click('.art.cur .vc'); g.wait_for_timeout(300)
        if not g.evaluate("document.getElementById('vd').open"): bad.append('video window')
        g.click('#vdX'); g.wait_for_timeout(300); c.close()
    b.close()
print('BAD' if bad else 'OK', *bad, sep='\n'); sys.exit(bool(bad))
