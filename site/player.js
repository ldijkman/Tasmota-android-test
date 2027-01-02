// The video pop-up of works.html, manual.html and projects.html: Next, mini window, autoplay, share.
// Made by tools/make_videos.py out of tools/videos/player.js (videos.html has the same buttons in its own code).
// 10 seconds back and forward: two round buttons on the video while the mouse moves over it. box = where they live, touch does not show them
function videoSkip(vv, box){
  const d = box.ownerDocument, go = s => { const e = isFinite(vv.duration) ? vv.duration - .2 : 1e9; vv.currentTime = Math.max(0, Math.min(e, vv.currentTime + s)); };
  const mk = (s, t) => { const b = d.createElement('button'); b.type = 'button'; b.className = 'sk ' + (s < 0 ? 'skb' : 'skf'); b.title = t; b.setAttribute('aria-label', t);
    b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor"' + (s > 0 ? ' transform="matrix(-1 0 0 1 24 0)"' : '') + ' d="M12 4.500V1L7 6l5 5V6.500a6.750 6.750 0 1 1-6.750 6.750h-2A8.750 8.750 0 1 0 12 4.500z"/><text x="12" y="16" text-anchor="middle" font-size="7.500" font-weight="700" font-family="system-ui,sans-serif" fill="currentColor">10</text></svg>'; b.onclick = () => go(s); return b; };
  const A = [mk(-10, '10 seconds back'), mk(10, '10 seconds forward')]; box.append(...A); return {A, go};
}
function videoSkipIn(vd, vv){   // the same in a pop-up
  const {A, go} = videoSkip(vv, vd), off = () => A.forEach(b => b.classList.remove('on')), put = () => A.forEach(b => b.style.top = vv.offsetTop + vv.offsetHeight / 2 - 29 + 'px'); let tm = 0; vv.after(...A);
  const on = e => { if (e.pointerType !== 'mouse' || !vd.contains(vv)) return; put(); A.forEach(b => b.classList.add('on')); clearTimeout(tm); tm = setTimeout(off, 2500); };
  for (const x of [vv, ...A]){ x.addEventListener('pointermove', on); x.addEventListener('pointerleave', e => { if (e.relatedTarget !== vv && !A.some(b => b.contains(e.relatedTarget))) off(); }); }
  A.forEach(b => b.addEventListener('focus', put));
  vd.addEventListener('keydown', e => { if (e.target === vv || e.ctrlKey || e.altKey || e.metaKey) return; if (e.key === 'ArrowLeft') go(-10); else if (e.key === 'ArrowRight') go(10); });   // the video itself knows the arrow keys already
}
function videoPlayer(sel, titleOf){
  const ALL = [["scan-control-one-app","An app for every lamp!? One is enough"],["shelly-tasmota-first-start","First start, step by step"],["shelly-tasmota-full-tour","The full tour, at a calm pace"],["shelly-tasmota-network-scan","Network scan: every device on your Wi-Fi"],["shelly-tasmota-find-new-devices","Find new devices: set up a new switch"],["shelly-tasmota-copy-from-phone","Copy your setup from another phone"],["shelly-tasmota-tapo","TP-Link Tapo plugs: how to"],["shelly-tasmota-lsc-action","LSC Smart Connect (Action): how to"],["shelly-tasmota-philips-hue","Philips Hue in the App"],["shelly-tasmota-ikea","IKEA lamps and plugs in the App"],["shelly-tasmota-ikea-buttons","An IKEA button switches Tasmota, Shelly and Hue"],["shelly-tasmota-openbeken-schedules","OpenBeken schedules, kept in the plug"],["shelly-how-to","Add and use a Shelly"],["shelly-device-card","The Shelly card explained"],["shelly-1-gen3-button","Shelly 1 Gen3: the tiny button"],["shelly-tasmota-rules","Rules: your house does it by itself"],["shelly-tasmota-scenes-moods","Scenes with moods, and an IKEA button runs one"],["tasmota-timers","Timers with sunrise and sunset"],["tasmota-auto-off","Auto-off, also with the button"],["tasmota-scenes","Make a scene"],["tasmota-arrange-scenes","Arrange scenes on a grid"],["shelly-toilet-fan","Toilet fan with a Shelly"],["shelly-christmas-tree","Christmas tree on a timer"],["tasmota-groups","Groups, details and removing a switch"],["shelly-tasmota-group-chips","Show only the groups you want"],["tasmota-icons","Change icon and colour"],["tasmota-wall-panel","Old phone or tablet as wall panel"],["tasmota-add-device","Add a new Tasmota"],["shelly-thermostat-26-7","The thermostat, step by step"],["shelly-tasmota-thermostat-rules","A thermostat in every Tasmota"],["shelly-thermostat-heat-cool","Heat or cool: airco mode"],["shelly-addon-ds18b20","Sensor Add-on with a DS18B20"],["shelly-temperature-history","Temperature history chart"],["chart-setup-on-a-pc","Chart setup on a PC"],["shelly-tasmota-power-lines","Power lines: watts in the chart"],["shelly-tasmota-house-log","House log, explained so a child gets it"],["shelly-tasmota-camera-stream","Camera Stream: an old phone as a live camera"],["shelly-tasmota-baby-camera","Old phone as baby camera, picture and sound"],["shelly-tasmota-esp32-camera","ESP32-S3 camera, live in the App"],["shelly-tasmota-raspberry-pi-card","Raspberry Pi: a house server on one SD card"],["shelly-tasmota-house-server-autostart","House server: starts by itself after a restart"],["shelly-tasmota-find-house-server","Find your house server with Network scan"],["shelly-tasmota-house-server-on-phone","House server on the phone"],["shelly-tasmota-iphone-ipad-explained","iPhone and iPad, explained"],["shelly-tasmota-pc-version","The App on your PC"],["shelly-tasmota-router-tailscale","Let the router do it"],["tasmota-tailscale","Away from home with Tailscale VPN"],["shelly-tasmota-new-13-december","News of 13 December",1],["shelly-tasmota-new-12-december","News of 12 December",1],["shelly-tasmota-iphone-ipad-tested","iPhone and iPad, tested",1],["shelly-tasmota-iphone-ipad","iPhone and iPad: the house server",1],["tasmota-install","Install and first scan",1],["tasmota-demo","The App in a minute",1]], PAGE = {'scan-control-one-app': 'one-app.html'};   // [file, title, newer one exists], in the order of the Videos page
  const $ = i => document.getElementById(i), vd = $('vd'), vv = $('vdV'), T = Object.fromEntries(ALL.map(x => [x[0], x[1]])), base = location.href.replace(/[^/]*([?#].*)?$/, '');
  const link = f => base + (PAGE[f] || 'videos.html#video-' + f), W = {}, name = f => W[f] || T[f] || 'Video';   // W = the titles on this page
  let cur = '', L = [], pw = null, back = false;
  const bar = document.createElement('div'); bar.className = 'vf'; bar.id = 'vdC';
  bar.innerHTML = '<button type="button" class="ic" id="vdN" aria-label="Next video"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M4 4v16l12-8zM17 4h3v16h-3z"/></svg></button><button type="button" class="ic" id="vdP" hidden aria-label="Play in a mini window" title="Play in a mini window"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2.500" y="4.500" width="19" height="15" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><rect x="11.500" y="11.500" width="7.500" height="5.500" rx="1" fill="currentColor"/></svg></button><button type="button" id="vdA" title="At the end, the next video starts"></button><button type="button" id="vdS"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81 1.66 0 3-1.34 3-3s-1.34-3-3-3-3 1.34-3 3c0 .24.04.47.09.7L8.04 9.81C7.5 9.31 6.79 9 6 9c-1.66 0-3 1.34-3 3s1.34 3 3 3c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65 0 1.61 1.31 2.92 2.92 2.92s2.92-1.31 2.92-2.92-1.31-2.92-2.92-2.92z"/></svg><span>Share</span></button>';
  vd.append(bar);
  const small = () => !!pw || document.pictureInPictureElement === vv, near = d => L[L.indexOf(cur) + d] || '';
  const auto = () => { try { return localStorage.sc_autoplay !== '0'; } catch (e) { return true; } };
  const fitV = () => { vv.style.maxHeight = ''; if (vd.open) vv.style.maxHeight = `calc(100dvh - ${vd.querySelector('.vdh').offsetHeight + bar.offsetHeight + 26}px)`; };
  function load(f){
    cur = f; $('vdT').textContent = name(f); $('vdL').href = './#video-' + f; $('vdE').hidden = true; const n = near(1); $('vdN').disabled = !n; $('vdN').title = n ? 'Next: ' + name(n) : 'This is the last one';
    fitV(); vv.src = f + '.mp4'; vv.play().catch(() => {});
  }
  const go = d => { const f = near(d); if (f) load(f); }, stop = () => { vv.pause(); vv.removeAttribute('src'); vv.load(); cur = ''; };
  const open = () => { vd.showModal(); history.pushState({vd: 1}, ''); fitV(); };
  const file = a => a.getAttribute('href').split('#video-')[1];
  addEventListener('click', e => {
    const a = e.target.closest(sel); if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.button || !vd.showModal) return;
    e.preventDefault(); const f = file(a), t = titleOf(a), P = [];
    // next: first the other videos that are in sight on this page, then the rest of the Videos page
    for (const x of document.querySelectorAll(sel)) if (x.getClientRects().length && !P.includes(file(x))) P.push(file(x));
    if (!P.includes(f)) P.unshift(f); if (t) W[f] = t;
    const k = ALL.findIndex(x => x[0] === f); L = [...P, ...ALL.slice(k + 1).concat(ALL.slice(0, Math.max(k, 0))).filter(x => !x[2] && !P.includes(x[0])).map(x => x[0])];
    if (pw){ back = true; pw.close(); } if (!vd.open) open(); load(f); if (document.pictureInPictureElement === vv) document.exitPictureInPicture().catch(() => {});
  });
  addEventListener('resize', fitV); videoSkipIn(vd, vv);
  vv.addEventListener('error', () => { if (vv.getAttribute('src')) $('vdE').hidden = false; });
  vv.addEventListener('ended', () => { if (auto() && (vd.open || small())) go(1); });
  $('vdX').addEventListener('click', () => vd.close()); $('vdN').addEventListener('click', () => go(1));
  vd.addEventListener('click', e => { if (e.target === vd) vd.close(); });
  vd.addEventListener('close', () => { if (!small()) stop(); if ((history.state || {}).vd) history.back(); });
  const showA = () => { const a = auto(); $('vdA').setAttribute('aria-pressed', String(a)); $('vdA').textContent = 'Autoplay ' + (a ? 'on' : 'off'); }; showA();
  $('vdA').addEventListener('click', () => { try { localStorage.sc_autoplay = auto() ? '0' : '1'; } catch (e) {} showA(); });
  $('vdS').addEventListener('click', () => {
    const t = $('vdS').querySelector('span'), say = x => { t.textContent = x; setTimeout(() => t.textContent = 'Share', 1800); }, u = link(cur);
    if (navigator.share) navigator.share({title: name(cur), url: u}).catch(() => {});
    else if (navigator.clipboard) navigator.clipboard.writeText(u).then(() => say('Link copied'), () => prompt('The link of this video:', u)); else prompt('The link of this video:', u);
  });
  // the mini window: the video goes on while you look at the page. Chrome / Edge on a PC: our own window with ‹ ›; others: the one of the browser
  async function mini(){
    if (vv.paused) vv.play().catch(() => {});
    const plain = () => vv.requestPictureInPicture && vv.requestPictureInPicture().then(() => vd.close()).catch(() => {});
    if (!window.documentPictureInPicture) return plain();
    const H = Math.min(640, Math.round((screen.availHeight || 900) * .6)); let w;
    try { w = await documentPictureInPicture.requestWindow({width: Math.max(240, Math.round(H * (vv.videoWidth || 1080) / (vv.videoHeight || 1920))), height: H, disallowReturnToOpener: true}); } catch (e) { return plain(); }
    pw = w; back = false; const d = w.document, home = vv.nextSibling, st = d.createElement('style'), $$ = i => d.getElementById(i); d.title = 'Scan & Control';
    st.textContent = `html,body{margin:0;height:100%;background:#000;overflow:hidden;font:14px system-ui,sans-serif;color:#fff}video{width:100%;height:100%;max-height:none!important;object-fit:contain;display:block}button{position:fixed;border-radius:50%;background:none;color:#fff;text-shadow:0 0 6px #000,0 0 2px #000;cursor:pointer;z-index:2}button,#t{opacity:0;transition:opacity .2s}.n{top:50%;margin-top:-29px;width:58px;height:58px;border:2px solid #fff9;font-size:40px;line-height:1;padding:0 0 6px}#a{left:10px}#b{right:10px}.sk{bottom:16px;width:48px;height:48px;border:0;padding:7px;background:#0009}.skb{left:50%;margin-left:-56px}.skf{left:50%;margin-left:8px}.sk svg{display:block;width:100%;height:100%}#k{top:8px;right:8px;width:38px;height:38px;border:0;font-size:20px}#t{position:fixed;left:0;right:0;top:0;padding:12px 54px 22px 12px;background:linear-gradient(#000c,#0000);font-weight:600;pointer-events:none}.on button,.on #t,button:focus-visible{opacity:1}[hidden]{display:none}@media (prefers-reduced-motion:reduce){button,#t{transition:none}}`;
    d.head.append(st); d.body.innerHTML = '<div id="t"></div><button class="n" id="a" aria-label="Previous video">‹</button><button class="n" id="b" aria-label="Next video">›</button><button id="k" aria-label="Back to the player" title="Back to the player">⤢</button>'; d.body.prepend(vv); videoSkip(vv, d.body); vv.play().catch(() => {});
    const upd = () => { $$('a').hidden = !near(-1); $$('b').hidden = !near(1); $$('t').textContent = name(cur); }; upd(); vv.addEventListener('play', upd);
    $$('a').onclick = () => go(-1); $$('b').onclick = () => go(1); $$('k').onclick = () => { back = true; w.close(); open(); };
    let tm = 0; d.addEventListener('mousemove', () => { d.body.classList.add('on'); clearTimeout(tm); tm = setTimeout(() => d.body.classList.remove('on'), 2500); }); d.addEventListener('mouseleave', () => d.body.classList.remove('on'));
    d.addEventListener('keydown', e => { if (e.key === 'ArrowLeft') go(-1); if (e.key === 'ArrowRight') go(1); });
    w.addEventListener('pagehide', () => { vv.removeEventListener('play', upd); vd.insertBefore(vv, home); pw = null; if (back) vv.play().catch(() => {}); else stop(); back = false; });
    vd.close();
  }
  if (window.documentPictureInPicture || document.pictureInPictureEnabled && vv.requestPictureInPicture){ $('vdP').hidden = false; $('vdP').addEventListener('click', mini); }
  vv.addEventListener('leavepictureinpicture', () => { if (vd.open || !cur) return; if (!vv.paused && !vv.ended) open(); else stop(); });   // still playing = “back to the page”, else closed
  if ('mediaSession' in navigator) vv.addEventListener('play', () => { if (!cur) return; const ms = navigator.mediaSession, set = (a, d) => { try { ms.setActionHandler(a, near(d) ? () => go(d) : null); } catch (e) {} }; set('previoustrack', -1); set('nexttrack', 1);
    try { ms.metadata = new MediaMetadata({title: name(cur), artist: 'Lubèrth Dijkman · Scan & Control'}); } catch (e) {} });
}
