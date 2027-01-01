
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
