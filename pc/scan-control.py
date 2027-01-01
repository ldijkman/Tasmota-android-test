#!/usr/bin/env python3
# Shelly & Tasmota Scan & Control, PC version
# Copyright (C) 2026 Dirk Lubèrth Dijkman (https://github.com/ldijkman/Tasmota-android-test)
# Written together with Claude, by Anthropic.
# New nerd item: the app on your PC (untested) https://ldijkman.github.io/Tasmota-android-test/#pc-version
#
# This program is free software: you can redistribute it and/or modify it under the terms of the
# GNU General Public License version 3, as published by the Free Software Foundation (see LICENSE).
# It is distributed WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
# FITNESS FOR A PARTICULAR PURPOSE. See https://www.gnu.org/licenses/gpl-3.0.html
"""
Shelly & Tasmota Scan & Control, for the PC (Windows, Linux, Mac).

The same screen as the Android app, in your browser. This small program does what a
browser may not do by itself: scan your network for Shellys and Tasmotas, and pass
the commands to them. Only the Python standard library is used: nothing to install.

    python3 scan-control.py            opens the app in your browser
    python3 scan-control.py --no-open  only starts it (open http://127.0.0.1:8800 yourself)
    python3 scan-control.py --port 8801
    python3 scan-control.py --autostart on    the house server starts by itself when you log in (off = not any more, window = with its terminal window)
    python3 scan-control.py --stop            stops the program that runs in the background

The app itself (index.html) comes from GitHub and is kept in a cache folder, so you
always get the newest version; without internet the cached copy is used.
Free, no cloud, no account. https://ldijkman.github.io/Tasmota-android-test/
"""
import argparse, base64, concurrent.futures as cf, hashlib, hmac, ipaddress, json, os, platform, re, secrets, shutil, socket
import html as htmllib, struct, urllib.parse, zlib
import datetime, glob, math, sqlite3, uuid
import subprocess, sys, threading, time, urllib.error, urllib.request, webbrowser
import http.client as httpclient, ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = '1.47'
RAW = 'https://raw.githubusercontent.com/ldijkman/Tasmota-android-test/main/plafond-led-app/app/src/main/assets/'
APP_FILES = ['index.html', 'thermostat-script.js']
UA = 'TasmotaScanControl/PC-' + VERSION
TOKEN = secrets.token_urlsafe(24)          # only the page we serve knows it: other web pages can't use this program
HERE = os.path.dirname(os.path.abspath(sys.argv[0]))
CACHE = os.path.join(os.path.expanduser('~'), '.scan-control')
FILES = {}                                  # name -> bytes
LOCAL = ''                                  # --local DIR
LAN = False                                 # the house server: --lan, or switched on in the app window (1.41, remembered in lan.json)
APP_DATE = ''
RAW_PAGE = b''


# ---------- the app files ----------
# 1.31: try IPv4 before IPv6. On some home networks IPv6 looks present but goes nowhere; then every GitHub request
# first waited for the IPv6 timeout (Lubèrth's start took 20 s).
_gai0 = socket.getaddrinfo
def _gai4(*a, **k):
    return sorted(_gai0(*a, **k), key=lambda x: x[0] != socket.AF_INET)
socket.getaddrinfo = _gai4


def _fetch_app(name, cached, timeout):
    req = urllib.request.Request(RAW + name + '?t=' + str(int(time.time())), headers={'User-Agent': UA})
    data = urllib.request.urlopen(req, timeout=timeout).read()
    if name == 'index.html' and b'</html>' not in data[-4000:].lower(): raise ValueError('incomplete download')
    open(cached, 'wb').write(data)
    return data


def _late_app(name, cached):
    """1.31: GitHub was slow at start, so we started with the saved copy; keep trying here, the next page load gets the new one."""
    for wait in (0, 20, 60, 180):
        time.sleep(wait)
        try:
            data = _fetch_app(name, cached, 30)
            if name == 'index.html': data = prep_index(data)
            if data != FILES.get(name):
                FILES[name] = data
                if name == 'index.html':
                    m = re.search(rb"const SCREENS = '([0-9.]+)'", data)
                    print('✓ New app screens from GitHub%s: press F5 in the app window.' % ((' (' + m.group(1).decode() + ')') if m else ''))
            return
        except Exception: pass


def load_app():
    """Newest index.html from GitHub (cached); a copy next to this program wins (handy for testing).
    1.31: the files are fetched at the same time; with a saved copy we wait at most 4 s, then start with that copy
    and keep fetching in the background (_late_app)."""
    global APP_DATE
    os.makedirs(CACHE, exist_ok=True)
    todo = []
    for name in APP_FILES:
        if LOCAL:   # --local DIR: use the app files from that folder (for testing)
            local = os.path.join(LOCAL, name)
            if os.path.isfile(local):
                FILES[name] = open(local, 'rb').read(); APP_DATE = 'local copy'; continue
        todo.append(name)
    if todo:
        with cf.ThreadPoolExecutor(len(todo)) as ex:
            futs = {name: ex.submit(_fetch_app, name, os.path.join(CACHE, name), 4 if os.path.isfile(os.path.join(CACHE, name)) else 15) for name in todo}
            for name, fu in futs.items():
                cached = os.path.join(CACHE, name)
                try:
                    FILES[name] = fu.result(); APP_DATE = APP_DATE or time.strftime('%Y-%m-%d')
                except Exception as e:
                    if os.path.isfile(cached):
                        FILES[name] = open(cached, 'rb').read()
                        if name == 'index.html' or not APP_DATE:
                            APP_DATE = time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(cached))) + ' (saved copy, GitHub slow: still trying)'
                        threading.Thread(target=_late_app, args=(name, cached), daemon=True).start()
                    elif name == 'index.html':
                        sys.exit('Could not download the app (%s) and there is no copy yet. Check the internet connection.' % e)
    FILES['index.html'] = prep_index(FILES['index.html'], True)


def prep_index(raw, first=False):
    """the app page with the PC bridge, title keeper and web-app tags (also for screens that arrive later)"""
    global RAW_PAGE
    html = raw.decode('utf-8', 'replace')
    if 'window.Tasmota' not in html or 'Scan' not in html:
        if not first: raise ValueError('not the app')
        sys.exit('The app file is not the Scan & Control app. Delete the folder %s and start again.' % CACHE)
    RAW_PAGE = raw   # 1.41: made again when the house server is switched on or off
    # served over http://, the app would think it runs on the Termux mini-server: use the bridge instead
    html = html.replace("if (location.protocol === 'http:') return `/cm?", "if (!APP && location.protocol === 'http:') return `/cm?")
    boot = ('<script>window.__PC=%s</script><script src="/pc-bridge.js"></script>\n<script>'
            % json.dumps({'token': TOKEN, 'version': 'PC ' + VERSION, 'date': APP_DATE or '?', 'lan': LAN, 'netscan': True, 'ikea': True, 'ikeaev': True, 'hist': True, 'wiz': True, 'lsc': True, 'tapo': True, 'rules': True, 'houseset': True}))
    html = html.replace('<script>', boot, 1)
    html = html.replace('<title>', '<title>PC %s · ' % VERSION, 1)
    # 1.18: the window title always starts with the version (the app sets the title to the device name later)
    html = html.replace('<script src="/pc-bridge.js"></script>', '<script src="/pc-bridge.js"></script><script>(function(){ var p = %s; function fix(){ var t = document.title; if (t.indexOf(p) !== 0) document.title = p + t.replace(/^PC [0-9.]* · /, ""); }'
                        ' document.addEventListener("DOMContentLoaded", function(){ fix(); var e = document.querySelector("title"); if (e) new MutationObserver(fix).observe(e, {childList: true, characterData: true, subtree: true}); }); })();</script>' % json.dumps('PC %s · ' % VERSION), 1)
    # installable web app: own icon, full screen (iPhone/iPad: Add to Home Screen; Chrome: Install app, needs https)
    html = html.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<link rel="manifest" href="/manifest.json"><link rel="apple-touch-icon" href="/icon-180.png">'
                        '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">'
                        '<meta name="apple-mobile-web-app-title" content="Scan & Control"><meta name="theme-color" content="#0e1525">'
                        "<script>if ('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('/sw.js').catch(function(){});</script>", 1)
    return html.encode('utf-8')


BRIDGE_JS = r"""
// PC bridge: stands in for the Android app (window.Tasmota) and asks the Python program to talk to the switches
(function () {
  const PC = window.__PC || {}, T = PC.token;
  const reply = (id, ok, txt) => { const b = new TextEncoder().encode(String(txt)); let s = ''; b.forEach(c => s += String.fromCharCode(c));
    if (window.__tasCb) window.__tasCb(id, ok, btoa(s)); };
  async function api(path, obj, id) {
    try {
      const r = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify(obj) });
      const j = await r.json(); reply(id, !!j.ok, j.body == null ? '' : j.body);
    } catch (e) { reply(id, false, 'PC program not reachable: ' + e); }
  }
  let hints = '', wifi = null, wifiT = 0, lock = null, ts = null, tsT = 0;
  // 1.26: Wi-Fi and Tailscale info are fetched in the background (3 s timeout); the page never waits on them (a waiting page went white overnight)
  let wifiB = false, tsB = false;
  const bgGet = (path, set, done) => { const c = new AbortController(), t = setTimeout(() => c.abort(), 3000);
    fetch(path, { headers: { 'X-PC-Token': T }, signal: c.signal }).then(r => r.ok ? r.text() : null).then(x => { if (x) set(x); })
      .catch(() => {}).finally(() => { clearTimeout(t); done(); }); };
  const wifiGo = () => { if (wifiB) return; wifiB = true; wifiT = Date.now(); bgGet('/api/wifi', x => wifi = x, () => wifiB = false); };
  const tsGo = () => { if (tsB) return; tsB = true; tsT = Date.now(); bgGet('/api/ts', x => ts = x, () => tsB = false); };
  wifiGo(); tsGo();
  const SHARE = k => /^(tas_(devs|devs_ordered|groups|my_icons|pw|scenes|kwh_price|range|name|ip|show_off|thlock|links|link_mode|share_v|hue|hue_meta|hue_order|hue_auto|ikea|ikea_meta|ikea_order|ikea_auto|wiz|wiz_loc|lsc|tapo|rules)|hv_devs_(?!open$).+)$/.test(k);
  if (PC.lan) {
    // House server: switches, groups, scenes and icons are shared by every device; view settings stay per device
    // 1.14: Philips Hue + IKEA settings shared too; tas_share_v marks a store that already knows them. 1.29: WiZ lamps (tas_wiz) too
    const NEW2 = k => /^tas_(links|link_mode|hue|hue_meta|hue_order|hue_auto|ikea|ikea_meta|ikea_order|ikea_auto)$/.test(k);
    const ls = window.localStorage, P = Storage.prototype, oSet = P.setItem, oRem = P.removeItem;
    let pend = {}, tmr = 0, wr = 0, busy = 0;
    const push = (o, all) => { busy++; return push0(o, all).finally(() => busy--); };
    const push0 = (o, all) => fetch('/api/store', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify({ set: o, all: !!all }) }).catch(() => {});
    const getStore = () => { try { const x = new XMLHttpRequest(); x.open('GET', '/api/store', false); x.setRequestHeader('X-PC-Token', T); x.send(); return x.status === 200 ? JSON.parse(x.responseText || '{}') : null; } catch (e) { return null; } };
    const mine = () => { const o = {}; for (let i = 0; i < ls.length; i++) { const k = ls.key(i); if (SHARE(k)) o[k] = ls.getItem(k); } return o; };
    const st = getStore();
    if (st) {
      if (!Object.keys(st).length) push(mine(), true);                    // first device: its setup becomes the shared one
      else {
        const m0 = mine(), add = {};
        if (!('tas_share_v' in st)) { Object.keys(m0).forEach(k => { if (NEW2(k) && !(k in st)) add[k] = m0[k]; }); add.tas_share_v = '2'; }
        if (PC.lsc && 'tas_lsc' in m0 && !('tas_lsc' in st)) add.tas_lsc = m0.tas_lsc;   // 1.35: LSC / Tuya
        if ('tas_wiz' in m0 && !('tas_wiz' in st)) add.tas_wiz = m0.tas_wiz;   // 1.29: WiZ lamps, shared from the first device that has them
        if ('tas_tapo' in m0 && !('tas_tapo' in st)) add.tas_tapo = m0.tas_tapo;   // 29.45: TP-Link Tapo / Kasa
        if ('tas_rules' in m0 && !('tas_rules' in st)) add.tas_rules = m0.tas_rules;   // 1.38: rules
        if (Object.keys(add).length) { push(add); Object.assign(st, add); }
        Object.keys(m0).forEach(k => { if (!(k in st)) oRem.call(ls, k); });
        Object.keys(st).forEach(k => { if (SHARE(k)) oSet.call(ls, k, st[k]); });
      }
    }
    const q = (k, v) => { wr++; pend[k] = v; clearTimeout(tmr); tmr = setTimeout(() => { const o = pend; pend = {}; push(o); }, 400); };
    P.setItem = function (k, v) { oSet.call(this, k, v); if (this === ls && SHARE(k)) q(k, String(v)); };
    P.removeItem = function (k) { oRem.call(this, k); if (this === ls && SHARE(k)) q(k, null); };
    // 1.35: LSC / Tuya devices change by themselves (last colour, times read from the device): take over what another device saved, without a reload
    const lscSync = async () => {
      if (!PC.lsc || document.visibilityState !== 'visible' || busy || Object.keys(pend).length) return;
      const w = wr; let v;
      try { const r = await fetch('/api/store?k=tas_lsc', { headers: { 'X-PC-Token': T } }); if (!r.ok) return; v = (await r.json()).tas_lsc; } catch (e) { return; }
      if (w !== wr || busy || Object.keys(pend).length || (v || '') === (ls.getItem('tas_lsc') || '')) return;
      if (v == null) oRem.call(ls, 'tas_lsc'); else oSet.call(ls, 'tas_lsc', v);
      try { window.lscCardsUpdate(); } catch (e) {}
    };
    setInterval(lscSync, 5000);
    // back to this tab: changed on another device? then reload
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState !== 'visible' || Object.keys(pend).length) return;
      lscSync(); const s2 = getStore(), m = mine(); if (!s2) return;
      const ks = new Set([...Object.keys(s2), ...Object.keys(m)]);
      for (const k of ks) if (SHARE(k) && k !== 'tas_lsc' && s2[k] !== m[k]) { location.reload(); return; }
    });
  }
  if (PC.lan && /^(127\.0\.0\.1|localhost)$/.test(location.hostname)) {
    // On the PC itself: a button that shows a QR code to open the house server on a phone
    addEventListener('DOMContentLoaded', () => {
      const st = document.createElement('style');
      st.textContent = '#pcQrBtn{position:fixed;right:14px;bottom:14px;z-index:9000;border:0;border-radius:22px;padding:10px 16px;background:#f0a630;color:#111;font:800 15px system-ui,sans-serif;box-shadow:0 6px 18px rgba(0,0,0,.45);cursor:pointer}'
        + '#pcQr{position:fixed;inset:0;z-index:9001;background:rgba(5,10,20,.75);display:flex;align-items:center;justify-content:center;padding:14px}'
        + '#pcQr .b{background:#fff;color:#111;border-radius:18px;padding:18px;max-width:360px;width:100%;max-height:calc(100dvh - 28px);overflow:auto;text-align:center;font:15px/1.45 system-ui,sans-serif}'
        + '#pcQr img{width:100%;max-width:280px;height:auto;display:block;margin:8px auto}#pcQr code{font-size:15px;font-weight:700;word-break:break-all}'
        + '#pcQr button{margin-top:10px;border:0;border-radius:18px;padding:10px 22px;background:#f0a630;font-weight:800;cursor:pointer}';
      document.head.appendChild(st);
      const b = document.createElement('button'); b.id = 'pcQrBtn'; b.type = 'button'; b.textContent = '📱 Open on phone';
      b.onclick = async () => {
        let list = [];
        try { list = await (await fetch('/api/lan', { headers: { 'X-PC-Token': T } })).json(); } catch (e) {}
        const d = document.createElement('div'); d.id = 'pcQr';
        d.innerHTML = '<div class="b"><b style="font-size:18px">Open the app on your phone</b><p style="margin:6px 0">Scan with the phone camera, then enter the PIN once.</p></div>';
        const box = d.firstChild;
        list.forEach((u, i) => {
          const h = document.createElement('div'); const im = document.createElement('img'); im.src = '/qr.svg?i=' + i; im.alt = 'QR code';
          const c = document.createElement('code'); c.textContent = u; h.append(im, c); box.appendChild(h);
        });
        const x = document.createElement('button'); x.textContent = 'Close'; x.onclick = () => d.remove(); box.appendChild(x);
        d.onclick = e => { if (e.target === d) d.remove(); };
        document.body.appendChild(d);
      };
      document.body.appendChild(b);
    });
  }
  // PC 1.41: switch the house server on or off here, no --lan needed. Only on the PC itself; the program remembers it.
  if (PC.houseset && /^(127\.0\.0\.1|localhost)$/.test(location.hostname)) {
    const ask = o => fetch('/api/house', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify(o || {}) }).then(r => r.json()).then(j => { if (!j.ok) throw new Error(j.body); return JSON.parse(j.body); });
    const nDev = o => { try { return JSON.parse(o.tas_devs || '[]').length; } catch (e) { return 0; } }, devs = n => n + (n === 1 ? ' switch' : ' switches');
    const mineNow = () => { const o = {}; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (SHARE(k)) o[k] = localStorage.getItem(k); } o.tas_share_v = '2'; return o; };
    const css = () => { if (document.getElementById('pcHsCss')) return; const st = document.createElement('style'); st.id = 'pcHsCss';
      st.textContent = '#pcHsBtn{position:fixed;right:14px;bottom:14px;z-index:9000;display:flex;border-radius:22px;background:#f0a630;box-shadow:0 6px 18px rgba(0,0,0,.45)}#pcHsBtn button{border:0;background:none;color:#111;font:800 15px system-ui,sans-serif;padding:10px 4px 10px 16px;cursor:pointer;border-radius:22px}#pcHsBtn button+button{padding:10px 14px 10px 8px;font-size:17px;line-height:1}'
        + 'body:has(#pcHsBtn) #detFab{bottom:72px}body:has(.modal:not([hidden])) #pcHsBtn{display:none}'
        + '#pcHs{color-scheme:light;border:0;padding:20px;border-radius:18px;background:#fff;color:#111;max-width:400px;width:calc(100vw - 28px);max-height:calc(100dvh - 28px);box-sizing:border-box;overflow:auto;font:16px/1.45 system-ui,sans-serif}#pcHs::backdrop{background:rgba(5,10,20,.75)}'
        + '#pcHs h2{margin:0 0 8px;font:800 20px/1.25 system-ui,sans-serif;color:#111}#pcHs p{margin:0 0 12px}#pcHs ul{margin:0 0 14px;padding-left:20px}#pcHs small{color:#444;font-size:14px}'
        + '#pcHs label{display:block;font-weight:700;margin:0 0 4px}#pcHs input[type=password]{width:100%;box-sizing:border-box;font:700 22px system-ui;letter-spacing:.3em;padding:10px 12px;border:2px solid #767676;border-radius:12px;background:#fff;color:#111}'
        + '#pcHs fieldset{border:1px solid #999;border-radius:12px;margin:14px 0;padding:8px 12px}#pcHs fieldset label{font-weight:400;padding:6px 0;margin:0}#pcHs legend{font-weight:700;padding:0 4px}#pcHs [role=alert]{color:#b00020;font-weight:700;min-height:1.4em;margin:8px 0}#pcHs [role=alert].ok{color:#11693a}'
        + '#pcHs label.ck{display:flex;gap:10px;align-items:flex-start;margin:14px 0 4px;cursor:pointer}#pcHs label.ck input{flex:none;width:22px;height:22px;margin:1px 0 0;accent-color:#b36b00}#pcHs .hn{margin:0 0 12px 32px}#pcHs .r{display:flex;gap:10px;flex-wrap:wrap}#pcHs .r button{flex:1 1 auto;min-height:44px;border:2px solid #f0a630;border-radius:14px;padding:8px 16px;background:#f0a630;color:#111;font:800 16px system-ui,sans-serif;cursor:pointer}#pcHs .r .s{background:#fff;border-color:#767676}#pcHs button:focus-visible,#pcHs input:focus-visible,#pcHsBtn button:focus-visible{outline:3px solid #1a5fb4;outline-offset:2px}#pcHs button:disabled{opacity:.55}#pcHs .lk{border:0;background:none;color:#0b57a4;text-decoration:underline;font:inherit;cursor:pointer;padding:6px 2px}#pcHs a{color:#0b57a4}';
      document.head.appendChild(st); };
    const back = async on => {   // the program opens its door again (all addresses / only this PC): wait for it, then load the page again
      for (let i = 0; i < 40; i++) { await new Promise(r => setTimeout(r, 300)); try { if ((await ask({})).on === on) { if (on) try { sessionStorage.setItem('pc_hs_qr', '1'); } catch (e) {} location.reload(); return; } } catch (e) {} }
      throw new Error('The program does not answer. Look in its window, or start it again.'); };
    // 1.43: start by itself after a restart of the PC
    const autoBox = h => { const A = h.auto; if (!A) return '';
      if (A.svc) return '<p>✓ <b>Starts by itself</b> at power-on <small>(the service <code>scan-control</code>)</small></p>';
      return '<label class="ck"><input type="checkbox" id="pcHsAu"' + (A.on ? ' checked' : '') + '> Start by itself after a restart</label><p class="hn"><small>When you log in' + (A.canwin ? '. ' : ', without a window. ')
        + (A.os === 'win' ? 'You also see it in Task Manager › Startup.' : A.os === 'mac' ? 'You also see it in System Settings › General › Login Items.' : 'You also see it in Startup Applications.')
        + ' A PC that sleeps is no house server: switch sleep off.</small></p>'
        + (A.canwin ? '<div id="pcHsWb"' + (A.on ? '' : ' hidden') + '><label class="ck"><input type="checkbox" id="pcHsWi"' + (A.win ? ' checked' : '') + '> Show the terminal window</label><p class="hn"><small>From the next login. Without this tick it runs hidden. Closing that window stops the house server.</small></p></div>' : ''); };
    window.pcHouse = async () => {
      css(); const old = document.getElementById('pcHs'); if (old) old.remove();
      const d = document.createElement('dialog'); d.id = 'pcHs'; d.setAttribute('aria-labelledby', 'pcHsT'); d.addEventListener('close', () => d.remove());
      let h; try { h = await ask({}); } catch (e) { h = null; }
      if (!h) { d.innerHTML = '<h2 id="pcHsT">House server</h2><p>The program does not answer. Is its window still open?</p><div class="r"><button type="button" class="s" data-x>Close</button></div>'; }
      else {
        const m = mineNow(), n = nDev(m), clash = !h.on && h.store && Object.keys(Object.assign({}, m, h.store.keys)).some(k => k !== 'tas_share_v' && (m[k] == null ? '' : String(m[k])) !== (h.store.keys[k] == null ? '' : h.store.keys[k]));
        d.innerHTML = '<form><h2 id="pcHsT">' + (h.on ? '🏠 House server is on' : '🏠 Turn on house server') + '</h2>'
          + (h.on ? '<p>Phones, an iPad and other PCs at home can open this app' + (h.addr.length ? ':<br><b id="pcHsA" style="overflow-wrap:anywhere"></b>' : '.') + '</p>'
            : '<p>Then this PC works for the whole house:</p><ul><li>phones, an iPad and other PCs open the same app in their browser,</li><li>your rules run, also when the app is closed on your phone.</li></ul>')
          + '<label for="pcHsP">' + (h.pin ? 'New PIN (4 to 8 digits), or leave empty to keep the old one' : 'Choose a PIN (4 to 8 digits)') + '</label><input id="pcHsP" type="password" inputmode="numeric" maxlength="8" autocomplete="new-password"' + (h.pin ? '' : ' required') + '>'
          + '<p style="margin-top:6px"><small>Each device asks for it once. Only on your own network or Tailscale.' + (h.pin ? ' After a new PIN every device asks again.' : '') + '</small></p>'
          + (clash ? '<fieldset><legend>There is an older shared setup. Which one do you want?</legend><label><input type="radio" name="w" value="mine" checked> The one on this screen (' + devs(n) + ')</label><label><input type="radio" name="w" value="old"> The shared one of ' + String(h.store.date).replace(/[^\d: -]/g, '') + ' (' + devs(+h.store.n || 0) + ')</label></fieldset>' : '')
          + autoBox(h)
          + (h.on ? (h.arg ? '<p><small>You started it with --lan: then it is on at every start, also after Turn off here.</small></p>' : '')
              + (h.new ? '<p>⬆️ <b>New: PC ' + String(h.new).replace(/[^\d.]/g, '') + '</b>. <a href="https://github.com/ldijkman/Tasmota-android-test/releases/tag/pc" target="_blank" rel="noopener">Download it</a> and start it: it takes the place of this one.</p>' : '')
              + (h.back ? '<p><small>It runs without a window. <button type="button" class="lk" data-quit>Stop the program</button></small></p>' : '')
            : '<p><small>Keep the program running: closing its window stops the house server.' + (/Win/.test(navigator.platform) ? ' Does Windows ask about the firewall? Choose Allow, for private networks.' : '') + '</small></p>')
          + '<p role="alert"></p><div class="r">' + (h.on ? '<button type="submit">Save new PIN</button><button type="button" class="s" data-off>Turn off</button>' : '<button type="submit">Turn on</button>') + '<button type="button" class="s" data-x>' + (h.on ? 'Close' : 'Cancel') + '</button></div></form>';
        if (h.on && h.addr.length) d.querySelector('#pcHsA').textContent = h.addr.join('  ');
        const err = t => { const a = d.querySelector('[role=alert]'); a.textContent = t; a.classList.toggle('ok', /^✓|…$/.test(t)); }, lock = on => d.querySelectorAll('button').forEach(b => b.disabled = on);
        const run = async (o, on, txt) => { err(txt); lock(true); try { await ask(o); if (on === h.on) { err('✓ PIN saved. Every device asks for the new PIN.'); lock(false); d.querySelector('#pcHsP').value = ''; } else await back(on); } catch (e) { err(String(e.message || e)); lock(false); } };
        d.querySelector('form').addEventListener('submit', e => { e.preventDefault(); const pin = d.querySelector('#pcHsP').value.trim(), w = (d.querySelector('[name=w]:checked') || {}).value;
          if (pin ? !/^\d{4,8}$/.test(pin) : (h.on || !h.pin)) return err('The PIN must be 4 to 8 digits.');
          run(Object.assign({ on: true, pin }, au && !h.on ? { auto: au.checked, win: wi ? wi.checked : null } : {}, h.on || w === 'old' ? {} : { set: mineNow() }), true, h.on ? 'Saving…' : 'Turning on…'); });
        const au = d.querySelector('#pcHsAu'), wi = d.querySelector('#pcHsWi'), wb = d.querySelector('#pcHsWb');   // 1.46: wi = the second tick, with the terminal window
        const tick = async x => { if (!h.on) { if (wb) wb.hidden = !au.checked; return; }   // house server on: saved at once
          au.disabled = true; if (wi) wi.disabled = true;
          try { const j = await ask({ auto: au.checked, win: wi ? wi.checked : null }); au.checked = j.auto.on; if (wi) wi.checked = j.auto.win;
            err(!au.checked ? '✓ Saved. It does not start by itself any more.' : j.auto.win ? '✓ Saved. At the next login it starts by itself, with its terminal window.' : '✓ Saved. It starts by itself when you log in.'); }
          catch (e) { x.checked = !x.checked; err(String(e.message || e)); }
          au.disabled = false; if (wi) wi.disabled = false; if (wb) wb.hidden = !au.checked; x.focus(); };
        for (const x of [au, wi]) if (x) x.onchange = () => tick(x);
        const qt = d.querySelector('[data-quit]'); if (qt) qt.onclick = async () => { qt.disabled = true; try { await fetch('/api/quit', { method: 'POST', headers: { 'X-PC-Token': T } }); } catch (e) {}
          d.innerHTML = '<h2 id="pcHsT">The program is stopped</h2><p>Other phones, tablets and PCs lose the connection, and your rules stop. Start Scan &amp; Control again to go on' + (h.auto && h.auto.on ? '; after a restart of the PC it starts by itself.' : '.') + '</p>'; };
        const off = d.querySelector('[data-off]'); if (off) off.onclick = () => {   // 1.42: say what stops, then ask
          const f = d.querySelector('form'), q = document.createElement('div'); q.id = 'pcHsQ'; f.hidden = true;
          q.innerHTML = '<h2 id="pcHsQT">Turn off the house server?</h2><p>Other phones, tablets and PCs <b>lose the connection</b>, and your <b>rules stop</b>.</p><p><small>Your switches, scenes, rules and PIN stay saved.</small></p><div class="r"><button type="button" data-no>No, keep it on</button><button type="button" class="s" data-yes>Yes, turn off</button></div>';
          d.setAttribute('aria-labelledby', 'pcHsQT'); d.appendChild(q); const end = () => { q.remove(); f.hidden = false; d.setAttribute('aria-labelledby', 'pcHsT'); };
          q.querySelector('[data-no]').onclick = () => { end(); off.focus(); }; q.querySelector('[data-yes]').onclick = () => { end(); run({ on: false }, false, 'Turning off…'); }; q.querySelector('[data-no]').focus();
        };
      }
      d.querySelector('[data-x]').onclick = () => d.close();
      document.body.appendChild(d); d.showModal(); const f = d.querySelector('#pcHsP') || d.querySelector('[data-x]'); f.focus(); setTimeout(() => { if (d.open && !d.contains(document.activeElement)) f.focus(); }, 150);
    };
    addEventListener('DOMContentLoaded', () => {
      css();
      const mi = document.getElementById('mHouse');   // ☰ › House server
      if (mi) { mi.hidden = false; mi.lastChild.textContent = ' House server on this PC'; mi.onclick = () => { try { window.toggleMenu(false); } catch (e) {} window.pcHouse(); }; }
      let hide = ''; try { hide = localStorage.getItem('pc_house_hide') || ''; } catch (e) {}
      if (!PC.lan && !hide) {
        const b = document.createElement('div'); b.id = 'pcHsBtn'; b.innerHTML = '<button type="button">🏠 Turn on house server</button><button type="button" aria-label="Hide this button. It stays in the menu." title="Hide. It stays in the ☰ menu.">×</button>';
        b.firstChild.onclick = window.pcHouse; b.lastChild.onclick = () => { try { localStorage.setItem('pc_house_hide', '1'); } catch (e) {} b.remove(); if (window.showToast) window.showToast('Hidden. You find it in ☰ › House server on this PC.', 5000); };
        document.body.appendChild(b);
      }
      let qr = ''; try { qr = sessionStorage.getItem('pc_hs_qr'); sessionStorage.removeItem('pc_hs_qr'); } catch (e) {}
      if (PC.lan && qr) setTimeout(() => { const b = document.getElementById('pcQrBtn'); if (b) b.click(); }, 1200);
    });
  }
  window.Tasmota = {
    get(url, id) { api('/api/get', { url }, id); },
    post(url, body, id) { api('/api/post', { url, body }, id); },
    setAuth(json) { try { fetch('/api/auth', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: json }); } catch (e) {} },
    scan(id) { this.scanRange('', id); },
    scanRange(range, id) { api('/api/scan', { range, hints }, id); },
    scanHints(csv) { hints = csv || ''; },
    wifiInfo() {
      if (!wifi || Date.now() - wifiT > 4000) wifiGo();
      return wifi || '{}';
    },
    appInfo() { return JSON.stringify({ version: PC.version, code: 0, date: PC.date }); },
    location(id) {
      if (!navigator.geolocation) return reply(id, false, 'off');
      navigator.geolocation.getCurrentPosition(p => reply(id, true, JSON.stringify({ lat: p.coords.latitude, lon: p.coords.longitude, acc: Math.round(p.coords.accuracy) })),
        e => reply(id, false, e && e.code === 1 ? 'noperm' : 'off'), { timeout: 20000, maximumAge: 1800000 });
    },
    openUrl(url) { window.open(url, '_blank', 'noopener'); },
    openWifi() {}, fixName() {},
    pendingLink() {
      const h = (location.hash || '').slice(1).toLowerCase();
      if (!['thermostat', 'tiles', 'scenes', 'rules', 'history'].includes(h)) return '';
      try { history.replaceState(null, '', location.pathname); } catch (e) {}
      return h;
    },
    keepScreenOn(on) {
      try { if (on && navigator.wakeLock) navigator.wakeLock.request('screen').then(l => lock = l).catch(() => {}); else if (lock) { lock.release(); lock = null; } } catch (e) {}
    },
    fullscreen(on) { try { if (on) document.documentElement.requestFullscreen().catch(() => {}); else if (document.fullscreenElement) document.exitFullscreen(); } catch (e) {} },
    tailscaleInfo() {
      if (!ts || Date.now() - tsT > 2500) tsGo();
      return ts || '{}';
    },
    tailscale(on) { tsT = 0; fetch('/api/tsset', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify({ on: !!on }) }).then(() => tsT = 0).catch(() => {}); },
    openTailscale() { window.open('https://login.tailscale.com/admin/machines', '_blank', 'noopener'); },
    isHomeApp() { return false; }
  };
  // PC 1.17 / app 28.65: the house log this server keeps (☰ › House log), and the list of devices it reads (sent by the app)
  if (PC.hist) Object.assign(window.Tasmota, {
    hist(path, id) {
      if (!/^\/api\/hist/.test(String(path))) return reply(id, false, 'bad path');
      fetch(String(path), { headers: { 'X-PC-Token': T } }).then(r => r.text().then(t => reply(id, r.ok, t))).catch(e => reply(id, false, 'house server not reachable: ' + e));
    },
    histCfg(json) { fetch('/api/histcfg', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: String(json) }).catch(() => {}); }
  });
  // PC 1.38 / app 29.57: rules (When / Then) that this house server runs: what they did, and the values of now
  if (PC.rules) window.Tasmota.rules = (read, id) => api('/api/rules', { read: !!read }, id);
  // ☰ › Network scan: only where the server can do it (the PC version, since 1.12; not the phone's house server yet)
  if (PC.netscan) window.Tasmota.netScan = (range, id) => api('/api/netscan', { range }, id);
  // IKEA DIRIGERA hub (PC 1.13): https :8443, the hub's certificate pinned at pairing, the token stays in the Python program
  if (PC.ikea) Object.assign(window.Tasmota, {
    ikea(ip, method, path, body, id) { api('/api/ikea', { ip, method, path, body }, id); },
    ikeaPairStart(ip, id) { api('/api/ikeapairstart', { ip }, id); },
    ikeaPairFinish(ip, id) { api('/api/ikeapairfinish', { ip }, id); },
    ikeaFind(prefix, id) { api('/api/ikeafind', { prefix }, id); },
    ikeaWhere(ip, id) { api('/api/ikeawhere', { ip }, id); },   // 1.47: the hub's address now (the pairing follows its certificate)
    ikeaForget(ip) { fetch('/api/ikeaforget', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify({ ip }) }).catch(() => {}); },
    ikeaPaired(ip) {
      try { const x = new XMLHttpRequest(); x.open('POST', '/api/ikeapaired', false); x.setRequestHeader('Content-Type', 'application/json'); x.setRequestHeader('X-PC-Token', T);
        x.send(JSON.stringify({ ip })); return x.status === 200 && JSON.parse(x.responseText).body === 'yes'; } catch (e) { return false; }
    }
  });
  // PC 1.29 / app 28.87: WiZ lamps (UDP 38899). The signing key stays in the Python program (~/.scan-control/wiz.json), never in the page
  if (PC.wiz) {
    let wk = false;   // is a key saved? asked once at start (the page itself never sees the key)
    fetch('/api/wizhas', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: '{}' }).then(r => r.json()).then(j => wk = j.body === 'yes').catch(() => {});
    Object.assign(window.Tasmota, {
      wiz(ip, json, id) { api('/api/wiz', { ip, json }, id); },
      wizFind(id) { api('/api/wizfind', {}, id); },
      wizKeySet() { return wk; },
      wizKey(text) {   // a tap on Save key: one short synchronous call is fine here
        try { const x = new XMLHttpRequest(); x.open('POST', '/api/wizkey', false); x.setRequestHeader('Content-Type', 'application/json'); x.setRequestHeader('X-PC-Token', T);
          x.send(JSON.stringify({ text: String(text || '') })); const r = JSON.parse(x.responseText).body; if (r === 'ok') wk = true; if (r === 'removed') wk = false; return r; } catch (e) { return 'bad'; }
      },
      // PC 1.30: WiZ schedules + auto-off run in this program (wiz_loop), the app sends them here
      wizCfg(json) { fetch('/api/wizcfg', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: String(json) }).catch(() => {}); },
      wizAuto(m, ip, end) { fetch('/api/wizauto', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify({ m, ip, end: +end || 0 }) }).catch(() => {}); },
      wizKeyUrl(url, id) { fetch('/api/wizkeyurl', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify({ url }) })
        .then(r => r.json()).then(j => { try { if (JSON.parse(j.body).r === 'ok') wk = true; } catch (e) {} reply(id, !!j.ok, j.body); }).catch(e => reply(id, false, 'PC program not reachable: ' + e)); }
    });
  }
  // app 29.45: TP-Link Tapo / Kasa through this server. The TP-Link account stays in the server program, never in the page
  if (PC.tapo) {
    let tk = false;   // is an account saved? (the page never sees it)
    fetch('/api/tapoacctset', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: '{}' }).then(r => r.json()).then(j => { tk = j.body === 'yes'; if (tk && window.tapoRender) window.tapoRender(); }).catch(() => {});
    Object.assign(window.Tasmota, {
      tapo(ip, proto, json, id) { api('/api/tapo', { ip, proto, json }, id); },
      tapoFind(prefix, id) { api('/api/tapofind', { prefix }, id); },
      tapoProbe(ip, id) { api('/api/tapoprobe', { ip }, id); },
      tapoAcctSet() { return tk; },
      tapoAcct(email, pw) {   // a tap on Save account: one short synchronous call is fine here
        try { const x = new XMLHttpRequest(); x.open('POST', '/api/tapoacct', false); x.setRequestHeader('Content-Type', 'application/json'); x.setRequestHeader('X-PC-Token', T);
          x.send(JSON.stringify({ email: String(email || ''), pw: String(pw || '') })); const b = JSON.parse(x.responseText).body; if (b === 'ok') tk = true; if (b === 'removed') tk = false; return b; } catch (e) { return 'bad'; }
      }
    });
  }
  // PC 1.35 / app 29.36: LSC Smart Connect / Tuya plugs and lamps, local (tcp 6668). The login and the device keys stay in the program, never in the page
  if (PC.lsc) {
    let tr = false;   // logged in to Tuya? (only needed to add a device)
    const ask = p => fetch(p, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: '{}' }).then(r => r.json());
    const has = () => ask('/api/tuyahas').then(j => { const o = tr; tr = !!(j.ok && JSON.parse(j.body).ok); if (o !== tr && window.lscRender) window.lscRender(); }).catch(() => {});
    has(); document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') has(); });
    const go = (p, id, ok) => ask(p).then(j => { if (ok) ok(j); reply(id, !!j.ok, j.body); }).catch(e => reply(id, false, 'house server not reachable: ' + e));
    Object.assign(window.Tasmota, {
      lsc(dev, ip, ver, set, fresh, want, id) { api('/api/lsc', { dev, ip, ver, set, fresh, want }, id); },
      lscAdd(dev, prefix, id) { api('/api/lscadd', { dev, prefix }, id); },
      lscFind(dev, prefix, id) { api('/api/lscfind', { dev, prefix }, id); },
      lscForget(dev) { fetch('/api/lscforget', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify({ dev }) }).catch(() => {}); },
      lscCfg(json) { fetch('/api/lsccfg', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: String(json) }).catch(() => {}); },
      tuyaReady() { return tr; },
      tuyaStart(code, id) { api('/api/tuyastart', { code }, id); },
      tuyaCheck(id) { go('/api/tuyacheck', id, j => { if (j.ok && JSON.parse(j.body).ok) tr = true; }); },
      tuyaCams(id) { go('/api/tuyacams', id, j => { if (/Log in to Tuya first/.test(j.body)) tr = false; }); },
      tuyaOut(id) { go('/api/tuyaout', id, j => { if (j.ok) tr = false; else if (window.showToast) window.showToast(j.body, 8000); }); }
    });
  }
  // PC 1.15: the hub's event stream. Listen to the hub, and BILRESA "Button actions via this app" (only on this PC's own page)
  if (PC.ikeaev) {
    window.Tasmota.ikeaListen = (ip, sec, id) => api('/api/ikealisten', { ip, sec }, id);
    if (/^(127\.0\.0\.1|localhost)$/.test(location.hostname)) {
      let evOn = false, evGen = 0;
      const post = (p, b) => fetch(p, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PC-Token': T }, body: JSON.stringify(b) });
      window.Tasmota.ikeaStream = (ip, on) => {
        evOn = !!(on && ip); post('/api/ikeastream', { ip, on: evOn }).catch(() => {});
        if (!evOn) { evGen++; return; }
        const g = ++evGen;
        (async () => {
          let since = -1;
          while (evOn && g === evGen) {
            try {
              const j = await (await post('/api/ikeaev', { since })).json();
              if (g !== evGen) break;
              if (since >= 0) for (const b of j.ev || []) { try { window.__ikeaEv && window.__ikeaEv(b); } catch (e) {} }
              since = j.seq; post('/api/ikeastream', { ip, on: true }).catch(() => {});
            } catch (e) { await new Promise(r => setTimeout(r, 5000)); }
          }
        })();
      };
    }
  }
})();
"""


# ---------- talking to the switches ----------
def allowed(url):
    """http only to addresses in the home network (and Tailscale); https anywhere (Google Sheets, GitHub, icons)."""
    m = re.match(r'^(https?)://(\[[^\]]+\]|[^/:?#]+)', url or '', re.I)
    if not m: return False
    if m.group(1).lower() == 'https': return True
    host = m.group(2).strip('[]')
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host.endswith('.local') or '.' not in host          # mDNS or a plain hostname on the LAN
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip in ipaddress.ip_network('100.64.0.0/10')


AUTH = {}   # host -> device password ('*' = default), from the app (Tasmota.setAuth)
AUTHF = os.path.join(CACHE, 'auth.json')   # kept (only readable by you), so a restart needs no page reload


def auth_load():
    try:
        with open(AUTHF, encoding='utf-8') as f: AUTH.update({str(k): str(v) for k, v in json.load(f).items() if v})
    except Exception: pass


def auth_save():
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(AUTHF, 'w', encoding='utf-8') as f: json.dump(AUTH, f)
        if os.name != 'nt': os.chmod(AUTHF, 0o600)
    except Exception: pass



# ---------- IKEA DIRIGERA hub (PC 1.13; same as Ikea.java in the Android app) ----------
# Unofficial local API https://<hub>:8443/v1/…, self-signed certificate: its SHA-256 is remembered at pairing
# (trust on first use) and after that only that certificate is trusted. Token + fingerprint in ~/.scan-control/ikea.json (0600).
IKEAF = os.path.join(CACHE, 'ikea.json')
IKEA = {}            # ip -> {'tok': token, 'pin': sha256 of the hub's certificate}
_IKEA_PEND = {}      # ip -> (code, verifier) while waiting for the button under the hub
_IKEA_ALPHA = '_-~.ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'


def ikea_load():
    try:
        with open(IKEAF, encoding='utf-8') as f: IKEA.update(json.load(f))
    except Exception: pass


def ikea_save():
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(IKEAF, 'w', encoding='utf-8') as f: json.dump(IKEA, f)
        if os.name != 'nt': os.chmod(IKEAF, 0o600)
    except Exception: pass


def ikea_ip_ok(ip):
    try:
        a = ipaddress.ip_address(ip)
        return a.version == 4 and (a.is_private or a.is_loopback)
    except Exception: return False


def ikea_raw(ip, method, path, body=None, tok=None, form=False, pin=None):
    """One request. pin=None: first contact (accept the certificate, return its fingerprint). Returns (status, text, fingerprint)."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    c = httpclient.HTTPSConnection(ip, 8443, context=ctx, timeout=9)
    try:
        c.connect()
        fp = hashlib.sha256(c.sock.getpeercert(True)).hexdigest()
        if pin is not None and fp != pin: raise RuntimeError('this is not the hub you paired with (certificate changed)')
        h = {'Accept': 'application/json', 'User-Agent': UA}
        if tok: h['Authorization'] = 'Bearer ' + tok
        data = None
        if body is not None:
            data = body.encode('utf-8'); h['Content-Type'] = 'application/x-www-form-urlencoded' if form else 'application/json'
        c.request(method, path, body=data, headers=h)
        r = c.getresponse()
        return r.status, r.read().decode('utf-8', 'replace'), fp
    finally:
        c.close()


def ikea_pair_start(ip):
    if not ikea_ip_ok(ip): return {'ok': False, 'body': 'not a home network address'}
    try:
        ver = ''.join(_IKEA_ALPHA[b % len(_IKEA_ALPHA)] for b in os.urandom(128))
        ch = base64.urlsafe_b64encode(hashlib.sha256(ver.encode('ascii')).digest()).rstrip(b'=').decode('ascii')
        st, txt, fp = ikea_raw(ip, 'GET', '/v1/oauth/authorize?audience=homesmart.local&response_type=code&code_challenge=%s&code_challenge_method=S256' % ch)
        if st >= 300: return {'ok': False, 'body': 'HTTP %d %s' % (st, txt[:200])}
        _IKEA_PEND[ip] = (json.loads(txt)['code'], ver)
        IKEA[ip] = {'pin': fp, 'tok': ''}; ikea_save()    # this also ends an old "moved to" of this address
        return {'ok': True, 'body': '{"ok":true}'}
    except Exception as e:
        return {'ok': False, 'body': str(e)}


def ikea_pair_finish(ip):
    p = _IKEA_PEND.get(ip)
    if not p or ip not in IKEA: return {'ok': False, 'body': 'start pairing first'}
    try:
        form = urllib.parse.urlencode({'code': p[0], 'name': 'Scan & Control PC ' + socket.gethostname()[:20], 'grant_type': 'authorization_code', 'code_verifier': p[1]})
        st, txt, _ = ikea_raw(ip, 'POST', '/v1/oauth/token', form, form=True, pin=IKEA[ip]['pin'])
        tok = json.loads(txt).get('access_token', '') if st < 300 else ''
        if tok:
            ikea_settle(ip, IKEA[ip]['pin'], tok); _IKEA_PEND.pop(ip, None)
        return {'ok': True, 'body': json.dumps({'paired': bool(tok)})}
    except Exception as e:
        return {'ok': False, 'body': str(e)}


# 1.47: the pairing follows the hub. Every hub has its own certificate, and nobody else can use it: the same certificate at another
# address = the same hub (after a new router, or a new address from the router). The token only goes to that certificate. Same as Ikea.java.
_ikea_lock, _ikea_claim = threading.Lock(), threading.Lock()
_ikea_hunt = {}      # address -> [misses, time of the next search, waiting time]


def ikea_at(ip):
    """where the hub of this (older) address is now"""
    n = (IKEA.get(ip) or {}).get('now')
    return n if n and (IKEA.get(n) or {}).get('tok') else ip


def ikea_settle(ip, pin, tok):
    """this hub lives at ip: every older address of the same hub points there"""
    with _ikea_lock:
        for k, h in list(IKEA.items()):
            if k != ip and h.get('pin') == pin: IKEA[k] = {'pin': pin, 'tok': tok, 'now': ip}
        IKEA[ip] = {'pin': pin, 'tok': tok}
        ikea_save()


def ikea_forget(ip):
    pin = (IKEA.get(ip) or {}).get('pin')
    with _ikea_lock:
        for k in [k for k, h in IKEA.items() if k == ip or (pin and h.get('pin') == pin)]: IKEA.pop(k, None); _IKEA_PEND.pop(k, None)
        ikea_save()


def ikea_cert(ip):
    """the certificate at port 8443, or b''"""
    try:
        with socket.create_connection((ip, 8443), timeout=0.9): pass
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
        with socket.create_connection((ip, 8443), timeout=2.5) as raw, ctx.wrap_socket(raw) as t: return t.getpeercert(True) or b''
    except Exception: return b''


def ikea_door(ip):
    """what is behind port 8443: '' nothing, 'tls' something with https, 'hub' an IKEA hub by its certificate, 'mine' the hub we are paired with.
    Only looks at the certificate: sends no question and no token."""
    der = ikea_cert(ip)
    if not der: return ''
    pin = hashlib.sha256(der).hexdigest()
    h = next((h for h in list(IKEA.values()) if h.get('pin') == pin and h.get('tok')), None)
    if h:
        if (IKEA.get(ip) or {}) != {'pin': pin, 'tok': h['tok']}:
            with _ikea_claim:    # one hub at two addresses (cable and Wi-Fi): stay at the one we use, as long as it answers
                cur = h.get('now') or next((k for k, v in list(IKEA.items()) if v is h), ip)
                if cur == ip or hashlib.sha256(ikea_cert(cur)).hexdigest() != pin: ikea_settle(ip, pin, h['tok'])
                else: IKEA[ip] = {'pin': pin, 'tok': h['tok'], 'now': cur}; ikea_save()
        return 'mine'
    return 'hub' if re.search(rb'gw2-|dirigera|homesmart|ikea', der, re.I) else 'tls'


def ikea_search(ip):
    """look for the hub of this address in its network and in this computer's own networks"""
    nets = [ip.rsplit('.', 1)[0] + '.']
    for a in list(my_nets()) + [local_ip()]:
        p = a.rsplit('.', 1)[0] + '.'
        if p not in nets and ikea_ip_ok(p + '1') and not p.startswith('127.'): nets.append(p)
    for p in nets[:4]:
        with cf.ThreadPoolExecutor(64) as ex: list(ex.map(ikea_door, [p + str(i) for i in range(1, 255)]))
        if ikea_at(ip) != ip: return print('IKEA hub: new address ' + ikea_at(ip))


def ikea_miss(ip):
    """no answer, or another device answers there: search after the second miss, then after 5, 10, 20 … 60 minutes"""
    m = _ikea_hunt.setdefault(ip, [0, 0, 300]); m[0] += 1
    if m[0] < 2 or time.time() < m[1]: return
    m[1] = time.time() + m[2]; m[2] = min(3600, m[2] * 2)
    threading.Thread(target=ikea_search, args=(ip,), daemon=True).start()


def ikea_where(ip):
    """the address of this hub now, and if we are paired with it; an address we do not know yet: look whose certificate is there"""
    if not ikea_ip_ok(ip): return {'ok': False, 'body': 'not a home network address'}
    if not (IKEA.get(ip) or {}).get('tok') and ip not in _IKEA_PEND: ikea_door(ip)
    n = ikea_at(ip)
    return {'ok': True, 'body': json.dumps({'ip': n, 'paired': bool((IKEA.get(n) or {}).get('tok'))})}


def ikea_request(ip, method, path, body):
    m = str(method or 'GET').upper()
    if not ikea_ip_ok(ip): return {'ok': False, 'body': 'not a home network address'}
    if not path.startswith('/v1/') or any(c in path for c in '\r\n '): return {'ok': False, 'body': 'bad path'}
    if m not in ('GET', 'PATCH', 'POST', 'PUT', 'DELETE'): return {'ok': False, 'body': 'bad method'}
    now = ikea_at(ip); h = IKEA.get(now) or {}
    if not h.get('tok') or not h.get('pin'): return {'ok': False, 'body': 'HTTP 401 not paired'}
    try:
        st, txt, _ = ikea_raw(now, m, path, body or None, tok=h['tok'], pin=h['pin'])
        _ikea_hunt.pop(now, None)
        return {'ok': st < 400, 'body': (txt or '{}') if st < 400 else 'HTTP %d %s' % (st, txt[:300])}
    except Exception as e:
        ikea_miss(now)
        return {'ok': False, 'body': str(e)}


def ikea_find(prefix):
    """Addresses in prefix (e.g. '192.168.1.') with port 8443 open and a TLS answer: {hubs:[{ip, cn}]}"""
    if not re.fullmatch(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.', prefix or '') or not ikea_ip_ok(prefix + '1'): return {'ok': False, 'body': 'bad range'}
    def probe(i):
        ip = prefix + str(i); d = ikea_door(ip)
        return {'ip': ip, 'cn': 'IKEA' if d != 'tls' else '', 'mine': d == 'mine'} if d else None
    with cf.ThreadPoolExecutor(64) as ex: hubs = [h for h in ex.map(probe, range(1, 255)) if h]
    return {'ok': True, 'body': json.dumps({'hubs': hubs})}


# ---------- WiZ lamps (PC 1.29; same as Wiz.java in the Android app) ----------
# Each lamp answers JSON over UDP port 38899. New firmware (1.38+) only takes signed set… commands: the WiZ home's
# udp_signing_key (WiZ app › Settings › Integrations › Local Integrations) signs them like pywizlight 0.6.7.
# The key is kept in ~/.scan-control/wiz.json (0600), never sent to the page.
WIZF = os.path.join(CACHE, 'wiz.json')
WIZ = {'k': ''}


def wiz_load():
    try:
        with open(WIZF, encoding='utf-8') as f: k = str(json.load(f).get('k') or '')
        WIZ['k'] = k if re.fullmatch(r'[0-9a-f]{32}', k) else ''
    except Exception: pass


def wiz_has_key(): return bool(WIZ.get('k'))


def wiz_key_set(text):
    t = (text or '').strip()
    if not t: WIZ['k'] = ''
    else:
        m = re.search(r'"udp_signing_key"\s*:\s*"([0-9a-fA-F]{32})"', t)
        k = m.group(1) if m else re.sub(r'\s', '', t)
        if not re.fullmatch(r'[0-9a-fA-F]{32}', k): return 'bad'
        WIZ['k'] = k.lower()
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(WIZF, 'w', encoding='utf-8') as f: json.dump({'k': WIZ['k']}, f)
        if os.name != 'nt': os.chmod(WIZF, 0o600)
    except Exception: pass
    return 'ok' if WIZ['k'] else 'removed'


def wiz_key_url(url):
    """The WiZ app's 15-minute export link: download it (https only, 512 KB max) and keep only udp_signing_key."""
    u = (url or '').strip()
    if not re.fullmatch(r'https://\S+', u): return 'only an https:// link'
    try:
        req = urllib.request.Request(u, headers={'Accept': 'application/json, text/plain, */*', 'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=10, context=ssl.create_default_context()) as r:
            if not r.geturl().startswith('https://'): return 'the link went to a non-https page'
            body = r.read(512 * 1024).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e: return 'the link answered HTTP %d (it only works for 15 minutes)' % e.code
    except Exception as e: return str(e)
    m = re.search(r'udp_signing_key\\?"\s*:\s*\\?"([0-9a-fA-F]{32})', body)
    return wiz_key_set(m.group(1)) if m else 'nokey'


def wiz_sign(o):
    """Message text to send: set… commands signed when a key is saved (params + sigTs, env pro, hmac)."""
    m = str(o.get('method') or '')
    k = WIZ.get('k')
    if not k or not m.startswith('set'): return json.dumps(o, separators=(',', ':'))
    p = dict(o.get('params') or {}); p['sigTs'] = int(time.time())
    ps = json.dumps(p, separators=(',', ':'))
    h = base64.b64encode(hmac.new(bytes.fromhex(k), ps.encode('utf-8'), hashlib.sha256).digest()).decode('ascii')
    return '{"method":%s,"env":"pro","params":%s,"hmac":"%s"}' % (json.dumps(m), ps, h)


def wiz_send(ip, text, port=38899):
    data = text.encode('utf-8')
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(0.7)
        for _ in range(3):   # UDP can drop a packet
            s.sendto(data, (ip, port))
            end = time.time() + 0.7
            while time.time() < end:
                try: b, a = s.recvfrom(2048)
                except socket.timeout: break
                if a[0] == ip: return b.decode('utf-8', 'replace')
    raise RuntimeError('no answer from %s (is "Allow local communication" on in the WiZ app?)' % ip)


def wiz_request(ip, text):
    if not ikea_ip_ok(ip): return {'ok': False, 'body': 'not a home network address'}
    try:
        o = json.loads(text)
        if not isinstance(o, dict): raise ValueError
    except Exception: return {'ok': False, 'body': 'bad message'}
    try: return {'ok': True, 'body': wiz_send(ip, wiz_sign(o))}
    except Exception as e: return {'ok': False, 'body': str(e)}


def wiz_find(ms=2500):
    """Broadcast getPilot + registration; then ask each lamp that answered for its model. {lamps:[{ip, mac, mod, fw, pilot}]}"""
    out = b'{"method":"getPilot","params":{}}'
    reg = b'{"method":"registration","params":{"phoneMac":"AAAAAAAAAAAA","register":false,"phoneIp":"1.2.3.4","id":"1"}}'
    bc = ['255.255.255.255']
    ip = local_ip()
    if ikea_ip_ok(ip) and not ip.startswith('127.'): bc.append(ip[:ip.rfind('.') + 1] + '255')
    got = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1); s.settimeout(0.3)
        end = time.time() + ms / 1000.0; nxt = 0; sent = 0
        while time.time() < end:
            if sent < 3 and time.time() >= nxt:
                for b in bc:
                    for m in (reg, out):
                        try: s.sendto(m, (b, 38899))
                        except Exception: pass
                sent += 1; nxt = time.time() + 0.8
            try: b, a = s.recvfrom(2048)
            except socket.timeout: continue
            except Exception: continue
            if not ikea_ip_ok(a[0]) or a[0] in got: continue
            try:
                r = json.loads(b.decode('utf-8', 'replace'))
                if isinstance(r.get('result'), dict): got[a[0]] = r['result']
            except Exception: pass
    lamps = []
    for lip, res in got.items():
        o = {'ip': lip, 'mac': str(res.get('mac') or '')}
        pl = res
        if 'state' not in pl:
            try: pl = json.loads(wiz_send(lip, '{"method":"getPilot","params":{}}')).get('result') or pl
            except Exception: pass
        if 'state' in pl: o['pilot'] = pl
        try:
            c = json.loads(wiz_send(lip, '{"method":"getSystemConfig","params":{}}')).get('result') or {}
            o['mod'] = str(c.get('moduleName') or ''); o['fw'] = str(c.get('fwVersion') or '')
            if not o['mac']: o['mac'] = str(c.get('mac') or '')
        except Exception: pass
        lamps.append(o)
    return {'ok': True, 'body': json.dumps({'lamps': lamps})}


# ---------- WiZ schedules + auto-off (PC 1.30; same as WizSched.java on a phone house server) ----------
# WiZ keeps the WiZ app's schedules in its cloud (encrypted), so ours can't go into the lamp: this thread switches the lamps
# at the set times while the program runs. Config from the app: {"loc":[lat,lon]|null,"lamps":[{"m","ip","on","t":[{"n","E","M","T","D","A","B"}]}]}
WIZSF = os.path.join(CACHE, 'wiz-sched.json')
WIZS = {'cfg': {}, 'auto': {}, 'lsc': {}}
_WIZ_FIRED = set()
_wizl = threading.Lock()


def wiz_sched_load():
    try:
        with open(WIZSF, encoding='utf-8') as f: d = json.load(f)
        WIZS['cfg'] = d.get('cfg') or {}; WIZS['auto'] = d.get('auto') or {}; WIZS['lsc'] = d.get('lsc') or {}
    except Exception: pass


def wiz_sched_save():
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(WIZSF, 'w', encoding='utf-8') as f: json.dump(WIZS, f)
    except Exception: pass


def wiz_cfg_set(q):
    if not isinstance(q, dict) or not isinstance(q.get('lamps', []), list): return
    with _wizl: WIZS['cfg'] = q; wiz_sched_save()


def wiz_auto_set(m, ip, end):
    m = str(m or '').lower()
    if not re.fullmatch(r'[0-9a-f]{12}', m): return
    with _wizl:
        try: end = int(end or 0)
        except Exception: end = 0
        if end > 0 and ikea_ip_ok(str(ip)): WIZS['auto'][m] = [str(ip), end]
        else: WIZS['auto'].pop(m, None)
        wiz_sched_save()


def sun_minutes(day, lat, lon):
    """Sunrise and sunset as minutes of the local day (same formula as sunRiseSet in the app); None = polar day/night."""
    r = math.pi / 180
    J = datetime.datetime(day.year, day.month, day.day, 12, tzinfo=datetime.timezone.utc).timestamp() / 86400 + 2440587.5
    n = round(J - 2451545 + 0.0008)
    Js = n - lon / 360; M = (357.5291 + 0.98560028 * Js) % 360
    C = 1.9148 * math.sin(M * r) + 0.02 * math.sin(2 * M * r) + 0.0003 * math.sin(3 * M * r)
    lam = (M + C + 180 + 102.9372) % 360
    Jt = 2451545 + Js + 0.0053 * math.sin(M * r) - 0.0069 * math.sin(2 * lam * r)
    dec = math.asin(math.sin(lam * r) * math.sin(23.4397 * r))
    cw = (math.sin(-0.833 * r) - math.sin(lat * r) * math.sin(dec)) / (math.cos(lat * r) * math.cos(dec))
    if cw < -1 or cw > 1: return None
    w = math.acos(cw) / r / 360
    def loc(j):
        t = datetime.datetime.fromtimestamp((j - 2440587.5) * 86400); return t.hour * 60 + t.minute
    return loc(Jt - w), loc(Jt + w)


def wiz_slot_min(t, sun):
    s = str(t.get('T') or '00:00'); sg = -1 if s.startswith('-') else 1; s = s.lstrip('+-')
    try: h, mi = s.split(':'); off = int(h) * 60 + int(mi)
    except Exception: return -1
    mode = int(t.get('M') or 0)
    if mode == 0: return off
    if not sun: return -1
    v = (sun[0] if mode == 1 else sun[1]) + sg * off
    return v if 0 <= v < 1440 else -1


def wiz_send_to(m, ip, msg):
    """send; when the lamp does not answer, look for it again (the router may have given it a new address)"""
    try: return wiz_send(ip, wiz_sign(msg))
    except Exception: pass
    try:
        for x in json.loads(wiz_find()['body']).get('lamps', []):
            if re.sub(r'[^0-9a-f]', '', str(x.get('mac', '')).lower()) == m: return wiz_send(x['ip'], wiz_sign(msg))
    except Exception: pass
    return None


def wiz_cycle(now=None):
    now = now or datetime.datetime.now()
    ms = int(time.time() * 1000)
    with _wizl: auto = dict(WIZS['auto']); cfg = WIZS['cfg'] or {}
    for m, (ip, end) in auto.items():
        if ms >= end:
            wiz_send_to(m, ip, {'method': 'setPilot', 'params': {'state': False}})
            wiz_auto_set(m, '', 0)
    day = now.strftime('%Y-%m-%d'); nm = now.hour * 60 + now.minute; dow = (now.weekday() + 1) % 7   # 0 = Sunday
    loc = cfg.get('loc'); sun = None
    if isinstance(loc, list) and len(loc) == 2:
        try: sun = sun_minutes(now.date(), float(loc[0]), float(loc[1]))
        except Exception: sun = None
    for k in [x for x in _WIZ_FIRED if not x.endswith('|' + day)]: _WIZ_FIRED.discard(k)
    for l in cfg.get('lamps') or []:
        if not isinstance(l, dict) or l.get('on') is False: continue
        m = str(l.get('m') or ''); ip = str(l.get('ip') or '')
        for t in l.get('t') or []:
            if not isinstance(t, dict) or int(t.get('E') or 0) != 1: continue
            d = str(t.get('D') or '')
            if len(d) < 7 or d[dow] != '1': continue
            at = wiz_slot_min(t, sun)
            if at < 0 or not (at <= nm < at + 3): continue   # its minute, or up to 2 min late
            key = '%s|%s|%s' % (m, t.get('n'), day)
            if key in _WIZ_FIRED: continue
            _WIZ_FIRED.add(key)
            act = int(t.get('A') if t.get('A') is not None else 1); b = int(t.get('B') or 0)
            if act == 2:
                try: on = bool(json.loads(wiz_send(ip, '{"method":"getPilot","params":{}}'))['result']['state'])
                except Exception: on = False
                act = 0 if on else 1; b = 0
            p = {'state': False} if act == 0 else ({'state': True, 'dimming': max(10, min(100, b))} if b > 0 else {'state': True})
            wiz_send_to(m, ip, {'method': 'setPilot', 'params': p})
            print('WiZ schedule: %s %s at %s' % (l.get('m'), 'off' if act == 0 else 'on', now.strftime('%H:%M')))


def wiz_loop():
    while True:
        try: wiz_cycle()
        except Exception: pass
        try: lsc_cycle()   # 1.35: LSC / Tuya
        except Exception: pass
        time.sleep(15 - time.time() % 15 + .05)   # 1.35: at :00, :15, :30, :45, so a time runs at the start of its minute


# ---------- LSC Smart Connect / Tuya plugs and lamps (PC 1.35; same as TuyaLan.java + Tuya.java in the Android app) ----------
# LOCAL: straight to the device on tcp port 6668. Only when you add one, Tuya's cloud gives its "local key" (login with a QR code).
# Written after tinytuya (MIT License, Copyright (c) Jason Cox, https://github.com/jasonacox/tinytuya) and Tuya's own
# tuya-device-sharing-sdk (MIT License, Copyright (c) 2023 Tuya); the same way in as Home Assistant's Tuya integration, with
# Home Assistant's public id: Tuya may close that for us. Keys and login stay in ~/.scan-control/tuya.json (0600), never in the page.
# Plain Python has no AES, so here is a small one (FIPS 197, and GCM from NIST SP 800-38D; checked against their test values).
def _aes_tables():
    p = q = 1; sb = [0] * 256
    while True:
        p = p ^ (p << 1) & 255 ^ (0x1B if p & 128 else 0)                       # p * 3
        q ^= q << 1; q ^= q << 2; q ^= q << 4; q &= 255
        if q & 128: q ^= 9                                                      # q / 3
        x = q ^ (q << 1 | q >> 7) & 255 ^ (q << 2 | q >> 6) & 255 ^ (q << 3 | q >> 5) & 255 ^ (q << 4 | q >> 4) & 255
        sb[p] = x ^ 0x63
        if p == 1: break
    sb[0] = 0x63; inv = [0] * 256
    for i, v in enumerate(sb): inv[v] = i
    def m(a, b):
        r = 0
        while b:
            if b & 1: r ^= a
            a = a << 1 ^ (0x11B if a & 128 else 0); b >>= 1
        return r
    e = [m(s, 2) << 24 | s << 16 | s << 8 | m(s, 3) for s in sb]
    d = [m(s, 14) << 24 | m(s, 9) << 16 | m(s, 13) << 8 | m(s, 11) for s in inv]
    ror = lambda t, n: [(x >> n | x << 32 - n) & 0xFFFFFFFF for x in t]
    return sb, inv, [ror(e, 8 * i) for i in range(4)], [ror(d, 8 * i) for i in range(4)]


_SB, _IS, _TE, _TD = _aes_tables()


class Aes:
    """AES-128: ecb / unecb (16-byte blocks) and gcm / ungcm (data + 16-byte tag)"""
    def __init__(self, key):
        if len(key) != 16: raise ValueError('bad key')
        w = list(struct.unpack('>4I', key)); rc = 1
        for i in range(4, 44):
            t = w[i - 1]
            if i % 4 == 0:
                t = (t << 8 | t >> 24) & 0xFFFFFFFF
                t = _SB[t >> 24] << 24 | _SB[t >> 16 & 255] << 16 | _SB[t >> 8 & 255] << 8 | _SB[t & 255]
                t ^= rc << 24; rc = rc << 1 ^ (0x11B if rc & 128 else 0)
            w.append(w[i - 4] ^ t)
        self.w = w; self.d = None

    def block(self, b):
        w = self.w; T0, T1, T2, T3 = _TE; S = _SB
        a, b_, c, d = struct.unpack('>4I', b); a ^= w[0]; b_ ^= w[1]; c ^= w[2]; d ^= w[3]
        for i in range(4, 40, 4):
            a, b_, c, d = (T0[a >> 24] ^ T1[b_ >> 16 & 255] ^ T2[c >> 8 & 255] ^ T3[d & 255] ^ w[i], T0[b_ >> 24] ^ T1[c >> 16 & 255] ^ T2[d >> 8 & 255] ^ T3[a & 255] ^ w[i + 1],
                           T0[c >> 24] ^ T1[d >> 16 & 255] ^ T2[a >> 8 & 255] ^ T3[b_ & 255] ^ w[i + 2], T0[d >> 24] ^ T1[a >> 16 & 255] ^ T2[b_ >> 8 & 255] ^ T3[c & 255] ^ w[i + 3])
        f = lambda p, q, r, s, k: (S[p >> 24] << 24 | S[q >> 16 & 255] << 16 | S[r >> 8 & 255] << 8 | S[s & 255]) ^ k
        return struct.pack('>4I', f(a, b_, c, d, w[40]), f(b_, c, d, a, w[41]), f(c, d, a, b_, w[42]), f(d, a, b_, c, w[43]))

    def unblock(self, b):
        T0, T1, T2, T3 = _TD; S = _IS
        if self.d is None:   # the round keys for the way back
            self.d = [x if i < 4 or i >= 40 else T0[_SB[x >> 24]] ^ T1[_SB[x >> 16 & 255]] ^ T2[_SB[x >> 8 & 255]] ^ T3[_SB[x & 255]] for i, x in enumerate(self.w)]
        w = self.d; a, b_, c, d = struct.unpack('>4I', b); a ^= w[40]; b_ ^= w[41]; c ^= w[42]; d ^= w[43]
        for i in range(36, 0, -4):
            a, b_, c, d = (T0[a >> 24] ^ T1[d >> 16 & 255] ^ T2[c >> 8 & 255] ^ T3[b_ & 255] ^ w[i], T0[b_ >> 24] ^ T1[a >> 16 & 255] ^ T2[d >> 8 & 255] ^ T3[c & 255] ^ w[i + 1],
                           T0[c >> 24] ^ T1[b_ >> 16 & 255] ^ T2[a >> 8 & 255] ^ T3[d & 255] ^ w[i + 2], T0[d >> 24] ^ T1[c >> 16 & 255] ^ T2[b_ >> 8 & 255] ^ T3[a & 255] ^ w[i + 3])
        f = lambda p, q, r, s, k: (S[p >> 24] << 24 | S[q >> 16 & 255] << 16 | S[r >> 8 & 255] << 8 | S[s & 255]) ^ k
        return struct.pack('>4I', f(a, d, c, b_, w[0]), f(b_, a, d, c, w[1]), f(c, b_, a, d, w[2]), f(d, c, b_, a, w[3]))

    def ecb(self, x, pad=True):
        if pad: n = 16 - len(x) % 16; x += bytes([n]) * n
        return b''.join(self.block(x[i:i + 16]) for i in range(0, len(x), 16))

    def unecb(self, x, pad=True):
        if len(x) % 16: raise BadKey()
        x = b''.join(self.unblock(x[i:i + 16]) for i in range(0, len(x), 16))
        if not pad: return x
        n = x[-1] if x else 0
        if not 1 <= n <= 16 or x[-n:] != bytes([n]) * n: raise BadKey()
        return x[:-n]

    def cbc(self, iv, x):                                   # 29.45: AES-128-CBC with PKCS7 padding (TP-Link KLAP)
        n = 16 - len(x) % 16; x += bytes([n]) * n; out = []; p = iv
        for i in range(0, len(x), 16):
            p = self.block(bytes(a ^ b for a, b in zip(x[i:i + 16], p))); out.append(p)
        return b''.join(out)

    def uncbc(self, iv, x):
        if len(x) % 16: raise BadKey()
        out = []; p = iv
        for i in range(0, len(x), 16):
            blk = x[i:i + 16]; out.append(bytes(a ^ b for a, b in zip(self.unblock(blk), p))); p = blk
        d = b''.join(out); n = d[-1] if d else 0
        if not 1 <= n <= 16 or d[-n:] != bytes([n]) * n: raise BadKey()
        return d[:-n]

    def _ctr(self, iv, x):
        n = (len(x) + 15) // 16; s = b''.join(self.block(iv + struct.pack('>I', i + 2)) for i in range(n))[:len(x)]
        return (int.from_bytes(x, 'big') ^ int.from_bytes(s, 'big')).to_bytes(len(x), 'big') if x else b''

    def _tag(self, iv, aad, c):
        h = int.from_bytes(self.block(bytes(16)), 'big'); R = 0xE1 << 120; t = [0] * 16; v = h
        for i in (8, 4, 2, 1): t[i] = v; v = v >> 1 ^ (R if v & 1 else 0)       # 4 bits at a time
        for i in (2, 4, 8):
            for j in range(1, i): t[i + j] = t[i] ^ t[j]
        red = []
        for i in range(16):
            v = i
            for _ in range(4): v = v >> 1 ^ (R if v & 1 else 0)
            red.append(v)
        pad = lambda z: z + bytes(-len(z) % 16)
        y = 0; m = pad(aad) + pad(c) + struct.pack('>QQ', len(aad) * 8, len(c) * 8)
        for i in range(0, len(m), 16):
            y ^= int.from_bytes(m[i:i + 16], 'big'); z = 0
            for _ in range(32): z = z >> 4 ^ red[z & 15] ^ t[y & 15]; y >>= 4
            y = z
        return (y ^ int.from_bytes(self.block(iv + b'\0\0\0\1'), 'big')).to_bytes(16, 'big')

    def gcm(self, iv, x, aad=b''): c = self._ctr(iv, x); return c + self._tag(iv, aad, c)

    def ungcm(self, iv, x, aad=b''):
        if len(x) < 16 or not hmac.compare_digest(self._tag(iv, aad, x[:-16]), x[-16:]): raise BadKey()
        return self._ctr(iv, x[:-16])


class BadKey(Exception):
    def __init__(self): super().__init__('the device does not accept this key (paired again? Then add it again)')


TUYAF = os.path.join(CACHE, 'tuya.json')
TUYA = {'login': {}, 'keys': {}}          # keys: device id -> local key
_TUYAL = threading.RLock()
_tuya_wait = [None, None]                 # User Code, QR token: a code that is not scanned yet
TUYA_LOGIN = os.environ.get('SC_TUYA_LOGIN') or 'https://apigw.iotbing.com'      # the test uses a pretend cloud on this PC
TUYA_CLIENT, TUYA_SCHEMA = 'HA_3y9q4ak7g4ephrvke', 'haauthorize'


def tuya_load():
    try:
        with open(TUYAF, encoding='utf-8') as f: d = json.load(f)
        TUYA['login'] = d.get('login') or {}; TUYA['keys'] = {str(k): str(v) for k, v in (d.get('keys') or {}).items()}
    except Exception: pass


def tuya_save():
    try:   # never readable by others, also not for a moment
        os.makedirs(CACHE, exist_ok=True); tmp = TUYAF + '.tmp'
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f: json.dump(TUYA, f)
        os.replace(tmp, TUYAF)
    except Exception as e: print('Could not save', TUYAF, e)


def _tuya_http(method, url, head=None, body=None):
    rq = urllib.request.Request(url, data=body if body is not None else (b'' if method == 'POST' else None), method=method, headers=dict({'User-Agent': UA}, **(head or {})))
    if body is not None: rq.add_header('Content-Type', 'application/json')
    try:
        with urllib.request.urlopen(rq, timeout=20) as r: t = r.read(4000000)
    except urllib.error.HTTPError as e: t = e.read(200000); code = e.code
    except (urllib.error.URLError, OSError) as e: raise RuntimeError('No connection with Tuya. Is there internet? (%s)' % type(getattr(e, 'reason', e)).__name__)
    else: code = 200
    try: return json.loads(t.decode('utf-8'))
    except Exception: raise RuntimeError('Tuya answers with HTTP %s' % code)


def _tuya_why(r): return str(r.get('msg') or 'unknown error') + (' (%s)' % r['code'] if 'code' in r else '')


def tuya_start(code):
    """User Code from the LSC Smart Connect / Tuya Smart / Smart Life app -> the text for the QR code"""
    u = str(code or '').strip()
    if not re.fullmatch(r'[A-Za-z0-9]{3,40}', u): raise RuntimeError('Fill in the User Code from the app (letters and numbers)')
    r = _tuya_http('POST', TUYA_LOGIN + '/v1.0/m/life/home-assistant/qrcode/tokens?clientid=%s&usercode=%s&schema=%s' % (TUYA_CLIENT, u, TUYA_SCHEMA))
    if not r.get('success'): raise RuntimeError('Tuya refused the User Code: ' + _tuya_why(r))
    with _TUYAL: _tuya_wait[:] = [u, r['result']['qrcode']]
    return 'tuyaSmart--qrLogin?token=' + r['result']['qrcode']


def tuya_check():
    """Scanned already? Then keep the login"""
    u, t = _tuya_wait
    if not t: raise RuntimeError('Get a QR code first')
    r = _tuya_http('GET', TUYA_LOGIN + '/v1.0/m/life/home-assistant/qrcode/tokens/%s?clientid=%s&usercode=%s' % (urllib.parse.quote(t, safe=''), TUYA_CLIENT, u))
    if not r.get('success'): return False
    a = r['result']; end = str(a['endpoint'])
    if not end.startswith('https://') and not end.startswith('http://127.0.0.1:'): raise RuntimeError('Unknown Tuya address')
    with _TUYAL:
        TUYA['login'] = {'end': end, 'term': a.get('terminal_id', ''), 't': int(r.get('t') or 0), 'exp': int(a.get('expire_time') or 0), 'uid': a.get('uid', ''), 'acc': a['access_token'], 'ref': a['refresh_token']}
        tuya_save(); _tuya_wait[:] = [None, None]
    return True


def _tuya_ask(s, method, path, query=None, body=None):
    rid = secrets.token_hex(16); rid = '-'.join((rid[:8], rid[8:12], rid[12:16], rid[16:20], rid[20:]))
    key = hashlib.md5((rid + s['ref']).encode()).hexdigest().encode()
    aes = Aes(hmac.new(rid.encode(), key, hashlib.sha256).hexdigest()[:16].encode())
    def seal(o):
        iv = ''.join(secrets.choice('ABCDEFGHJKMNPQRSTWXYZabcdefhijkmnprstwxyz2345678') for _ in range(12)).encode()
        return (base64.b64encode(iv) + base64.b64encode(aes.gcm(iv, json.dumps(o, separators=(',', ':')).encode()))).decode()
    q = seal(query) if query else ''; d = seal(body) if body else ''; now = str(int(time.time() * 1000)); acc = s.get('acc') or ''
    sign = hmac.new(key, ('X-appKey=' + TUYA_CLIENT + '||X-requestId=' + rid + '||X-time=' + now + ('||X-token=' + acc if acc else '') + q + d).encode(), hashlib.sha256).hexdigest()
    r = _tuya_http(method, s['end'] + path + ('?encdata=' + urllib.parse.quote(q, safe='') if q else ''), {'X-appKey': TUYA_CLIENT, 'X-requestId': rid, 'X-sid': '', 'X-time': now, 'X-token': acc, 'X-sign': sign},
                   json.dumps({'encdata': d}).encode() if d else None)
    if not r.get('success'): raise RuntimeError('Tuya: ' + _tuya_why(r))
    x = r.get('result')
    if isinstance(x, str) and x:
        x = base64.b64decode(x); t = aes.ungcm(x[:12], x[12:]).decode('utf-8').strip()
        x = json.loads(t) if t[:1] in '{[' else t
    return x, int(r.get('t') or now)


def tuya_call(method, path, query=None, body=None):
    with _TUYAL:
        s = TUYA['login']
        if not s: raise RuntimeError('Log in to Tuya first')
        if s['t'] + s['exp'] * 1000 - 60000 < time.time() * 1000 and not path.startswith('/v1.0/m/token/'):   # renew the login
            n, t = _tuya_ask(s, 'GET', '/v1.0/m/token/' + urllib.parse.quote(s['ref'], safe=''))
            s.update(t=t, exp=int(n['expireTime']), uid=n.get('uid', ''), acc=n['accessToken'], ref=n['refreshToken']); tuya_save()
        return _tuya_ask(s, method, path, query, body)[0]


def tuya_logout():
    with _TUYAL:
        try: tuya_call('POST', '/v1.0/m/token/terminal/expire', None, {'accessToken': TUYA['login'].get('acc', ''), 'terminalId': TUYA['login'].get('term', '')})
        except Exception: pass   # no internet: forget it here anyway
        TUYA['login'] = {}; _tuya_wait[:] = [None, None]; tuya_save()


def tuya_all():
    """every device of all homes in the Tuya account, as Tuya knows it (with local_key: only for use here, never to the page)"""
    out = []
    for h in tuya_call('GET', '/v1.0/m/life/users/homes') or []:
        l = tuya_call('GET', '/v1.0/m/life/ha/home/devices', {'homeId': str(h['ownerId'])})
        out += l if isinstance(l, list) else []
    return out


def tuya_devices():
    return [{'sub': bool(d.get('sub')), 'id': d.get('id', ''), 'n': d.get('name', ''), 'on': bool(d.get('online')), 'cam': d.get('category') in ('sp', 'dghsxj'), 'cat': d.get('category', '')} for d in tuya_all()]


def tuya_codes(i):
    """what the numbered values of a device mean: {"19": {"c": "cur_power", "s": 1}} (s = digits behind the point)"""
    o = {}
    for d in tuya_call('GET', '/v1.0/m/life/devices/%s/status' % i)['dpStatusRelationDTOS']:
        try: s = int(json.loads(d.get('valueDesc') or '{}').get('scale') or 0)
        except Exception: s = 0
        o[str(d['dpId'])] = {'c': d.get('statusCode', ''), 's': s}
    return o


# ---------- the local language of the devices. 3.1 plain questions; 3.2/3.3 AES-ECB; 3.4 session key + HMAC; 3.5 session key + AES-GCM (frames 6699)
LSC_PORT = 6668
_L55, _L66 = 0x55AA, 0x6699
_CONTROL, _STATUS, _QUERY, _CONTROL_N, _QUERY_N, _UPDATE = 7, 8, 10, 13, 16, 18
_LSC_UDP = hashlib.md5(b'yGAdlopoPVldABfn').digest()
_LSC_LOCKS, _LSC_LL = {}, threading.Lock()


def _lsc_pack(p, seq, cmd, data, key):
    if p == _L66:
        iv = secrets.token_bytes(12); h = struct.pack('>IHIII', _L66, 0, seq, cmd, len(data) + 28)
        return h + iv + Aes(key).gcm(iv, data, h[4:]) + b'\0\0\x99\x66'
    x = struct.pack('>4I', _L55, seq, cmd, len(data) + (36 if key else 8)) + data
    return x + (hmac.new(key, x, hashlib.sha256).digest() if key else struct.pack('>I', zlib.crc32(x) & 0xffffffff)) + b'\0\0\xaa\x55'


class LscTalk:
    """One short conversation: a device takes only one connection at a time"""
    def __init__(self, ip, i, key, ver):
        self.id, self.ver, self.seq = i, ver, 1
        self.real = self.key = key.encode('latin-1'); self.v34, self.v35 = ver == '3.4', ver == '3.5'
        self.s = socket.create_connection((ip, LSC_PORT), 2.5)
        try:
            self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1); self.s.settimeout(3)
            if self.v34 or self.v35: self.session()
        except Exception: self.close(); raise

    def close(self):
        try: self.s.close()
        except Exception: pass

    def session(self):
        mine = secrets.token_bytes(16); self.send(3, mine); cmd, _, d = self.read()
        if cmd != 4 or len(d) < 48 or not hmac.compare_digest(hmac.new(self.real, mine, hashlib.sha256).digest(), d[16:48]): raise BadKey()
        self.send(5, hmac.new(self.real, d[:16], hashlib.sha256).digest())
        x = bytes(a ^ b for a, b in zip(mine, d[:16])); a = Aes(self.real)
        self.key = a.ecb(x, False) if self.v34 else a.gcm(mine[:12], x)[:16]

    def send(self, cmd, x):
        if isinstance(x, (dict, list)): x = json.dumps(x, separators=(',', ':')).encode()
        h = b'' if cmd in (_QUERY, _QUERY_N, _UPDATE, 3, 5) else self.ver.encode() + bytes(12); s = self.seq; self.seq += 1
        if self.v35: f = _lsc_pack(_L66, s, cmd, h + x, self.key)
        elif self.v34: f = _lsc_pack(_L55, s, cmd, Aes(self.key).ecb(h + x), self.key)
        elif self.ver != '3.1': f = _lsc_pack(_L55, s, cmd, h + Aes(self.key).ecb(x), None)
        elif cmd == _CONTROL:
            e = base64.b64encode(Aes(self.key).ecb(x)); f = _lsc_pack(_L55, s, cmd, b'3.1' + hashlib.md5(b'data=' + e + b'||lpv=3.1||' + self.key).hexdigest()[8:24].encode() + e, None)
        else: f = _lsc_pack(_L55, s, cmd, x, None)
        self.s.sendall(f)

    def exact(self, n):
        b = b''
        while len(b) < n:
            c = self.s.recv(n - len(b))
            if not c: raise ConnectionError('closed')
            b += c
        return b

    def read(self):
        """-> command, result code, data"""
        p = struct.unpack('>I', self.exact(4))[0]
        for i in range(4001):
            if p in (_L55, _L66): break
            p = (p << 8 | self.exact(1)[0]) & 0xffffffff
        else: raise RuntimeError('strange answer')
        h = struct.pack('>I', p) + self.exact(14 if p == _L66 else 12); n = struct.unpack('>I', h[-4:])[0]
        if n > 20000: raise RuntimeError('strange answer')
        b = self.exact(n); code = 0
        if p == _L66:
            self.exact(4)
            if not self.v35 or n < 28: raise BadKey()
            cmd = struct.unpack('>I', h[10:14])[0]; d = Aes(self.key).ungcm(b[:12], b[12:], h[4:])
            if len(d) >= 4 and d[:3] == b'\0\0\0' and cmd != _STATUS: code = d[3]; d = d[4:]
            return cmd, code, d
        if self.v35: raise BadKey()
        m = n - (36 if self.v34 else 8); cmd = struct.unpack('>I', h[8:12])[0]
        if m < 0: raise RuntimeError('short answer')
        if self.v34 and not hmac.compare_digest(hmac.new(self.key, h + b[:m], hashlib.sha256).digest(), b[m:m + 32]): raise BadKey()
        d = b[:m]
        if m >= 4 and d[:3] == b'\0\0\0': code = d[3]; d = d[4:]   # a result code is in front of most answers
        if not d: return cmd, code, d
        if self.v34: d = Aes(self.key).unecb(d, cmd != 4 or len(d) % 48 != 0)
        elif d[:3] == b'3.1' and len(d) > 19: d = Aes(self.key).unecb(base64.b64decode(d[19:]))
        else:
            if d[:3] in (b'3.2', b'3.3') and len(d) > 15: d = d[15:]
            if d and len(d) % 16 == 0: d = Aes(self.key).unecb(d)
        return cmd, code, d

    @staticmethod
    def dps(d):
        t = d.decode('utf-8', 'replace'); i = t.find('{')
        if i < 0 or i > 24: return None
        try: o = json.loads(t[i:t.rindex('}') + 1])
        except Exception: return None
        x = o.get('dps') if isinstance(o.get('dps'), dict) else (o.get('data') or {}).get('dps') if isinstance(o.get('data'), dict) else None
        return x if isinstance(x, dict) else None

    def query(self, fresh, want):
        """All values: {"1": true, "19": 421}. fresh = numbers that must be measured now"""
        got, again, n = {}, False, self.v34 or self.v35; now = str(int(time.time())); end = time.time() + 5
        self.send(_QUERY_N if n else _QUERY, b'{}' if n else {'gwId': self.id, 'devId': self.id, 'uid': self.id, 't': now})
        while time.time() < end:
            try: cmd, code, d = self.read()
            except socket.timeout:
                if got: break
                raise
            x = self.dps(d)
            if x is not None:
                got.update(x)
                if cmd != _STATUS or again: break
                self.s.settimeout(.9); continue
            if not again and b'unvalid' in d:   # some devices want to hear which values ("device22")
                again = True; self.send(_CONTROL_N, {'devId': self.id, 'uid': self.id, 't': now, 'dps': {k: None for k in (want or '1').split(',')}})
            elif cmd in (_QUERY, _QUERY_N):
                if d and b'{' not in d: raise BadKey()
                if code: raise RuntimeError('the device refuses (code %d)' % code)
        if not got: raise RuntimeError('no values from the device')
        if fresh:
            try:
                self.send(_UPDATE, {'dpId': fresh}); self.s.settimeout(.7)
                for _ in range(4):
                    x = self.dps(self.read()[2])
                    if x is not None: got.update(x); break
            except Exception: pass   # not every plug knows this question
        return got

    def set(self, want):
        got, ack = {}, False
        if self.v34 or self.v35: self.send(_CONTROL_N, {'protocol': 5, 't': int(time.time()), 'data': {'dps': want}})
        else: self.send(_CONTROL, {'devId': self.id, 'uid': self.id, 't': str(int(time.time())), 'dps': want})
        self.s.settimeout(2.5)
        try:
            for _ in range(6):
                _c, code, d = self.read()
                if code: raise RuntimeError('the device refuses (code %d)' % code)
                x = self.dps(d)
                if x is not None:
                    got.update(x)
                    if next(iter(want)) in got: break
                elif not ack: ack = True; self.s.settimeout(.9)
        except (socket.timeout, ConnectionError):
            if not ack and not got: raise
        return got


def lsc_talk(ip, i, key, ver='', want_set=None, fresh=None, want=''):
    """set = None / {}: only read. ver '' = find out. -> {"dps": {...}, "v": "3.3"}"""
    if not ikea_ip_ok(ip): raise RuntimeError('not a home network address')
    if len(key or '') != 16: raise RuntimeError('no local key: add the device again')
    vs = [ver] if re.fullmatch(r'3\.[1-5]', ver or '') else ['3.3', '3.4', '3.5', '3.1']; last = None
    with _LSC_LL: lock = _LSC_LOCKS.setdefault(ip, threading.Lock())
    with lock:
        for v in vs:
            t = None
            try:
                t = LscTalk(ip, i, key, v); return {'dps': t.set(want_set) if want_set else t.query(fresh, want), 'v': v}
            except socket.timeout: last = RuntimeError('no answer from the device')
            except (ConnectionRefusedError, socket.gaierror): raise RuntimeError('not reachable at %s (off, or the Tuya app is using it?)' % ip)
            except ConnectionError: last = RuntimeError('the device closed the connection (Tuya app open? Or paired again: then add it again)')
            except OSError: raise RuntimeError('not reachable at %s (off, or the Tuya app is using it?)' % ip)
            except Exception as e: last = e
            finally:
                if t: t.close()
            if len(vs) > 1: time.sleep(.25)
    raise last


def _lsc_heard(x):
    try:
        if len(x) > 28 and x[:4] == b'\0\0\x55\xaa':
            d = x[16:-8]; d = d[4:] if d[:3] == b'\0\0\0' else d
            if d[:1] != b'{': d = Aes(_LSC_UDP).unecb(d)
        elif len(x) > 50 and x[:4] == b'\0\0\x66\x99': d = Aes(_LSC_UDP).ungcm(x[18:30], x[30:-4], x[4:18])
        else: d = x if x[:1] == b'{' else Aes(_LSC_UDP).unecb(x)
        t = d.decode('utf-8', 'replace'); return json.loads(t[t.index('{'):t.rindex('}') + 1])
    except Exception: return None


def lsc_find(sec, only=None):
    """[{id, ip, v}]: the devices call out every few seconds on udp 6666 (plain), 6667 (encrypted) and, when asked, 7000 (3.5)"""
    got, end = {}, time.time() + sec
    def run(port):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                if hasattr(socket, 'SO_REUSEPORT') and sys.platform == 'darwin': s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
                s.bind(('', port)); asked = 0
                while time.time() < end and not (only and only in got):
                    if port == 7000 and time.time() - asked > 2.5:
                        asked = time.time(); me = local_ip(); q = _lsc_pack(_L66, 0, 0x25, json.dumps({'from': 'app', 'ip': me}).encode(), _LSC_UDP)
                        for to in ('255.255.255.255', me.rsplit('.', 1)[0] + '.255'):
                            try: s.sendto(q, (to, 7000))
                            except Exception: pass
                    s.settimeout(max(.01, min(1, end - time.time())))
                    try: x, a = s.recvfrom(2048)
                    except socket.timeout: continue
                    o = _lsc_heard(x)
                    if o and o.get('gwId') and ikea_ip_ok(a[0]): got[str(o['gwId'])] = {'id': str(o['gwId']), 'ip': a[0], 'v': str(o.get('version') or '')}
        except Exception: pass   # this port is in use: the others still listen
    th = [threading.Thread(target=run, args=(p,), daemon=True) for p in (6666, 6667, 7000)]
    for t in th: t.start()
    for t in th: t.join(sec + 1.5)
    return list(got.values())


def lsc_locate(i, key, prefix, sec=9):
    """Where is this device? First listen, then knock on port 6668 of the whole network and try the key. {id, ip, v}"""
    for d in lsc_find(sec, i):
        if d['id'] == i: return d
    if not re.fullmatch(r'\d+\.\d+\.\d+\.', prefix or '') or not ikea_ip_ok(prefix + '1'): raise RuntimeError('not found on this network')   # no prefix = only listen
    def knock(ip):
        try: socket.create_connection((ip, LSC_PORT), .9).close(); return ip
        except Exception: return None
    with cf.ThreadPoolExecutor(48) as ex: hit = [x for x in ex.map(knock, [prefix + str(n) for n in range(1, 255)]) if x]
    time.sleep(.4); end = time.time() + 45
    for ip in hit:
        if time.time() > end: break
        try: return {'id': i, 'ip': ip, 'v': lsc_talk(ip, i, key)['v']}
        except Exception: pass
    raise RuntimeError('not found on this network: is it on, and on the same network as this PC (not the guest Wi-Fi)?')


def lsc_key(i):
    k = TUYA['keys'].get(str(i))
    if not k: raise RuntimeError('no key saved for this device: add it again (☰ › LSC / Tuya)')
    return k


def lsc_add(i, prefix):
    """The key and the meaning of the values from Tuya (once), then find the device at home and try it"""
    if not re.fullmatch(r'[\w-]{6,64}', i): raise RuntimeError('bad id')
    d = next((x for x in tuya_all() if x.get('id') == i), None)
    if not d: raise RuntimeError('this device is not in your Tuya account (any more)')
    key = str(d.get('local_key') or '')
    if len(key) != 16: raise RuntimeError('Tuya gives no local key for this device')
    try: codes = tuya_codes(i)
    except Exception: codes = {}   # then the page guesses from the values
    at = lsc_locate(i, key, prefix); a = lsc_talk(at['ip'], i, key, at.get('v', ''), None, None, ','.join(codes))
    with _TUYAL: TUYA['keys'][i] = key; tuya_save()
    return {'id': i, 'n': d.get('name', ''), 'cat': d.get('category', ''), 'mod': d.get('product_name', ''), 'ip': at['ip'], 'v': a['v'], 'codes': codes, 'dps': a['dps']}


def lsc_api(path, q):
    """The page's questions. Answers never hold a key or an address of Tuya."""
    s = lambda k: str(q.get(k) or '')
    try:
        if path == '/api/tuyahas': b = {'ok': bool(TUYA['login'])}
        elif path == '/api/tuyastart': b = {'qr': tuya_start(s('code'))}
        elif path == '/api/tuyacheck': b = {'ok': tuya_check()}
        elif path == '/api/tuyacams': b = {'devs': tuya_devices()}
        elif path == '/api/tuyaout': tuya_logout(); b = {}
        elif path == '/api/lscadd': b = lsc_add(s('dev'), s('prefix'))
        elif path == '/api/lscfind': b = lsc_locate(s('dev'), lsc_key(s('dev')), s('prefix'))
        elif path == '/api/lscforget':
            with _TUYAL: TUYA['keys'].pop(s('dev'), None); tuya_save()
            b = {}
        elif path == '/api/lsccfg': lsc_cfg_set(q); b = {}
        elif path == '/api/lsc':
            st = json.loads(s('set') or 'null'); fr = json.loads(s('fresh') or 'null')
            b = lsc_talk(s('ip'), s('dev'), lsc_key(s('dev')), s('ver'), st if isinstance(st, dict) else None, fr if isinstance(fr, list) else None, s('want'))
        else: return None
        return {'ok': True, 'body': json.dumps(b)}
    except Exception as e: return {'ok': False, 'body': re.sub(r'(?i)[a-z]+://\S+', '(address)', str(e) or type(e).__name__)}


def lsc_cfg_set(q):
    """the times that this program switches: only what the device can't keep itself, or what the user wants here"""
    if isinstance(q, dict) and isinstance(q.get('devs', []), list):
        with _wizl: WIZS['lsc'] = q; wiz_sched_save()


def _lsc_switch(d, t, key):
    m, ip, v = str(d.get('m')), str(d.get('ip')), str(d.get('v') or '')
    for n in range(2):
        try:
            k = lsc_key(m); st = t.get('S')
            if not isinstance(st, dict) or not st: return
            if int(t.get('A') or 0) == 2: x = str(t.get('X')); on = lsc_talk(ip, m, k, v, None, None, x)['dps'].get(x) is True; st = {y: not on for y in st}
            lsc_talk(ip, m, k, v, st); print('LSC / Tuya schedule: %s at %s' % (ip, time.strftime('%H:%M'))); return
        except Exception:
            if n == 0:
                try: f = lsc_locate(m, lsc_key(m), ''); ip = f['ip']; v = f.get('v') or v   # a new address?
                except Exception: pass
    _WIZ_FIRED.discard(key)   # no answer: again in the next round, up to 2 minutes


def lsc_cycle(now=None):
    now = now or datetime.datetime.now(); cfg = WIZS.get('lsc') or {}; day = now.strftime('%Y-%m-%d'); nm = now.hour * 60 + now.minute; dow = (now.weekday() + 1) % 7
    loc = cfg.get('loc'); sun = None
    if isinstance(loc, list) and len(loc) == 2:
        try: sun = sun_minutes(now.date(), float(loc[0]), float(loc[1]))
        except Exception: sun = None
    for d in cfg.get('devs') or []:
        for t in (d.get('t') or []) if isinstance(d, dict) else []:
            w = str(t.get('D') or '')
            if len(w) < 7 or w[dow] != '1': continue
            at = wiz_slot_min(t, sun); key = 'lsc|%s|%s|%s' % (d.get('m'), t.get('n'), day)
            if at < 0 or not at <= nm < at + 3 or key in _WIZ_FIRED: continue
            _WIZ_FIRED.add(key); threading.Thread(target=_lsc_switch, args=(d, t, key), daemon=True).start()


# ---------- IKEA hub event stream (PC 1.15; same as Ikea.ws / ikeaStreamSet in the Android app) ----------
# The hub sends events over a websocket on wss://<hub>:8443/v1 (same pinned certificate + token).
# Button presses (remotePressEvent) go to the PC's own app page, which runs "Button actions via this app".
def ikea_ws(ip, on_text, stop, idle=50):
    """Open the websocket and call on_text(str) for every text message until stop() is true. Raises on errors."""
    ip = ikea_at(ip); h = IKEA.get(ip) or {}
    if not ikea_ip_ok(ip): raise RuntimeError('not a home network address')
    if not h.get('tok') or not h.get('pin'): raise RuntimeError('not paired')
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    s = ctx.wrap_socket(socket.create_connection((ip, 8443), timeout=10))
    try:
        if hashlib.sha256(s.getpeercert(True)).hexdigest() != h['pin']: raise RuntimeError('this is not the hub you paired with (certificate changed)')
        key = base64.b64encode(secrets.token_bytes(16)).decode()
        s.sendall(('GET /v1 HTTP/1.1\r\nHost: %s:8443\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\n'
                   'Sec-WebSocket-Version: 13\r\nAuthorization: Bearer %s\r\nUser-Agent: %s\r\n\r\n' % (ip, key, h['tok'], UA)).encode())
        buf = b''
        while b'\r\n\r\n' not in buf:
            d = s.recv(4096)
            if not d or len(buf) > 16384: raise RuntimeError('no websocket answer')
            buf += d
        head, buf = buf.split(b'\r\n\r\n', 1)
        if b' 101 ' not in head.split(b'\r\n', 1)[0]: raise RuntimeError('hub said: ' + head.split(b'\r\n', 1)[0].decode('latin-1')[:80])

        def send(op, data=b''):   # client frames must be masked
            m = secrets.token_bytes(4); n = len(data)
            hd = bytes([0x80 | op]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack('>H', n))
            s.sendall(hd + m + bytes(b ^ m[i % 4] for i, b in enumerate(data)))

        s.settimeout(1.0); quiet = time.time(); parts = b''
        while not stop():
            # take every complete frame out of the buffer
            while len(buf) >= 2:
                op, n, p = buf[0] & 0x0f, buf[1] & 0x7f, 2
                if n == 126:
                    if len(buf) < 4: break
                    n, p = struct.unpack('>H', buf[2:4])[0], 4
                elif n == 127:
                    if len(buf) < 10: break
                    n, p = struct.unpack('>Q', buf[2:10])[0], 10
                if buf[1] & 0x80: p += 4   # the server never masks, but skip a mask if it does
                if n > 1 << 20: raise RuntimeError('frame too big')
                if len(buf) < p + n: break
                data, fin, buf = buf[p:p + n], buf[0] & 0x80, buf[p + n:]
                if op == 9: send(10, data)
                elif op == 8: raise RuntimeError('hub closed the connection')
                elif op in (0, 1):
                    parts += data
                    if fin:
                        t = parts.decode('utf-8', 'replace'); parts = b''
                        try: on_text(t)
                        except Exception: pass
            try:
                d = s.recv(65536)
                if not d: raise RuntimeError('connection closed')
                buf += d; quiet = time.time()
            except socket.timeout:
                if time.time() - quiet > idle: send(9, b'sc'); quiet = time.time()
    finally:
        try: s.close()
        except Exception: pass


_EV = {'seq': 0, 'list': []}            # remotePressEvent texts (base64) for the app page: [(seq, b64)]
_EVC = threading.Condition()
_STREAM = {'ip': '', 'gen': 0, 'poll': 0.0}


def _press(t):
    if '"remotePressEvent"' not in t and not ('"deviceStateChanged"' in t and '"light"' in t and ('"lightLevel"' in t or '"isOn"' in t)): return   # 1.45: lamps too, the others follow them
    with _EVC:
        _EV['seq'] += 1
        _EV['list'] = (_EV['list'] + [(_EV['seq'], base64.b64encode(t.encode('utf-8')).decode())])[-50:]
        _EVC.notify_all()


def ikea_stream_set(ip, on):
    """on: keep a websocket to this hub (reconnect 2 s → 60 s) while the app page keeps asking for events; off: stop."""
    with _EVC:
        if on and ikea_ip_ok(ip) and _STREAM['ip'] == ip and _STREAM.get('run'): _STREAM['poll'] = time.time(); return {'ok': True, 'body': ''}
        _STREAM['gen'] += 1; _STREAM['ip'] = ip if on else ''; _STREAM['run'] = False
        if not on or not ikea_ip_ok(ip): return {'ok': True, 'body': ''}
        gen = _STREAM['gen']; _STREAM['poll'] = time.time(); _STREAM['run'] = True

    def alive(): return _STREAM['gen'] == gen and time.time() - _STREAM['poll'] < 90   # page closed: stop after 90 s

    def run():
        wait = 2
        while alive():
            t0 = time.time()
            try: ikea_ws(ip, _press, lambda: not alive())
            except Exception: pass
            if not alive(): break
            if time.time() - t0 > 60: wait = 2
            for _ in range(wait * 2):
                if not alive(): break
                time.sleep(0.5)
            wait = min(wait * 2, 60)
        with _EVC:
            if _STREAM['gen'] == gen: _STREAM['run'] = False
    threading.Thread(target=run, daemon=True).start()
    return {'ok': True, 'body': ''}


def ikea_events(since, wait=25):
    """Long poll: the press events after `since` (since < 0: none, only the current number)."""
    _STREAM['poll'] = time.time()
    end = time.time() + wait
    with _EVC:
        if since < 0: return {'seq': _EV['seq'], 'ev': []}
        while _EV['seq'] <= since and time.time() < end:
            _EVC.wait(min(5, max(0.1, end - time.time())))
            _STREAM['poll'] = time.time()
        return {'seq': _EV['seq'], 'ev': [b for n, b in _EV['list'] if n > since]}


def ikea_listen(ip, seconds):
    """☰ › IKEA › Listen to the hub: every text the hub sends for `seconds` (max 300 texts, 4000 characters each)."""
    out, end = [], time.time() + max(5, min(int(seconds or 60), 120))
    def keep(t):
        if len(out) < 300: out.append(t[:4000])
    try: ikea_ws(ip, keep, lambda: time.time() > end)
    except Exception as e:
        if not out: return {'ok': False, 'body': str(e)}
    return {'ok': True, 'body': json.dumps({'events': out})}


def auth_header(challenge, method, url, pw, user='admin', ncnum=1):
    """The answer to a switch's login question: Digest (Shelly Gen2+, SHA-256 or MD5) or Basic (Shelly Gen1)."""
    ch = (challenge or '').strip()
    if ch[:5].lower() == 'basic':
        return 'Basic ' + base64.b64encode(('%s:%s' % (user, pw)).encode('utf-8')).decode()
    if ch[:6].lower() != 'digest': return None
    p = {k.lower(): (a if a else b) for k, a, b in re.findall(r'(\w+)=(?:"([^"]*)"|([^,\s]*))', ch[6:])}
    realm, nonce = p.get('realm'), p.get('nonce')
    if realm is None or nonce is None: return None
    alg = p.get('algorithm') or 'MD5'
    H = (lambda x: hashlib.sha256(x.encode('utf-8')).hexdigest()) if alg.upper().startswith('SHA-256') else (lambda x: hashlib.md5(x.encode('utf-8')).hexdigest())
    u = urllib.parse.urlsplit(url)
    uri = (u.path or '/') + ('?' + u.query if u.query else '')
    ha1, ha2 = H('%s:%s:%s' % (user, realm, pw)), H('%s:%s' % (method, uri))
    h = 'Digest username="%s", realm="%s", nonce="%s", uri="%s", algorithm=%s' % (user, realm, nonce, uri, alg)
    if 'auth' in (p.get('qop') or '').lower():
        cn, nc = secrets.token_hex(8), '%08x' % max(1, ncnum)
        h += ', qop=auth, nc=%s, cnonce="%s", response="%s"' % (nc, cn, H('%s:%s:%s:%s:auth:%s' % (ha1, nonce, nc, cn, ha2)))
    else:
        h += ', response="%s"' % H('%s:%s:%s' % (ha1, nonce, ha2))
    if p.get('opaque'): h += ', opaque="%s"' % p['opaque']
    return h


CHAL = {}   # host -> [last login question, nc]: the next request sends the password straight away (1 request, not 2)
CHAL_LOCK = threading.Lock()


def _next_auth(host, method, url, pw):
    with CHAL_LOCK:
        c = CHAL.get(host)
        if not c: return None
        c[1] += 1
        return auth_header(c[0], method, url, pw, ncnum=c[1])


def http(url, body=None, connect=4.0, read=6.0, _auth=None, _retry=True):
    """Returns (status, text). Errors are raised, like the Android app reports them.
    A Shelly with a device password asks to log in (401): the password goes along (again)."""
    put, dele = url.startswith('put:'), url.startswith('del:')   # "put:http://..." = HTTP PUT, "del:http://..." = DELETE (Philips Hue)
    if put or dele: url = url[4:]
    data = None if body is None or dele else body.encode('utf-8')   # DELETE sends no body
    method = 'DELETE' if dele else 'GET' if data is None else ('PUT' if put else 'POST')
    host = urllib.parse.urlsplit(url).hostname or ''
    pw = AUTH.get(host) or AUTH.get('*')
    if _auth is None and pw: _auth = _next_auth(host, method, url, pw)
    hdr = {'User-Agent': UA, **({'Content-Type': 'application/json'} if data else {})}
    if _auth: hdr['Authorization'] = _auth
    req = urllib.request.Request(url, data=data, headers=hdr, method=method)
    try:
        with urllib.request.urlopen(req, timeout=max(connect, read)) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        txt = e.read().decode('utf-8', 'replace')
        ch = e.headers.get('WWW-Authenticate')
        if e.code == 401 and pw and ch and _retry:
            with CHAL_LOCK: CHAL[host] = [ch, 1]
            a = auth_header(ch, method, url, pw, ncnum=1)
            if a: return http(('put:' if put else 'del:' if dele else '') + url, body, connect, read, a, _retry=False)
        return e.code, txt


def do_get(url, body=None):
    if not allowed(url[4:] if url.startswith(('put:', 'del:')) else url): return {'ok': False, 'body': 'Blocked: only addresses in your own network (or https)'}
    try:
        web = url.lower().startswith('https://')
        code, txt = http(url, body, *( (10, 30) if web else (4, 15 if body is not None else 6) ))
        return {'ok': code < 400, 'body': txt if code < 400 else 'HTTP %d %s' % (code, txt)}
    except Exception as e:
        return {'ok': False, 'body': exc_text(e)}


def exc_text(e):
    r = getattr(e, 'reason', None)
    if isinstance(r, socket.timeout) or isinstance(e, socket.timeout): return 'java.net.SocketTimeoutException: ' + str(e)
    return '%s: %s' % (type(r or e).__name__, r or e)


# ---------- scanning ----------
def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('10.255.255.255', 1)); ip = s.getsockname()[0]; s.close(); return ip
    except Exception:
        return '127.0.0.1'


def parse_range(r):
    r = (r or '').strip().lower()
    if not r or r == 'auto':
        ip = local_ip(); return ip[:ip.rfind('.') + 1], 1, 254
    m = re.match(r'^(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?:\.(?:x|\*|0/24|(\d{1,3})(?:\s*-\s*(\d{1,3}))?))?(?:/24)?$', r)
    if not m or any(int(m.group(g)) > 255 for g in (1, 2, 3)): return None
    a, b = 1, 254
    if m.group(4):
        a = int(m.group(4)); b = int(m.group(5)) if m.group(5) else a
        if a < 1 or b > 254 or a > b: return None
    return '%s.%s.%s.' % m.group(1, 2, 3), a, b


SLOW = object()


def port_open(ip, t):
    try:
        with socket.create_connection((ip, 80), timeout=t): return True
    except socket.timeout:
        return None                      # no answer in time
    except OSError:
        return False                     # refused / unreachable: nothing there


def probe(ip, connect, read, hints):
    po = port_open(ip, connect)
    if not po: return SLOW if (po is None and ip in hints) else None
    try:
        code, txt = http('http://%s/cm?cmnd=Status' % ip, None, connect, read)
    except Exception as e:
        return SLOW if 'timed out' in str(e).lower() else None
    o = {'ip': ip, 'kind': 'tasmota'}
    if code == 401:
        if 'password' not in txt: return None
        o['protected'] = True; return o
    st = None
    try: st = json.loads(txt).get('Status')
    except Exception: pass
    if not isinstance(st, dict): return shelly_probe(ip, connect, read)
    fn = st.get('FriendlyName') or []
    o.update(name=st.get('DeviceName', ''), topic=st.get('Topic', ''), friendly=fn[0] if fn else '',
             power='' if st.get('Power') is None else str(st.get('Power')))
    return o


def shelly_probe(ip, connect, read):
    try:
        code, txt = http('http://%s/shelly' % ip, None, connect, read)
        if code != 200: return None
        j = json.loads(txt)
        if 'mac' not in j or not ('type' in j or 'gen' in j): return None
        gen = int(j.get('gen', 1) or 1)
        model = (j.get('app') or j.get('model') or 'Shelly') if gen >= 2 else j.get('type', 'Shelly')
        mac = re.sub(r'[^0-9A-Fa-f]', '', str(j.get('mac', ''))).upper()
        o = {'ip': ip, 'kind': 'shelly', 'gen': gen, 'model': model, 'name': j.get('id', model) if gen >= 2 else model,
             'friendly': '' if j.get('name') in (None, 'null') else j.get('name'),
             'protected': bool(j.get('auth') or j.get('auth_en')), 'comp': shelly_comp(ip, gen, model, connect, read)}
        if len(mac) == 12: o['mac'] = ':'.join(mac[i:i + 2] for i in range(0, 12, 2))
        return o
    except Exception:
        return None


def shelly_comp(ip, gen, model, connect, read):
    if gen < 2:
        t = model.upper(); return 'g1light' if t.startswith(('SHBDUO', 'SHVIN')) else 'switch'
    try:
        code, txt = http('http://%s/rpc/Shelly.GetStatus' % ip, None, connect, max(read, 1.5))
        s = json.loads(txt) if code == 200 else {}
        for c in ('switch', 'rgbcct', 'cct', 'rgbw', 'rgb', 'light'):
            if c + ':0' in s: return c
    except Exception:
        pass
    return 'switch'


def do_scan(rng, hints):
    p = parse_range(rng)
    if not p: return {'ok': False, 'body': 'Invalid range: ' + str(rng)}
    prefix, a, b = p
    hints = set(h.strip() for h in (hints or '').split(',') if h.strip())
    found, ips = [], [prefix + str(i) for i in range(a, b + 1)]
    for rnd in (1, 2):
        if not ips: break
        connect, read = (1.5, 3) if rnd == 1 else (3, 5)
        with cf.ThreadPoolExecutor(64 if rnd == 1 else 24) as pool:
            res = list(pool.map(lambda ip: probe(ip, connect, read, hints), ips))
        slow = []
        for ip, r in zip(ips, res):
            if isinstance(r, dict): found.append(r)
            elif r is SLOW: slow.append(ip)
        ips = slow
    label = prefix + '0/24' if (a, b) == (1, 254) else prefix + str(a) if a == b else '%s%d–%d' % (prefix, a, b)
    return {'ok': True, 'body': json.dumps({'subnet': label, 'devices': found})}


# ---------- ☰ › Network scan (since 1.12): every device that answers in a range, like the Android app ----------
# {subnet, ms, devices:[{ip, web, kind: tasmota|shelly|hue|web|other, name, model, title, server, https, mac, protected,
#  dns, mdns, upnp, maker, umodel}]}. Only home network ranges; never sends a password (no AUTH here, a plain GET).
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def home_range(prefix):
    a = prefix.split('.')
    x, y = int(a[0]), int(a[1])
    return x == 10 or (x == 172 and 16 <= y <= 31) or (x == 192 and y == 168)


class _NoHttps(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.lower().startswith('http://'): return None   # a move to https: only note it, don't follow
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_PEEK = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoHttps())


def peek(url):
    """One plain GET: never a password, short timeouts, at most 64 KB. (code, body, Server, Location) or None"""
    try:
        r = _PEEK.open(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=2.5)
        code, hd, body = r.status, r.headers, r.read(65536)
    except urllib.error.HTTPError as e:
        code, hd = e.code, e.headers
        try: body = e.read(65536)
        except Exception: body = b''
    except Exception:
        return None
    return str(code), body.decode('utf-8', 'replace'), (hd.get('Server') or '') if hd else '', (hd.get('Location') or '') if hd else ''


def ping(ip):
    sysname = platform.system()
    cmd = (['ping', '-n', '1', '-w', '1000', ip] if sysname == 'Windows' else
           ['ping', '-c', '1', '-t', '1', ip] if sysname == 'Darwin' else ['ping', '-c', '1', '-W', '1', ip])
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=4, creationflags=NOWIN)
        return r.returncode == 0 and 'ttl=' in r.stdout.lower()     # Windows also says 0 for "unreachable": look for a real reply
    except Exception:
        return False


def what(ip, o):
    """What is it: Tasmota, Shelly, Philips Hue Bridge, or another web page (its title)"""
    b = 'http://' + ip
    r = peek(b + '/cm?cmnd=Status')
    if r and r[0] == '401' and 'password' in r[1]: o.update(kind='tasmota', protected=True); return
    st = None
    if r and r[0] == '200':
        try: st = json.loads(r[1]).get('Status')
        except Exception: pass
    if isinstance(st, dict):
        fn = st.get('FriendlyName') or []
        f = fn[0] if fn else ''
        o.update(kind='tasmota', name=f or st.get('DeviceName', ''))
        if st.get('DeviceName') and st.get('DeviceName') != f: o['model'] = st.get('DeviceName')
        return
    r = peek(b + '/shelly')
    if r and r[0] == '200':
        try:
            j = json.loads(r[1])
            if 'mac' in j and ('type' in j or 'gen' in j):
                gen = int(j.get('gen', 1) or 1)
                model = (j.get('app') or j.get('model') or 'Shelly') if gen >= 2 else j.get('type', 'Shelly')
                nm = j.get('name') or ''
                o.update(kind='shelly', name=model if nm in ('', 'null') else nm, model='%s · Gen%d' % (model, gen))
                mac = re.sub(r'[^0-9A-Fa-f]', '', str(j.get('mac', ''))).upper()
                if len(mac) == 12: o['mac'] = ':'.join(mac[i:i + 2] for i in range(0, 12, 2))
                if j.get('auth') or j.get('auth_en'): o['protected'] = True
                return
        except Exception:
            pass
    r = peek(b + '/api/config')   # Philips Hue Bridge (a Tasmota with Hue emulation was caught above)
    if r and r[0] == '200':
        try:
            j = json.loads(r[1])
            if 'bridgeid' in j:
                o.update(kind='hue', name=j.get('name', 'Hue Bridge'), model=j.get('modelid', ''))
                if j.get('mac'): o['mac'] = str(j['mac']).upper()
                return
        except Exception:
            pass
    r = peek(b + '/')
    o['kind'] = 'web'
    if not r: return
    m = re.search(r'(?is)<title[^>]*>(.*?)</title>', r[1])
    if m:
        t = htmllib.unescape(re.sub(r'\s+', ' ', m.group(1)).strip())
        if t: o['title'] = t[:80]
    if r[2]: o['server'] = r[2][:60]
    if r[3].lower().startswith('https:'): o['https'] = True


def _dns_name(b, pos):
    """A DNS name at pos (with compression): (name, position after it) or (None, pos)"""
    out, p, jumps, end = [], pos, 0, None
    while True:
        if p >= len(b): return None, pos
        l = b[p]
        if l == 0: p += 1; break
        if l & 0xC0 == 0xC0:
            if p + 1 >= len(b) or jumps > 10: return None, pos
            if end is None: end = p + 2
            jumps += 1; p = ((l & 0x3F) << 8) | b[p + 1]; continue
        if l > 63 or p + 1 + l > len(b): return None, pos
        out.append(b[p + 1:p + 1 + l].decode('utf-8', 'replace')); p += 1 + l
    return '.'.join(out), (end if end is not None else p)


def mdns_name(ip):
    """The device's own name over mDNS (e.g. "raspberrypi.local"): a reverse question sent straight to the device, port 5353"""
    try:
        q = struct.pack('>HHHHHH', secrets.randbelow(65535), 0, 1, 0, 0, 0)
        for l in ip.split('.')[::-1] + ['in-addr', 'arpa']: q += bytes([len(l)]) + l.encode('ascii')
        q += b'\0' + struct.pack('>HH', 12, 0x8001)          # PTR, class IN, answer straight back to me
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(0.8); s.sendto(q, (ip, 5353))
            b, addr = s.recvfrom(1500)
        if addr[0] != ip or len(b) < 12: return None
        qd, an = struct.unpack('>HH', b[4:8]); pos = 12
        for _ in range(qd):
            n, pos = _dns_name(b, pos)
            if n is None: return None
            pos += 4
        for _ in range(an):
            n, pos = _dns_name(b, pos)
            if n is None or pos + 10 > len(b): return None
            typ, rdl = struct.unpack('>H', b[pos:pos + 2])[0], struct.unpack('>H', b[pos + 8:pos + 10])[0]; pos += 10
            if typ == 12:
                n, _ = _dns_name(b, pos)
                return n[:80] if n else None
            pos += rdl
    except Exception:
        pass
    return None


_NAMES = cf.ThreadPoolExecutor(16)


def names(ip, o):
    """Names: from the router (reverse DNS) and from the device itself over mDNS"""
    f = _NAMES.submit(lambda: socket.gethostbyaddr(ip)[0])
    try:
        h = f.result(3)
        if h and h != ip: o['dns'] = h
    except Exception:
        pass
    m = mdns_name(ip)
    if m: o['mdns'] = m


def look(ip):
    """Does anything answer here? Port 80 (a web page), else a ping. Then what it is and its names."""
    web = alive = False
    try:
        with socket.create_connection((ip, 80), timeout=1.2): web = alive = True
    except ConnectionRefusedError:
        alive = True                       # there, but no web page
    except OSError:
        pass
    if not alive: alive = ping(ip)
    if not alive: return None
    o = {'ip': ip, 'web': web, 'kind': 'other'}
    try:
        if web: what(ip, o)
        names(ip, o)
    except Exception:
        pass
    return o


# 1.40: a house server says who it is (name, PC or phone, cable or Wi-Fi), so the scan shows a PC with two addresses once.
# The id is new at every start: only good for "these two addresses are the same program", not to follow anybody.
HOUSE_ID = secrets.token_hex(6)
_nets = {'t': 0, 'v': {}}


def nets_linux():
    import fcntl
    o = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        for _, n in socket.if_nameindex():
            try: ip = socket.inet_ntoa(fcntl.ioctl(s.fileno(), 0x8915, struct.pack('256s', n[:15].encode()))[20:24])   # SIOCGIFADDR
            except OSError: continue
            d = '/sys/class/net/' + n
            o[ip] = 'wifi' if os.path.exists(d + '/wireless') or os.path.exists(d + '/phy80211') else 'lan' if os.path.exists(d + '/device') or glob.glob(d + '/brif/*/device') else ''
    return o


def nets_windows():
    import ctypes as C
    class Addr(C.Structure): pass
    Addr._fields_ = [('next', C.POINTER(Addr)), ('ip', C.c_char * 16), ('mask', C.c_char * 16), ('ctx', C.c_uint32)]
    class Ad(C.Structure): pass
    Ad._fields_ = [('next', C.POINTER(Ad)), ('combo', C.c_uint32), ('name', C.c_char * 260), ('desc', C.c_char * 132), ('alen', C.c_uint), ('addr', C.c_ubyte * 8),
                   ('index', C.c_uint32), ('type', C.c_uint), ('dhcp', C.c_uint), ('cur', C.POINTER(Addr)), ('ips', Addr)]   # the rest is not needed
    n = C.c_uint32(0); f = C.windll.iphlpapi.GetAdaptersInfo
    f(None, C.byref(n)); buf = C.create_string_buffer(max(n.value, 1) + 4096); n.value = len(buf)
    if f(buf, C.byref(n)): return {}
    o, a = {}, C.cast(buf, C.POINTER(Ad))
    while a:
        k = {6: 'lan', 71: 'wifi'}.get(a.contents.type, '')
        if re.search(rb'(?i)tailscale|virtual|tap-|vpn', a.contents.desc): k = ''
        q = C.pointer(a.contents.ips)
        while q: o[q.contents.ip.decode('ascii', 'ignore')] = k; q = q.contents.next
        a = a.contents.next
    return o


def nets_mac():
    run = lambda *c: subprocess.run(c, capture_output=True, text=True, timeout=5).stdout
    kind = {}
    for port, dev in re.findall(r'Hardware Port: (.+)\nDevice: (\S+)', run('networksetup', '-listallhardwareports')):
        kind[dev] = 'wifi' if re.search(r'Wi-?Fi|AirPort', port, re.I) else 'lan' if re.search(r'Ethernet|LAN', port) else ''
    o, dev = {}, ''
    for line in run('ifconfig').splitlines():
        m = re.match(r'(\S+?):', line)
        if m: dev = m.group(1)
        m = re.match(r'\s+inet (\d+(?:\.\d+){3})', line)
        if m: o[m.group(1)] = kind.get(dev, '')
    return o


def my_nets():
    """this computer's own addresses -> wifi | lan | '' (not known); looked up at most twice a minute"""
    if time.time() - _nets['t'] > 30:
        try: _nets['v'] = {'Linux': nets_linux, 'Windows': nets_windows, 'Darwin': nets_mac}[platform.system()]()
        except Exception: _nets['v'] = {}
        _nets['v'].pop('0.0.0.0', None); _nets['t'] = time.time()
    return _nets['v']


def house_card(ip):
    """goes along with /manifest.json (no PIN needed): name, PC or phone, and how this address is connected"""
    return {'id': HOUSE_ID, 'kind': 'pc', 'name': socket.gethostname().split('.')[0][:60], 'net': my_nets().get(ip, ''), 'version': VERSION}


def house_info(j):
    """what a house server says about itself, checked: only known words, short names"""
    h, o = j.get('house'), {}
    if not isinstance(h, dict): return o
    g = lambda k, n: h[k].strip()[:n] if isinstance(h.get(k), str) else ''
    if re.match(r'^[0-9a-f]{12}$', g('id', 20)): o['hid'] = g('id', 20)
    if g('kind', 9) in ('pc', 'phone'): o['hkind'] = g('kind', 9)
    if g('net', 9) in ('lan', 'wifi'): o['hnet'] = g('net', 9)
    if g('name', 60): o['hname'] = g('name', 60)
    return o


def doors(ip, cam=8080, house=8800):
    """More doors at every address: Camera Stream (8080), our house server (8800), and since 1.47 the IKEA hub (8443, ikea_door). Same as Ports.java in the app.
    One address at a time, so it also works through Tailscale. An open port is not enough: the answer must be ours."""
    def js(port, path):
        try:
            with socket.create_connection((ip, port), timeout=1.2): pass
            c = httpclient.HTTPConnection(ip, port, timeout=2.5)
            try:
                c.request('GET', path)
                r = c.getresponse()
                j = json.loads(r.read(16384).decode('utf-8')) if r.status == 200 else None
                return j if isinstance(j, dict) else {}
            finally: c.close()
        except Exception:
            return {}
    o, j = {}, js(cam, '/status')
    if j.get('name') == 'Camera Stream':
        o['stream'] = 'http://%s:%d/stream' % (ip, cam)
        o['server'] = 'CameraStream/%s' % j.get('version', '?')
        n = str(j.get('camera') or '').strip()[:60]
        if n: o['cam'] = n
    j = js(house, '/manifest.json')
    if j.get('short_name') == 'Scan & Control':
        o['house'] = 'http://%s:%d/' % (ip, house); o.update(house_info(j))
    k = ikea_door(ip)
    if k: o['ikea'] = k
    return ip, o


def ssdp(prefix, a, b, loc, cam=None):
    """UPnP devices (TV, printer, router, Hue Bridge …) answer an SSDP search with the address of their description"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
            try: s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(local_ip()))
            except OSError: pass
            s.settimeout(0.4)
            q = b'M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 2\r\nST: ssdp:all\r\n\r\n'
            s.sendto(q, ('239.255.255.250', 1900)); time.sleep(0.2); s.sendto(q, ('239.255.255.250', 1900))
            end = time.time() + 3.5
            while time.time() < end:
                try: d, addr = s.recvfrom(2048)
                except socket.timeout: continue
                ip = addr[0]
                if not ip.startswith(prefix) or not a <= int(ip.rsplit('.', 1)[1]) <= b: continue
                txt = d.decode('utf-8', 'replace')
                xm = re.search(r'(?im)^x-stream-location:\s*(http://\S+)', txt)   # Camera Stream (old phone camera)
                if cam is not None and xm and urllib.parse.urlsplit(xm.group(1)).hostname == ip:
                    sm = re.search(r'(?im)^server:\s*([^\r\n]{1,80})', txt)
                    cam[ip] = (xm.group(1), sm.group(1).strip() if sm else '')
                m = re.search(r'(?im)^location:\s*(http://\S+)', txt)
                if m and urllib.parse.urlsplit(m.group(1)).hostname == ip: loc.setdefault(ip, m.group(1))   # only its own address
    except Exception:
        pass


def upnp(url, o):
    """friendlyName, manufacturer and model from a UPnP description (only from the device's own address)"""
    if urllib.parse.urlsplit(url).hostname != o['ip']: return
    r = peek(url)
    if not r or r[0] != '200': return
    for tag, key in (('friendlyName', 'upnp'), ('manufacturer', 'maker'), ('modelName', 'umodel')):
        m = re.search(r'<%s>\s*([^<]{1,100}?)\s*</%s>' % (tag, tag), r[1], re.I)
        if m: o[key] = htmllib.unescape(m.group(1))


def arp_table():
    """ip -> MAC from this computer's neighbour table (a PC can see MACs, unlike Android 10+)"""
    sysname, out = platform.system(), ''
    for cmd in ((['arp', '-a'],) if sysname == 'Windows' else (['arp', '-an'],) if sysname == 'Darwin' else (['ip', 'neigh'], ['arp', '-an'])):
        try: out = subprocess.run(cmd, capture_output=True, text=True, timeout=5, creationflags=NOWIN).stdout
        except Exception: out = ''
        if out: break
    if not out and os.path.isfile('/proc/net/arp'):
        try: out = open('/proc/net/arp').read()
        except Exception: pass
    t = {}
    for line in out.splitlines():
        ip = re.search(r'\b(\d{1,3}(?:\.\d{1,3}){3})\b', line)
        mac = re.search(r'\b([0-9A-Fa-f]{1,2}(?:[:-][0-9A-Fa-f]{1,2}){5})\b', line)
        if not ip or not mac: continue
        m = ':'.join(x.zfill(2) for x in re.split('[:-]', mac.group(1))).upper()
        if m in ('00:00:00:00:00:00', 'FF:FF:FF:FF:FF:FF'): continue
        t[ip.group(1)] = m
    return t


def do_netscan(rng):
    p = parse_range(rng)
    if not p: return {'ok': False, 'body': 'Invalid range: ' + str(rng)}
    prefix, a, b = p
    if not home_range(prefix): return {'ok': False, 'body': 'Only home network ranges: 10.x, 172.16–31.x or 192.168.x.'}
    t0 = time.time()
    loc, cam = {}, {}
    ss = threading.Thread(target=ssdp, args=(prefix, a, b, loc, cam), daemon=True); ss.start()
    with cf.ThreadPoolExecutor(64) as pool, cf.ThreadPoolExecutor(48) as pool2:
        dj = [pool2.submit(doors, prefix + str(i)) for i in range(a, b + 1)]    # Camera Stream and house server, beside the normal sweep
        by_ip = {o['ip']: o for o in pool.map(look, [prefix + str(i) for i in range(a, b + 1)]) if o}
        ss.join(6)
        arp = arp_table()
        extra = [ip for ip in list(loc) + list(cam) + list(arp) if ip not in by_ip and ip.startswith(prefix) and a <= int(ip.rsplit('.', 1)[1]) <= b]
        for ip in dict.fromkeys(extra):    # answered the UPnP search, or this PC talked to it: there too, with its names
            o = by_ip[ip] = {'ip': ip, 'web': False, 'kind': 'other'}
            pool.submit(names, ip, o)
        found = [f.result() for f in dj]
        for ip, d in found:
            if d and ip not in by_ip:
                o = by_ip[ip] = {'ip': ip, 'web': False, 'kind': 'other'}
                pool.submit(names, ip, o)
    for ip, d in found:
        for k, v in d.items(): by_ip[ip].setdefault(k, v)
    with cf.ThreadPoolExecutor(16) as pool:
        for ip, url in loc.items():
            if ip in by_ip: pool.submit(upnp, url, by_ip[ip])
    for ip, (url, srv) in cam.items():
        if ip in by_ip:
            by_ip[ip]['stream'] = url
            if srv: by_ip[ip].setdefault('server', srv)
    for ip, o in by_ip.items():
        if 'mac' not in o and ip in arp: o['mac'] = arp[ip]
        if ip in my_nets(): o['self'] = True    # 1.40: this computer, also at its second address
    lst = sorted(by_ip.values(), key=lambda o: int(o['ip'].rsplit('.', 1)[1]))
    label = prefix + '0/24' if (a, b) == (1, 254) else prefix + str(a) if a == b else '%s%d–%d' % (prefix, a, b)
    return {'ok': True, 'body': json.dumps({'subnet': label, 'ms': int((time.time() - t0) * 1000), 'devices': lst})}


# ---------- Wi-Fi name (best effort) ----------
_wifi = {'t': 0, 'ssid': ''}


def ssid():
    if time.time() - _wifi['t'] < 30: return _wifi['ssid']
    s = ''
    try:
        sysname = platform.system()
        if sysname == 'Windows':
            out = subprocess.run(['netsh', 'wlan', 'show', 'interfaces'], capture_output=True, text=True, timeout=5,
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout
            m = re.search(r'^\s*SSID\s*:\s*(.+)$', out, re.M); s = m.group(1).strip() if m else ''
        elif sysname == 'Darwin':
            out = subprocess.run(['networksetup', '-getairportnetwork', 'en0'], capture_output=True, text=True, timeout=5).stdout
            s = out.split(':', 1)[1].strip() if 'Network:' in out else ''
        elif shutil.which('nmcli'):
            out = subprocess.run(['nmcli', '-t', '-f', 'active,ssid', 'dev', 'wifi'], capture_output=True, text=True, timeout=5).stdout
            s = next((l.split(':', 1)[1] for l in out.splitlines() if l.startswith('yes:')), '')
        elif shutil.which('iwgetid'):
            s = subprocess.run(['iwgetid', '-r'], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        pass
    _wifi.update(t=time.time(), ssid=s)
    return s


def wifi_info():
    s = ssid()
    return json.dumps({'ssid': s or 'Network of this PC', 'ip': local_ip(), 'status': 'ok', 'perm': True, 'loc': True})


# ---------- Tailscale (optional): status for the app's Tailscale card, and on/off ----------
def ts_exe():
    exe = shutil.which('tailscale')
    if not exe and platform.system() == 'Windows':
        for base in (os.environ.get('PROGRAMFILES', ''), os.environ.get('PROGRAMFILES(X86)', '')):
            c = os.path.join(base, 'Tailscale', 'tailscale.exe')
            if os.path.isfile(c): exe = c; break
    if not exe and platform.system() == 'Darwin' and os.path.isfile('/Applications/Tailscale.app/Contents/MacOS/Tailscale'):
        exe = '/Applications/Tailscale.app/Contents/MacOS/Tailscale'
    return exe


_ts = {'t': 0, 'v': '{"installed":false}'}


def ts_info():
    if time.time() - _ts['t'] < 2.5: return _ts['v']
    exe, o = ts_exe(), {'installed': False, 'on': False, 'ip': ''}
    if exe:
        o['installed'] = True
        try:
            out = subprocess.run([exe, 'status', '--json'], capture_output=True, text=True, timeout=4,
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout
            j = json.loads(out or '{}')
            ips = [i for i in ((j.get('Self') or {}).get('TailscaleIPs') or []) if '.' in i]
            o['on'] = j.get('BackendState') == 'Running'
            o['ip'] = ips[0] if (o['on'] and ips) else ''
        except Exception:
            pass
    _ts.update(t=time.time(), v=json.dumps(o))
    return _ts['v']


def ts_set(on):
    exe = ts_exe()
    if not exe: return {'ok': False, 'body': 'Tailscale is not installed'}
    try:
        r = subprocess.run([exe, 'up' if on else 'down'], capture_output=True, text=True, timeout=20,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        _ts['t'] = 0
        return {'ok': r.returncode == 0, 'body': (r.stderr or r.stdout or '').strip()}
    except Exception as e:
        return {'ok': False, 'body': str(e)}


# ---------- house log (PC 1.17): this program reads every saved device once a minute and keeps the values ----------
# Watts, kWh, temperatures, humidity, on/off and the thermostat (setpoint, heating), in a small SQLite database
# ~/.scan-control/history.db: one value per minute for 7 days, then 10-minute min/average/max for good.
# The app shows them in ☰ › House log (no Google Sheet needed). Only while this program runs.
# The phone house server (Hist.java) does the same, with the same /api/hist answers.
HISTDB = os.path.join(CACHE, 'history.db')
HISTCFGF = os.path.join(CACHE, 'hist-cfg.json')    # the devices to read, sent by the app page (Tasmota.histCfg)
HISTSETF = os.path.join(CACHE, 'hist.json')        # {"on": true|false, "iv": minutes}
HIST_IVS = (1, 2, 5, 10, 15, 30)                  # 1.33: read every N minutes
RAW_DAYS = 7
_H = {'cfg': {}, 'on': True, 'iv': 1, 'db': None, 'ids': {}, 'err': {}, 'last': 0, 'took': 0.0, 'prune': 0}
_HL = threading.Lock()


def _jsave(path, obj):
    try:
        os.makedirs(CACHE, exist_ok=True)
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f: json.dump(obj, f)
        os.replace(tmp, path)
        if os.name != 'nt': os.chmod(path, 0o600)
    except Exception as e: print('Could not save', path, e)


def hist_load():
    try:
        with open(HISTCFGF, encoding='utf-8') as f: _H['cfg'] = json.load(f)
    except Exception: _H['cfg'] = {}
    try:
        with open(HISTSETF, encoding='utf-8') as f: hs = json.load(f)
        _H['on'] = bool(hs.get('on', True)); _H['iv'] = hs.get('iv') if hs.get('iv') in HIST_IVS else 1
    except Exception: pass


def hist_db():
    """One connection for all threads; every use holds _HL."""
    if _H['db'] is None:
        os.makedirs(CACHE, exist_ok=True)
        db = sqlite3.connect(HISTDB, check_same_thread=False, timeout=15)
        db.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;
            CREATE TABLE IF NOT EXISTS series (id INTEGER PRIMARY KEY, k TEXT UNIQUE, d TEXT, n TEXT, m TEXT, u TEXT, l TEXT, v REAL, t INTEGER);
            CREATE TABLE IF NOT EXISTS raw (s INTEGER, t INTEGER, v REAL);
            CREATE INDEX IF NOT EXISTS raw_st ON raw(s, t);
            CREATE INDEX IF NOT EXISTS raw_t ON raw(t);
            CREATE TABLE IF NOT EXISTS agg (s INTEGER, t INTEGER, mn REAL, av REAL, mx REAL, PRIMARY KEY (s, t));
            CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);''')
        _H['ids'] = {k: i for i, k in db.execute('SELECT id, k FROM series')}
        if os.name != 'nt':
            try: os.chmod(HISTDB, 0o600)
            except Exception: pass
        _H['db'] = db
    return _H['db']


def _meta(db, k, v=None):
    if v is None:
        r = db.execute('SELECT v FROM meta WHERE k=?', (k,)).fetchone()
        return r[0] if r else None
    db.execute('INSERT OR REPLACE INTO meta(k, v) VALUES(?, ?)', (k, str(v)))


def hist_cfg_set(q):
    """{"devs": [{"k": key, "h": host, "t": "t"|"s", "g": gen, "n": name, "rl": [[relay, name]], "th": script id}], "ikea": hub ip}"""
    devs = []
    for d in (q.get('devs') or [])[:200]:
        try:
            h = str(d.get('h') or '')
            if not re.fullmatch(r'[\w.:-]{1,64}', h) or not allowed('http://%s/' % h): continue
            devs.append({'k': re.sub(r'[^\w:.#-]', '', str(d.get('k') or h))[:40] or h, 'h': h, 't': 's' if d.get('t') == 's' else 't',
                         'g': int(d.get('g') or 1), 'n': str(d.get('n') or h)[:60], 'th': int(d.get('th') or 0),
                         'rl': [[str(a)[:4], str(b)[:60]] for a, b in (d.get('rl') or [])[:8]]})
        except Exception:
            continue
    ik = str(q.get('ikea') or '')
    cfg = {'devs': devs, 'ikea': ik if ikea_ip_ok(ik) else ''}
    _H['cfg'] = cfg
    _jsave(HISTCFGF, cfg)
    return cfg


def _num(v):
    try:
        if isinstance(v, bool): return 1.0 if v else 0.0
        if isinstance(v, (list, tuple)): v = sum(float(x) for x in v if isinstance(x, (int, float)) and not isinstance(x, bool))
        f = float(v)
        return f if f == f and abs(f) < 1e12 else None
    except Exception:
        return None


def _getj(url):
    code, txt = http(url, None, 2.5, 5.0)
    if code >= 400: raise Exception('HTTP %d' % code)
    return json.loads(txt or '{}')


def hist_read_dev(d):
    """The values of one saved switch: [(metric, unit, label, value)]"""
    h, out = d['h'], []

    def add(m, u, l, v):
        v = _num(v)
        if v is not None: out.append((m, u, l, v))
    names = {str(a): b for a, b in d.get('rl') or []}
    if d['t'] == 't':   # Tasmota: sensors + energy (Status 8), relays (State); a device password goes in the URL
        pw = AUTH.get(h) or AUTH.get('*')
        base = 'http://%s/cm?%scmnd=' % (h, ('user=admin&password=%s&' % urllib.parse.quote(pw, safe='')) if pw else '')
        sns = (_getj(base + 'Status%208') or {}).get('StatusSNS') or {}
        tu = '°F' if str(sns.get('TempUnit', 'C')).upper() == 'F' else '°C'
        for k, v in sns.items():
            if not isinstance(v, dict): continue
            if k == 'ENERGY':
                add('w', 'W', '', v.get('Power')); add('kwh', 'kWh', '', v.get('Total'))
            else:
                if 'Temperature' in v: add('t:' + k, tu, k, v.get('Temperature'))
                if 'Humidity' in v: add('h:' + k, '%', k, v.get('Humidity'))
        for k, v in (_getj(base + 'State') or {}).items():
            m = re.fullmatch(r'POWER(\d*)', k)
            if m and v in ('ON', 'OFF'):
                n = m.group(1) or '1'; add('on:' + n, 'on', names.get(n, ''), v == 'ON')
    elif d['g'] >= 2:   # Shelly Gen2+: one Shelly.GetStatus
        j = _getj('http://%s/rpc/Shelly.GetStatus' % h) or {}
        w = kwh = None
        for key, v in j.items():
            if not isinstance(v, dict): continue
            comp, _, idx = key.partition(':')
            if comp in ('switch', 'light') and 'output' in v:
                add('on:' + str(int(idx or 0) + 1), 'on', names.get(str(int(idx or 0) + 1), ''), v.get('output'))
            if comp in ('switch', 'light', 'pm1', 'em1', 'em'):
                p = _num(v.get('apower', v.get('act_power', v.get('total_act_power'))))
                if p is not None: w = (w or 0) + p
            e = v.get('aenergy')
            if comp in ('switch', 'light', 'pm1') and isinstance(e, dict) and _num(e.get('total')) is not None: kwh = (kwh or 0) + _num(e['total']) / 1000
            if comp in ('emdata', 'em1data') and _num(v.get('total_act', v.get('total_act_energy'))) is not None:
                kwh = (kwh or 0) + _num(v.get('total_act', v.get('total_act_energy'))) / 1000
            if comp == 'temperature' and idx.isdigit() and int(idx) >= 100: add('t:' + idx, '°C', 'sensor %d' % (int(idx) - 99), v.get('tC'))   # Add-on sensors
            if comp == 'humidity' and idx.isdigit() and int(idx) >= 100: add('h:' + idx, '%', 'sensor %d' % (int(idx) - 99), v.get('rh'))
        if w is not None: add('w', 'W', '', w)
        if kwh is not None: add('kwh', 'kWh', '', kwh)
        if d.get('th'):   # our thermostat script: setpoint and heating
            try:
                s = _getj('http://%s/script/%d/state' % (h, d['th'])) or {}
                add('set', '°C', 'setpoint', s.get('set')); add('heat', 'on', 'heating', bool(s.get('heating')))
            except Exception:
                pass
    else:   # Shelly Gen1: /status
        j = _getj('http://%s/status' % h) or {}
        for i, r in enumerate(j.get('relays') or []): add('on:%d' % (i + 1), 'on', names.get(str(i + 1), ''), (r or {}).get('ison'))
        ms = [m for m in (j.get('meters') or []) if isinstance(m, dict) and m.get('is_valid', True)]
        em = [m for m in (j.get('emeters') or []) if isinstance(m, dict) and m.get('is_valid', True)]
        if ms:
            add('w', 'W', '', sum(_num(m.get('power')) or 0 for m in ms))
            if any('total' in m for m in ms): add('kwh', 'kWh', '', sum(_num(m.get('total')) or 0 for m in ms) / 60000)   # watt-minutes
        elif em:
            add('w', 'W', '', sum(_num(m.get('power')) or 0 for m in em)); add('kwh', 'kWh', '', sum(_num(m.get('total')) or 0 for m in em) / 1000)
        for k, v in (j.get('ext_temperature') or {}).items(): add('t:ext' + k, '°C', 'sensor %d' % (int(k) + 1) if k.isdigit() else k, (v or {}).get('tC'))
        for k, v in (j.get('ext_humidity') or {}).items(): add('h:ext' + k, '%', 'sensor %d' % (int(k) + 1) if k.isdigit() else k, (v or {}).get('hum'))
    return out


def hist_read_ikea(ip):
    """IKEA hub: lamps and plugs on/off, plug watts + kWh (electricalSensor), TIMMERFLOTTE temperature + humidity.
    [(device key, name, metric, unit, label, value)]"""
    r = ikea_request(ip, 'GET', '/v1/devices', None)
    if not r.get('ok'): raise Exception(str(r.get('body'))[:120])
    lst = [d for d in json.loads(r['body'] or '[]') if isinstance(d, dict)]
    rel = {d.get('relationId'): d for d in lst if d.get('deviceType') == 'outlet' and d.get('relationId')}
    out = []

    def add(d, m, u, l, v):
        v = _num(v)
        if v is None: return
        a = d.get('attributes') or {}
        out.append(('ikea:' + str(d.get('id')), str(a.get('customName') or a.get('model') or d.get('id'))[:60], m, u, l, v))
    for d in lst:
        if d.get('isReachable') is False: continue
        a, dt = d.get('attributes') or {}, d.get('deviceType') or ''
        if dt in ('outlet', 'light') or d.get('type') == 'light':
            add(d, 'on', 'on', '', a.get('isOn'))
            if dt == 'outlet' and a.get('currentActivePower') is not None:   # older plugs (INSPELNING): the values on the outlet itself
                add(d, 'w', 'W', '', a.get('currentActivePower')); add(d, 'kwh', 'kWh', '', a.get('totalEnergyConsumed'))
            continue
        if dt == 'electricalSensor':   # GRILLPLATS, TOFSMYGGA: a sibling of the outlet (same relationId)
            o = rel.get(d.get('relationId')) or d
            add(o, 'w', 'W', '', a.get('currentActivePower')); add(o, 'kwh', 'kWh', '', a.get('totalEnergyConsumed'))
            continue
        t, hu = _num(a.get('currentTemperature')), _num(a.get('currentRH'))
        if t is not None: add(d, 't', '°C', '', t / 100 if abs(t) > 100 else t)
        if hu is not None: add(d, 'h', '%', '', hu / 100 if hu > 100 else hu)
    return out


def hist_store(t, rows):
    """rows: (device key, name, metric, unit, label, value), all at minute t"""
    db = hist_db()
    with _HL:
        cur = db.cursor()
        for dk, n, m, u, l, v in rows:
            k = dk + '|' + m
            sid = _H['ids'].get(k)
            if sid is None:
                cur.execute('INSERT OR IGNORE INTO series(k, d, n, m, u, l) VALUES(?, ?, ?, ?, ?, ?)', (k, dk, n, m, u, l))
                sid = cur.execute('SELECT id FROM series WHERE k=?', (k,)).fetchone()[0]; _H['ids'][k] = sid
            cur.execute('UPDATE series SET n=?, u=?, l=?, v=?, t=? WHERE id=?', (n, u, l, v, t, sid))
            cur.execute('INSERT INTO raw(s, t, v) VALUES(?, ?, ?)', (sid, t, v))
        # 10-minute min / average / max of every finished block; raw values older than 7 days go
        last = int(_meta(db, 'agg') or 0)
        if not last:
            r = cur.execute('SELECT MIN(t) FROM raw').fetchone()[0]
            last = (r // 600 * 600) if r else 0
        end = t // 600 * 600
        if last and end > last:
            cur.execute('INSERT OR REPLACE INTO agg(s, t, mn, av, mx) SELECT s, (t / 600) * 600, MIN(v), AVG(v), MAX(v) FROM raw WHERE t >= ? AND t < ? GROUP BY s, t / 600', (last, end))
            _meta(db, 'agg', end)
        if time.time() - _H['prune'] > 3600:
            _H['prune'] = time.time()
            cur.execute('DELETE FROM raw WHERE t < ?', (t - (RAW_DAYS + 1) * 86400,))
        db.commit()


def hist_cycle(t):
    cfg, err, rows = _H['cfg'] or {}, {}, []
    t0 = time.time()

    def one(d):
        try: return [(d['k'], d['n'], m, u, l, v) for m, u, l, v in hist_read_dev(d)]
        except Exception as e:
            err[d['n'] or d['h']] = exc_text(e)[:140]; return []
    devs = cfg.get('devs') or []
    if devs:
        with cf.ThreadPoolExecutor(8) as ex:
            for r in ex.map(one, devs): rows += r
    ik = cfg.get('ikea') or ''
    if ik and (IKEA.get(ik) or {}).get('tok'):
        try: rows += hist_read_ikea(ik)
        except Exception as e: err['IKEA hub'] = exc_text(e)[:140]
    if rows: hist_store(int(t), rows)
    _H['err'], _H['last'], _H['took'] = err, int(t), round(time.time() - t0, 1)


def hist_loop():
    while True:
        now = time.time(); nxt = (int(now) // 60 + 1) * 60   # on the whole minute
        time.sleep(max(0.5, nxt - now))
        if not _H['on'] or (nxt // 60) % _H['iv']: continue
        try: hist_cycle(nxt)
        except Exception as e: _H['err'] = {'log': exc_text(e)[:140]}


def _days(n):
    """Local midnights: [today 00:00, yesterday 00:00, …] (n days), as unix seconds"""
    d0 = datetime.date.today()
    return [int(time.mktime((d0 - datetime.timedelta(days=i)).timetuple())) for i in range(n)]


def hist_api(path, qs):
    """GET /api/hist…: (code, content type, body)"""
    def q(k, dflt=''): return (qs.get(k) or [dflt])[0]
    J = 'application/json; charset=utf-8'
    db = hist_db()
    now = int(time.time())
    if path == '/api/hist/set':
        if q('on') in ('0', '1'):
            _H['on'] = q('on') == '1'
        if q('iv') in [str(x) for x in HIST_IVS]: _H['iv'] = int(q('iv'))
        if q('on') in ('0', '1') or q('iv'): _jsave(HISTSETF, {'on': _H['on'], 'iv': _H['iv']})
        if q('clear') == '1':
            with _HL:
                db.executescript('DELETE FROM raw; DELETE FROM agg; DELETE FROM series; DELETE FROM meta;'); _H['ids'] = {}
        path = '/api/hist/info'
    if path == '/api/hist/info':
        with _HL:
            r = db.execute('SELECT COUNT(*), MIN(t) FROM raw').fetchone(); a = db.execute('SELECT COUNT(*), MIN(t) FROM agg').fetchone()
            ns = db.execute('SELECT COUNT(*) FROM series').fetchone()[0]
        size = sum(os.path.getsize(p) for p in (HISTDB, HISTDB + '-wal') if os.path.exists(p))
        since = min([x for x in (r[1], a[1]) if x] or [0])
        cfg = _H['cfg'] or {}
        return 200, J, json.dumps({'on': _H['on'], 'running': True, 'server': 'PC ' + VERSION, 'since': since, 'last': _H['last'], 'took': _H['took'],
                                   'rows': r[0] + a[0], 'bytes': size, 'series': ns, 'interval': 60 * _H['iv'], 'ivs': list(HIST_IVS), 'devs': len(cfg.get('devs') or []),
                                   'ikea': bool(cfg.get('ikea')), 'err': _H['err']})
    if path == '/api/hist/series':
        with _HL: rows = db.execute('SELECT k, d, n, m, u, l, v, t FROM series ORDER BY n, m').fetchall()
        return 200, J, json.dumps([dict(zip('kdnmulvt', x)) for x in rows])
    try:
        to = int(float(q('to') or now)); fr = int(float(q('from') or to - 86400))
    except ValueError:
        return 400, J, '{"err":"bad from/to"}'
    if fr >= to: fr = to - 3600
    with _HL: sids = {i: k for k, i in _H['ids'].items()}
    want = [k for k in q('k').split(',') if k]
    if want: sids = {i: k for i, k in sids.items() if k in want}
    if path == '/api/hist/kwh':
        n = max(1, min(400, int(float(q('days') or 30))))
        starts = _days(n); lo = starts[-1]
        kid = {i: k for i, k in sids.items() if k.endswith('|kwh')}
        mm = {}   # (series, day index) -> [min, max]
        def put(s, t, mn, mx):
            di = next((i for i, d0 in enumerate(starts) if t >= d0), None)
            if di is None: return
            c = mm.setdefault((s, di), [mn, mx]); c[0] = min(c[0], mn); c[1] = max(c[1], mx)
        if kid:
            marks = ','.join('?' * len(kid))
            with _HL:
                aggd = int(_meta(db, 'agg') or 0)
                for s, t, mn, mx in db.execute('SELECT s, t, mn, mx FROM agg WHERE t >= ? AND t < ? AND s IN (%s)' % marks, (lo, aggd or lo, *kid)): put(s, t, mn, mx)
                for s, t, v in db.execute('SELECT s, t, v FROM raw WHERE t >= ? AND s IN (%s)' % marks, (max(lo, aggd), *kid)): put(s, t, v, v)
        out = {}
        with _HL: names = {k: n for k, n in db.execute('SELECT k, n FROM series')}
        for s, k in kid.items():
            days = [[d0, round(mm[(s, i)][1] - mm[(s, i)][0], 3) if (s, i) in mm and mm[(s, i)][1] >= mm[(s, i)][0] else None] for i, d0 in enumerate(starts)]
            if any(x[1] is not None for x in days): out[k.rsplit('|', 1)[0]] = {'n': names.get(k, k), 'd': days}
        return 200, J, json.dumps({'days': n, 'd': out})
    if not sids: return 200, J, json.dumps({'step': 60, 'from': fr, 'to': to, 'd': {}})
    marks = ','.join('?' * len(sids))
    span, out = to - fr, {}
    with _HL:
        aggd = int(_meta(db, 'agg') or 0)
        if span <= 36 * 3600 and fr >= now - RAW_DAYS * 86400:
            step = 60 * _H['iv']
            for s, t, v in db.execute('SELECT s, t, v FROM raw WHERE t >= ? AND t <= ? AND s IN (%s) ORDER BY t' % marks, (fr, to, *sids)):
                out.setdefault(sids[s], []).append([t, round(v, 3)])
        else:
            step = max(60 * _H['iv'], 600 * max(1, math.ceil(span / 600 / 1500)))   # at most ~1500 points per line
            got = {}
            for s, tb, mn, av, mx in db.execute('SELECT s, (t / ?) * ?, MIN(mn), AVG(av), MAX(mx) FROM agg WHERE t >= ? AND t < ? AND t < ? AND s IN (%s) GROUP BY s, t / ?'
                                                 % marks, (step, step, fr, to, aggd or to, *sids, step)):
                got[(s, tb)] = [tb, av, mn, mx]
            for s, tb, mn, av, mx in db.execute('SELECT s, (t / ?) * ?, MIN(v), AVG(v), MAX(v) FROM raw WHERE t >= ? AND t <= ? AND s IN (%s) GROUP BY s, t / ?'
                                                 % marks, (step, step, max(fr, aggd), to, *sids, step)):
                c = got.get((s, tb))
                got[(s, tb)] = [tb, (c[1] + av) / 2, min(c[2], mn), max(c[3], mx)] if c else [tb, av, mn, mx]
            for (s, tb), c in sorted(got.items(), key=lambda x: x[0][1]):
                out.setdefault(sids[s], []).append([c[0], round(c[1], 3), round(c[2], 3), round(c[3], 3)])
    if path == '/api/hist.csv':
        with _HL: meta = {k: (n, m, u, l) for k, n, m, u, l in db.execute('SELECT k, n, m, u, l FROM series')}
        lines = ['time,device,value name,value,unit']
        WHAT = {'w': 'power', 'kwh': 'energy total', 't': 'temperature', 'h': 'humidity', 'on': 'on', 'set': 'setpoint', 'heat': 'heating'}
        rows = sorted(((p[0], k, p[1]) for k, ps in out.items() for p in ps), key=lambda x: (x[0], x[1]))
        def cell(x): x = str(x); return '"%s"' % x.replace('"', '""') if any(c in x for c in ',"\n') else x
        for t, k, v in rows:
            n, m, u, l = meta.get(k, (k, '', '', ''))
            what = WHAT.get(m.split(':')[0], m) + (' ' + l if l and l not in ('setpoint', 'heating') else '')
            lines.append(','.join(cell(x) for x in (time.strftime('%Y-%m-%d %H:%M', time.localtime(t)), n, what, v, u)))
        return 200, 'text/csv; charset=utf-8', '\n'.join(lines) + '\n'
    if path == '/api/hist': return 200, J, json.dumps({'step': step, 'from': fr, 'to': to, 'd': out})
    return 404, J, '{"err":"unknown"}'


# ---------- house server (--lan): PIN, remembered devices, one shared setup ----------
LANF = os.path.join(CACHE, 'lan.json')          # PIN (salted hash) and the devices that entered it
STOREF = os.path.join(CACHE, 'shared-setup.json')
_lan = {'salt': '', 'pin': '', 'sessions': []}
_store, _slock, _fails = {}, threading.Lock(), {}


def _h(x): return hashlib.sha256(x.encode('utf-8')).hexdigest()


def lan_read():
    """what lan.json remembers: PIN, devices, and 'on' = switched on in the app window (1.41)"""
    try:
        d = json.load(open(LANF))
        if isinstance(d, dict): _lan.update(d)
    except Exception: pass


def store_load():
    global _store
    try: _store = json.load(open(STOREF, encoding='utf-8'))
    except Exception: _store = {}
    if not isinstance(_store, dict): _store = {}


def pin_set(pin):
    _lan['salt'] = secrets.token_hex(16); _lan['pin'] = _h(_lan['salt'] + pin); _lan['sessions'] = []   # new PIN: every device asks again


def lan_load(pin_arg):
    os.makedirs(CACHE, exist_ok=True)
    lan_read(); store_load()
    pin = pin_arg
    while not pin and not _lan['pin']:
        try: pin = input('Choose a PIN (4 to 8 digits) for the other devices at home: ').strip()
        except EOFError: sys.exit('Start it with --pin 1234 to choose a PIN.')
        if not re.fullmatch(r'[0-9]{4,8}', pin): print('  4 to 8 digits, please.'); pin = ''
    if pin:
        if not re.fullmatch(r'[0-9]{4,8}', pin): sys.exit('The PIN must be 4 to 8 digits.')
        pin_set(pin)
    lan_save()


# ---------- 1.43: start by itself after a restart of the PC ----------
# Linux: ~/.config/autostart/scan-control.desktop (Mint: Startup Applications) · Windows: HKCU\...\Run (Task Manager > Startup)
# Mac: ~/Library/LaunchAgents/nl.dijkman.scancontrol.plist · Raspberry Pi without a screen: the systemd service scan-control
# No administrator needed. The command is this program with --auto: no window, output in ~/.scan-control/log.txt,
# and it stops at once when the house server is switched off.
AUTO_NAME = 'Scan & Control house server'
AUTO_LINUX = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.join(os.path.expanduser('~'), '.config'), 'autostart', 'scan-control.desktop')
AUTO_MAC = os.path.join(os.path.expanduser('~'), 'Library', 'LaunchAgents', 'nl.dijkman.scancontrol.plist')
AUTO_WIN = r'Software\Microsoft\Windows\CurrentVersion\Run'
AUTO_WINOK = r'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run'
AUTO_SVC = '/etc/systemd/system/multi-user.target.wants/scan-control.service'
RUNF = os.path.join(CACHE, 'run.json')      # which one runs now, and the key to ask it to stop (only this user can read it)
LOGF = os.path.join(CACHE, 'log.txt')
QUIT = secrets.token_urlsafe(24)
BACK = False                                # started by itself, without a window
NEWPC = ''                                  # a newer PC version is out


def auto_term():
    """1.46: the words that open a terminal window with a command in it (None = not possible here). Windows: a console program gets its window by itself"""
    if os.name == 'nt': return []
    if sys.platform == 'darwin': return None
    for name, arg in (('gnome-terminal', '--'), ('mate-terminal', '-x'), ('xfce4-terminal', '-x'), ('konsole', '-e'), ('x-terminal-emulator', '-e'), ('xterm', '-e')):
        t = shutil.which(name)
        if t: return [t, arg]
    return None


def auto_cmd(copy=False, win=False):
    """the command that starts this program by itself; win: in a terminal window that you see"""
    if win and auto_term() is None: win = False
    if getattr(sys, 'frozen', False): c = [sys.executable]
    else:
        me = os.path.abspath(__file__); py = sys.executable or shutil.which('python3') or 'python3'
        pw = os.path.join(os.path.dirname(py), 'python.exe' if win else 'pythonw.exe')   # pythonw = Python without a window
        if os.name == 'nt' and os.path.isfile(pw): py = pw
        if sys.platform == 'darwin' and any(me.startswith(os.path.join(os.path.expanduser('~'), d) + os.sep) for d in ('Downloads', 'Documents', 'Desktop')):
            to = os.path.join(CACHE, 'scan-control.py')   # macOS keeps programs that start by themselves out of these folders: use a copy
            if copy: os.makedirs(CACHE, exist_ok=True); shutil.copyfile(me, to)
            me = to
        c = [py, me]
    return (auto_term() if win else []) + c + ['--auto'] + (['--window'] if win else []) + (['--port', str(_srv['port'])] if _srv['port'] != 8800 else [])


def _desktop_exec(cmd):
    """Exec= line of a .desktop file: quoted as the freedesktop rules want it"""
    return ' '.join('"' + re.sub(r'(["`$\\])', r'\\\1', x).replace('\\', '\\\\').replace('%', '%%') + '"' for x in cmd)


def auto_text(cmd):
    """what goes into the autostart file (Linux, Mac) or registry value (Windows)"""
    if os.name == 'nt': return subprocess.list2cmdline(cmd)
    if sys.platform == 'darwin':
        return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                '<plist version="1.0">\n<dict>\n  <key>Label</key><string>nl.dijkman.scancontrol</string>\n  <key>ProgramArguments</key>\n  <array>\n%s  </array>\n'
                '  <key>RunAtLoad</key><true/>\n  <key>ProcessType</key><string>Interactive</string>\n</dict>\n</plist>\n') % ''.join('    <string>%s</string>\n' % htmllib.escape(x, quote=False) for x in cmd)
    return ('[Desktop Entry]\nType=Application\nName=%s\nComment=Phones and tablets at home open the app on this PC, rules keep running\nExec=%s\nTerminal=false\n'
            'X-GNOME-Autostart-enabled=true\nX-GNOME-Autostart-Delay=5\n') % (AUTO_NAME, _desktop_exec(cmd))


def _auto_read():
    """(on, text) as it is now"""
    if os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTO_WIN) as k: t = winreg.QueryValueEx(k, AUTO_NAME)[0]
        except OSError: return False, ''
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTO_WINOK) as k: ok = not (bytes(winreg.QueryValueEx(k, AUTO_NAME)[0])[:1] or b'\2')[0] & 1   # odd = switched off in Task Manager
        except OSError: ok = True
        return ok, t
    try:
        with open(AUTO_MAC if sys.platform == 'darwin' else AUTO_LINUX, encoding='utf-8') as f: t = f.read()
    except OSError: return False, ''
    return not re.search(r'^(Hidden=true|X-GNOME-Autostart-enabled=false)', t, re.M | re.I), t


def _auto_win(t):
    return '--window' in t


def auto_state():
    """on: starts by itself. svc: the systemd service does it (Raspberry Pi), then the tick box is not needed"""
    svc = sys.platform.startswith('linux') and os.path.lexists(AUTO_SVC)
    try: on, t = _auto_read()
    except Exception: on, t = False, ''
    return {'on': on or svc, 'win': on and _auto_win(t), 'canwin': not svc and auto_term() is not None, 'svc': svc, 'os': 'win' if os.name == 'nt' else 'mac' if sys.platform == 'darwin' else 'linux'}


def auto_set(on, win=None):
    """win: with its terminal window, yes or no (None = leave that as it is)"""
    if on and win is None: win = _auto_win(_auto_read()[1])
    if os.name == 'nt':
        import winreg
        if on:
            t = auto_text(auto_cmd(win=win))
            if len(t) > 260: raise ValueError('The path of this program is too long for Windows. Put it in a shorter folder.')
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, AUTO_WIN) as k: winreg.SetValueEx(k, AUTO_NAME, 0, winreg.REG_SZ, t)
        for key in ([] if on else [AUTO_WIN]) + [AUTO_WINOK]:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k: winreg.DeleteValue(k, AUTO_NAME)
            except OSError: pass
        return
    f = AUTO_MAC if sys.platform == 'darwin' else AUTO_LINUX
    if on and f == AUTO_LINUX:   # the hand-made one of before 1.46 would start a second one
        try: os.remove(os.path.join(os.path.dirname(f), 'scan-control-window.desktop'))
        except OSError: pass
    if on:
        t = auto_text(auto_cmd(True, win)); os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f + '.tmp', 'w', encoding='utf-8') as h: h.write(t)
        os.replace(f + '.tmp', f)
    else:
        try: os.remove(f)
        except FileNotFoundError: pass


def auto_fix():
    """a newer copy of the program in another folder: start that one by itself from now on"""
    try:
        on, t = _auto_read()
        if on and (t != auto_text(auto_cmd(win=_auto_win(t))) or sys.platform == 'darwin'): auto_set(True)
    except Exception as e: print('Start by itself:', e)


def go_back():
    """--auto: no window. Windows: start again without a console; the output goes to log.txt"""
    global BACK
    BACK = True
    if os.name == 'nt' and not os.environ.get('SC_BACK') and os.path.basename(sys.executable).lower() != 'pythonw.exe':
        env = dict(os.environ, SC_BACK='1', PYINSTALLER_RESET_ENVIRONMENT='1'); env.pop('_MEIPASS2', None)
        me = [sys.executable] + ([] if getattr(sys, 'frozen', False) else [os.path.abspath(__file__)]) + sys.argv[1:]
        subprocess.Popen(me, env=env, creationflags=0x08000000 | 0x00000200, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)   # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
        sys.exit(0)
    os.environ.pop('SC_BACK', None)
    if os.environ.get('INVOCATION_ID') and os.path.lexists(AUTO_SVC): return    # systemd keeps the log itself
    os.makedirs(CACHE, exist_ok=True)
    sys.stdout = sys.stderr = open(LOGF, 'w', encoding='utf-8', errors='replace', buffering=1)
    if os.name != 'nt': os.chmod(LOGF, 0o600)
    print(time.strftime('%Y-%m-%d %H:%M:%S'), 'started by itself · PC', VERSION)


def run_note():
    """run.json: this one runs now"""
    try:
        os.makedirs(CACHE, exist_ok=True)
        fd = os.open(RUNF, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as f: json.dump({'pid': os.getpid(), 'port': _srv['port'], 'version': VERSION, 'key': QUIT}, f)
        if os.name != 'nt': os.chmod(RUNF, 0o600)
    except Exception as e: print('Could not save', RUNF, e)


def run_version(port):
    """the version that answers on this port: '' = nothing, '?' = something else"""
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:%d/manifest.json' % port, timeout=3) as r: return str((json.loads(r.read()).get('house') or {}).get('version') or '?')
    except urllib.error.HTTPError: return '?'
    except ValueError: return '?'
    except Exception: return ''


def run_stop(port):
    """ask the running one to stop; True = stopped"""
    try:
        with open(RUNF) as f: d = json.load(f)
        if d.get('port') != port: return False
        rq = urllib.request.Request('http://127.0.0.1:%d/api/quit' % port, data=b'{}', headers={'X-Quit': str(d.get('key')), 'Content-Type': 'application/json'})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(rq, timeout=5) as r: r.read()
    except Exception: return False
    for i in range(50):
        time.sleep(0.2)
        try:
            with socket.create_connection(('127.0.0.1', port), 1): pass
        except OSError: return True
    return False


def fresh_loop():
    """without a window nobody starts it again every day: twice a day the newest app screens, and is there a newer PC version?"""
    global NEWPC
    while True:
        time.sleep(12 * 3600)
        if not LOCAL:
            for name in APP_FILES: _late_app(name, os.path.join(CACHE, name))
            NEWPC = newer_pc() or NEWPC


def auto_cli(what, port):
    """--autostart on | window | off | (nothing: how is it now)"""
    _srv['port'] = port; lan_read()
    if what in ('on', 'window'):
        if not _lan['pin']: sys.exit('First turn on the house server once (choose a PIN): start with --lan, or use the button in the app window.')
        if sys.platform.startswith('linux') and not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
            sys.exit('No desktop here (a Raspberry Pi without a screen, or ssh): use the service instead, it starts at power-on.\nThe commands: https://ldijkman.github.io/Tasmota-android-test/works.html#autostart')
        if what == 'window' and auto_term() is None: sys.exit('No terminal window possible here. Use --autostart on.')
        auto_set(True, what == 'window'); _lan['on'] = True; lan_save()
    elif what == 'off': auto_set(False)
    elif what: sys.exit('Use --autostart on, --autostart window or --autostart off.')
    a = auto_state(); t = _auto_read()[1]
    print('Start by itself: %s' % ('ON (the systemd service scan-control)' if a['svc'] else 'ON, when you log in' + (', with its terminal window' if a['win'] else '') if a['on'] else 'off'))
    if a['on'] and t: print({'win': 'Registry HKCU\\' + AUTO_WIN + ' › ' + AUTO_NAME, 'mac': AUTO_MAC, 'linux': AUTO_LINUX}[a['os']] + '\n' + t)
    return 0


# 1.41: the house server on or off while the program runs. serve() opens the door again: all addresses, or only this PC.
_srv = {'s': None, 'port': 8800, 'arg': False, 'again': False}
_hlock = threading.Lock()


def house_state():
    o = {'on': LAN, 'pin': bool(_lan['pin']), 'arg': _srv['arg'], 'addr': [u.split()[0] for u in lan_addresses(_srv['port'])] if LAN else [], 'store': None, 'auto': auto_state(), 'back': BACK, 'new': NEWPC}
    if not LAN:
        try:
            with open(STOREF, encoding='utf-8') as f: d = json.load(f)
            if d: o['store'] = {'n': len(json.loads(d.get('tas_devs') or '[]')), 'date': time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(STOREF))), 'keys': d}
        except Exception: pass
    return o


def house_set(q):
    """q: {on, pin, set: the setup on this PC's screen}. Remembered for the next start."""
    global LAN
    on, pin = q.get('on'), str(q.get('pin') or '').strip()
    if on is None:
        if 'auto' in q:   # 1.43: the tick box "Start by itself"
            if q['auto'] and LAN and not _lan.get('on'): _lan['on'] = True; lan_save()   # started with --lan: remember it, --auto needs it
            auto_set(bool(q['auto']), q.get('win'))
        return house_state()
    with _hlock:
        if _srv['again']: raise ValueError('Busy, try again in a moment.')
        if pin and not re.fullmatch(r'[0-9]{4,8}', pin): raise ValueError('The PIN must be 4 to 8 digits.')
        if on and not pin and not _lan['pin']: raise ValueError('Choose a PIN first.')
        os.makedirs(CACHE, exist_ok=True)
        if on and pin: pin_set(pin)
        if on and not LAN:
            new = q.get('set')
            with _slock:
                store_load()
                if isinstance(new, dict) and new:
                    if _store:
                        try: shutil.copyfile(STOREF, STOREF + '.old')      # the older shared setup is kept once
                        except Exception: pass
                    _store.clear(); _store.update({str(k): str(v) for k, v in new.items() if v is not None}); store_save()
            with _RL: _R['edge'].clear()    # like a fresh start: a sensor rule waits until something changes
        _lan['on'] = bool(on); lan_save()
        if 'auto' in q: auto_set(bool(q['auto']), q.get('win'))
        if bool(on) != LAN:
            LAN = bool(on); FILES['index.html'] = prep_index(RAW_PAGE)
            if _srv['s']: _srv['again'] = True; threading.Timer(0.3, _srv['s'].shutdown).start()    # after this answer is sent
    return house_state()


def house_print(port):
    print('House server is on. On a phone, tablet or other PC at home, open:')
    for u in lan_addresses(port): print('   ', u)
    print('  and enter the PIN once. Change the PIN: in the app window, ☰ › House server on this PC, or --pin 1234 (every device then asks again).')
    try:
        if os.name == 'nt': os.system('')          # lets the Windows console show colours
        print('\n  Or scan this with the phone camera:\n')
        print(qr_terminal(lan_addresses(port)[0]))
        print('\n  (The app window on this PC has the same code: the 📱 button.)')
    except Exception as e:
        print('  (QR code not available: %s)' % e)


class Door(ThreadingHTTPServer):
    """1.43: on Windows two programs could open the same port (Python asks for that), so a second start did not see the first one, and rules ran twice"""
    if os.name == 'nt': allow_reuse_address = False

    def server_bind(self):
        if os.name == 'nt': self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def serve(srv):
    global LAN
    while True:
        _srv['s'] = srv
        srv.serve_forever(0.2)
        if _srv.get('quit') or not _srv['again']: return
        srv.server_close(); port, srv = _srv['port'], None
        for i in range(25):
            try: srv = Door(('0.0.0.0' if LAN else '127.0.0.1', port), Handler); break
            except OSError as e: err = e; time.sleep(0.2)
        if not srv:
            if not LAN: raise err
            print('Could not turn on the house server:', err)
            LAN = _lan['on'] = False; lan_save(); FILES['index.html'] = prep_index(RAW_PAGE)
            srv = Door(('127.0.0.1', port), Handler)
        if LAN: house_print(port)
        else: print('House server is off: only this PC can open the app, rules are paused.')
        _srv['again'] = False


def lan_save():
    try:
        with open(LANF, 'w') as f: json.dump(_lan, f)
        if os.name != 'nt': os.chmod(LANF, 0o600)
    except Exception as e: print('Could not save', LANF, e)


def store_save():
    try:
        tmp = STOREF + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f: json.dump(_store, f)
        os.replace(tmp, STOREF)
        if os.name != 'nt': os.chmod(STOREF, 0o600)
    except Exception as e: print('Could not save', STOREF, e)


def pin_ok(pin): return bool(_lan['pin']) and hmac.compare_digest(_h(_lan['salt'] + pin), _lan['pin'])


def new_session():
    t = secrets.token_urlsafe(32); _lan['sessions'] = (_lan['sessions'] + [_h(t)])[-50:]; lan_save(); return t


def session_ok(cookie):
    m = re.search(r'(?:^|;\s*)sc_lan=([A-Za-z0-9_\-]+)', cookie or '')
    return bool(m) and _h(m.group(1)) in _lan['sessions']


def lan_addresses(port):
    out = ['http://%s:%d/' % (local_ip(), port)]
    try:
        t = json.loads(ts_info())
        if t.get('ip'): out.append('http://%s:%d/  (Tailscale)' % (t['ip'], port))
    except Exception: pass
    return out


PIN_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Scan & Control · PIN</title><meta name="theme-color" content="#0e1525"><style>
body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0e1525;color:#e8e4da;font:17px/1.5 system-ui,sans-serif}
form{width:min(340px,90vw);text-align:center}h1{font-size:1.35rem;margin:0 0 4px}p{color:#a3abbd;margin:0 0 18px}
input{width:100%;box-sizing:border-box;font:700 2rem system-ui;letter-spacing:.4em;text-align:center;padding:12px;border-radius:14px;border:2px solid #f0a630;background:#16203a;color:#fff}
button{margin-top:14px;width:100%;padding:13px;border:0;border-radius:14px;background:#f0a630;color:#111;font:800 1.05rem system-ui;cursor:pointer}
.err{color:#ff8a8a;font-weight:700;min-height:1.5em;margin-top:10px}</style></head><body>
<form method="post" action="/login"><h1>Shelly &amp; Tasmota Scan &amp; Control</h1><p>Enter the PIN of the house server (the PC that runs it).</p>
<input name="pin" type="password" inputmode="numeric" pattern="[0-9]*" autocomplete="one-time-code" maxlength="8" autofocus required>
<button>Open the app</button><div class="err">%ERR%</div></form></body></html>"""


# ---------- QR code (for the house server address) ----------
def qr_matrix(text):
    """Small QR Code encoder (byte mode, error correction M, versions 1-10). Returns rows of booleans (True = dark)."""
    ECC = [0, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26]
    BLK = [0, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5]
    data = text.encode('utf-8')

    def raw_modules(v):
        r = (16 * v + 128) * v + 64
        if v >= 2:
            n = v // 7 + 2; r -= (25 * n - 10) * n - 55
            if v >= 7: r -= 36
        return r

    for ver in range(1, 11):
        cap = raw_modules(ver) // 8 - ECC[ver] * BLK[ver]
        cc = 8 if ver < 10 else 16
        if 4 + cc + 8 * len(data) <= cap * 8: break
    else:
        raise ValueError('text too long for this small QR encoder')
    bits = []
    def put(val, n): bits.extend((val >> i) & 1 for i in range(n - 1, -1, -1))
    put(4, 4); put(len(data), cc)
    for b in data: put(b, 8)
    put(0, min(4, cap * 8 - len(bits)))
    while len(bits) % 8: bits.append(0)
    cw = [int(''.join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(cw) < cap: cw.append(pad); pad ^= 0xEC ^ 0x11

    def mul(x, y):
        z = 0
        for i in range(7, -1, -1):
            z = (z << 1) ^ ((z >> 7) * 0x11D); z ^= ((y >> i) & 1) * x
        return z
    deg = ECC[ver]; div = [0] * (deg - 1) + [1]; root = 1
    for _ in range(deg):
        for j in range(deg):
            div[j] = mul(div[j], root)
            if j + 1 < deg: div[j] ^= div[j + 1]
        root = mul(root, 2)
    def rem(dat):
        r = [0] * deg
        for b in dat:
            f = b ^ r.pop(0); r.append(0)
            for i, c in enumerate(div): r[i] ^= mul(c, f)
        return r
    nb = BLK[ver]; raw = raw_modules(ver) // 8; nshort = nb - raw % nb; slen = raw // nb
    blocks, k = [], 0
    for i in range(nb):
        dat = cw[k:k + slen - deg + (0 if i < nshort else 1)]; k += len(dat)
        e = rem(dat)
        if i < nshort: dat = dat + [0]
        blocks.append(dat + e)
    final = []
    for i in range(len(blocks[0])):
        for j, b in enumerate(blocks):
            if i != slen - deg or j >= nshort: final.append(b[i])

    size = ver * 4 + 17
    M = [[False] * size for _ in range(size)]; F = [[False] * size for _ in range(size)]
    def setf(x, y, d): M[y][x] = d; F[y][x] = True
    for i in range(size): setf(6, i, i % 2 == 0); setf(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x, y = cx + dx, cy + dy
                if 0 <= x < size and 0 <= y < size: setf(x, y, max(abs(dx), abs(dy)) not in (2, 4))
    if ver > 1:
        n = ver // 7 + 2; step = (ver * 4 + n * 2 + 1) // (n * 2 - 2) * 2
        pos = [6]; p = size - 7
        for _ in range(n - 1): pos.insert(1, p); p -= step
        for i in pos:
            for j in pos:
                if (i == 6 and j == 6) or (i == 6 and j == pos[-1]) or (i == pos[-1] and j == 6): continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3): setf(i + dx, j + dy, max(abs(dx), abs(dy)) != 1)
    def fmt(mask):
        d = (0 << 3) | mask; r = d                       # error correction M = 0
        for _ in range(10): r = (r << 1) ^ ((r >> 9) * 0x537)
        b = ((d << 10) | r) ^ 0x5412; bit = lambda i: (b >> i) & 1 == 1
        for i in range(6): setf(8, i, bit(i))
        setf(8, 7, bit(6)); setf(8, 8, bit(7)); setf(7, 8, bit(8))
        for i in range(9, 15): setf(14 - i, 8, bit(i))
        for i in range(8): setf(size - 1 - i, 8, bit(i))
        for i in range(8, 15): setf(8, size - 15 + i, bit(i))
        setf(8, size - 8, True)
    fmt(0)
    if ver >= 7:
        r = ver
        for _ in range(12): r = (r << 1) ^ ((r >> 11) * 0x1F25)
        b = (ver << 12) | r
        for i in range(18):
            d = (b >> i) & 1 == 1; a = size - 11 + i % 3; c = i // 3
            setf(a, c, d); setf(c, a, d)
    i = 0; right = size - 1
    while right >= 1:
        if right == 6: right = 5
        for vert in range(size):
            for j in range(2):
                x = right - j; up = ((right + 1) & 2) == 0; y = size - 1 - vert if up else vert
                if not F[y][x] and i < len(final) * 8:
                    M[y][x] = (final[i >> 3] >> (7 - (i & 7))) & 1 == 1; i += 1
        right -= 2
    mask = 0
    for y in range(size):
        for x in range(size):
            if not F[y][x] and (x + y) % 2 == 0: M[y][x] = not M[y][x]
    fmt(mask)
    return M


PC_URL = 'https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/'

def newer_pc():
    """1.20: ask GitHub (once, at start, 3 s at most) if there is a newer PC version. Only reads the first 4 KB
    (the VERSION line). Offline, slow or anything odd: just ''. Never downloads or changes anything."""
    if LOCAL: return ''
    try:
        rq = urllib.request.Request('https://raw.githubusercontent.com/ldijkman/Tasmota-android-test/main/pc/scan-control.py',
                                    headers={'Range': 'bytes=0-4095', 'User-Agent': 'scan-control/' + VERSION})
        with urllib.request.urlopen(rq, timeout=3) as r: head = r.read(4096)
        m = re.search(rb"^VERSION = '(\d+(?:\.\d+)*)'", head, re.M)
        if not m: return ''
        new = m.group(1).decode(); num = lambda v: tuple(int(x) for x in v.split('.'))
        return new if num(new) > num(VERSION) else ''
    except Exception:
        return ''

ART_SCAN = ["███████╗ ██████╗ █████╗ ███╗   ██╗", "██╔════╝██╔════╝██╔══██╗████╗  ██║", "███████╗██║     ███████║██╔██╗ ██║",
            "╚════██║██║     ██╔══██║██║╚██╗██║", "███████║╚██████╗██║  ██║██║ ╚████║", "╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═══╝"]
ART_CTRL = [" ██████╗ ██████╗ ███╗   ██╗████████╗██████╗  ██████╗ ██╗", "██╔════╝██╔═══██╗████╗  ██║╚══██╔══╝██╔══██╗██╔═══██╗██║",
            "██║     ██║   ██║██╔██╗ ██║   ██║   ██████╔╝██║   ██║██║", "██║     ██║   ██║██║╚██╗██║   ██║   ██╔══██╗██║   ██║██║",
            "╚██████╗╚██████╔╝██║ ╚████║   ██║   ██║  ██║╚██████╔╝███████╗", " ╚═════╝ ╚═════╝ ╚═╝  ╚═══╝   ╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚══════╝"]
ART_LAMP = ["....yyy....", "..yyyyyyy..", ".yyyywyyyy.", ".yyywwwyyy.", "yyyyywyyyyy", "yyyyyyyyyyy",
            ".yyyyyyyyy.", "..yyyyyyy..", "...ooooo...", "...ggggg...", "...ooooo...", "....ggg...."]
ART_RGB = {'y': (255, 200, 61), 'w': (255, 246, 213), 'o': (201, 138, 26), 'g': (138, 138, 138)}

def ts_hijack():
    """1.22: Linux with --accept-routes on a PC at home: when another Tailscale device advertises the home network,
    table 52 sends the switches into tailscale0 and none is reachable (Lubèrth's PC, 16 Dec 2026)"""
    if not sys.platform.startswith('linux') or not shutil.which('ip'): return False
    try:
        me = local_ip(); p = me.split('.')
        if len(p) != 4 or not ipaddress.ip_address(me).is_private: return False
        probe = '.'.join(p[:3] + ['1' if p[3] != '1' else '2'])
        out = subprocess.run(['ip', 'route', 'get', probe], capture_output=True, text=True, timeout=2).stdout
        return 'tailscale0' in out
    except Exception:
        return False

def ts_line(port, color):
    """1.21: the Tailscale state for the start screen: the address for away from home, or how to switch it on"""
    try: t = json.loads(ts_info())
    except Exception: t = {}
    red, grey, end = ('\033[1;97;101m', '\033[90m', '\033[0m') if color else ('', '', '')
    if t.get('ip') and ts_hijack():
        return '%s takes over your home network! %s %s(see below)%s' % (red, end, grey, end)
    if t.get('ip'): return 'http://%s:%d/  %saway from home%s' % (t['ip'], port, grey, end)
    if t.get('installed'):
        how = 'sudo tailscale up' if sys.platform.startswith('linux') else 'switch it on in the Tailscale app'
        return '%s off %s %s(%s)%s' % (red, end, grey, how, end)
    return '%snot installed (only needed away from home: tailscale.com)%s' % (grey, end)

def art_ok():
    """1.20: the big start screen only in a real colour terminal that can print the block characters"""
    if not ansi_ok(): return False
    try: ('█╗═▀▄·→').encode(sys.stdout.encoding or 'ascii'); return True
    except Exception: return False

def art_lamp():
    """the amber lamp as 6 lines of half blocks (2 pixels per character, square pixels)"""
    out = []
    for r in range(0, len(ART_LAMP), 2):
        line = ''
        for c in range(len(ART_LAMP[0])):
            t, b = ART_RGB.get(ART_LAMP[r][c]), ART_RGB.get(ART_LAMP[r + 1][c])
            if t and b: line += '\033[38;2;%d;%d;%dm\033[48;2;%d;%d;%dm▀\033[0m' % (t + b)
            elif t: line += '\033[38;2;%d;%d;%dm▀\033[0m' % t
            elif b: line += '\033[38;2;%d;%d;%dm▄\033[0m' % b
            else: line += ' '
        out.append(line)
    return out

def art_banner(info):
    """1.20: big SCAN & CONTROL in amber → orange with a dim shadow, then the lamp next to the info lines (like neofetch)"""
    def row(txt, i, n=12):
        a, b, t = (255, 214, 90), (255, 110, 20), i / (n - 1)
        rgb = tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))
        o, last = '', None
        for ch in txt:
            c = '\033[38;2;107;74;28m' if ch in '╗╔╝╚║═' else '\033[38;2;%d;%d;%dm' % rgb
            if ch != ' ' and c != last: o += c; last = c
            o += ch
        return o + '\033[0m'
    print()
    for i, l in enumerate(ART_SCAN):
        print(row(l, i) + ('  \033[38;2;255;190;70m&\033[0m' if i == 2 else '') + ('   \033[90mShelly · Tasmota · Hue · IKEA · OpenBeken\033[0m' if i == 4 else ''))
    for i, l in enumerate(ART_CTRL): print(row(l, i + 6))
    print('\033[90m  GPL-3.0 · Dirk Lubèrth Dijkman, with Claude\033[0m\n')
    lamp = art_lamp()
    for i in range(max(len(lamp), len(info))):
        k, v = info[i] if i < len(info) else ('', '')
        print('%s  %s' % (lamp[i] if i < len(lamp) else ' ' * 11, ('\033[38;2;240;166;48m%-11s\033[0m %s' % (k, v)) if k else ''))
    print()

def ansi_ok():
    """Colours in this terminal? Not when piped, not with NO_COLOR, not on Windows 7/8 (no ANSI there)."""
    if os.environ.get('NO_COLOR') or not sys.stdout.isatty(): return False
    if os.name == 'nt':
        try:
            if sys.getwindowsversion().major < 10: return False
            os.system('')          # switches the Windows 10/11 console to ANSI colours
        except Exception: return False
    return True

def qr_terminal(text):
    """The QR code with half blocks, black on white (ANSI colours), so it scans on dark and light terminals."""
    m = qr_matrix(text); n = len(m); q = 2
    g = [[False] * (n + 2 * q) for _ in range(n + 2 * q)]
    for y in range(n):
        for x in range(n): g[y + q][x + q] = m[y][x]
    if len(g) % 2: g.append([False] * len(g[0]))
    out = []
    for y in range(0, len(g), 2):
        line = ''
        for x in range(len(g[0])):
            top, bot = g[y][x], g[y + 1][x]                # dark = printed (black on a white background)
            line += '█' if top and bot else '▀' if top else '▄' if bot else ' '
        out.append('\033[30;47m' + line + '\033[0m')
    return '\n'.join(out)


MANIFEST = json.dumps({
    'name': 'Shelly & Tasmota Scan & Control', 'short_name': 'Scan & Control', 'start_url': '/', 'scope': '/',
    'display': 'standalone', 'background_color': '#0e1525', 'theme_color': '#0e1525',
    'icons': [{'src': '/icon-%d.png' % n, 'sizes': '%dx%d' % (n, n), 'type': 'image/png', 'purpose': 'any'} for n in (180, 192, 512)]})
SW_JS = "self.addEventListener('install', e => self.skipWaiting());\nself.addEventListener('fetch', e => {});\n"
_icons = {}


def icon_png(n):
    """The app icon (amber bulb on dark blue) as a PNG, drawn here: no picture files needed."""
    if n in _icons: return _icons[n]
    k = n / 64.0; rows = []
    def inside(x, y):   # x, y in 0..64
        if (x - 32) ** 2 + (y - 26) ** 2 <= 14 ** 2: return 1       # bulb
        if 24 <= x <= 40 and 34 <= y <= 43: return 1                 # neck
        if 25 <= x <= 39 and 46 <= y <= 51: return 1                 # base
        return 0
    sub = (0.25, 0.75)
    for py in range(n):
        row = bytearray(b'\0')
        for px in range(n):
            c = sum(inside((px + a) / k, (py + b) / k) for a in sub for b in sub) / 4.0
            row += bytes((int(14 + (240 - 14) * c), int(21 + (166 - 21) * c), int(37 + (48 - 37) * c)))
        rows.append(bytes(row))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(b''.join(rows), 9)) + chunk(b'IEND', b''))
    _icons[n] = png
    return png


def qr_svg(text, px=8):
    m = qr_matrix(text); n = len(m); q = 4; s = (n + 2 * q) * px
    rects = ''.join('<rect x="%d" y="%d" width="%d" height="%d"/>' % ((x + q) * px, (y + q) * px, px, px)
                    for y in range(n) for x in range(n) if m[y][x])
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" shape-rendering="crispEdges">'
            '<rect width="100%%" height="100%%" fill="#fff"/><g fill="#000">%s</g></svg>' % (s, s, s, s, rects))


# ---------- the little web server ----------
class Handler(BaseHTTPRequestHandler):
    server_version = 'ScanControlPC/' + VERSION

    def log_message(self, *a): pass

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def send(self, code, body, ctype='application/json; charset=utf-8'):
        if isinstance(body, str): body = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff')
        try:
            self.end_headers(); self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass   # the browser closed the request early (reload, closed window): nothing to do

    def local(self): return self.client_address[0] in ('127.0.0.1', '::1', '::ffff:127.0.0.1')

    def okhost(self):
        """This PC: only by its own name (guards against DNS tricks). Other devices (--lan): only with the PIN cookie."""
        if self.local(): return self.headers.get('Host', '').split(':')[0] in ('127.0.0.1', 'localhost')
        return LAN and session_ok(self.headers.get('Cookie'))

    def pin_page(self, err=''):
        self.send(200, PIN_PAGE.replace('%ERR%', err), 'text/html; charset=utf-8')

    def do_GET(self):
        path = self.path.split('?')[0].split('#')[0]
        if path == '/manifest.json': return self.send(200, json.dumps(dict(json.loads(MANIFEST), house=house_card(self.connection.getsockname()[0]))), 'application/manifest+json')   # browsers fetch these without the PIN cookie
        if path in ('/icon-180.png', '/icon-192.png', '/icon-512.png'): return self.send(200, icon_png(int(path[6:9])), 'image/png')
        if path == '/favicon.ico': return self.send(200, icon_png(64), 'image/png')   # 1.28: browsers ask for it (was a 404 in the console)
        if path == '/sw.js': return self.send(200, SW_JS, 'text/javascript; charset=utf-8')
        if path.startswith('/api/hist'):   # 1.17: the house log
            qs = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            ok = self.okhost() and self.headers.get('X-PC-Token') == TOKEN
            if not ok and LAN and not self.local() and 'pin' in qs:   # the Android app on another phone: the house server PIN
                ip = self.client_address[0]; f = _fails.get(ip, [0, 0])
                if time.time() < f[1]: return self.send(429, '{"err":"Too many tries. Wait a minute."}')
                if pin_ok(qs['pin'][0]): _fails.pop(ip, None); ok = True
                else:
                    f[0] += 1
                    if f[0] >= 5: f[:] = [0, time.time() + 60]
                    _fails[ip] = f
                    return self.send(403, '{"err":"Wrong PIN."}')
            if not ok: return self.send(403, '{"err":"forbidden"}')
            try: code, ctype, body = hist_api(path, qs)
            except Exception as e: code, ctype, body = 500, 'application/json', json.dumps({'err': exc_text(e)})
            return self.send(code, body, ctype)
        if not self.okhost():
            if LAN and not self.local() and path in ('/', '/index.html'): return self.pin_page()
            return self.send(403, 'Forbidden', 'text/plain')
        if path == '/qr.svg' and LAN and self.local():
            try:
                i = int((urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '').get('i') or ['0'])[0])
                u = lan_addresses(self.server.server_address[1])[i].split()[0]
                return self.send(200, qr_svg(u), 'image/svg+xml')
            except Exception:
                return self.send(404, 'Not found', 'text/plain')
        if path == '/api/lan' and LAN and self.local():
            if self.headers.get('X-PC-Token') != TOKEN: return self.send(403, '{}')
            return self.send(200, json.dumps(lan_addresses(self.server.server_address[1])))
        if path == '/api/store':
            if not LAN or self.headers.get('X-PC-Token') != TOKEN: return self.send(403, '{}')
            k = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '').get('k')   # 1.35: only one part (tas_lsc, asked every 5 s)
            with _slock: return self.send(200, json.dumps({x: _store[x] for x in k if x in _store} if k else _store))
        if path in ('/', '/index.html'): return self.send(200, FILES['index.html'], 'text/html; charset=utf-8')
        if path == '/pc-bridge.js': return self.send(200, BRIDGE_JS, 'text/javascript; charset=utf-8')
        if path == '/thermostat-script.js' and 'thermostat-script.js' in FILES:
            return self.send(200, FILES['thermostat-script.js'], 'text/javascript; charset=utf-8')
        if path == '/api/ts':
            if self.headers.get('X-PC-Token') != TOKEN: return self.send(403, '{}')
            return self.send(200, ts_info())
        if path == '/api/wifi':
            if self.headers.get('X-PC-Token') != TOKEN: return self.send(403, '{}')
            return self.send(200, wifi_info())
        if path.startswith('/img/'):   # pictures the app links to: from the website
            return self.redirect('https://ldijkman.github.io/Tasmota-android-test' + path)
        self.send(404, 'Not found', 'text/plain')

    def login(self):
        ip = self.client_address[0]; f = _fails.get(ip, [0, 0])
        if time.time() < f[1]: return self.pin_page('Too many tries. Wait a minute.')
        try:
            n = min(int(self.headers.get('Content-Length') or 0), 200)
            pin = (urllib.parse.parse_qs(self.rfile.read(n).decode('utf-8', 'replace')).get('pin') or [''])[0].strip()
        except Exception:
            pin = ''
        if not pin_ok(pin):
            f[0] += 1
            if f[0] >= 5: f[:] = [0, time.time() + 60]
            _fails[ip] = f
            return self.pin_page('Wrong PIN.')
        _fails.pop(ip, None)
        self.send_response(303)
        self.send_header('Set-Cookie', 'sc_lan=%s; Max-Age=31536000; Path=/; HttpOnly; SameSite=Strict' % new_session())
        self.send_header('Location', '/'); self.send_header('Content-Length', '0'); self.end_headers()
        print('A new device entered the PIN:', ip)

    def redirect(self, url):
        self.send_response(302); self.send_header('Location', url); self.send_header('Content-Length', '0'); self.end_headers()

    def do_POST(self):
        if self.path == '/login' and LAN and not self.local(): return self.login()
        if self.path == '/api/quit':   # 1.43: --stop, or a newer version takes over: only this PC, with the key out of run.json or the page's own token
            if not self.local() or not self.okhost() or not (hmac.compare_digest(self.headers.get('X-Quit') or '', QUIT) or hmac.compare_digest(self.headers.get('X-PC-Token') or '', TOKEN)): return self.send(403, '{"ok":false,"body":"forbidden"}')
            _srv['quit'] = True
            if _srv['s']: threading.Timer(0.3, _srv['s'].shutdown).start()
            return self.send(200, '{"ok":true,"body":""}')
        if not self.okhost() or self.headers.get('X-PC-Token') != TOKEN: return self.send(403, '{"ok":false,"body":"forbidden"}')
        try:
            n = int(self.headers.get('Content-Length') or 0)
            q = json.loads(self.rfile.read(n) or b'{}')
        except Exception:
            return self.send(400, '{"ok":false,"body":"bad request"}')
        if self.path == '/api/get': r = do_get(str(q.get('url', '')))
        elif self.path == '/api/post': r = do_get(str(q.get('url', '')), str(q.get('body') or '{}'))
        elif self.path == '/api/scan': r = do_scan(q.get('range', ''), q.get('hints', ''))
        elif self.path == '/api/netscan': r = do_netscan(str(q.get('range', '')))
        elif self.path == '/api/ikea': r = ikea_request(str(q.get('ip', '')), q.get('method'), str(q.get('path', '')), q.get('body') or None)
        elif self.path == '/api/ikeapairstart': r = ikea_pair_start(str(q.get('ip', '')))
        elif self.path == '/api/ikeapairfinish': r = ikea_pair_finish(str(q.get('ip', '')))
        elif self.path == '/api/ikeafind': r = ikea_find(str(q.get('prefix', '')))
        elif self.path == '/api/ikealisten': r = ikea_listen(str(q.get('ip', '')), q.get('sec') or 60)
        elif self.path == '/api/ikeastream':   # only this PC's own page runs the button actions (not phones via --lan: actions would run twice)
            if not self.local(): return self.send(403, '{"ok":false,"body":"this PC only"}')
            r = ikea_stream_set(str(q.get('ip', '')), bool(q.get('on')))
        elif self.path == '/api/ikeaev':
            if not self.local(): return self.send(403, '{"ok":false,"body":"this PC only"}')
            try: since = int(q.get('since', -1))
            except Exception: since = -1
            return self.send(200, json.dumps(ikea_events(since)))
        elif self.path == '/api/wiz': r = wiz_request(str(q.get('ip', '')), str(q.get('json') or ''))
        elif self.path == '/api/wizfind': r = wiz_find()
        elif self.path == '/api/wizcfg': wiz_cfg_set(q); r = {'ok': True, 'body': ''}
        elif self.path == '/api/rules': r = {'ok': True, 'body': json.dumps(rules_api(bool(q.get('read'))))}
        elif self.path == '/api/wizauto': wiz_auto_set(q.get('m'), q.get('ip'), q.get('end')); r = {'ok': True, 'body': ''}
        elif self.path == '/api/wizhas': r = {'ok': True, 'body': 'yes' if wiz_has_key() else 'no'}
        elif self.path == '/api/wizkey': r = {'ok': True, 'body': wiz_key_set(str(q.get('text') or ''))}
        elif self.path == '/api/wizkeyurl': r = {'ok': True, 'body': json.dumps({'r': wiz_key_url(str(q.get('url') or ''))})}
        elif self.path == '/api/tapo': r = tapo_request(str(q.get('ip', '')), str(q.get('proto') or ''), str(q.get('json') or '{}'))
        elif self.path == '/api/tapofind': r = tapo_find(str(q.get('prefix', '')))
        elif self.path == '/api/tapoprobe': r = tapo_probe(str(q.get('ip', '')))
        elif self.path == '/api/tapoacct': r = {'ok': True, 'body': tapo_set_creds(str(q.get('email') or ''), str(q.get('pw') or ''))}
        elif self.path == '/api/tapoacctset': r = {'ok': True, 'body': 'yes' if tapo_has() else 'no'}
        elif self.path.startswith(('/api/lsc', '/api/tuya')): r = lsc_api(self.path, q) or {'ok': False, 'body': 'unknown'}   # 1.35: LSC / Tuya
        elif self.path == '/api/ikeawhere': r = ikea_where(str(q.get('ip', '')))
        elif self.path == '/api/ikeapaired':
            h = IKEA.get(ikea_at(str(q.get('ip', '')))) or {}; r = {'ok': True, 'body': 'yes' if h.get('tok') and h.get('pin') else 'no'}
        elif self.path == '/api/ikeaforget':
            ikea_forget(str(q.get('ip', ''))); r = {'ok': True, 'body': ''}
        elif self.path == '/api/auth':
            AUTH.clear(); AUTH.update({str(k): str(v) for k, v in q.items() if v}); auth_save()
            r = {'ok': True, 'body': ''}
        elif self.path == '/api/tsset': r = ts_set(bool(q.get('on')))
        elif self.path == '/api/house':   # 1.41: on, off, PIN: only from this PC's own page
            if not self.local(): return self.send(403, '{"ok":false,"body":"this PC only"}')
            try: r = {'ok': True, 'body': json.dumps(house_set(q))}
            except Exception as e: r = {'ok': False, 'body': str(e)}
        elif self.path == '/api/histcfg': hist_cfg_set(q); r = {'ok': True, 'body': ''}
        elif self.path == '/api/scene' and LAN:   # run a scene here, all brands, without a page
            try: x = scene_run(str(q.get('id') or '')); print(scene_text(x)); x.pop('why'); r = {'ok': True, 'body': json.dumps(x)}
            except Exception as e: r = {'ok': False, 'body': str(e.args[0] if e.args else e)}
        elif self.path == '/api/store' and LAN:
            with _slock:
                if q.get('all'): _store.clear()
                for k, v in (q.get('set') or {}).items():
                    if v is None: _store.pop(str(k), None)
                    else: _store[str(k)] = str(v)
                store_save()
            r = {'ok': True, 'body': ''}
        else: return self.send(404, '{"ok":false,"body":"unknown"}')
        self.send(200, json.dumps(r))


def open_window(url):
    """An app-like window (Chrome/Chromium/Edge --app) if available, else the normal browser."""
    cands = ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'msedge', 'brave-browser']
    if platform.system() == 'Windows':
        for base in (os.environ.get('PROGRAMFILES(X86)', ''), os.environ.get('PROGRAMFILES', ''), os.environ.get('LOCALAPPDATA', '')):
            cands += [os.path.join(base, 'Microsoft', 'Edge', 'Application', 'msedge.exe'), os.path.join(base, 'Google', 'Chrome', 'Application', 'chrome.exe')]
    for c in cands:
        exe = shutil.which(c) or (c if os.path.isfile(c) else None)
        if exe:
            try:
                # 1.16: start the browser detached, so Ctrl+C or closing this terminal never takes the user's other browser windows with it
                kw = {'creationflags': 0x00000008 | 0x00000200} if os.name == 'nt' else {'start_new_session': True}   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
                # 1.26: --disable-gpu (the window stayed white after the screen went off at night). 1.23: keep drawing the window when Chrome thinks it is covered (Linux: after hours or the screen saver it stayed white; flags only count when this start launches the browser)
                subprocess.Popen([exe, '--app=' + url, '--window-size=460,900', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding', '--disable-gpu'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **kw)
                return
            except Exception:
                pass
    webbrowser.open(url)


BOLD = '' if os.name == 'nt' else '1;'   # 1.25: Windows consoles draw bold black as dark grey (unreadable on the green badge)


class Indent:
    """1.32: stdout that puts 4 spaces at the start of every line (only on a terminal, not in logs or pipes)"""
    def __init__(self, f): self.f = f; self.bol = True
    def write(self, t):
        if not t: return 0
        out = []
        for ch in str(t).splitlines(True):
            if self.bol and ch not in ('\n', '\r\n'): out.append('    ')
            out.append(ch); self.bol = ch.endswith('\n')
        self.f.write(''.join(out)); return len(t)
    def flush(self): self.f.flush()
    def __getattr__(self, k): return getattr(self.f, k)


# ---------- TP-Link Tapo / Kasa (PC 29.45; same as Tapo.java in the Android app) ----------
# KLAP (Tapo, and Kasa with newer firmware): http port 80, /app/handshake1 + /app/handshake2 prove both sides know the
# TP-Link account (hashed), then every message is AES-128-CBC encrypted and signed (/app/request?seq=N), like python-kasa.
# "xor" = older Kasa on tcp 9999, no password. The older RSA "AES" login and TP-Link's UDP discovery are not done here
# (the Android app has them); KLAP covers the common plugs (P100/P110/P115). The account stays in ~/.scan-control/tapo.json.
TAPOF = os.path.join(CACHE, 'tapo.json')
TAPO = {'u': '', 'p': ''}
_TAPO_SESS = {}   # ip -> dict(key, iv, sig, seq, cookie, until, who)
_TAPO_BAD = {}    # ip -> time of a refused login (ask again after 5 minutes)
_TAPO_UUID = base64.b64encode(str(uuid.uuid4()).encode()).decode()
_TAPO_WRONG = 'the TP-Link email or password is wrong (or not saved yet)'


def tapo_load():
    try:
        with open(TAPOF, encoding='utf-8') as f: d = json.load(f)
        TAPO['u'] = str(d.get('u') or ''); TAPO['p'] = str(d.get('p') or '') if TAPO['u'] else ''
    except Exception: pass


def tapo_has(): return bool(TAPO['u'])


def tapo_set_creds(email, pw):
    u = (email or '').strip()
    if not u:
        TAPO['u'] = ''; TAPO['p'] = ''; _TAPO_SESS.clear(); _TAPO_BAD.clear()
        try: os.remove(TAPOF)
        except Exception: pass
        return 'removed'
    if '@' not in u or len(u) > 120 or not pw or len(pw) > 120: return 'bad'
    TAPO['u'] = u; TAPO['p'] = pw; _TAPO_SESS.clear(); _TAPO_BAD.clear()
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(TAPOF, 'w', encoding='utf-8') as f: json.dump({'u': u, 'p': pw}, f)
        if os.name != 'nt': os.chmod(TAPOF, 0o600)
    except Exception: pass
    return 'ok'


def _t_md5(b): return hashlib.md5(b).digest()
def _t_sha1(b): return hashlib.sha1(b).digest()
def _t_sha256(*p):
    h = hashlib.sha256()
    for x in p: h.update(x)
    return h.digest()


def _t_auth_hash(v, u, p):
    u = u.encode(); p = p.encode()
    return _t_md5(_t_md5(u) + _t_md5(p)) if v == 1 else _t_sha256(_t_sha1(u) + _t_sha1(p))


def _t_post(ip, path, body, cookie, timeout, as_json=False):
    c = httpclient.HTTPConnection(ip, 80, timeout=timeout)
    try:
        hd = {'Content-Type': 'application/json' if as_json else 'application/octet-stream'}
        if as_json: hd['requestByApp'] = 'true'; hd['Accept'] = 'application/json'
        if cookie: hd['Cookie'] = cookie
        c.request('POST', path, body, hd)
        r = c.getresponse(); data = r.read(200000)
        ck = None; sc = r.getheader('Set-Cookie')
        if sc:
            for part in sc.split(';'):
                t = part.strip()
                if t.startswith('TP_SESSIONID='): ck = t
                elif t.startswith('SESSIONID='): ck = 'TP_' + t
        return r.status, data, ck
    finally: c.close()


def _t_handshake(ip):
    local = secrets.token_bytes(16)
    st, body, ck = _t_post(ip, '/app/handshake1', local, None, 4)
    if st != 200 or len(body) != 48: raise RuntimeError('not a KLAP device (old firmware: use the Android app)')
    remote, server = body[:16], body[16:48]
    cand = []
    if TAPO['u']: cand += [(2, TAPO['u'], TAPO['p'], 'account'), (1, TAPO['u'], TAPO['p'], 'account')]
    cand += [(2, '', '', 'blank'), (1, '', '', 'blank'), (2, 'test@tp-link.net', 'test', 'default'), (1, 'kasa@tp-link.net', 'kasaSetup', 'default')]
    for v, u, p, who in cand:
        ah = _t_auth_hash(v, u, p)
        want = _t_sha256(local, ah) if v == 1 else _t_sha256(local, remote, ah)
        if not hmac.compare_digest(want, server): continue
        h2 = _t_sha256(remote, ah) if v == 1 else _t_sha256(remote, local, ah)
        st2, _b, _c = _t_post(ip, '/app/handshake2', h2, ck, 4)
        if st2 != 200: raise RuntimeError('handshake2 %d' % st2)
        ls = local + remote + ah; ivf = _t_sha256(b'iv', ls)
        return {'key': _t_sha256(b'lsk', ls)[:16], 'iv': ivf[:12],
                'seq': int.from_bytes(ivf[-4:], 'big', signed=True),
                'sig': _t_sha256(b'ldk', ls)[:28], 'cookie': ck, 'who': who, 'until': time.time() + 20 * 3600}
    raise PermissionError(_TAPO_WRONG)


def _t_session(ip, fresh):
    s = _TAPO_SESS.get(ip)
    if fresh or (s and time.time() > s['until']): _TAPO_SESS.pop(ip, None); s = None
    if s is None and not fresh:
        t = _TAPO_BAD.get(ip)
        if t and time.time() - t < 300: raise PermissionError(_TAPO_WRONG)
    if s: return s
    try: s = _t_handshake(ip)
    except PermissionError: _TAPO_BAD[ip] = time.time(); raise
    _TAPO_SESS[ip] = s; _TAPO_BAD.pop(ip, None)
    return s


def _t_once(ip, s, msg):
    s['seq'] += 1
    sq = (s['seq'] & 0xFFFFFFFF).to_bytes(4, 'big'); iv16 = s['iv'] + sq
    ct = Aes(s['key']).cbc(iv16, msg)
    body = _t_sha256(s['sig'], sq, ct) + ct
    st, data, _c = _t_post(ip, '/app/request?seq=%d' % s['seq'], body, s['cookie'], 5)
    if st != 200 or len(data) <= 32: raise RuntimeError('session %d' % st)
    return Aes(s['key']).uncbc(iv16, data[32:]).decode('utf-8')


def _t_stamp(js):
    try:
        o = json.loads(js)
        if isinstance(o, dict) and 'method' in o:
            o.setdefault('request_time_milis', int(time.time() * 1000))
            o.setdefault('terminal_uuid', _TAPO_UUID)
            return json.dumps(o, separators=(',', ':'))
    except Exception: pass
    return js


def _t_xor(ip, js, timeout=4):
    p = js.encode(); e = bytearray(len(p)); k = 171
    for i, b in enumerate(p): k ^= b; e[i] = k
    with socket.create_connection((ip, 9999), timeout) as so:
        so.settimeout(timeout)
        so.sendall(struct.pack('>I', len(e)) + bytes(e))
        hd = b''
        while len(hd) < 4: hd += so.recv(4 - len(hd))
        n = struct.unpack('>I', hd)[0]
        if n > 200000: raise RuntimeError('bad answer')
        buf = b''
        while len(buf) < n: buf += so.recv(n - len(buf))
    out = bytearray(n); k = 171
    for i in range(n): c = buf[i]; out[i] = k ^ c; k = c
    return bytes(out).decode('utf-8')


def tapo_request(ip, proto, js):
    if not ikea_ip_ok(ip): return {'ok': False, 'body': 'not a home network address'}
    if proto == 'xor':
        try: return {'ok': True, 'body': _t_xor(ip, js)}
        except Exception as e: return {'ok': False, 'body': str(e)}
    msg = _t_stamp(js).encode()
    try:
        try: return {'ok': True, 'body': _t_once(ip, _t_session(ip, False), msg)}
        except PermissionError: raise
        except Exception: return {'ok': True, 'body': _t_once(ip, _t_session(ip, True), msg)}
    except Exception as e: return {'ok': False, 'body': str(e)}


def _t_open(ip, port, timeout=0.6):
    try:
        with socket.create_connection((ip, port), timeout): return True
    except Exception: return False


def tapo_probe_one(ip):
    """{ip, p, auth, who, enc, f, info} or None"""
    if not ikea_ip_ok(ip): return None
    o = {'ip': ip}
    if _t_open(ip, 80, 0.9):
        try:
            s = _t_session(ip, True)
            o.update({'p': 'klap', 'auth': True, 'who': s['who'], 'enc': 'klap'})
            a = json.loads(_t_once(ip, s, _t_stamp('{"method":"get_device_info"}').encode()))
            if a.get('error_code', -1) == 0 and 'result' in a:
                o['f'] = 'tapo'; o['info'] = a['result']; return o
            a = json.loads(_t_once(ip, s, b'{"system":{"get_sysinfo":{}}}'))
            o['f'] = 'kasa'; o['info'] = a['system']['get_sysinfo']; return o
        except PermissionError:
            o.update({'p': 'klap', 'auth': False}); return o
        except Exception: pass
    if _t_open(ip, 9999, 0.9):
        try:
            j = json.loads(_t_xor(ip, '{"system":{"get_sysinfo":{}}}', 3))
            o.update({'p': 'xor', 'auth': True, 'f': 'kasa', 'info': j['system']['get_sysinfo']}); return o
        except Exception: pass
    return None


def tapo_probe(ip):
    if not ikea_ip_ok(ip): return {'ok': True, 'body': json.dumps({'dev': None})}
    try: d = tapo_probe_one(ip)
    except Exception: d = None
    return {'ok': True, 'body': json.dumps({'dev': d})}


def tapo_find(prefix):
    if not re.fullmatch(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.', prefix or '') or not ikea_ip_ok(prefix + '1'):
        return {'ok': False, 'body': 'bad range'}
    def scan(i):
        ip = prefix + str(i)
        k = _t_open(ip, 80, 0.6); x = (not k) and _t_open(ip, 9999, 0.6)
        if not k and not x: return None
        if k:
            try:
                st, body, _c = _t_post(ip, '/app/handshake1', secrets.token_bytes(16), None, 2.5)
                if st != 200 or len(body) != 48: return None   # old-AES or blocked firmware: the Android app handles those
            except Exception: return None
        try: return tapo_probe_one(ip)
        except Exception: return None
    with cf.ThreadPoolExecutor(48) as ex:
        devs = [d for d in ex.map(scan, range(1, 255)) if d]
    return {'ok': True, 'body': json.dumps({'devs': devs})}


# ---------- scenes run by the house server itself (PC 1.37, Rules step 1; does the same as runScene / sceneLight in the app page) ----------
# Everything comes out of the shared setup (_store, the tas_… keys the app pages save there), so no page has to be open.
# A scene: {id, name, acts: {key: 'on'|'off'}, lv: {key: {b: 1-100 %, c: '#rrggbb', w: warmth 0-100}}, others: switch the rest off, timers: ''|'pause'|'resume'}
# Keys: '<host>' or '<host>#<relay>' (Tasmota, Shelly, OpenBeken), hue:<lamp>, ikea:<id>, wiz:<mac>, tapo:<mac>, lsc:<id>.
# govee: and snf: (Sonoff with eWeLink firmware) only exist in the Android app: named in 'skipped'.
_SH_NS = {'switch': 'Switch', 'cct': 'CCT', 'rgbcct': 'RGBCCT', 'rgb': 'RGB', 'rgbw': 'RGBW', 'light': 'Light'}
_SCENE_BUSY = set()
_SCENE_L = threading.Lock()


def _st_json(k, d):
    with _slock: v = _store.get(k)
    try: r = json.loads(v) if v else d
    except Exception: return d
    return r if isinstance(r, type(d)) else d


def scene_list(): return [s for s in _st_json('tas_scenes', []) if isinstance(s, dict) and s.get('id')]


def _jround(v): return math.floor(float(v) + .5)   # like Math.round in the page (Python rounds .5 to even)
def _clamp(v, a, b): return max(a, min(b, v))


def _hsl(c):
    """'#rrggbb' -> hue 0-360, saturation %, like hexToHsl in the page"""
    r, g, b = _rgb(c); r, g, b = r / 255, g / 255, b / 255; mx, mn = max(r, g, b), min(r, g, b); l = (mx + mn) / 2; h = s = 0
    if mx != mn:
        d = mx - mn; s = d / (2 - mx - mn) if l > .5 else d / (mx + mn)
        h = 60 * ((g - b) / d + (6 if g < b else 0) if mx == r else (b - r) / d + 2 if mx == g else (r - g) / d + 4)
    return _jround(h), _jround(s * 100)


def _rgb(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def _hsv_rgb(h, s, v):
    s /= 100; v /= 100
    def f(n): k = (n + h / 60) % 6; return _jround((v - v * s * max(0, min(k, 4 - k, 1))) * 255)
    return [f(5), f(3), f(1)]


def _scene_lv(lv):
    """Brightness / colour / white of one lamp, checked: {} when there is nothing to set. K = kelvin, 6500 (cool) .. 2200 (warm)."""
    o = {}
    if not isinstance(lv, dict): return o
    b, w = _num(lv.get('b')), _num(lv.get('w'))
    if b is not None: o['b'] = _clamp(_jround(b), 1, 100)
    if re.fullmatch(r'#[0-9a-fA-F]{6}', str(lv.get('c') or '')): o['rgb'] = _rgb(lv['c']); o['h'], o['s'] = _hsl(lv['c'])
    elif w is not None: o['w'] = _clamp(w, 0, 100); o['K'] = _jround(6500 - o['w'] / 100 * 4300)
    return o


def _get_ok(url, body=None):
    r = do_get(url, body)
    if not r['ok']: raise RuntimeError(r['body'])
    try: return json.loads(r['body'] or '{}')
    except Exception: return {}


def _sh_rpc(h, m, **p):
    return _get_ok('http://%s/rpc/%s%s' % (h, m, '?' + '&'.join('%s=%s' % (k, urllib.parse.quote(json.dumps(v, separators=(',', ':')), safe='')) for k, v in p.items()) if p else ''))


def _scene_switch(d, on, L):
    """A saved Tasmota, OpenBeken or Shelly"""
    key = str(d['ip']); h, _, rel = key.partition('#'); mired = _clamp(_jround(1e6 / L['K']), 153, 500) if 'K' in L else None
    if d.get('kind') == 'shelly':
        c = d.get('comp') or 'switch'; lamp = c in _SH_NS and c != 'switch'; k = _clamp(_jround(1e6 / mired), 2700, 6500) if mired else None
        if int(d.get('gen') or 1) < 2:
            if c != 'g1light': _get_ok('http://%s/relay/0?turn=%s' % (h, 'on' if on else 'off')); return
            q = ['turn=' + ('on' if on else 'off')]
            if on and 'b' in L: q.append('brightness=%d' % L['b'])
            elif on and 'rgb' in L: q.append('brightness=100')
            if on and k: q.append('temp=%d' % k)
            _get_ok('http://%s/light/0?%s' % (h, '&'.join(q))); return
        p = {'id': 0, 'on': bool(on)}
        if on and lamp:
            if 'rgb' in L:
                p['brightness'] = L.get('b', 100)
                if c in ('rgb', 'rgbw', 'rgbcct'): p['rgb'] = _hsv_rgb(L['h'], L['s'], 100)
                if c == 'rgbcct': p['mode'] = 'rgb'
            else:
                if 'b' in L: p['brightness'] = L['b']
                if k and c in ('cct', 'rgbcct'): p['ct'] = k
                if k and c == 'rgbcct': p['mode'] = 'cct'
        _sh_rpc(h, _SH_NS.get(c, 'Switch') + '.Set', **p); return
    if not on or not L: cmds = ['Power%s %s' % (rel if rel not in ('', '1') else '', 'ON' if on else 'OFF')]
    elif 'rgb' in L: cmds = ['HSBColor %d,%d,%d' % (L['h'], L['s'], L.get('b', 100))]
    else: cmds = (['Dimmer %d' % L['b']] if 'b' in L else []) + (['CT %d' % mired] if mired else [])
    for x in cmds: _tas_cmd(d, x)


def _tas_cmd(d, cmd):
    pw = str(d.get('pw') or '') or str(_store.get('tas_pw') or '')
    r = _get_ok('http://%s/cm?%scmnd=%s' % (str(d['ip']).split('#')[0], 'user=admin&password=%s&' % urllib.parse.quote(pw, safe='') if pw else '', urllib.parse.quote(cmd, safe='')))
    if isinstance(r, dict) and (r.get('WARNING') or r.get('Command') in ('Unknown', 'Error')): raise RuntimeError(str(r.get('WARNING') or 'does not know ' + cmd.split()[0]))


def _scene_timers(d, on):
    """Pause / resume the schedules inside a Tasmota or a Shelly Gen2+ (the schedules themselves stay there)"""
    if d.get('kind') != 'shelly': _tas_cmd(d, 'Timers %d' % on); return
    h = str(d['ip']).split('#')[0]
    _sh_rpc(h, 'KVS.Set', key='tsc_on', value='1' if on else '0')
    it = _sh_rpc(h, 'KVS.GetMany', match='tsc_t*').get('items') or {}
    for v in ([x.get('value') for x in it] if isinstance(it, list) else [(x or {}).get('value') for x in it.values()]):
        v = str(v or ''); f = v.split('|')   # "E|M|T|D|A|job[|B]", older ones are JSON
        try:
            if v[:1] in '{\\': o = json.loads(re.sub(r'\\+"', '"', v)); f = [str(int(o.get('E') or 0)), '', '', str(o.get('D') or ''), '', '' if o.get('j') is None else str(o['j'])]
            if f[5] != '': _sh_rpc(h, 'Schedule.Update', id=int(f[5]), enable=bool(on and f[0] == '1' and '1' in f[3]))
        except (IndexError, ValueError): pass


def _hue_url(H, path): return 'http://%s/api/%s%s' % (H['ip'], H['key'], path)


def _scene_hue(H, i, lamp, on, L):
    st = lamp.get('state') or {}
    if st.get('reachable') is False: raise RuntimeError('not reachable')
    p = {'on': bool(on)}
    if on and L:
        if 'b' in L: p['bri'] = max(1, _jround(L['b'] / 100 * 254))
        if 'rgb' in L: p['hue'] = min(65535, _jround(L['h'] / 360 * 65535)); p['sat'] = _jround(L['s'] / 100 * 254)
        elif 'K' in L:
            r = ((lamp.get('capabilities') or {}).get('control') or {}).get('ct') or {}
            p['ct'] = _clamp(_jround(1e6 / L['K']), int(r.get('min') or 153), int(r.get('max') or 500))
    r = _get_ok('put:' + _hue_url(H, '/lights/%s/state' % i), json.dumps(p))
    e = next((x['error'] for x in r if isinstance(x, dict) and x.get('error')), None) if isinstance(r, list) else None
    if e: raise RuntimeError(str(e.get('description') or 'the Bridge refused it'))


def _scene_ikea(hub, i, on, L):
    parts = [{'isOn': bool(on)}]
    if on:
        if 'b' in L: parts.append({'lightLevel': L['b']})
        if 'rgb' in L: parts.append({'colorHue': L['h'], 'colorSaturation': 1 if L['s'] >= 100 else L['s'] / 100})
        elif 'K' in L: parts.append({'colorTemperature': L['K']})
    for a in parts:   # one request per kind: the hub refuses them together
        r = ikea_request(hub, 'PATCH', '/v1/devices/' + urllib.parse.quote(i, safe=''), json.dumps([{'attributes': a}]))
        if not r['ok']: raise RuntimeError(r['body'])


def _scene_wiz(x, on, L):
    p = {'state': bool(on)}
    if on:
        if 'b' in L: p['dimming'] = max(10, L['b'])
        if 'rgb' in L: p['r'], p['g'], p['b'] = L['rgb']
        elif 'K' in L: p['temp'] = L['K']
    a = wiz_send_to(str(x['m']).lower(), str(x['ip']), {'method': 'setPilot', 'params': p})
    if a is None: raise RuntimeError('no answer')
    r = json.loads(a)
    if r.get('error') or (r.get('result') or {}).get('success') is False: raise RuntimeError(str((r.get('error') or {}).get('message') or 'refused'))


def _scene_tapo(x, on, L):
    on = bool(on); a = {}
    if on:
        if 'b' in L: a['brightness'] = L['b']
        if 'rgb' in L: a.update(hue=L['h'], saturation=L['s'], color_temp=0)
        elif 'K' in L: a['color_temp'] = L['K']
    if x.get('f') == 'kasa':
        if x.get('k') == 'plug': o = {'system': {'set_relay_state': {'state': int(on)}}}
        elif re.match(r'HS220|KS220|KS230|ES20M|KP405', str(x.get('mod') or ''), re.I):
            o = {'system': {'set_relay_state': {'state': int(on)}}}
            if 'brightness' in a: o['smartlife.iot.dimmer'] = {'set_brightness': {'brightness': a['brightness']}}
        else: o = {'smartlife.iot.smartbulb.lightingservice': {'transition_light_state': dict(a, on_off=int(on), transition_period=0)}}
    else: o = {'method': 'set_device_info', 'params': dict(a, device_on=on)}
    r = tapo_request(str(x['ip']), str(x.get('p') or 'klap'), json.dumps(o))
    if not r['ok']: raise RuntimeError(r['body'])

    def err(v):   # Tapo: error_code on top, Kasa: err_code inside each part of the answer
        if not isinstance(v, dict): return 0
        return v.get('error_code') or v.get('err_code') or next((e for e in map(err, v.values()) if e), 0)
    e = err(json.loads(r['body'] or '{}'))
    if e: raise RuntimeError('TP-Link error %s' % e)


def _scene_lsc(x, on, L):
    i, ip, ver, C = str(x['m']), str(x['ip']), str(x.get('v') or ''), x.get('c') or {}
    dp = lambda rx: next((k for k in C if re.search(rx, str((C[k] or {}).get('c') or ''))), None)
    B, T, CO, W, CD = dp(r'^bright_value(_v2|_1)?$'), dp(r'^temp_value(_v2)?$'), dp(r'^colou?r_data(_v2)?$'), dp(r'^work_mode$'), dp(r'^countdown(_1)?$')
    new = int(dp(r'^switch_led$') or 0) >= 20 or int(dp(r'^bright_value') or 0) >= 20; mx, mn = (1000, 10) if new else (255, 25)
    out = {str(k): bool(on) for k in x.get('sw') or []}; key = lsc_key(i); lamp = B or CO
    if not out: raise RuntimeError('no switch known: add it again')
    now = {}
    if on and lamp and (x.get('t') or L and not ('b' in L and ('rgb' in L or 'K' in L))):
        now = lsc_talk(ip, i, key, ver, None, None, ','.join(k for k in (B, CO, W) if k))['dps']   # what does it show now?
    hx = lambda v, n: format(max(0, _jround(v)), '0%dx' % n)

    def hsv():
        v = str(now.get(CO) or ''); v = v[6:] if len(v) == 14 else v
        try:
            if len(v) == 12: return int(v[:4], 16) % 360, _jround(int(v[4:8], 16) / 10), _jround(int(v[8:], 16) / 10)
            if len(v) == 8: return int(v[:4], 16) % 360, _jround(int(v[4:6], 16) / 2.55), _jround(int(v[6:], 16) / 2.55)
        except ValueError: pass
        return 0, 100, 100
    col = bool(CO) and now.get(W) == 'colour'
    bri = _clamp(hsv()[2] if col else _jround((_num(now.get(B)) or mx) / mx * 100), 1, 100)

    def colour(h, s, v): out[CO] = (hx(h, 4) + hx(s * 10, 4) + hx(v * 10, 4)) if new else ''.join('%02x' % q for q in _hsv_rgb(h, s, v)) + hx(h, 4) + hx(s * 2.55, 2) + hx(v * 2.55, 2)

    def white(b, t):
        if W and B: out[W] = 'white'
        if B: out[B] = max(mn, _jround(b / 100 * mx))
        if T and t is not None: out[T] = _jround(t / 100 * mx)
    if on and lamp:
        lk = x.get('lk') or {}
        if CO and 'rgb' in L:
            colour(L['h'], L['s'], L.get('b', bri))
            if W: out[W] = 'colour'
        elif 'K' in L: white(L.get('b', bri), 100 - _jround(L['w']))
        elif 'b' in L and col: colour(hsv()[0], hsv()[1], L['b'])
        elif 'b' in L: white(L['b'], None)
        elif x.get('t') and bri <= 1 and (_num(lk.get('b')) or 0) > 1:   # after its own Off time it sleeps at 1 %: back to how it looked
            if CO and lk.get('c'):
                colour(_num(lk.get('h')) or 0, _num(lk.get('s')) or 0, lk['b'])
                if W: out[W] = 'colour'
            else: white(lk['b'], _num(lk.get('t')))
        if CD:   # goes along with "on": auto-off, or its next Off time (a lamp switched on by hand would stay on)
            a = int(_num(x.get('ao')) or 0) * 60; t = _lsc_off_in(x); s = min(a, t) if a and t else a or t
            if s: out[CD] = s
    elif not on and lamp and CD and (x.get('ao') or x.get('t') or x.get('cd')): out[CD] = 0   # our countdown stops with it (a Tuya countdown can also switch it on again)
    try: lsc_talk(ip, i, key, ver, out)
    except Exception:
        f = lsc_locate(i, key, ip.rsplit('.', 1)[0] + '.')   # a new address from the router?
        if f['ip'] == ip: raise
        lsc_talk(f['ip'], i, key, f.get('v') or ver, out)


def _lsc_off_in(x, now=None):
    """Seconds until the next Off time of an LSC / Tuya lamp (0 = none in the next 24 hours), like lscOffIn in the page"""
    if x.get('ton') is False or not isinstance(x.get('t'), dict): return 0
    now = now or datetime.datetime.now(); sec = now.hour * 3600 + now.minute * 60 + now.second; dow = (now.weekday() + 1) % 7; best = 0
    for v in x['t'].values():
        if not isinstance(v, dict) or v.get('A') != 0 or v.get('E') == 0: continue
        sun = None
        if v.get('M'):
            loc = _st_json('tas_wiz_loc', {})
            try: sun = sun_minutes(now.date(), float(loc['lat']), float(loc['lon']))
            except Exception: continue
        q = wiz_slot_min(v, sun)
        if q < 0: continue
        s, day = q * 60 - sec, dow
        if s <= 0: s += 86400; day = (day + 1) % 7
        s += 8
        if str(v.get('D') or '')[day:day + 1] == '1' and s <= 86400 and (not best or s < best): best = s
    return best


def scene_run(ident, keep=True):
    """Run a scene by its id or its name -> {name, n, done, bad: [names], why: {name: reason}, skipped: [text]}. keep = this program stays on (WiZ auto-off)."""
    S = scene_list(); sc = next((s for s in S if str(s['id']) == str(ident)), None) or next((s for s in S if str(s.get('name') or '').strip().lower() == str(ident).strip().lower()), None)
    if not sc: raise KeyError('no such scene')
    with _SCENE_L:
        if sc['id'] in _SCENE_BUSY: raise RuntimeError('this scene is already running')
        _SCENE_BUSY.add(sc['id'])
    try: return _scene_run(sc, keep)
    finally:
        with _SCENE_L: _SCENE_BUSY.discard(sc['id'])


def _scene_run(sc, keep):
    acts = sc.get('acts') if isinstance(sc.get('acts'), dict) else {}; lvs = sc.get('lv') if isinstance(sc.get('lv'), dict) else {}
    tm = {'pause': 0, 'resume': 1}.get(sc.get('timers')); jobs, bad, why, skipped = {}, [], {}, []   # jobs: one list per box that has to answer (never two questions at once to one switch)
    n = [0]; failed = [0]; paused = set(); twice = {}

    def want(key):
        a = acts.get(key) or ('off' if sc.get('others') else None); return None if a not in ('on', 'off') else a == 'on'

    def add(box, name, key, f):
        on = want(key)
        if on is None: return
        L = _scene_lv(lvs.get(key)) if on else {}; n[0] += 1
        jobs.setdefault(box, []).append((name, 1, lambda: f(on, L)))
    any_of = lambda p: bool(sc.get('others')) or any(str(k).startswith(p) and v in ('on', 'off') for k, v in acts.items())
    for d in _st_json('tas_devs', []):
        if not isinstance(d, dict) or not d.get('ip') or not re.fullmatch(r'[\w.:-]+(#\d+)?', str(d['ip'])): continue
        name = str(d.get('friendly') or d.get('name') or d['ip']); box = str(d['ip']).split('#')[0]
        add(box, name, d['ip'], lambda on, L, d=d: _scene_switch(d, on, L))
        if tm is not None and want(d['ip']) is not None:
            if d.get('obk') or d.get('kind') == 'shelly' and int(d.get('gen') or 1) < 2: skipped.append('schedules of ' + name)
            elif box not in paused: paused.add(box); jobs.setdefault(box, []).append((name, 0, lambda d=d: _scene_timers(d, tm)))
    H = _st_json('tas_hue', {})
    if H.get('ip') and H.get('key') and any_of('hue:'):
        try:
            G = _get_ok(_hue_url(H, '/lights'))
            if not isinstance(G, dict): raise RuntimeError('the Bridge does not know this app any more')
            for i, l in G.items(): add('hue', str(l.get('name') or 'Lamp ' + i), 'hue:' + i, lambda on, L, i=i, l=l: _scene_hue(H, i, l, on, L))
            if tm is not None and any(want('hue:' + i) is not None for i in G): skipped.append('schedules of Philips Hue')
        except Exception as e: n[0] += 1; failed[0] += 1; bad.append('Philips Hue Bridge'); why['Philips Hue Bridge'] = str(e)
    hub = str(_st_json('tas_ikea', {}).get('ip') or '')
    if hub and any_of('ikea:'):
        try:
            r = ikea_request(hub, 'GET', '/v1/devices', None)
            if not r['ok']: raise RuntimeError(r['body'])
            G = [d for d in json.loads(r['body']) if isinstance(d, dict) and d.get('id') and (d.get('type') == 'light' or d.get('deviceType') in ('light', 'outlet')) and not d.get('isHidden')]
            for d in G: add('ikea', str((d.get('attributes') or {}).get('customName') or (d.get('attributes') or {}).get('model') or 'IKEA'), 'ikea:' + d['id'], lambda on, L, d=d: _scene_ikea(hub, d['id'], on, L))
            if tm is not None and any(want('ikea:' + d['id']) is not None for d in G): skipped.append('schedules of IKEA')
        except Exception as e: n[0] += 1; failed[0] += 1; bad.append('IKEA hub'); why['IKEA hub'] = str(e)

    def wiz(x):
        def f(on, L):
            _scene_wiz(x, on, L); ao = int(_num(x.get('ao')) or 0)
            if keep: wiz_auto_set(x['m'], x['ip'], int(time.time() * 1000) + ao * 60000 if on and ao else 0)
            elif on and ao: skipped.append('auto-off of ' + str(x.get('n') or 'WiZ lamp'))
        return f
    for k, p, f, nm in (('tas_wiz', 'wiz:', wiz, 'WiZ lamp'), ('tas_tapo', 'tapo:', lambda x: lambda on, L: _scene_tapo(x, on, L), 'TP-Link'), ('tas_lsc', 'lsc:', lambda x: lambda on, L: _scene_lsc(x, on, L), 'LSC / Tuya')):
        for x in _st_json(k, []):
            if isinstance(x, dict) and x.get('m') and x.get('ip'): add(p + str(x['m']), str(x.get('n') or x.get('mod') or nm), p + str(x['m']), f(x))
    for p, nm in (('govee:', 'Govee'), ('snf:', 'Sonoff (eWeLink)')):
        c = sum(1 for k, v in acts.items() if str(k).startswith(p) and v in ('on', 'off'))
        if c: skipped.append('%d %s (only in the Android app)' % (c, nm))

    def box(L):
        for name, one, f in L:
            try: f()
            except Exception as e:
                with _SCENE_L: failed[0] += one   # two lamps with the same name count as two
                if name not in bad: bad.append(name)
                elif one: twice[name] = twice.get(name, 1) + 1
                why.setdefault(name, str(e) or type(e).__name__)
    if jobs:
        with cf.ThreadPoolExecutor(min(24, len(jobs))) as ex: list(ex.map(box, list(jobs.values())))
    return {'name': str(sc.get('name') or ''), 'n': n[0], 'done': n[0] - failed[0], 'bad': bad, 'why': why, 'skipped': skipped, 'twice': twice}


# ---------- rules: When / Then (PC 1.38; same as Rules.java on a phone house server) ----------
# tas_rules (shared, saved by the page): [{id, on, ts: ms when saved or switched on, w: when, c: [only if], t: [then]}]
# {k:'sw'} is also for sensors (1.44): key '…|motion', '…|open', '…|leak' (on = motion, open, water).
#   when: {k:'time', T:'18:30', D:'1111111'} (Sunday first) · {k:'sun', M: 1 sunrise | 2 sunset, T:'+00:15', D}
#         {k:'val', key:'<device>|<metric>', op:'lt'|'gt', v, u: unit, m: minutes} · {k:'sw', key, s:'on'|'off', m} · {k:'gone', key, m}
#   only if: {k:'btw', a:'07:00', b:'23:00'} · {k:'dark'} · {k:'light'} · {k:'dev', key, s:'on'|'off'}     then: {s: scene id} · {d: switch key, a:'on'|'off', m: off again after N minutes}
# A value, switch or gone rule runs once when it becomes true, and again only after it went back (no flapping, nothing at start-up).
RULEF = os.path.join(CACHE, 'rules-state.json')
_R = {'st': {}, 'fired': {}, 'off': {}, 'edge': {}, 'runs': {}, 'stop': {}, 'again': {}}   # st: what each rule did last · off: {switch: when it goes off} · edge: only in memory
_RL = threading.Lock()


def rules_load():
    try:
        with open(RULEF, encoding='utf-8') as f: d = json.load(f)
        for k in ('st', 'fired', 'off'):
            if isinstance(d.get(k), dict): _R[k] = d[k]
    except Exception: pass


def _rules_save():
    with _RL: d = {k: dict(_R[k]) for k in ('st', 'fired', 'off')}
    _jsave(RULEF, d)


def rule_list(): return [r for r in _st_json('tas_rules', []) if isinstance(r, dict) and r.get('id') and isinstance(r.get('w'), dict)]


def why_text(e):
    """Network errors in plain words"""
    s = re.sub(r'(password=)[^&\s]*|(/api/)[\w-]{20,}', lambda m: (m.group(1) or m.group(2)) + '…', str(e))
    return 'not reachable' if re.search(r'no route|timed out|timeout|refused|unreachable|name or service|getaddrinfo|resolution|no answer|not reachable|reset by peer|host is down|WinError 100[56]\d|Errno 11[0-3]\b', s, re.I) else s[:80]


def _rule_loc():
    for k in ('tas_wiz_loc', 'tas_hue'):
        L = _st_json(k, {})
        try: return float(L['lat']), float(L['lon'])
        except Exception: pass
    return None


def _rule_sun(day):
    ll = _rule_loc()
    try: return sun_minutes(day, *ll) if ll else None
    except Exception: return None


# ---------- 1.44: motion, door and water sensors of the IKEA hub and the Hue Bridge ----------
# Values: '<device>|motion' (1 = motion), '|open' (1 = door or window open), '|leak' (1 = water). Rules see them as a switch: {k:'sw', key, s, m}.
# IKEA: motionSensor / occupancySensor isDetected, openCloseSensor isOpen, waterSensor waterLeakDetected; MYGGSPRAY = two devices with one relationId (light + occupancy).
# Hue (v1 API): ZLLPresence state.presence; its light and temperature are separate sensors with the same uniqueid in front.
FAST = ('motion', 'open', 'leak')


def ikea_sense(lst):
    """[(device key, name, metric, unit, label, value)] out of GET /v1/devices"""
    out = []; lst = [d for d in lst or [] if isinstance(d, dict)]; A = lambda d: d.get('attributes') or {}
    lux = {d['relationId']: A(d)['illuminance'] for d in lst if d.get('relationId') and _num(A(d).get('illuminance')) is not None}
    for d in lst:
        a = A(d)
        if d.get('isReachable') is False or d.get('type') == 'light' or d.get('deviceType') in ('light', 'outlet'): continue
        n = str(a.get('customName') or a.get('model') or d.get('id'))[:60]; k = 'ikea:' + str(d.get('id')); got = False
        for f, m in (('isDetected', 'motion'), ('isOpen', 'open'), ('waterLeakDetected', 'leak')):
            if isinstance(a.get(f), bool): out.append((k, n, m, m, '', a[f])); got = True
        l = a.get('illuminance') if a.get('illuminance') is not None else lux.get(d.get('relationId'))
        if got and _num(l) is not None: out.append((k, n, 'lux', 'lx', '', l))
    return out


def hue_sense(S):
    """the same out of GET /sensors: {id: sensor}"""
    out = []; S = {i: x for i, x in (S or {}).items() if isinstance(x, dict)}; mac = lambda x: str(x.get('uniqueid') or '')[:23]
    for i, x in S.items():
        if x.get('type') != 'ZLLPresence' or (x.get('config') or {}).get('reachable') is False: continue
        k, n, v = 'hue:s' + i, str(x.get('name') or 'Motion sensor ' + i)[:60], (x.get('state') or {}).get('presence')
        if v is not None: out.append((k, n, 'motion', 'motion', '', bool(v)))
        for y in S.values():
            if not mac(x) or mac(y) != mac(x): continue
            z = y.get('state') or {}
            if y.get('type') == 'ZLLTemperature' and _num(z.get('temperature')) is not None: out.append((k, n, 't', '°C', '', z['temperature'] / 100))
            if y.get('type') == 'ZLLLightLevel' and _num(z.get('lightlevel')) is not None: out.append((k, n, 'lux', 'lx', '', round(10 ** ((z['lightlevel'] - 1) / 10000))))
    return out


def _ikea_ip(): ik = str((_H['cfg'] or {}).get('ikea') or _st_json('tas_ikea', {}).get('ip') or ''); return ik if ik and (IKEA.get(ik) or {}).get('tok') else ''


def _ikea_devs(ip):
    r = ikea_request(ip, 'GET', '/v1/devices', None)
    if not r.get('ok'): raise RuntimeError(str(r.get('body'))[:120])
    return json.loads(r['body'] or '[]')


def _rows(l): return {k + '|' + m: (n, m, u, t, float(v)) for k, n, m, u, t, v in l}


_F = {'rows': {}, 'ev': {}, 'ikea': 0.0, 'ws': '', 'since': 0.0, 'n': 0}     # the sensors now, when the hub told us, last full reading, websocket
_FL = threading.RLock()


def fast_rules(): return [r for r in rule_list() if r.get('on') and r['w'].get('k') == 'sw' and str(r['w'].get('key') or '').rsplit('|', 1)[-1] in FAST and _R['stop'].get(r['id']) != str(r.get('ts'))]


def sense_feed(rows, now=None, t0=None, gone=()):
    """New values: run the rules that became true. t0: when this reading was asked (an event that came later wins); gone: does not answer any more."""
    now = now or time.time()
    with _FL:
        rows = {k: v for k, v in rows.items() if t0 is None or _F['ev'].get(k, 0) <= t0}
        for k in gone: _F['rows'].pop(k, None)
        _F['rows'].update(rows); go = [r for r in fast_rules() if r['w']['key'] in rows and rule_edge(r, _F['rows'], now)]
        for r in go: _rule_go(r, dict(_F['rows']))
    return go


def sense_event(t):
    """a text of the IKEA hub: {type: deviceStateChanged, data: {id, attributes: {isDetected: true}}} (only what changed)"""
    if '"deviceStateChanged"' not in t: return
    d = json.loads(t).get('data') or {}; a = d.get('attributes') or {}; rows = {}
    for f, m in (('isDetected', 'motion'), ('isOpen', 'open'), ('waterLeakDetected', 'leak')):
        if isinstance(a.get(f), bool):
            k = 'ikea:%s|%s' % (d.get('id'), m); old = _F['rows'].get(k)
            rows[k] = (old[0] if old else 'Sensor', m, m, '', float(a[f])); _F['ev'][k] = time.time()
    if rows: sense_feed(rows)


def _sense_ws(ip):
    """keep the hub's websocket open while a rule needs it"""
    wait = 2; need = lambda: LAN and _F['ws'] == ip and _ikea_ip() == ip and any(r['w']['key'].startswith('ikea:') for r in fast_rules())
    while need():
        _F['since'] = t = time.time()
        try: ikea_ws(ip, sense_event, lambda: not need())
        except Exception: pass
        _F['since'] = 0.0
        if time.time() - t > 60: wait = 2
        time.sleep(wait); wait = min(wait * 2, 60)
    with _FL:
        if _F['ws'] == ip: _F['ws'] = ''


def sense_tick(now=None, ws=True):
    """every second, only when a rule looks at such a sensor. Hue: asks the Bridge. IKEA: the hub tells us; every 30 s all of them again (every 3 s when the websocket is not there)."""
    R = fast_rules()
    if not R: _F['rows'].clear(); return False
    t = now or time.time(); keys = {str(r['w']['key']) for r in R}; H = _st_json('tas_hue', {}); hue = sorted({k.split('|')[0][5:] for k in keys if k.startswith('hue:s')})
    if hue and H.get('ip') and H.get('key'):
        t0 = time.time()
        try: rows = _rows(hue_sense({hue[0]: _get_ok(_hue_url(H, '/sensors/' + hue[0]))} if len(hue) == 1 else _get_ok(_hue_url(H, '/sensors')))); _F['hue'] = 0; sense_feed(rows, t, t0, [k for k in _F['rows'] if k.startswith('hue:') and k not in rows])
        except Exception:
            _F['hue'] = _F.get('hue', 0) + 1
            if _F['hue'] > 20: sense_feed({}, t, gone=[k for k in _F['rows'] if k.startswith('hue:')])
    ip = _ikea_ip() if any(k.startswith('ikea:') for k in keys) else ''
    if ip:
        if ws and _F['ws'] != ip: _F['ws'] = ip; threading.Thread(target=_sense_ws, args=(ip,), daemon=True, name='ikea-sensors').start()
        up = _F['since'] and time.time() - _F['since'] > 3
        if t - _F['ikea'] >= (30 if up else 3):
            _F['ikea'] = t; t0 = time.time()
            try: rows = _rows(ikea_sense(_ikea_devs(ip))); _F['n'] = 0; sense_feed(rows, t, t0, [k for k in _F['rows'] if k.startswith('ikea:') and k not in rows])
            except Exception:
                _F['n'] += 1
                if _F['n'] > 3: sense_feed({}, t, gone=[k for k in _F['rows'] if k.startswith('ikea:')])
    with _FL: sense_feed(dict(_F['rows']), t)    # "no motion for 5 minutes": the time goes on without news
    with _RL:   # still motion: the lamp stays on, its minutes start again
        for r in R:
            v = _F['rows'].get(r['w']['key'])
            if r['w'].get('s') == 'off' or not v or v[4] <= .5: continue
            for a in r.get('t') or []:
                if a.get('d') and a.get('a') != 'off' and _num(a.get('m')) and str(a['d']) in _R['off']: _R['off'][str(a['d'])] = max(_R['off'][str(a['d'])], int(t + _num(a['m']) * 60))
    return True


def rule_read(need=None):
    """The values now, asked straight from the devices: {'<device>|<metric>': (name, metric, unit, label, value)}. need = device keys (None = every device)."""
    out = {}; jobs = []; dev = lambda k: need is None or k in need; anyp = lambda p: need is None or any(x.startswith(p) for x in need)

    def put(dk, n, rows):
        for m, u, l, v in rows:
            v = _num(v)
            if v is not None: out[dk + '|' + m] = (n, m, u, l, v)
    for d in (_H['cfg'] or {}).get('devs') or []:
        if dev(d['k']): jobs.append(lambda d=d: put(d['k'], d['n'], hist_read_dev(d)))
    ik = str((_H['cfg'] or {}).get('ikea') or _st_json('tas_ikea', {}).get('ip') or '')
    if ik and anyp('ikea:') and (IKEA.get(ik) or {}).get('tok'):
        jobs.append(lambda: [put(r[0], r[1], [r[2:]]) for r in hist_read_ikea(ik) if dev(r[0])])
        jobs.append(lambda: [put(r[0], r[1], [r[2:]]) for r in ikea_sense(_ikea_devs(ik)) if dev(r[0])])   # 1.44
    H = _st_json('tas_hue', {})
    if H.get('ip') and H.get('key') and anyp('hue:'):
        if anyp('hue:s'): jobs.append(lambda: [put(r[0], r[1], [r[2:]]) for r in hue_sense(_get_ok(_hue_url(H, '/sensors'))) if dev(r[0])])

        def hue():
            for i, l in _get_ok(_hue_url(H, '/lights')).items():
                if dev('hue:' + i) and (l.get('state') or {}).get('reachable') is not False: put('hue:' + i, str(l.get('name') or 'Lamp ' + i), [('on', 'on', '', bool(l['state'].get('on')))])
        jobs.append(hue)

    def wiz(x):
        r = json.loads(wiz_send_to(str(x['m']).lower(), str(x['ip']), {'method': 'getPilot', 'params': {}}) or '{}').get('result') or {}
        if 'state' in r: put('wiz:' + str(x['m']), str(x.get('n') or 'WiZ lamp'), [('on', 'on', '', r['state'])])

    def tapo(x):
        ask = lambda o: json.loads((lambda r: r['body'] if r['ok'] else '{}')(tapo_request(str(x['ip']), str(x.get('p') or 'klap'), json.dumps(o))) or '{}'); rows = []
        if x.get('f') == 'kasa':
            r = ask({'system': {'get_sysinfo': {}}, 'emeter': {'get_realtime': {}}}); I = (r.get('system') or {}).get('get_sysinfo') or {}; E = (r.get('emeter') or {}).get('get_realtime') or {}
            on = I.get('relay_state', (I.get('light_state') or {}).get('on_off')); w = None if E.get('err_code') else E['power_mw'] / 1000 if 'power_mw' in E else E.get('power')
        else:
            on = (ask({'method': 'get_device_info'}).get('result') or {}).get('device_on'); w = None
            if on is not None and x.get('k') == 'plug' and x.get('e') is not False:
                w = _num((ask({'method': 'get_energy_usage'}).get('result') or {}).get('current_power')); w = None if w is None else w / 1000
        if on is not None: rows.append(('on', 'on', '', bool(on)))
        if w is not None: rows.append(('w', 'W', '', w))
        put('tapo:' + str(x['m']), str(x.get('n') or x.get('mod') or 'TP-Link'), rows)

    def lsc(x):
        C = x.get('c') or {}; P = next((k for k in C if (C[k] or {}).get('c') == 'cur_power'), None); sw = [str(k) for k in x.get('sw') or []]
        D = lsc_talk(str(x['ip']), str(x['m']), lsc_key(str(x['m'])), str(x.get('v') or ''), None, [int(P)] if P else None, ','.join(sw + ([P] if P else [])))['dps']; rows = []
        if any(k in D for k in sw): rows.append(('on', 'on', '', any(D.get(k) for k in sw)))
        if P and _num(D.get(P)) is not None: rows.append(('w', 'W', '', _num(D[P]) / 10 ** int(C[P].get('s') or 0)))
        put('lsc:' + str(x['m']), str(x.get('n') or 'LSC'), rows)
    for k, p, f in (('tas_wiz', 'wiz:', wiz), ('tas_tapo', 'tapo:', tapo), ('tas_lsc', 'lsc:', lsc)):
        for x in _st_json(k, []):
            if isinstance(x, dict) and x.get('m') and x.get('ip') and dev(p + str(x['m'])): jobs.append(lambda f=f, x=x: f(x))

    def one(j):
        try: j()
        except Exception: pass
    if jobs:
        with cf.ThreadPoolExecutor(min(16, len(jobs))) as ex: list(ex.map(one, jobs))
    return out


def _rdev(key): return str(key or '').rsplit('|', 1)[0]


def _rule_hys(u, v): return .3 if '°' in str(u) else 2 if u == '%' else max(1, abs(v) * .05) if u == 'W' else max(1, abs(v) * .1) if u == 'lx' else 0


def rule_edge(r, rows, now):
    """True once, when a value / switch / gone rule becomes true (and stayed so for its minutes)"""
    w = r['w']; key = str(w.get('key') or ''); row = rows.get(key); m = _num(w.get('m')) or 0; k = w.get('k')
    if k == 'gone':
        seen = any(x.startswith(_rdev(key) + '|') for x in rows)
        if not seen and not rows: return False   # nothing answers at all: this PC has no network, not a device that is gone
        cond, back = not seen, seen
    elif row is None: return False   # no answer: wait for the next one
    elif k == 'sw': cond = (row[4] > .5) == (w.get('s') != 'off'); back = not cond
    else:
        v, lim = row[4], _num(w.get('v'))
        if lim is None: return False
        h = _rule_hys(w.get('u'), lim); up = w.get('op') != 'lt'; cond = v > lim if up else v < lim; back = v <= lim - h if up else v >= lim + h
    sig = json.dumps(w, sort_keys=True) + '|' + str(r.get('ts')); E = _R['edge'].get(r['id'])
    if not E or E['sig'] != sig: E = _R['edge'][r['id']] = {'sig': sig, 'arm': False, 'since': 0}
    if back: E['arm'] = True; E['since'] = 0
    elif not cond: E['since'] = 0
    elif E['arm']:
        E['since'] = E['since'] or now
        if now - E['since'] >= m * 60 - 1: E['arm'] = False; E['since'] = 0; return True
    return False


def rule_stopped(r, now, rows=None):
    """'' when the rule may run now, else why not (its 'only if' checks)"""
    nm = now.hour * 60 + now.minute; hm = lambda s: int(str(s).split(':')[0]) * 60 + int(str(s).split(':')[1])
    for c in r.get('c') or []:
        k = c.get('k')
        if k == 'btw':
            a, b = hm(c['a']), hm(c['b'])
            if a != b and not (a <= nm < b if a < b else nm >= a or nm < b): return 'not between %s and %s' % (c['a'], c['b'])
        elif k in ('dark', 'light'):
            s = _rule_sun(now.date())
            if not s: return 'no location for sunset'
            if (nm < s[0] or nm >= s[1]) != (k == 'dark'): return 'it is not dark' if k == 'dark' else 'it is dark'
        elif k == 'dev':
            key = str(c.get('key') or ''); v = (rows or {}).get(key) or rule_read({_rdev(key)}).get(key)
            if not v: return '%s does not answer' % (c.get('n') or 'the switch')
            if (v[4] > .5) != (c.get('s') != 'off'): return '%s is %s' % (v[0], 'on' if v[4] > .5 else 'off')
    return ''


def rule_do(r):
    """The Then part: scenes first, then the single switches -> (all done, text)"""
    ok, tx, acts = True, [], {}
    for t in r.get('t') or []:
        if t.get('s'):
            try: x = scene_run(t['s']); ok = ok and not x['bad']; tx.append('%s: %d of %d done%s' % (x['name'], x['done'], x['n'], ' · not reachable: ' + ', '.join(x['bad'][:4]) if x['bad'] else ''))
            except KeyError: ok = False; tx.append('that scene is deleted')
            except Exception as e: ok = False; tx.append(why_text(e))
        elif t.get('d'): acts[str(t['d'])] = 'off' if t.get('a') == 'off' else 'on'
    if acts:
        x = _scene_run({'id': 'rule', 'name': '', 'acts': acts}, True); ok = ok and x['n'] > 0 and not x['bad']
        tx.append('not done: ' + ', '.join('%s (%s)' % (b, why_text(x['why'].get(b, ''))) for b in x['bad']) if x['bad'] else 'switched' if x['n'] else 'that switch is not saved any more')
        end = lambda t: int(time.time() + (_num(t.get('m')) or 0) * 60)
        with _RL:
            for t in r.get('t') or []:
                if t.get('d'):
                    if t.get('a') != 'off' and _num(t.get('m')): _R['off'][str(t['d'])] = end(t)
                    else: _R['off'].pop(str(t['d']), None)
    return ok, ' · '.join(tx) or 'nothing to do'


def rule_fire(r, rows=None):
    i, now = r['id'], datetime.datetime.now(); t = time.time()
    try: why = rule_stopped(r, now, rows)
    except Exception as e: why = why_text(e)
    if why: ok, tx = None, 'Not run: ' + why
    else:
        with _RL: L = _R['runs'][i] = [x for x in _R['runs'].get(i, []) if t - x < 600] + [t]
        top = 60 if str(r['w'].get('key') or '').rsplit('|', 1)[-1] in FAST else 10   # people walk by more often
        if len(L) > top:   # two rules that keep switching each other
            _R['stop'][i] = str(r.get('ts')); ok, tx = False, 'Stopped: it ran ' + str(top) + ' times in 10 minutes. Switch it off and on again.'
        else:
            try: ok, tx = rule_do(r)
            except Exception as e: ok, tx = False, why_text(e)
    with _RL: _R['st'][i] = {'t': int(t), 'ok': ok, 'x': tx[:300]}
    _rules_save(); print('Rule %s: %s' % (str(r.get('n') or i)[:60], tx[:300]))


def _rule_go(r, rows=None): threading.Thread(target=rule_fire, args=(r, rows), daemon=True, name='rule').start()


def rules_clock(now=None):
    """Times, sunrise / sunset and "off again after": every 15 seconds"""
    now = now or datetime.datetime.now(); nm = now.hour * 60 + now.minute; dow = (now.weekday() + 1) % 7; day = now.strftime('%Y-%m-%d'); sun = None; ids = set()
    for r in rule_list():
        ids.add(r['id']); w = r['w']
        if not r.get('on') or w.get('k') not in ('time', 'sun') or _R['stop'].get(r['id']) == str(r.get('ts')) or str(w.get('D') or '1111111')[dow:dow + 1] != '1': continue
        if w['k'] == 'sun': sun = sun or _rule_sun(now.date())
        at = wiz_slot_min(dict(w, M=w.get('M') if w['k'] == 'sun' else 0), sun)
        if at < 0 or not at <= nm < at + 3: continue   # its minute, or up to 2 min late
        ts = r.get('ts') if isinstance(r.get('ts'), (int, float)) else 0; key = '%s|%d' % (day, at)
        if ts / 1000 > now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp() + at * 60 + 59: continue   # made after that moment
        if _R['fired'].get(r['id']) == key: continue
        with _RL: _R['fired'][r['id']] = key
        _rule_go(r)
    with _RL:
        due = [k for k, v in _R['off'].items() if time.time() >= v]
        for k in due: del _R['off'][k]
        for k in ('st', 'fired'):   # rules that were deleted
            for i in [i for i in _R[k] if i not in ids]: del _R[k][i]
    if due:
        _rules_save(); x = _scene_run({'id': 'rule', 'name': '', 'acts': {k: 'off' for k in due}}, True)
        with _RL:
            for k in due:
                n = _R['again'].pop(k, 0) + 1
                if x['bad'] and n <= 5 and k not in _R['off']: _R['again'][k] = n; _R['off'][k] = int(time.time()) + 60   # no answer: again in a minute, 5 times
        _rules_save()


def rules_watch(now=None):
    """Sensors, watts, switches and devices that are gone: every 30 seconds, only the devices that rules look at"""
    R = [r for r in rule_list() if r.get('on') and r['w'].get('k') in ('val', 'sw', 'gone') and r['w'].get('key') and _R['stop'].get(r['id']) != str(r.get('ts')) and not (r['w']['k'] == 'sw' and str(r['w']['key']).rsplit('|', 1)[-1] in FAST)]
    if not R: return
    need = {_rdev(r['w']['key']) for r in R}
    if any(r['w']['k'] == 'gone' for r in R): need |= {d['k'] for d in ((_H['cfg'] or {}).get('devs') or [])[:4]}   # does anything answer at all?
    rows = rule_read(need); t = now or time.time()
    for r in R:
        if rule_edge(r, rows, t): _rule_go(r, rows)


def rules_loop():
    def watch():
        while True:
            t = time.time()
            try:
                if LAN: rules_watch()
            except Exception as e: print('Rules:', why_text(e))
            time.sleep(max(5, 30 - (time.time() - t)))
    def fast():
        while True:
            t = time.time(); on = False
            try: on = bool(LAN) and sense_tick()
            except Exception as e: print('Rules:', why_text(e))
            time.sleep(max(.2, (1 if on else 5) - (time.time() - t)))
    threading.Thread(target=fast, daemon=True, name='rules-sensors').start()   # 1.44: motion, doors, water: at once
    threading.Thread(target=watch, daemon=True, name='rules-watch').start()
    while True:
        try:
            if LAN: rules_clock()     # 1.41: the house server can be switched on later
        except Exception as e: print('Rules:', why_text(e))
        time.sleep(15 - time.time() % 15 + .1)


def rules_api(read=False):
    with _RL: o = {'on': LAN, 'st': dict(_R['st']), 'stop': dict(_R['stop']), 'since': {i: int(e['since']) for i, e in _R['edge'].items() if e['since']}, 'loc': bool(_rule_loc())}
    if read: o['vals'] = [[k, n, m, u, l, round(v, 2)] for k, (n, m, u, l, v) in sorted(rule_read().items(), key=lambda x: (x[1][0].lower(), x[0]))]
    return o


def scene_text(r):
    """One line for the terminal"""
    t = 'Scene %s: %d of %d done' % (r['name'], r['done'], r['n']) if r['n'] else 'Scene %s: nothing to switch' % r['name']
    if r['bad']: t += ' · not done: ' + ', '.join('%s%s (%s)' % (b, ' ×%d' % r['twice'][b] if b in r['twice'] else '', why_text(r['why'].get(b, ''))) for b in r['bad'])
    if r['skipped']: t += ' · left alone: ' + ', '.join(r['skipped'])
    return t


def scene_cli(name):
    """--scene "Evening": run one scene and stop. --scene alone: the list. Uses the setup that the house server (--lan) keeps."""
    global _store
    try:
        with open(STOREF, encoding='utf-8') as f: _store = json.load(f)
    except Exception: sys.exit('No shared setup yet: start once with --lan and open the app.')
    if not name:
        S = scene_list(); print('Scenes: ' + ', '.join(str(s.get('name') or s['id']) for s in S) if S else 'No scenes yet. Make one in the app.'); return 0
    try: r = scene_run(name, keep=False)
    except KeyError: sys.exit('No scene called "%s". Try --scene for the list.' % name)
    print(scene_text(r)); return 1 if r['bad'] else 0


def main():
    # 1.24: when the output is not a UTF-8 terminal (Windows log file, pipe, Task Scheduler), a character like ☰ crashed the start; now it prints as ?
    for st in (sys.stdout, sys.stderr):
        try: st.reconfigure(errors='replace')
        except Exception: pass
    # 1.32: everything printed starts 4 spaces in from the left edge of the terminal window (Lubèrth: lines stuck to the edge)
    if sys.stdout and sys.stdout.isatty(): sys.stdout = Indent(sys.stdout)
    ap = argparse.ArgumentParser(description='Shelly & Tasmota Scan & Control for the PC')
    ap.add_argument('--port', type=int, default=8800)
    ap.add_argument('--no-open', action='store_true', help='do not open a browser window')
    ap.add_argument('--browser', action='store_true', help='open in the normal browser, not as an app window')
    ap.add_argument('--local', metavar='DIR', help='use index.html from this folder instead of GitHub (testing)')
    ap.add_argument('--lan', action='store_true', help='house server: every phone, tablet or PC at home can open the app (with a PIN)')
    ap.add_argument('--pin', metavar='PIN', help='with --lan: set a new PIN (4 to 8 digits)')
    ap.add_argument('--scene', metavar='NAME', nargs='?', const='', help='run one scene of the house server and stop (without a name: show the list)')
    ap.add_argument('--autostart', metavar='on|window|off', nargs='?', const='', help='start the house server by itself when you log in (window: with its terminal window; without a word: show how it is now)')
    ap.add_argument('--stop', action='store_true', help='stop the program that runs in the background')
    ap.add_argument('--auto', action='store_true', help=argparse.SUPPRESS)   # what the autostart uses: no window, only as house server
    ap.add_argument('--window', action='store_true', help=argparse.SUPPRESS)   # 1.46: with --auto, but in a terminal window
    a = ap.parse_args()
    if a.autostart is not None: sys.exit(auto_cli(a.autostart, a.port))
    if a.stop:
        v = run_version(a.port)
        if not v: print('Nothing runs on port %d.' % a.port); return
        if sys.platform.startswith('linux') and os.path.lexists(AUTO_SVC): sys.exit('The service runs it. Stop it with: sudo systemctl stop scan-control')
        if run_stop(a.port): print('Stopped.'); return
        sys.exit('Could not stop it (PC %s). Close its own window, or end it in the task manager.' % v)
    if a.auto:
        a.no_open = True; lan_read()
        if not (a.lan or (_lan.get('on') and _lan['pin'])):
            if a.window: print('\nThe house server is switched off, so there is nothing to start. This window closes by itself.'); time.sleep(15)
            return     # nothing to do
        if not a.window: go_back()
    ikea_load()   # IKEA hub pairing (token + certificate fingerprint)
    wiz_load()    # 1.29: WiZ signing key
    tapo_load()   # 29.45: TP-Link Tapo / Kasa account
    tuya_load()   # 1.35: LSC / Tuya login and device keys
    wiz_sched_load()   # 1.30: WiZ schedules + auto-off
    auth_load()   # device passwords from last time (Shelly login), so the page needs no reload after a restart
    hist_load()   # 1.17: house log settings and the devices to read
    global LOCAL, LAN, NEWPC
    if a.scene is not None: sys.exit(scene_cli(a.scene))
    LOCAL = a.local or ''
    lan_read(); LAN = a.lan or bool(_lan.get('on') and _lan['pin'])   # 1.41: switched on in the app window = on at every start
    _srv.update(port=a.port, arg=a.lan)
    ver = ('\033[%s30;102m PC %s \033[0m' % (BOLD, VERSION)) if ansi_ok() else 'PC ' + VERSION   # 1.18: the version in Android green, easy to spot
    ART = art_ok()   # 1.20: big start screen (K2); plain lines when there are no colours (Windows 7/8, a service log, NO_COLOR)
    if not ART: print('Shelly & Tasmota Scan & Control · %s · GPL-3.0 · Dirk Lubèrth Dijkman, with Claude' % ver)
    if LAN: lan_load((a.pin or '').strip())
    url = 'http://127.0.0.1:%d/' % a.port
    try:
        srv = Door(('0.0.0.0' if LAN else '127.0.0.1', a.port), Handler)
    except OSError:
        srv = None; v = run_version(a.port); num = lambda t: tuple(int(x) for x in re.findall(r'\d+', t))
        if v not in ('', '?') and num(VERSION) > num(v) and sys.platform.startswith('linux') and os.path.lexists(AUTO_SVC):
            print('The service runs PC %s, this is PC %s. Put this file in its place, then: sudo systemctl restart scan-control' % (v, VERSION))
        elif v not in ('', '?') and num(VERSION) > num(v):   # 1.43: an older one runs in the background: take its place
            print('PC %s is running, this is PC %s: taking over.' % (v, VERSION))
            if run_stop(a.port):
                for i in range(20):
                    try: srv = Door(('0.0.0.0' if LAN else '127.0.0.1', a.port), Handler); break
                    except OSError: time.sleep(0.25)
            if not srv: print('That did not work. Stop the older one first (close its window), then start this one again.')
    if not srv:
        print('Already running (port %d is in use)%s' % (a.port, '.' if a.no_open else ': opening it.'))
        if not a.no_open: (webbrowser.open if a.browser else open_window)(url)
        return
    load_app(); run_note()
    if not LOCAL: auto_fix()
    m = re.search(rb"const SCREENS = '([0-9.]+)'", FILES.get('index.html') or b'')   # 1.19: which app screens came from GitHub, highlighted like the PC version
    scr = m.group(1).decode() if m else ''
    if ART:
        info = [('PC version', ver), ('Screens', ('\033[%s30;103m %s \033[0m \033[90m%s\033[0m' % (BOLD, scr, APP_DATE)) if scr else APP_DATE),
                ('This PC', url),
                ('Phones', ('%s  \033[90mPIN once\033[0m' % lan_addresses(a.port)[0]) if LAN else '\033[90mclick "Turn on house server" in the app, or start with --lan\033[0m'),
                ('Tailscale', ts_line(a.port, True)),   # 1.21: away from home (phone with the Tailscale app)
                ('House log', 'every minute' if _H['on'] else 'switched off'),
                ('By itself', 'after a restart, when you log in' if auto_state()['on'] else '\033[90moff: tick it in the app, ☰ › House server\033[0m'),
                ('Stop', '\033[90mCtrl+C or close this window\033[0m')]
        try: art_banner(info)
        except Exception: ART = False
    if not ART:
        if scr: scr = (('\033[%s30;103m screens %s \033[0m' % (BOLD, scr)) if ansi_ok() else 'screens ' + scr) + ' (%s)' % APP_DATE
        print('App: %s · open %s · stop with Ctrl+C or by closing this window' % (scr or APP_DATE, url))
    nv = NEWPC = newer_pc()   # 1.20: tell when a newer PC version is out (no automatic update)
    if nv:
        badge = ('\033[1;97;101m New: PC %s \033[0m' % nv) if ansi_ok() else '*** New: PC %s ***' % nv
        if getattr(sys, 'frozen', False): how = 'download it: https://github.com/ldijkman/Tasmota-android-test/releases/tag/pc'
        elif sys.platform == 'darwin': how = 'get it: curl -L -o scan-control.py ' + PC_URL + 'scan-control.py'
        elif os.name == 'nt': how = 'download it: ' + PC_URL + 'scan-control.py'
        else: how = 'get it: wget -O scan-control.py ' + PC_URL + 'scan-control.py'
        print('%s (you run %s) · %s' % (badge, VERSION, how))
    threading.Thread(target=fresh_loop, daemon=True, name='fresh').start()   # 1.43
    threading.Thread(target=hist_loop, daemon=True, name='house-log').start()
    threading.Thread(target=wiz_loop, daemon=True, name='wiz-sched').start()   # 1.30
    rules_load(); threading.Thread(target=rules_loop, daemon=True, name='rules').start()   # 1.38: When / Then, only as house server (--lan)
    if not ART: print('Tailscale: ' + ts_line(a.port, False))
    if ts_hijack():   # 1.22: say what is wrong and how to fix it
        print(('\033[1;97;101m ⚠ Tailscale \033[0m' if ansi_ok() else '*** Tailscale ***') + ' sends your home network (switches) into the tunnel, so no switch answers.')
        print('   Fix: sudo tailscale set --accept-routes=false   (not needed on a PC at home)')
    if not ART: print('House log: every device once a minute, kept in %s (☰ › House log)%s' % (HISTDB, '' if _H['on'] else ' · switched off'))
    if LAN: house_print(a.port)
    if not a.no_open: threading.Timer(0.6, lambda: (webbrowser.open if a.browser else open_window)(url)).start()
    try:
        serve(srv)
    except KeyboardInterrupt: pass
    print('Stopped.')


if __name__ == '__main__':
    main()
