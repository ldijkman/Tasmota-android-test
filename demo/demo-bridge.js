// Demo bridge for GitHub Pages.
// The Android app gives the page a `window.Tasmota` object (see MainActivity.java -> Bridge).
// This file fakes that object with a few simulated Tasmota switches, so the real
// index.html runs unchanged in any browser. Nothing here talks to a real network.
(function () {
  'use strict';

  // After "Reset demo": clear once more before the page starts (the page saves a few things while it closes)
  const clearDemo = () => { try { Object.keys(localStorage).filter(k => k.startsWith('tas_')).forEach(k => localStorage.removeItem(k)); } catch (e) {} };
  try { if (sessionStorage.getItem('demo_reset')) { sessionStorage.removeItem('demo_reset'); clearDemo(); } } catch (e) {}

  // 23 Dec 2026: the demo starts in the Blue theme (first visit and after Reset demo); a theme the visitor picks stays.
  // ?theme=dark (or any theme name) in the address picks one for a link.
  try {
    const q = (location.search.match(/[?&]theme=([a-z]+)/) || [])[1];
    if (q) localStorage.setItem('tas_theme', q === 'auto' ? '' : q);
    else if (!localStorage.getItem('tas_demo_thm')) { if (!localStorage.getItem('tas_theme')) localStorage.setItem('tas_theme', 'blue'); }
    localStorage.setItem('tas_demo_thm', '1');
    // 25 Dec 2026: the app's "New here? Watch how to start" card also in the demo (first 5 visits, or until ✕), although the demo starts with switches
    if (!localStorage.getItem('tas_demo_first')) { localStorage.setItem('tas_first', '{"n":0}'); localStorage.setItem('tas_demo_first', '1'); }
  } catch (e) {}

  // First start of the demo (also after "Reset demo"): example switches with icons and on colours
  try {
    if (!localStorage.getItem('tas_devs')) {
      const D = (ip, friendly, name, icon, oncolor, group) => Object.assign({ ip: '10.10.100.' + ip, friendly, name, icon, oncolor }, group ? { group } : {});
      localStorage.setItem('tas_devs', JSON.stringify([
        D(114, 'Plafond LED', 'plafond-led', 'ceiling', '#ffffff', 'living'),
        D(131, 'Desk lamp', 'bureau', 'desk', '#b48cff', 'living'),
        D(115, 'Kitchen', 'keuken', 'spot', '#ffd27a'),
        D(120, 'Garden lights', 'tuin', 'tree', '#3ccf6e')
      ]));
      localStorage.setItem('tas_groups', JSON.stringify([{ id: 'living', name: 'Living', color: '#3ccf6e' }]));
      localStorage.setItem('tas_devs_ordered', '1');
    }
    // the thermostat Shelly (also added once for people who opened the demo before)
    if (!localStorage.getItem('tas_demo_th1')) {
      const devs = JSON.parse(localStorage.getItem('tas_devs') || '[]');
      if (!devs.some(d => d.ip === '10.10.100.153')) devs.push({ ip: '10.10.100.153', kind: 'shelly', gen: 3, comp: 'switch', model: 'S1G3',
        name: 'shelly1g3-ecda3bc1e2f0', friendly: 'Living room', mac: 'EC:DA:3B:C1:E2:F0', icon: 'fire', oncolor: '#ff6a1f', group: 'living', thermo: 1 });
      localStorage.setItem('tas_devs', JSON.stringify(devs));
      if (!localStorage.getItem('tas_groups')) localStorage.setItem('tas_groups', JSON.stringify([{ id: 'living', name: 'Living', color: '#3ccf6e' }]));
      localStorage.setItem('tas_demo_th1', '1');
    }
    // Kitchen: Tasmota with the Rules thermostat (also added once for people who opened the demo before)
    if (!localStorage.getItem('tas_demo_tth')) {
      const devs = JSON.parse(localStorage.getItem('tas_devs') || '[]'), k = devs.find(d => d.ip === '10.10.100.115');
      if (k) { k.tth = 'AM2301#Temperature'; localStorage.setItem('tas_devs', JSON.stringify(devs)); }
      localStorage.setItem('tas_demo_tth', '1');
    }
    // Christmas group with the four twinkling icons (also added once for people who opened the demo before)
    if (!localStorage.getItem('tas_demo_xmas')) {
      const devs = JSON.parse(localStorage.getItem('tas_devs') || '[]'), X = (ip, friendly, name, icon, oncolor) => ({ ip: '10.10.100.' + ip, friendly, name, icon, oncolor, group: 'xmas' });
      [X(160, 'Xmas tree', 'kerstboom', 'xmaslights', '#3ccf6e'), X(161, 'String lights', 'lichtsnoer', 'stringlights', '#ff5ad1'),
       X(162, 'Xmas tree, warm white', 'kerstboom-warm', 'warmtree', '#ffd27a'), X(163, 'String lights, warm white', 'lichtsnoer-warm', 'warmlights', '#ffd27a')]
        .forEach(d => { if (!devs.some(x => x.ip === d.ip)) devs.push(d); });
      localStorage.setItem('tas_devs', JSON.stringify(devs));
      const g = JSON.parse(localStorage.getItem('tas_groups') || '[]');
      if (!g.some(x => x.id === 'xmas')) g.push({ id: 'xmas', name: 'Christmas', color: '#e5484d' });
      localStorage.setItem('tas_groups', JSON.stringify(g));
      localStorage.setItem('tas_demo_xmas', '1');
    }
    // 28.79: an Action LSC plug with OpenBeken (schedules are kept in its autoexec.bat)
    if (!localStorage.getItem('tas_demo_obk')) {
      const devs = JSON.parse(localStorage.getItem('tas_devs') || '[]');
      if (!devs.some(d => d.ip === '10.10.100.170')) devs.push({ ip: '10.10.100.170', friendly: 'LSC plug', name: 'obk-lsc-plug', icon: 'plug', oncolor: '#3ccf6e', obk: 1 });
      localStorage.setItem('tas_devs', JSON.stringify(devs));
      localStorage.setItem('tas_demo_obk', '1');
    }
    // 23 Dec 2026: two example scenes, "All on" (every switch, not the thermostats) and "All off"
    if (!localStorage.getItem('tas_demo_sc')) {
      const devs = JSON.parse(localStorage.getItem('tas_devs') || '[]'), sc = JSON.parse(localStorage.getItem('tas_scenes') || '[]'), acts = {};
      devs.filter(d => !d.tth && d.ip !== '10.10.100.153').forEach(d => acts[d.ip] = 'on');
      if (!sc.some(x => x.id === 'demo-all-on')) sc.push({ id: 'demo-all-on', name: 'All on', icon: 'bulb', acts, others: false, timers: '', icolor: '#f5a623' });
      if (!sc.some(x => x.id === 'demo-all-off')) sc.push({ id: 'demo-all-off', name: 'All off', icon: 'moon', acts: {}, others: true, timers: '', icolor: '#7aa2ff' });
      localStorage.setItem('tas_scenes', JSON.stringify(sc));
      localStorage.setItem('tas_demo_sc', '1');
    }
  } catch (e) {}

  const SUBNET = '10.10.100.';
  const devices = {
    '10.10.100.114': Object.assign(dev('plafond-led', 'Plafond LED', true), { watt: 18, kwh: 41.2 }),
    '10.10.100.115': Object.assign(dev('keuken', 'Kitchen', false), { sns: { AM2301: { Temperature: 21.4, Humidity: 55 } }, watt: 2100, idle: 1.2, kwh: 312.7, mem: { 1: '21.7', 2: '22.3', 3: '21.7', 4: '22.3', 5: '16.7', 6: '17.3', 7: 'comfort' }, rule1: { on: true, rules: 'ON Tele-AM2301#Temperature<%mem1% DO Power1 1 ENDON ON Tele-AM2301#Temperature>%mem2% DO Power1 0 ENDON ON Tele-AM2301#Temperature DO RuleTimer1 180 ENDON ON System#Boot DO RuleTimer1 180 ENDON ON Rules#Timer=1 DO Power1 0 ENDON' } }),   // Rules thermostat (Mem1 on below, Mem2 off above)
    '10.10.100.120': Object.assign(dev('tuin', 'Garden lights', false), { sns: { DS18B20: { Temperature: 6.3 } } }),
    '10.10.100.131': Object.assign(dev('bureau', 'Desk lamp', true), { dim: 60 }),   // 29.69: a Tasmota lamp that can dim
    '10.10.100.140': Object.assign(dev('garage', 'Garage', false), { protected: true }),   // switch with web password "demo"
    // Christmas: the four twinkling icons (they twinkle while the switch is on)
    '10.10.100.170': Object.assign(dev('obk-lsc-plug', 'LSC plug', false), { obk: true, timers: {}, files: {}, ev: [], ntp: false, tz: '0' }),   // OpenBeken: no Timers, clock events + LittleFS
    '10.10.100.160': dev('kerstboom', 'Xmas tree', true),
    '10.10.100.161': dev('lichtsnoer', 'String lights', true),
    '10.10.100.162': dev('kerstboom-warm', 'Xmas tree, warm white', true),
    '10.10.100.163': dev('lichtsnoer-warm', 'String lights, warm white', true)
  };

  function dev(name, friendly, on) {
    const t = (n, mode, time, action) => ({ Enable: 1, Mode: mode, Time: time, Window: 0, Days: '1111111', Repeat: 1, Output: 1, Action: action });
    return {
      name, friendly, topic: 'tasmota_' + name, on,
      timers: { Timer1: t(1, 2, '00:30', 1), Timer2: t(2, 0, '23:00', 0), Timer3: t(3, 0, '07:00', 1), Timer4: t(4, 1, '00:00', 0) },
      lat: 52.37, lon: 4.89
    };
  }

  const pad = n => String(n).padStart(2, '0');
  function localIso(d = new Date()) {
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  }
  // Rough sunrise/sunset (NOAA approximation), good enough for a demo
  function sunTimes(lat, lon) {
    const now = new Date(), rad = Math.PI / 180;
    const doy = Math.floor((now - new Date(now.getFullYear(), 0, 0)) / 864e5);
    const g = 2 * Math.PI / 365 * (doy - 1);
    const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g);
    const eq = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
    const ha = Math.acos(Math.cos(90.833 * rad) / (Math.cos(lat * rad) * Math.cos(decl)) - Math.tan(lat * rad) * Math.tan(decl)) / rad;
    const tz = -now.getTimezoneOffset();
    const fmt = m => { m = ((Math.round(m) % 1440) + 1440) % 1440; return pad(Math.floor(m / 60)) + ':' + pad(m % 60); };
    return { rise: fmt(720 - 4 * (lon + ha) - eq + tz), set: fmt(720 - 4 * (lon - ha) - eq + tz) };
  }

  function status(d) {
    return { Status: { Module: 1, DeviceName: d.name, FriendlyName: [d.friendly], Topic: d.topic, Power: d.on ? 1 : 0 } };
  }

  // Answer one Tasmota command the way real firmware does
  // Auto-off (PulseTime1): 1-111 = tenths of a second, 112+ = seconds + 100
  const pulseSec = v => { v = +v || 0; return v > 111 ? v - 100 : v / 10; };
  const secPulse = s => s <= 0 ? 0 : s <= 11.1 ? Math.round(s * 10) : Math.round(s) + 100;
  function checkPulse(d) { if (d.offAt && Date.now() >= d.offAt) { d.on = false; d.offAt = null; } }
  // demo of the Rules thermostat: the switch follows Mem1 / Mem2 like the rule in a real Tasmota
  function ruleTick(d, sns) {
    if (!d.rule1 || !d.rule1.on || !/%mem1%/i.test(d.rule1.rules) || !d.mem) return;
    const s = (d.rule1.rules.match(/Tele-([^#]+)#Temperature/) || [])[1], t = ((d.sns || {})[s] || {}).Temperature;
    if (t == null) return;
    const test = /DO Var9 1/.test(d.rule1.rules); d.vars = d.vars || {};
    if (t < +d.mem[1]) { if (test) d.vars[9] = '1'; else d.on = true; } else if (t > +d.mem[2]) { if (test) d.vars[9] = '0'; else d.on = false; }
  }
  // ---- OpenBeken (28.79): the commands the app uses for schedules, and its start-up file ----
  function obkRun(d, line) {   // one script line, like OpenBeken: comments and waitFor are skipped here
    line = String(line || '').trim();
    if (!line || line.startsWith('//') || /^waitFor\b/i.test(line) || /:$/.test(line)) return;
    command(d, line);
  }
  function obkCmd(d, key, arg, cmnd) {
    if (key === 'backlog') { let r = {}; arg.split(';').forEach(c => { r = command(d, c.trim()) || r; }); return r; }
    if (key === 'timers' || /^timer\d+$/.test(key)) return { Command: 'Unknown' };
    if (key === 'status' && arg === '2') return { StatusFWR: { Version: 'OpenBK7231N_1.18.229', BuildDateTime: '2026-11-30', Hardware: 'BK7231N' } };
    if (key === 'status' && arg === '7') return { StatusTIM: { UTC: new Date().toISOString().slice(0, 19), Local: localIso(), StartDST: '2022-03-27T02:00:00', EndDST: '2022-10-30T03:00:00', Timezone: '+01:00', Sunrise: '07:50', Sunset: '17:17' } };
    if (key === 'addclockevent') {
      const t = arg.match(/^(\S+)\s+(\S+)\s+(\d+)\s+(.+)$/); if (!t) return { addClockEvent: 'Error' };
      d.ev.push({ when: t[1], mask: t[2], id: +t[3], cmd: t[4] }); return { addClockEvent: 'OK' };
    }
    if (key === 'removeclockevent') { d.ev = d.ev.filter(e => e.id !== +arg); return { removeClockEvent: 'OK' }; }
    if (key === 'clearclockevents') { d.ev = []; return {}; }
    if (key === 'listclockevents') return { events: d.ev.map(e => `${e.id} ${e.when} ${e.mask} ${e.cmd}`) };
    if (key === 'startdriver') { if (/ntp/i.test(arg)) d.ntp = true; return {}; }
    if (key === 'ntp_timezoneofs') { d.tz = arg; return {}; }
    if (key === 'ntp_setlatlong') { const [a, b] = arg.split(/\s+/).map(Number); d.lat = a; d.lon = b; return {}; }
    if (key === 'startscript') { const f = d.files[arg.split(/\s+/)[0]]; if (f) f.split('\n').forEach(l => obkRun(d, l)); return {}; }
    if (key === 'addrepeatingeventid') return {};
    return undefined;
  }
  // test helper: switch the plug off and on (power cut) - clock events are lost, autoexec.bat runs again
  window.__obkBoot = ip => { const d = devices[ip || '10.10.100.170']; if (!d) return; d.ev = []; d.ntp = false; const f = d.files['autoexec.bat']; if (f) f.split('\n').forEach(l => obkRun(d, l)); return d.ev.length; };
  window.__obkDev = ip => devices[ip || '10.10.100.170'];
  function command(d, cmnd) {
    checkPulse(d);
    const m = cmnd.match(/^(\S+)\s*(.*)$/s) || [];
    const key = (m[1] || '').toLowerCase(), arg = (m[2] || '').trim();
    const power = () => ({ POWER: d.on ? 'ON' : 'OFF' });
    if (d.obk) { const r = obkCmd(d, key, arg, cmnd); if (r !== undefined) return r; }

    if (key === 'power' || key === 'power1') {
      const a = arg.toLowerCase();
      if (a === 'on' || a === '1') d.on = true;
      else if (a === 'off' || a === '0') d.on = false;
      else if (a === 'toggle' || a === '2') d.on = !d.on;
      d.offAt = d.on && d.pulse ? Date.now() + d.pulse * 1000 : null;   // every "on" starts the auto-off again
      return power();
    }
    if (d.dim != null && key === 'dimmer') { if (arg !== '') { d.dim = Math.max(0, Math.min(100, Math.round(+arg) || 0)); d.on = d.dim > 0; } return { POWER: d.on ? 'ON' : 'OFF', Dimmer: d.dim }; }
    if (d.dim != null && key === 'status' && arg === '11') return { StatusSTS: { Time: localIso(), UptimeSec: 864000, POWER: d.on ? 'ON' : 'OFF', Dimmer: d.dim, Wifi: { RSSI: 78 } } };
    if (key === 'status') {
      if (arg === '7') {
        const s = sunTimes(d.lat, d.lon);
        return { StatusTIM: { UTC: new Date().toISOString().slice(0, 19), Local: localIso(), Timezone: 99, Sunrise: s.rise, Sunset: s.set } };
      }
      if (arg === '2') {
        // firmware version and chip, like real firmware (StatusFWR)
        return { StatusFWR: { Version: d.name === 'tuin' ? '13.4.0(release-tasmota)' : '14.3.0(release-tasmota)', BuildDateTime: '2024-10-15T10:00:00',
          Core: '2_7_7', SDK: '2.2.2-dev(38a443e)', CpuFrequency: 80, Hardware: d.name === 'bureau' ? 'ESP32-C3' : 'ESP8285N08' } };
      }
      if (arg === '1') {
        // last restart reason and boot count, like real firmware (StatusPRM)
        return { StatusPRM: { Baudrate: 115200, GroupTopic: 'tasmotas', OtaUrl: 'http://ota.tasmota.com/tasmota/release/tasmota.bin.gz',
          RestartReason: d.name === 'tuin' ? 'Hardware Watchdog' : d.name === 'keuken' ? 'Software/System restart' : 'Power On',
          BootCount: d.name === 'tuin' ? 41 : d.name === 'keuken' ? 9 : 17 } };
      }
      if (arg === '10' || arg === '8') {
        // sensors (temperature, humidity) with a small drift, like a real sensor
        const sns = { Time: localIso() };
        if (d.watt) { const w = d.on ? +(d.watt * (0.97 + Math.random() * 0.06)).toFixed(1) : d.idle || 0;   // energy meter (power lines demo)
          sns.ENERGY = { TotalStartTime: '2025-01-01T00:00:00', Total: +(d.kwh + (Date.now() % 864e5) / 864e5 * 0.2).toFixed(3), Yesterday: 0.31, Today: +((Date.now() % 864e5) / 864e5 * 0.2).toFixed(3), Power: w, Voltage: 231, Current: +(w / 231).toFixed(3), Factor: 0.93 }; }
        Object.keys(d.sns || {}).forEach(k => { const o = {}; Object.keys(d.sns[k]).forEach(f => { o[f] = +(d.sns[k][f] + (Math.random() - .5) * (f === 'Humidity' ? 2 : .2)).toFixed(1); }); sns[k] = o; });
        if (d.sns) sns.TempUnit = 'C';
        ruleTick(d, sns);
        return { StatusSNS: sns };
      }
      return status(d);
    }
    if (key === 'backlog') { let r = {}; arg.split(';').map(x => x.trim()).filter(Boolean).forEach(c => { r = Object.assign(r, command(d, c)); }); return r; }
    if (/^var\d+$/.test(key)) { d.vars = d.vars || {}; const n = key.slice(3); if (arg !== '') d.vars[n] = arg; return { ['Var' + n]: d.vars[n] || '' }; }
    if (/^mem\d+$/.test(key)) { d.mem = d.mem || {}; const n = key.slice(3); if (arg !== '') d.mem[n] = arg; return { ['Mem' + n]: d.mem[n] || '' }; }
    if (/^rule[123]$/.test(key)) { const rk = key; d[rk] = d[rk] || { on: false, rules: '' }; const R = d[rk];
      if (/^(1|on)$/i.test(arg)) R.on = true; else if (/^(0|off)$/i.test(arg)) R.on = false;
      else if (arg === '"') R.rules = ''; else if (arg !== '') R.rules = arg;
      ruleTick(d, null);
      return { ['Rule' + rk.slice(4)]: { State: R.on ? 'ON' : 'OFF', Once: 'OFF', StopOnError: 'OFF', Length: R.rules.length, Free: 511 - R.rules.length, Rules: R.rules } }; }
    if (key === 'event' && d.mem) { const c = /^c$/i.test(arg), e = /^e$/i.test(arg);   // Comfort / Eco of the Rules thermostat (Rule3)
      if (c || e) { d.mem[1] = d.mem[c ? 3 : 5]; d.mem[2] = d.mem[c ? 4 : 6]; d.mem[7] = c ? 'comfort' : 'eco'; ruleTick(d, null); }
      return { Event: 'Done' }; }
    if (key === 'teleperiod') return { TelePeriod: 60 };
    if (key === 'poweronstate') return { PowerOnState: 0 };
    if (key === 'time') return { Time: localIso() };
    if (key === 'pulsetime1' || key === 'pulsetime') {
      if (arg !== '') { d.pulse = pulseSec(arg); d.offAt = d.on && d.pulse ? Date.now() + d.pulse * 1000 : null; }
      const rem = d.offAt ? Math.max(0, (d.offAt - Date.now()) / 1000) : 0;
      return { PulseTime1: { Set: secPulse(d.pulse || 0), Remaining: secPulse(rem) } };
    }
    if (key === 'timers') return Object.assign({ Timers: 'ON' }, d.timers);
    const tm = key.match(/^timer(\d+)$/);
    if (tm) {
      const k = 'Timer' + tm[1];
      if (arg) { try { d.timers[k] = Object.assign({}, d.timers[k], JSON.parse(arg)); } catch (e) { return { Command: 'Error' }; } }
      return { [k]: d.timers[k] || { Enable: 0 } };
    }
    if (key === 'friendlyname1' || key === 'friendlyname') { if (arg) d.friendly = arg; return { FriendlyName1: d.friendly }; }
    if (key === 'devicename') { if (arg) d.name = arg; return { DeviceName: d.name }; }
    if (key === 'latitude') { if (arg) d.lat = parseFloat(arg); return { Latitude: d.lat }; }
    if (key === 'longitude') { if (arg) d.lon = parseFloat(arg); return { Longitude: d.lon }; }
    return { Command: 'Unknown' };
  }

  // Same callback format as the Java bridge: __tasCb(id, ok, base64(utf8 text))
  // Shellys in the demo (Gen2+ RPC API): a Plus 1PM switch, a Duo Bulb Gen3 (white) and a Multicolor Bulb Gen3
  const shellies = {
    [SUBNET + '150']: { on: false, comp: 'switch', app: 'Plus1PM', model: 'SNSW-001P16EU', gen: 2, id: 'shellyplus1pm-a8032ab1c2d4', mac: 'A8032AB1C2D4' },
    [SUBNET + '151']: { on: false, comp: 'cct', app: 'DuoBulbG3', model: 'S3BL-D010009AEU', gen: 3, id: 'shellyduobulbg3-e4b063b1a2c4', mac: 'E4B063B1A2C4', bri: 70, ct: 3000 },
    [SUBNET + '152']: { on: false, comp: 'rgbcct', app: 'RGBCCTBulbG3', model: 'S3BL-C010007AEU', gen: 3, id: 'shellyrgbcctbulbg3-e4b063b1d7f0', mac: 'E4B063B1D7F0', bri: 80, ct: 4000, rgb: [255, 80, 0], mode: 'rgb' },
    // Shelly 1 Gen3 with the Sensor Add-on + 1 DS18B20, the thermostat script already installed (runs here in the browser)
    [SUBNET + '153']: { on: false, comp: 'switch', app: 'S1G3', model: 'S3SW-001X16EU', gen: 3, id: 'shelly1g3-ecda3bc1e2f0', mac: 'ECDA3BC1E2F0', name: 'Living room', room: 19.6, thermo: true, radio: { ap: false, open: false, ble: false } },
  };
  const NS = { switch: 'Switch', cct: 'CCT', rgbcct: 'RGBCCT' };
  Object.values(shellies).forEach(sh => Object.assign(sh, { kvs: {}, jobs: [], nextJob: 1, rev: 1, ver: '1.7.1', loc: { lat: 52.37, lon: 4.9, tz: 'Europe/Amsterdam' }, scripts: {}, nextScript: 1, handlers: [] }));
  const ipOf = sh => Object.keys(shellies).find(ip => shellies[ip] === sh);
  const r1 = x => Math.round(x * 10) / 10;

  // ---- A tiny Shelly script runtime: the real thermostat script (thermostat-script.js) runs in this page ----
  function startScript(sh, sc) {
    if (sc.name === 'Temperature log (Scan & Control)') { sc.running = true; return; }   // the log script only sends to Google: not run here
    stopScript(sc); sc.ep = {}; sc.tm = [];
    const call = (m, a, cb) => {
      const u = new URL('http://' + ipOf(sh) + '/rpc/' + m);
      Object.keys(a || {}).forEach(k => u.searchParams.set(k, JSON.stringify(a[k])));
      const res = shellyApi(sh, u);
      setTimeout(() => { if (cb) { if (res && res.__err) cb(null, -1, res.__err); else cb(res, 0, ''); } }, 20);
    };
    const comp = (k, id) => {
      if (k === 'sys') { const d = new Date(); return { uptime: Math.floor((Date.now() - T0) / 1000) + 86400, time: pad(d.getHours()) + ':' + pad(d.getMinutes()), unixtime: Math.floor(Date.now() / 1000) }; }
      if (k === 'wifi') return { sta_ip: ipOf(sh), status: 'got ip' };
      if (k === 'switch') return { id: 0, output: sh.on };
      if (k === 'temperature') return sh.room != null && +id === 100 ? { id: 100, tC: r1(sh.room) } : null;
      return null;
    };
    const env = {
      Shelly: { call, getComponentStatus: comp, getCurrentScriptId: () => sc.id, addStatusHandler: f => { sh.handlers.push(f); sc.hs = (sc.hs || []).concat(f); } },
      Timer: { set: (ms, rep, f) => { const h = rep ? setInterval(f, ms) : setTimeout(f, ms); sc.tm.push(h); return h; }, clear: h => { clearInterval(h); clearTimeout(h); } },
      HTTPServer: { registerEndpoint: (n, f) => { sc.ep[n] = f; } },
      console: { log: () => {} }
    };
    try { new Function('Shelly', 'Timer', 'HTTPServer', 'console', sc.code)(env.Shelly, env.Timer, env.HTTPServer, env.console); sc.running = true; }
    catch (e) { sc.running = false; console.warn('demo script error', e); }
  }
  function stopScript(sc) {
    (sc.tm || []).forEach(h => { clearInterval(h); clearTimeout(h); }); sc.tm = []; sc.ep = {}; sc.running = false;
    Object.values(shellies).forEach(sh => { sh.handlers = sh.handlers.filter(f => !(sc.hs || []).includes(f)); }); sc.hs = [];
  }
  const T0 = Date.now();
  // install the thermostat once the page has the script code (option A: it is there from the start)
  function ensureThermo(sh) {
    if (!sh.thermo || sh.thInstalled || !window.SH_THERMO_CODE) return;
    sh.thInstalled = true;
    // two ready-made schedules (every day): morning Comfort 06:30–08:30, evening Comfort 17:00–22:30, Eco in between
    const SCH = [['06:30', 1], ['08:30', 0], ['17:00', 1], ['22:30', 0]];
    SCH.forEach(([t, A], k) => {
      const [hh, mm] = t.split(':').map(Number), id = sh.nextJob++;
      sh.jobs.push({ id, enable: true, timespec: `0 ${mm} ${hh} * * *`, calls: [{ method: 'KVS.Set', params: { key: 'th_level', value: A ? 'comfort' : 'eco' } }] });
      sh.kvs['tsc_t' + (k + 1)] = ['1', '0', t, '1111111', String(A), String(id)].join('|');
    });
    const d = new Date(), now = d.getHours() * 60 + d.getMinutes(), inC = (a, b) => now >= a && now < b;
    const comfort = inC(390, 510) || inC(1020, 1350);
    if (!comfort) sh.room = 16.4;   // Eco now: start a bit below 17 °C, so the flame still shows
    Object.assign(sh.kvs, { th_comfort: 21, th_eco: 17, th_level: comfort ? 'comfort' : 'eco', th_mode: 'on', th_test: 'off', th_sensor: 100 });
    const sc = sh.scripts[1] = { id: 1, name: 'Thermostat (Scan & Control)', code: window.SH_THERMO_CODE, enable: true, running: false };
    sh.nextScript = 2; startScript(sh, sc);
    // temperature log to Google: already set up in the demo, the CSV below stands in for the user's Google Sheet
    Object.assign(sh.kvs, { th_glog: 'https://docs.google.com/forms/d/e/DEMO/formResponse', th_gcsv: 'https://docs.google.com/spreadsheets/d/e/DEMO/pub?output=csv',
      pwr_x1: JSON.stringify({ n: 'Plafond LED', k: 't', u: 'http://10.10.100.114/cm?cmnd=Status%208' }) });   // one power line already added
    sh.scripts[2] = { id: 2, name: 'Temperature log (Scan & Control)', code: window.SH_LOG_CODE || '', enable: true, running: true }; sh.nextScript = 3;
  }
  document.addEventListener('DOMContentLoaded', () => Object.values(shellies).forEach(ensureThermo));
  // a link to a screen: wait until the app (and for the Heating screen the thermostat) is ready, then open it
  if (/^#schedules$/i.test(location.hash || '')) window.addEventListener('load', () => {   // demo/#schedules: the thermostat's schedules
    let n = 0; const t = setInterval(() => { n++;
      const ready = typeof openSchedView === 'function' && typeof devThermo === 'object' && Object.values(devThermo).some(x => x && !x.err);
      if (!ready && n < 40) return; clearInterval(t);
      try { history.replaceState(null, '', location.pathname); } catch (e) {}
      try { if (typeof closeSheet === 'function') closeSheet(true); } catch (e) {}
      setTimeout(() => openSchedView(SUBNET + '153'), 1200); }, 300);   // a moment more: the device list must be complete too
  });
  // demo/#today: the Today view with all schedules (on a fresh load, and when only the #today part of the address changes)
  const demoToday = () => {
    if (!/^#today$/i.test(location.hash || '')) return;
    let n = 0; const t = setInterval(() => { n++;
      const ready = typeof openToday === 'function' && typeof devSched === 'object' && Object.keys(devSched).length >= 3;
      if (!ready && n < 40) return; clearInterval(t);
      try { history.replaceState(null, '', location.pathname); } catch (e) {}
      try { if (typeof closeSheet === 'function') closeSheet(true); } catch (e) {}
      setTimeout(() => { try { openToday(); } catch (e) {} }, ready && n > 1 ? 800 : 0); }, 300);
  };
  window.addEventListener('load', demoToday);
  window.addEventListener('hashchange', demoToday);
  // demo/#open-hue, #open-menu, … : the "Try it in the live demo" buttons of the How it works page (site/manual.html). Only the names in this list work.
  const demoOpen = () => {
    const w = (/^#open-([a-z]+)$/i.exec(location.hash || '') || [])[1]; if (!w) return;
    const sheet = ['settings', 'hue', 'ikea', 'wiz', 'tapo', 'govee', 'lsc', 'snf', 'net', 'exp', 'share', 'tips', 'about'], own = {
      menu: () => toggleMenu(true), houselog: () => openHl(), cameras: () => camOpen(), energy: () => openEnergyView(SUBNET + '114'), edit: () => editDev(SUBNET + '114'),
      light: () => hueLightOpen('1'), rule: () => { openRules(); editRule(null); }, scene: () => { openScenes(); editScene(null); }, schedules: () => openSchedView(SUBNET + '114') };
    const go = sheet.includes(w) ? () => openSheet(w) : Object.prototype.hasOwnProperty.call(own, w) ? own[w] : null; if (!go) return;
    let n = 0; const t = setInterval(() => { n++;
      const ready = typeof openSheet === 'function' && typeof devSched === 'object' && Object.keys(devSched).length >= 3;
      if (!ready && n < 40) return; clearInterval(t);
      try { history.replaceState(null, '', location.pathname); localStorage.setItem('tas_tips_seen', '1'); closeSheet(true); } catch (e) {}
      setTimeout(() => { try { go(); } catch (e) {} }, n > 1 ? 800 : 0); }, 300);
  };
  window.addEventListener('load', demoOpen);
  window.addEventListener('hashchange', demoOpen);
  if (/^#(thermostat|tiles|scenes|history)$/i.test(location.hash || '')) window.addEventListener('load', () => {
    const want = location.hash.slice(1).toLowerCase(); let n = 0;
    const t = setInterval(() => {
      n++;
      const ready = typeof window.__openLink === 'function' && ((want !== 'thermostat' && want !== 'history') ||
        (typeof devThermo === 'object' && Object.values(devThermo).some(x => x && !x.err)));
      if (!ready && n < 40) return;
      clearInterval(t);
      try { if (typeof closeSheet === 'function') closeSheet(true); } catch (e) {}
      window.__openLink();
    }, 300);
  });
  // the Shelly's own schedules: run a job when its minute comes (simple "0 m h * * *" timespecs)
  setInterval(() => {
    const d = new Date(), key = d.getHours() * 60 + d.getMinutes();
    Object.values(shellies).forEach(sh => (sh.jobs || []).forEach(j => {
      const m = j.enable && String(j.timespec || '').match(/^0 (\d+) (\d+) \* \* \*$/);
      if (!m || +m[2] * 60 + +m[1] !== key || j.ran === key) return;
      j.ran = key;
      (j.calls || []).forEach(c => { const u = new URL('http://' + ipOf(sh) + '/rpc/' + c.method);
        Object.keys(c.params || {}).forEach(k => u.searchParams.set(k, JSON.stringify(c.params[k]))); shellyApi(sh, u); });
    }));
  }, 20000);
  // the room: warms up while the heating is on, cools down slowly when it is off; the sensor reports every 0.1 °C
  setInterval(() => {
    Object.values(shellies).forEach(sh => {
      if (sh.room == null) return;
      if (sh.tgAt && Date.now() / 1000 >= sh.tgAt) { sh.on = !sh.on; sh.tgAt = null; }   // watchdog: toggle_after ran out
      const before = r1(sh.room);
      sh.room = Math.max(14, Math.min(27, sh.room + (sh.on ? 0.1 : -0.04)));
      const now = r1(sh.room);
      if (now !== before) sh.handlers.slice().forEach(f => { try { f({ component: 'temperature:100', id: 100, delta: { id: 100, tC: now } }); } catch (e) {} });
    });
  }, 5000);
  shellies[SUBNET + '152'].errors = ['overtemp'];   // demo: the colour bulb shows a warning
  function shellyApi(sh, u) {
    const p = u.pathname, q = k => u.searchParams.get(k), js = k => { try { return JSON.parse(q(k)); } catch (e) { return q(k); } };
    const ns = NS[sh.comp];
    if (sh.offAt && Date.now() / 1000 >= sh.offAt) { sh.on = false; sh.offAt = null; }   // auto-off reached
    const startTimer = () => { sh.offAt = sh.on && sh.autoOff ? Date.now() / 1000 + sh.autoOff : null; sh.started = sh.offAt ? Date.now() / 1000 : null; };
    const status = () => Object.assign({ id: 0, source: 'init', output: sh.on },
      sh.comp === 'switch' ? Object.assign(/PM|Plug/i.test(sh.app || '') ? { apower: sh.on ? 18.2 : 0, voltage: 231.4, current: sh.on ? 0.079 : 0, pf: 0.98, aenergy: { total: 1234.5 + (Date.now() / 1000 % 86400) / 3600 * 18.2 } } : {}, { temperature: { tC: 41.2 } })
        : { brightness: sh.bri, ct: sh.ct, apower: sh.on ? +(sh.bri * 0.09).toFixed(1) : 0, temperature: { tC: sh.comp === 'cct' ? 47.5 : 52.1 } },
      sh.errors ? { errors: sh.errors } : {},
      sh.comp === 'rgbcct' ? { mode: sh.mode, rgb: sh.rgb } : {},
      sh.offAt ? { timer_started_at: sh.started, timer_duration: sh.autoOff } : {},
      sh.tgAt ? { timer_started_at: sh.tgStart, timer_duration: sh.tgDur } : {});
    if (p === '/shelly') return { name: sh.name || null, id: sh.id, mac: sh.mac, model: sh.model, gen: sh.gen, fw_id: '20250924-062743/1.7.1-gd336f31', ver: '1.7.1', app: sh.app, auth_en: false };
    if (p === '/rpc/Shelly.GetDeviceInfo') return { name: sh.name || null, id: sh.id, mac: sh.mac, model: sh.model, gen: sh.gen, fw_id: '20250924-062743/' + sh.ver + '-gd336f31', ver: sh.ver, app: sh.app, auth_en: false };
    if (p === '/rpc/Shelly.Update') { sh.updating = Date.now(); setTimeout(() => { sh.ver = '1.7.2'; sh.updating = 0; }, 4000); return null; }
    ensureThermo(sh);
    if (sh.tgAt && Date.now() / 1000 >= sh.tgAt) { sh.on = !sh.on; sh.tgAt = null; }
    const sp = p.match(/^\/script\/(\d+)\/(\w+)$/);
    if (sp) {
      const sc = sh.scripts[sp[1]], f = sc && sc.running && sc.ep[sp[2]];
      if (!f) return { __err: 'HTTP 404 Not Found' };
      const res = { code: 200, body: '', send() { this.sent = true; } }; f({ query: '' }, res);
      try { return JSON.parse(res.body); } catch (e) { return { __raw: res.body }; }
    }
    if (p === '/rpc/Script.List') return { scripts: Object.values(sh.scripts).map(x => ({ id: x.id, name: x.name, enable: x.enable, running: x.running })) };
    if (p === '/rpc/Script.Create') { const id = sh.nextScript++; sh.scripts[id] = { id, name: js('name') || 'script_' + id, code: '', enable: false, running: false }; return { id }; }
    if (p === '/rpc/Script.PutCode') { const x = sh.scripts[js('id')]; if (!x) return { __err: 'HTTP 500 {"code":-105,"message":"Script not found"}' }; x.code = js('append') ? x.code + js('code') : js('code'); return { len: x.code.length }; }
    if (p === '/rpc/Script.SetConfig') { const x = sh.scripts[js('id')]; if (x) { const c = js('config') || {}; if ('enable' in c) x.enable = !!c.enable; if (c.name) x.name = c.name; } return { restart_required: false }; }
    if (p === '/rpc/Script.Start') { const x = sh.scripts[js('id')]; if (!x) return { __err: 'HTTP 500 {"code":-105,"message":"Script not found"}' }; const was = x.running; startScript(sh, x); return { was_running: was }; }
    if (p === '/rpc/Script.Stop') { const x = sh.scripts[js('id')]; if (x) { const was = x.running; stopScript(x); return { was_running: was }; } return { __err: 'HTTP 500 {"code":-105,"message":"Script not found"}' }; }
    if (p === '/rpc/Script.Delete') { const x = sh.scripts[js('id')]; if (x) { stopScript(x); delete sh.scripts[js('id')]; } return null; }
    if (p === '/rpc/KVS.Delete') { delete sh.kvs[js('key')]; return { rev: ++sh.rev }; }
    if (p === '/rpc/Shelly.GetStatus' && sh.room != null) return { sys: { uptime: 86400 * 3 + 5123, available_updates: sh.ver === '1.7.2' ? {} : { stable: { version: '1.7.2' } } }, wifi: { sta_ip: u.hostname, status: 'got ip', ssid: 'Demo-WiFi', rssi: -55 },
      mqtt: { connected: !!(sh.mqtt && sh.mqtt.enable && sh.mqtt.connected) }, 'switch:0': status(), 'temperature:100': { id: 100, tC: r1(sh.room) } };
    if (p === '/rpc/Shelly.GetStatus') return { sys: { uptime: 86400 * 3 + 5123, available_updates: sh.ver === '1.7.2' ? {} : { stable: { version: '1.7.2' } } }, wifi: { sta_ip: u.hostname, status: 'got ip', ssid: 'Demo-WiFi', rssi: -58 }, mqtt: { connected: !!(sh.mqtt && sh.mqtt.enable && sh.mqtt.connected) }, [sh.comp + ':0']: status() };
    if (p === '/rpc/Sys.SetConfig') { try { const c = JSON.parse(q('config') || '{}'); if (c.device && 'name' in c.device) sh.name = c.device.name; if (c.location) Object.assign(sh.loc, c.location); } catch (e) {} return { restart_required: false }; }
    if (!sh.radio) sh.radio = sh.comp === 'switch' ? { ap: true, open: true, ble: true } : { ap: false, open: false, ble: true };
    if (!sh.mqtt) sh.mqtt = sh.comp === 'switch' ? { enable: true, server: '10.10.100.2:1883', connected: true } : sh.comp === 'rgbcct' ? { enable: true, server: '10.10.100.9:1883', connected: false } : { enable: false, server: null, connected: false };
    if (p === '/rpc/Shelly.GetConfig' && sh.room != null) return { ble: { enable: sh.radio.ble, rpc: { enable: sh.radio.ble } }, wifi: { ap: { ssid: 'Shelly-' + sh.mac, is_open: sh.radio.open, enable: sh.radio.ap }, sta: { ssid: 'Demo-WiFi', enable: true } },
      sys: { device: { name: sh.name || null } }, mqtt: { enable: sh.mqtt.enable, server: sh.mqtt.server, client_id: sh.id }, 'temperature:100': { id: 100, name: 'Living room' } };
    if (p === '/rpc/Shelly.GetConfig') return { ble: sh.comp === 'switch' ? { rpc: { enable: sh.radio.ble } } : { enable: sh.radio.ble, rpc: { enable: true } }, wifi: { ap: { ssid: 'Shelly-' + sh.mac, is_open: sh.radio.open, enable: sh.radio.ap }, sta: { ssid: 'Demo-WiFi', enable: true } }, sys: { device: { name: sh.name || null } }, mqtt: { enable: sh.mqtt.enable, server: sh.mqtt.server, client_id: sh.id } };
    if (p === '/rpc/Wifi.SetConfig') { try { const c = JSON.parse(q('config') || '{}'); if (c.ap && 'enable' in c.ap) sh.radio.ap = !!c.ap.enable; } catch (e) {} return { restart_required: false }; }
    if (p === '/rpc/BLE.SetConfig') { try { const c = JSON.parse(q('config') || '{}'); if ('enable' in c) sh.radio.ble = !!c.enable; if (c.rpc && 'enable' in c.rpc) sh.radio.ble = !!c.rpc.enable; } catch (e) {} return { restart_required: true }; }
    if (p === '/rpc/Sys.GetConfig') return { device: { name: sh.name || null, mac: sh.mac }, location: Object.assign({}, sh.loc) };
    if (p === '/rpc/Sys.GetStatus') return { mac: sh.mac, unixtime: Math.floor(Date.now() / 1000), time: new Date().toTimeString().slice(0, 5), uptime: 86400 * 3 + 5123 };
    // KVS and Schedule (schedules from the app are stored as jobs, like on a real Gen2+ Shelly)
    if (p === '/rpc/KVS.Get') { const k = js('key'); return k in sh.kvs ? { etag: 'x', value: sh.kvs[k] } : { __err: 'HTTP 500 {"code":-105,"message":"Argument key not found"}' }; }
    // like Shelly firmware 1.4: a string value from a GET parameter is stored without unescaping \" inside it
    if (p === '/rpc/KVS.Set') { const raw = String(q('value') || ''); sh.kvs[js('key')] = /^".*"$/.test(raw) ? raw.slice(1, -1) : js('value'); return { etag: 'x', rev: ++sh.rev }; }
    if (p === '/rpc/KVS.GetMany') { const m = new RegExp('^' + String(js('match') || '*').replace(/[.]/g, '\\.').replace(/\*/g, '.*') + '$'); return { items: Object.keys(sh.kvs).filter(k => m.test(k)).map(k => ({ key: k, etag: 'x', value: sh.kvs[k] })), offset: 0, total: 0 }; }
    if (p === '/rpc/Schedule.List') return { jobs: sh.jobs, rev: sh.rev };
    if (p === '/rpc/Schedule.Create') { if (sh.jobs.length >= 20) return { __err: 'HTTP 500 {"code":-103,"message":"Too many jobs"}' }; const j = { id: sh.nextJob++, enable: js('enable') !== false, timespec: js('timespec'), calls: js('calls') }; sh.jobs.push(j); return { id: j.id, rev: ++sh.rev }; }
    if (p === '/rpc/Schedule.Update') { const j = sh.jobs.find(x => x.id === +js('id')); if (!j) return { __err: 'HTTP 500 {"code":-105,"message":"Job not found"}' }; ['enable', 'timespec', 'calls'].forEach(k => { if (q(k) != null) j[k] = js(k); }); return { rev: ++sh.rev }; }
    if (p === '/rpc/Schedule.Delete') { const i = sh.jobs.findIndex(x => x.id === +js('id')); if (i < 0) return { __err: 'HTTP 500 {"code":-105,"message":"Job not found"}' }; sh.jobs.splice(i, 1); return { rev: ++sh.rev }; }
    if (p === `/rpc/${ns}.GetConfig`) return Object.assign({ id: 0, name: null, auto_on: false, auto_off: !!sh.autoOff, auto_off_delay: sh.autoOff || 60 }, ns === 'Switch' ? { in_mode: sh.inMode || 'follow' } : {});
    if (p === `/rpc/${ns}.SetConfig`) { try { const c = JSON.parse(q('config') || '{}'); if ('auto_off' in c) sh.autoOff = c.auto_off ? +c.auto_off_delay || 0 : 0; if (c.in_mode) sh.inMode = c.in_mode; } catch (e) {} startTimer(); return { restart_required: false }; }
    if (p === '/rpc/Input.GetConfig') return { id: 0, name: null, type: sh.inType || 'switch', enable: true, invert: false };
    if (p === '/rpc/Input.SetConfig') { try { const c = JSON.parse(q('config') || '{}'); if (c.type) sh.inType = c.type; } catch (e) {} return { restart_required: false }; }
    if (p === `/rpc/${ns}.GetStatus`) return status();
    if (p === `/rpc/${ns}.Set`) {
      const was = sh.on;
      if (q('on') != null) sh.on = q('on') === 'true';
      const ta = +js('toggle_after') || 0;   // the thermostat's watchdog: switch back after ta seconds
      if (q('on') != null) { sh.tgAt = ta ? Date.now() / 1000 + ta : null; sh.tgStart = ta ? Date.now() / 1000 : null; sh.tgDur = ta || null; }
      if (q('brightness') != null) sh.bri = Math.max(0, Math.min(100, +q('brightness')));
      if (q('ct') != null) sh.ct = Math.max(2700, Math.min(6500, +q('ct')));
      if (q('rgb') != null) sh.rgb = js('rgb');
      if (q('mode') != null) sh.mode = js('mode');
      startTimer(); return sh.comp === 'switch' ? { was_on: was } : null;
    }
    if (p === `/rpc/${ns}.Toggle`) { const was = sh.on; sh.on = !sh.on; startTimer(); return { was_on: was }; }
    return { code: 404, message: 'No handler for ' + p };
  }
  function reply(id, ok, text, delay) {
    const b64 = btoa(unescape(encodeURIComponent(text)));
    setTimeout(() => window.__tasCb && window.__tasCb(id, ok, b64), delay == null ? 150 + Math.random() * 250 : delay);
  }

  function inRange(range, ip) {
    const r = (range || '').trim().toLowerCase();
    if (!r || r === 'auto') return ip.startsWith(SUBNET);
    const m = r.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?:\.(?:x|\*|0\/24|(\d{1,3})(?:\s*-\s*(\d{1,3}))?))?(?:\/24)?$/);
    if (!m) return null;
    const pre = `${m[1]}.${m[2]}.${m[3]}.`, last = +ip.split('.')[3];
    const from = m[4] ? +m[4] : 1, to = m[5] ? +m[5] : (m[4] ? +m[4] : 254);
    return ip.startsWith(pre) && last >= from && last <= to;
  }

  // for recordings: make a running auto-off end in a few seconds
  window.__demoPulseSoon = (ip, sec) => { const d = devices[ip]; if (d && d.offAt) d.offAt = Date.now() + sec * 1000; };

  // three days of made-up readings every 10 minutes: schedule Comfort 21 / Eco 17, boiler on when below target, a woodstove in the evening
  function demoCsv() {
    const out = ['Timestamp,device,temp,target,heating,level,t2,t3,t4,t5,humidity,input,analog,volt,shelly_c,x1,x2,x3,x4,x5,x6,x7,x8,x9,x10'];
    const step = 600e3, end = Math.floor(Date.now() / step) * step; let room = 18.5, heat = false;
    for (let t = end - 3 * 86400e3; t <= end; t += step) {
      const d = new Date(t), m = d.getHours() * 60 + d.getMinutes(), comfort = (m >= 390 && m < 510) || (m >= 1020 && m < 1350);
      const target = comfort ? 21 : 17, stove = m >= 1140 && m < 1380, outside = 4 + 3 * Math.sin((m - 540) / 1440 * 2 * Math.PI);
      heat = !stove && (heat ? room < target + 0.3 : room < target - 0.3);   // with the switch margin, like the real script
      room += (heat ? 0.45 : 0) + (stove ? 0.15 : 0) - (room - outside) * 0.006; room = Math.min(room, 27);
      const p = n => String(n).padStart(2, '0');
      out.push(`${d.getMonth() + 1}/${d.getDate()}/${d.getFullYear()} ${d.getHours()}:${p(d.getMinutes())}:02,Living room,${room.toFixed(1)},${target},${heat ? 1 : 0},${comfort ? 'comfort' : 'eco'},${outside.toFixed(1)},,,,,,,,${(41 + (heat ? 3 : 0)).toFixed(1)},${(m >= 1050 && m < 1410) || (m >= 400 && m < 480) ? (17 + Math.random()).toFixed(1) : 0},,,,,,,,,`);   // x1: Plafond LED on in the evening
    }
    return out.join('\n');
  }
  // a pretend Philips Hue Bridge (local API v1) at .50: /api/config, pairing, lights
  try { if (!localStorage.getItem('tas_demo_hue')) { localStorage.setItem('tas_hue', JSON.stringify({ip: SUBNET + '50', key: 'demo-key', lat: 52.37, lon: 4.89})); localStorage.setItem('tas_demo_hue', '1'); }
    const h = JSON.parse(localStorage.getItem('tas_hue') || '{}'); if (h.key === 'demo-key' && h.lat == null) localStorage.setItem('tas_hue', JSON.stringify(Object.assign(h, {lat: 52.37, lon: 4.89})));
  } catch (e) {}   // the demo starts paired (with a location for sunrise/sunset), so the Hue cards show
  const HUEIP = SUBNET + '50', hueL = {
    '1': {name: 'Sofa lamp', type: 'Extended color light', productname: 'Hue color lamp', state: {on: true, bri: 180, hue: 8000, sat: 200, ct: 366, colormode: 'hs', reachable: true}, capabilities: {control: {ct: {min: 153, max: 500}}}, config: {archetype: 'sultanbulb', function: 'mixed', startup: {mode: 'safety', configured: true}}},
    '2': {name: 'Hallway', type: 'Color temperature light', productname: 'Hue white ambiance lamp', state: {on: false, bri: 120, ct: 400, colormode: 'ct', reachable: true}, capabilities: {control: {ct: {min: 153, max: 454}}}, config: {archetype: 'sultanbulb', function: 'functional', startup: {mode: 'powerfail', configured: true}}},
    '3': {name: 'TV light strip', type: 'Extended color light', productname: 'Hue lightstrip plus', state: {on: true, bri: 90, hue: 46000, sat: 254, ct: 300, colormode: 'hs', reachable: true}, capabilities: {control: {ct: {min: 153, max: 500}}}}};
  let hueScan = 0, hueSchN = 1, hueRuleN = 2; const hueCfg = {name: 'Hue Bridge (demo)', timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'Europe/Amsterdam'};
  // schedules and rules in the app's own format (name "SC <lamp> t<n> E|M|T|D|A"): Sofa on 07:00 Mon–Fri, off at sunrise +00:30; TV strip on at sunset −00:15, off 23:30
  const hueS = {'1': {name: 'SC 1 t1 1|0|07:00|0111110|1', description: 'Scan & Control', command: {address: '/api/demo-key/lights/1/state', method: 'PUT', body: {on: true}}, localtime: 'W124/T07:00:00', status: 'enabled'},
    '2': {name: 'SC 3 t2 1|0|23:30|1111111|0', description: 'Scan & Control', command: {address: '/api/demo-key/lights/3/state', method: 'PUT', body: {on: false}}, localtime: 'W127/T23:30:00', status: 'enabled'}};
  hueSchN = 2;
  // 29.68: made-up people: 25 s of motion in every 90 s
  const demoMo = o => (Date.now() / 1000 + o) % 90 < 25, demoMoAt = o => { const p = (Date.now() / 1000 + o) % 90; return Date.now() - (p < 25 ? p : p - 25) * 1000; };
  const DL = '/sensors/1/state/daylight', hueR = {
    '1': {name: 'SC 1 t2 1|1|00:30|0111110|0', status: 'enabled', conditions: [{address: DL, operator: 'eq', value: 'true'}, {address: DL, operator: 'dx'}, {address: '/config/localtime', operator: 'in', value: 'W124/T00:00:00/T23:59:59'}], actions: [{address: '/lights/1/state', method: 'PUT', body: {on: false}}]},
    '2': {name: 'SC 3 t1 1|2|-00:15|1111111|1', status: 'enabled', conditions: [{address: DL, operator: 'eq', value: 'false'}, {address: DL, operator: 'ddx', value: 'PT00:15:00'}], actions: [{address: '/lights/3/state', method: 'PUT', body: {on: true}}]}};
  const hueSen = {'1': {name: 'Daylight', type: 'Daylight', modelid: 'PHDL00', manufacturername: 'Signify Netherlands B.V.', state: {daylight: true, lastupdated: 'none'}, config: {on: true, configured: true, sunriseoffset: 30, sunsetoffset: -30}},
    // 29.68: a Hue motion sensor = 3 sensors with one uniqueid
    '5': {name: 'Stairs', type: 'ZLLPresence', modelid: 'SML003', productname: 'Hue motion sensor', uniqueid: '00:17:88:01:0b:cd:ef:01-02-0406', state: {get presence() { return demoMo(40); }, get lastupdated() { return new Date(demoMoAt(40)).toISOString().slice(0, 19); }}, config: {on: true, battery: 91, reachable: true}},
    '6': {name: 'Stairs light', type: 'ZLLLightLevel', uniqueid: '00:17:88:01:0b:cd:ef:01-02-0400', state: {lightlevel: 12300}}, '7': {name: 'Stairs temperature', type: 'ZLLTemperature', uniqueid: '00:17:88:01:0b:cd:ef:01-02-0402', state: {temperature: 1890}}};
  const hueNow = () => { const d = new Date(); return {localtime: new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 19), UTC: d.toISOString().slice(0, 19)}; };
  const hueOk = (kind, id, b) => Object.keys(b).map(k => ({success: {[`/${kind}/${id}/${k}`]: b[k]}}));
  function hueApi(method, u, body) {
    const p = u.pathname.replace(/\/+$/, '');
    if (p === '/api/config') return {name: 'Hue Bridge (demo)', bridgeid: '001788FFFE000DEMO', modelid: 'BSB002', apiversion: '1.66.0'};
    if (p === '/api' && method === 'POST') return [{success: {username: 'demo-key'}}];
    if (p === '/api/demo-key/lights' && method === 'POST') { hueScan = Date.now(); return [{success: {'/lights': 'Searching for new devices'}}]; }
    if (p === '/api/demo-key/lights/new') { const done = hueScan && Date.now() - hueScan > 8000;
      if (done && !hueL['4']) hueL['4'] = {name: 'Hue smart plug 1', type: 'On/Off plug-in unit', productname: 'Hue smart plug', state: {on: false, reachable: true}};
      return done ? Object.assign({lastscan: new Date().toISOString().slice(0, 19)}, hueL['4'] ? {'4': {name: hueL['4'].name}} : {}) : {lastscan: hueScan ? 'active' : 'none'}; }
    if (p === '/api/demo-key/config') { if (method === 'PUT') { Object.assign(hueCfg, JSON.parse(body || '{}')); return [{success: {'/config/timezone': hueCfg.timezone}}]; } return Object.assign({}, hueCfg, hueNow()); }
    if (p === '/api/demo-key/schedules') { if (method === 'POST') { const k = String(++hueSchN); hueS[k] = Object.assign({status: 'enabled'}, JSON.parse(body || '{}')); return [{success: {id: k}}]; } return hueS; }
    if (p === '/api/demo-key/rules') { if (method === 'POST') { const k = String(++hueRuleN); hueR[k] = Object.assign({status: 'enabled'}, JSON.parse(body || '{}')); return [{success: {id: k}}]; } return hueR; }
    if (p === '/api/demo-key/sensors') return hueSen;
    if (p === '/api/demo-key') return {lights: hueL, sensors: hueSen, schedules: hueS, rules: hueR, scenes: {},
      groups: {'1': {name: 'Living room', type: 'Room', class: 'Living room', lights: ['1', '3']}},
      config: Object.assign({name: 'Hue Bridge (demo)', bridgeid: '001788FFFE000DEMO', modelid: 'BSB002', apiversion: '1.66.0', swversion: '1966060010',
        ipaddress: HUEIP, mac: '00:17:88:00:0d:e0', dhcp: true, zigbeechannel: 25, swupdate2: {state: 'noupdates'},
        whitelist: {'demo-key': {name: 'Scan & Control#phone'}, 'abcdef0123456789': {name: 'Hue#Pixel'}}}, hueCfg, hueNow())};
    let s = p.match(/^\/api\/demo-key\/(schedules|rules)\/(\d+)$/);
    if (s) { const set = s[1] === 'rules' ? hueR : hueS, o = set[s[2]];
      if (!o) return [{error: {type: 3, description: 'resource not available'}}];
      if (method === 'DELETE') { delete set[s[2]]; return [{success: `/${s[1]}/${s[2]} deleted`}]; }
      if (method === 'PUT') { const b = JSON.parse(body || '{}'); Object.assign(o, b); return hueOk(s[1], s[2], b); }
      return o; }
    s = p.match(/^\/api\/demo-key\/sensors\/(\d+)\/config$/);
    if (s && hueSen[s[1]] && method === 'PUT') { const b = JSON.parse(body || '{}'); Object.assign(hueSen[s[1]].config, b, b.lat ? {configured: true} : {}); delete hueSen[s[1]].config.lat; delete hueSen[s[1]].config.long; return hueOk('sensors/' + s[1], 'config', b); }
    let m = p.match(/^\/api\/demo-key\/lights$/); if (m) return hueL;
    m = p.match(/^\/api\/demo-key\/lights\/(\d+)$/);
    if (m && hueL[m[1]] && method === 'PUT') { const b = JSON.parse(body || '{}'); if (b.name) hueL[m[1]].name = String(b.name).slice(0, 32); return [{success: {[`/lights/${m[1]}/name`]: hueL[m[1]].name}}]; }
    if (m && hueL[m[1]] && method === 'GET') return hueL[m[1]];
    m = p.match(/^\/api\/demo-key\/lights\/(\d+)\/config$/);   // 28.70: after a power cut (startup mode)
    if (m && hueL[m[1]] && method === 'PUT') { const L = hueL[m[1]], b = JSON.parse(body || '{}'); if (!(L.config && L.config.startup)) return [{error: {type: 6, address: `/lights/${m[1]}/config/startup`, description: 'parameter, startup, not available'}}];
      if (b.startup && b.startup.mode) L.config.startup = {mode: b.startup.mode, configured: true}; return [{success: {[`/lights/${m[1]}/config/startup/mode`]: L.config.startup.mode}}]; }
    m = p.match(/^\/api\/demo-key\/lights\/(\d+)\/state$/);
    if (m && hueL[m[1]]) { const b = JSON.parse(body || '{}'); Object.assign(hueL[m[1]].state, b);
      if (b.ct != null) hueL[m[1]].state.colormode = 'ct'; else if (b.hue != null || b.xy) hueL[m[1]].state.colormode = 'hs'; return Object.keys(b).map(k => ({success: {[`/lights/${m[1]}/state/${k}`]: b[k]}})); }
    return [{error: {type: 1, description: 'unauthorized user'}}];
  }
  // 28.82 WiZ lamps: UDP port 38899 in the real app (Wiz.java); here two simulated lamps (.90 colour, .91 white), already added
  const WIZ = {
    [SUBNET + '90']: {mac: 'a8bb5012ab90', mod: 'ESP03_SHRGB1W_01', fw: '1.31.1', P: {state: true, sceneId: 0, r: 255, g: 120, b: 30, c: 0, w: 0, dimming: 70, rssi: -58}},
    [SUBNET + '91']: {mac: 'a8bb5012ab91', mod: 'ESP06_SHTW1C_31', fw: '1.30.0', P: {state: false, sceneId: 0, temp: 2700, dimming: 100, rssi: -64}}};
  try { if (!localStorage.getItem('tas_demo_wiz')) { localStorage.setItem('tas_wiz', JSON.stringify([
    {m: 'a8bb5012ab90', ip: SUBNET + '90', mod: WIZ[SUBNET + '90'].mod, fw: '1.31.1', n: 'Desk lamp'},
    {m: 'a8bb5012ab91', ip: SUBNET + '91', mod: WIZ[SUBNET + '91'].mod, fw: '1.30.0', n: 'Hall lamp'}])); localStorage.setItem('tas_demo_wiz', '1'); } } catch (e) {}
  // 29.08 TP-Link Tapo: in the real app Tapo.java (encrypted, TP-Link account); here two P110 plugs and an L530E bulb, already added
  const TAPO = {
    [SUBNET + '95']: {model: 'P110', type: 'SMART.TAPOPLUG', mac: '5C-62-8B-11-22-95', fw_ver: '1.3.1 Build 240621 Rel.162048', nickname: btoa('Coffee machine'), device_on: false, rssi: -49, w: 1450},
    [SUBNET + '96']: {model: 'P110', type: 'SMART.TAPOPLUG', mac: '5C-62-8B-11-22-96', fw_ver: '1.3.1 Build 240621 Rel.162048', nickname: btoa('TV corner'), device_on: true, rssi: -61, w: 86},
    [SUBNET + '97']: {model: 'L530', type: 'SMART.TAPOBULB', mac: '5C-62-8B-11-22-97', fw_ver: '1.1.9 Build 240524', nickname: btoa('Reading lamp'), device_on: true, rssi: -55,
      brightness: 60, hue: 0, saturation: 100, color_temp: 2700, color_temp_range: [2500, 6500]}};
  try { if (!localStorage.getItem('tas_demo_tapo')) { localStorage.setItem('tas_tapo', JSON.stringify(Object.keys(TAPO).map(ip => { const D = TAPO[ip];
    return {m: D.mac.toLowerCase().replace(/[^0-9a-f]/g, ''), ip, p: 'klap', f: 'tapo', k: D.type === 'SMART.TAPOBULB' ? 'rgb' : 'plug', mod: D.model, fw: D.fw_ver, n: atob(D.nickname)}; })));
    localStorage.setItem('tas_demo_tapo', '1'); } } catch (e) {}
  const tapoRule = (id, on, type, v, days) => ({id, enable: true, mode: 'repeat', week_day: days, s_type: type, s_min: type === 'normal' ? v : 1000, time_offset: type === 'normal' ? 0 : v, e_type: 'normal', e_min: 0, e_action: 'none', day: 1, month: 12, year: 2026, desired_states: {on}});
  TAPO[SUBNET + '95'].rules = [tapoRule('S1', true, 'normal', 405, 62), tapoRule('S2', false, 'normal', 450, 62)];   // weekdays 06:45–07:30
  TAPO[SUBNET + '96'].rules = [tapoRule('S1', true, 'sunset', -15, 127), tapoRule('S2', false, 'normal', 1380, 127)];
  TAPO[SUBNET + '97'].rules = [tapoRule('S1', true, 'sunset', 30, 127), tapoRule('S2', false, 'normal', 1350, 127)];
  TAPO[SUBNET + '97'].rules[0].desired_states = {auto: false, brightness: 40, color_temp: 2700, hue: 0, on: true, saturation: 0};
  let tapoAcct = true, tapoKwh = {};
  function tapoInfo(ip) { const T = TAPO[ip]; if (T.aoT && Date.now() >= T.aoT) { T.device_on = false; T.aoT = 0; } const D = Object.assign({}, T); ['w', 'rules', 'rid', 'ao', 'aoL', 'aoT', 'cd'].forEach(k => delete D[k]);
    if (D.type === 'SMART.TAPOPLUG') { D.auto_off_status = T.aoT ? 'on' : 'off'; D.auto_off_remain_time = T.aoT ? Math.round((T.aoT - Date.now()) / 1000) : 0; D.latitude = 523676; D.longitude = 49041; D.has_set_location_info = true; } D.ip = ip; D.device_id = 'demo' + ip.split('.').pop(); return D; }
  function tapoApi(ip, json) {
    const D = TAPO[ip]; if (!D) return null; let q = {}; try { q = JSON.parse(json); } catch (e) { return {error_code: -1003}; }
    if (D.cd && !D.cd.done && Date.now() >= D.cd.end) { D.cd.done = 1; D.device_on = !!D.cd.st.on; }
    const pr = q.params || {};
    if (q.method === 'get_device_info') return {error_code: 0, result: tapoInfo(ip)};
    if (q.method === 'set_device_info') { ['device_on', 'brightness', 'hue', 'saturation', 'color_temp', 'nickname'].forEach(k => { if (pr[k] != null) D[k] = pr[k]; }); if (pr.device_on != null) D.aoT = pr.device_on && D.ao ? D.aoT || Date.now() + D.ao * 60000 : 0; return {error_code: 0}; }
    if (q.method === 'get_energy_usage' && D.type === 'SMART.TAPOPLUG') { const w = D.device_on ? D.w * (0.92 + Math.random() * 0.16) : 0; tapoKwh[ip] = (tapoKwh[ip] || D.w * 1.7) + w / 240;
      return {error_code: 0, result: {current_power: Math.round(w * 1000), today_energy: Math.round(tapoKwh[ip]), month_energy: Math.round(tapoKwh[ip] * 21), today_runtime: 95, month_runtime: 2210}}; }
    // 29.40 schedules + auto-off, kept in the (demo) plug
    const RL = D.rules = D.rules || [], hit = (n, id) => RL.some(o => o.id !== id && o.s_type === 'normal' && n.s_type === 'normal' && o.s_min === n.s_min && (o.week_day & n.week_day));
    {
      if (q.method === 'get_schedule_rules') { const i = pr.start_index || 0; return {error_code: 0, result: {rule_list: RL.slice(i, i + 10), schedule_rule_max_count: 32, start_index: i, sum: RL.length, enable: RL.length > 0}}; }
      if (q.method === 'add_schedule_rule') { if (RL.length >= 32) return {error_code: -1802}; if (hit(pr)) return {error_code: -1803}; const id = 'S' + (D.rid = (D.rid || RL.length) + 1); RL.push(Object.assign({}, pr, {id})); return {error_code: 0, result: {id}}; }
      if (q.method === 'edit_schedule_rule') { const o = RL.find(z => z.id === pr.id); if (!o) return {error_code: -1805}; if (hit(pr, pr.id)) return {error_code: -1803}; Object.assign(o, pr); return {error_code: 0, result: {id: o.id}}; }
      if (q.method === 'remove_schedule_rules') { D.rules = pr.remove_all ? [] : RL.filter(z => !(pr.rule_list || []).some(y => y.id === z.id)); return {error_code: 0}; }
      if (D.type === 'SMART.TAPOPLUG' && q.method === 'get_auto_off_config') return {error_code: 0, result: {enable: !!D.ao, delay_min: D.ao || D.aoL || 120}};
      if (D.type === 'SMART.TAPOPLUG' && q.method === 'set_auto_off_config') { D.ao = pr.enable ? pr.delay_min : 0; D.aoL = pr.delay_min; D.aoT = D.ao && D.device_on ? Date.now() + D.ao * 60000 : 0; return {error_code: 0}; }
    }
    // 29.59 the timer of the (demo) bulb: one rule; at 0 it switches
    if (q.method === 'get_countdown_rules') return {error_code: 0, result: {rule_list: D.cd ? [{id: 'C1', enable: D.cd.end > Date.now(), delay: D.cd.delay, remain: Math.max(0, Math.round((D.cd.end - Date.now()) / 1000)), desired_states: D.cd.st}] : [], countdown_rule_max_count: 1, enable: !!D.cd}};
    if (q.method === 'add_countdown_rule') { if (D.cd && D.cd.end > Date.now()) return {error_code: -1901}; D.cd = {delay: pr.delay, st: pr.desired_states, end: Date.now() + pr.delay * 1000}; return {error_code: 0, result: {id: 'C1'}}; }
    if (q.method === 'remove_countdown_rules') { D.cd = null; return {error_code: 0}; }
    if (q.method === 'get_device_time') return {error_code: 0, result: {timestamp: Math.floor(Date.now() / 1000), time_diff: 60, region: 'Europe/Amsterdam'}};
    return {error_code: -1002};
  }
  // 29.30 LSC / Tuya plugs (local): .92 Christmas tree (measures power), .93 Workbench power strip
  const LSC = {
    demoxmastree0000lsc1: {ip: SUBNET + '92', d: {'1': true, '9': 0, '18': 190, '19': 421, '20': 2312}},
    demoworkbench000lsc2: {ip: SUBNET + '93', d: {'1': true, '2': false, '3': false, '7': false}},
    demospotlight000lsc3: {ip: SUBNET + '94', d: {'20': true, '21': 'colour', '22': 800, '23': 300, '24': '011803e803e8', '26': 0}}
  };
  try { if (!localStorage.getItem('tas_demo_lsc')) { localStorage.setItem('tas_lsc', JSON.stringify([
      {m: 'demoxmastree0000lsc1', ip: SUBNET + '92', v: '3.4', cat: 'cz', mod: 'LSC Power Plug', n: 'Fairy lights', sw: ['1'],
        c: {'1': {c: 'switch_1', s: 0}, '9': {c: 'countdown_1', s: 0}, '18': {c: 'cur_current', s: 0}, '19': {c: 'cur_power', s: 1}, '20': {c: 'cur_voltage', s: 1}}},
      {m: 'demoworkbench000lsc2', ip: SUBNET + '93', v: '3.3', cat: 'pc', mod: 'LSC Power Strip', n: 'Workbench', sw: ['1', '2', '3', '7'],
        c: {'1': {c: 'switch_1', s: 0}, '2': {c: 'switch_2', s: 0}, '3': {c: 'switch_3', s: 0}, '7': {c: 'switch_usb1', s: 0}}}]));
    localStorage.setItem('tas_demo_lsc', '1'); }
    if (!localStorage.getItem('tas_demo_lsc2')) { const a = JSON.parse(localStorage.getItem('tas_lsc') || '[]'); const X = a.find(y => y.m === 'demoxmastree0000lsc1');   // 29.31: a colour lamp; the plug keeps its times itself
      if (X) { Object.assign(X.c, {'42': {c: 'cycle_time', s: 0}, '44': {c: 'switch_inching', s: 0}}); X.t = {1: {E: 1, M: 2, T: '-00:15', D: '1111111', A: 1, B: 0}, 2: {E: 1, M: 0, T: '23:00', D: '1111111', A: 0, B: 0}}; X.dw = 1; }
      a.push({m: 'demospotlight000lsc3', ip: SUBNET + '94', v: '3.5', cat: 'dj', mod: 'LSC smart GU10', n: 'Spotlight', sw: ['20'], c: {'20': {c: 'switch_led', s: 0}, '21': {c: 'work_mode', s: 0}, '22': {c: 'bright_value_v2', s: 0},
        '23': {c: 'temp_value_v2', s: 0}, '24': {c: 'colour_data_v2', s: 0}, '26': {c: 'countdown_1', s: 0}, '31': {c: 'sleep_mode', s: 0}, '32': {c: 'wakeup_mode', s: 0}}});
      localStorage.setItem('tas_lsc', JSON.stringify(a)); localStorage.setItem('tas_demo_lsc2', '1'); } } catch (e) {}
  function lscApi(m, set, fresh) {
    const D = LSC[m]; if (!D) return null; let q = {}; try { q = JSON.parse(set || '{}'); } catch (e) {}
    if (D.end && Date.now() >= D.end) { D.end = 0; D.d['26'] = 0; D.d['20'] = !D.d['20']; }   // the lamp's own countdown: at 0 it switches over
    if ('26' in q) D.end = q['26'] > 0 ? Date.now() + q['26'] * 1000 : 0;
    Object.assign(D.d, q); if (D.end) D.d['26'] = Math.ceil((D.end - Date.now()) / 1000);
    if ('19' in D.d) { D.d['19'] = D.d['1'] ? 415 + Math.round(Math.random() * 14) : 0; D.d['18'] = D.d['1'] ? 190 : 0; }
    const o = Object.assign({}, D.d); if (!Object.keys(q).length) ['31', '32', '44'].forEach(k => { if (!JSON.parse(fresh || '[]').map(String).includes(k)) delete o[k]; });   // like the real ones: a plug sends its times (42) along, a lamp only when asked
    return {dps: Object.keys(q).length ? q : o, v: '3.4'};
  }
  // 29.42 Sonoff with eWeLink firmware (local): .87 BASIC R4 Hallway (auto-off in the Sonoff), .88 4CH R3 Shed (needs its key first)
  const snfPu = n => Array.from({length: n}, (_, i) => ({pulse: 'off', switch: 'off', outlet: i, width: 500})), snfSw = n => Array.from({length: n}, (_, i) => ({switch: 'off', outlet: i}));
  const SNF = {
    '1000d3m001': {ip: SUBNET + '87', ty: 'plug', n: 'Hallway', mod: 'BASICR4', u: 138, S: {switches: snfSw(4), pulses: snfPu(4), sledOnline: 'on', rssi: -52, fwVersion: '1.1.0'}},
    '1000d3m002': {ip: SUBNET + '88', ty: 'strip', n: 'Shed', mod: '4CHR3', u: 4, S: {switches: snfSw(4), pulses: snfPu(4), rssi: -71, fwVersion: '3.5.1'}}
  };
  SNF['1000d3m001'].S.switches[0].switch = 'on'; Object.assign(SNF['1000d3m001'].S.pulses[0], {pulse: 'on', width: 600000}); SNF['1000d3m001'].t = Date.now();
  try { if (!localStorage.getItem('tas_demo_snf')) { localStorage.setItem('tas_snf', JSON.stringify([{m: '1000d3m001', ip: SUBNET + '87', port: 8081, ty: 'plug', enc: 1, u: 138, mod: 'BASICR4', o: [0], n: 'Hallway', t: {1: {E: 1, M: 2, T: '00:00', D: '1111111', A: 1}, 2: {E: 1, M: 0, T: '23:15', D: '1111111', A: 0}}}]));
    localStorage.setItem('tas_demo_snf', '1'); } } catch (e) {}
  const snfK = () => (localStorage.getItem('tas_demo_snfk') || '1000d3m001').split(',').filter(Boolean);   // demo: which keys are 'saved'
  function snfTell(id) { const D = SNF[id], o = {id, ip: D.ip, port: 8081, ty: D.ty, enc: true}; if (!snfK().includes(id)) return Object.assign(o, {err: 'key'});
    D.S.switches.forEach((x, i) => { const p = D.S.pulses[i]; if (x.switch === 'on' && p.pulse === 'on' && Date.now() - D.t > p.width) x.switch = 'off'; }); return Object.assign(o, {S: JSON.parse(JSON.stringify(D.S))}); }
  // 29.15 Govee (LAN API): .98 TV backlight strip H6199, .99 Floor lamp H6076
  const GOVEE = {
    [SUBNET + '98']: {device: '1F:80:C5:32:32:36:72:98', sku: 'H6199', fw: '1.02.03', st: {onOff: 1, brightness: 70, color: {r: 120, g: 40, b: 255}, colorTemInKelvin: 0}},
    [SUBNET + '99']: {device: '1F:80:C5:32:32:36:72:99', sku: 'H6076', fw: '1.04.11', st: {onOff: 0, brightness: 55, color: {r: 255, g: 255, b: 255}, colorTemInKelvin: 2700}}
  };
  try { if (!localStorage.getItem('tas_demo_govee')) { localStorage.setItem('tas_govee', JSON.stringify([
      {m: '1f80c53232367298', ip: SUBNET + '98', sku: 'H6199', fw: '1.02.03', n: 'TV backlight'},
      {m: '1f80c53232367299', ip: SUBNET + '99', sku: 'H6076', fw: '1.04.11', n: 'Floor lamp'}]));
    localStorage.setItem('tas_demo_govee', '1'); } } catch (e) {}
  function goveeApi(ip, json) {
    const D = GOVEE[ip]; if (!D) return null; let q = {}; try { q = JSON.parse(json).msg; } catch (e) { return null; }
    const d = q.data || {}, S = D.st;
    if (q.cmd === 'devStatus') return JSON.parse(JSON.stringify(S));
    if (q.cmd === 'turn') S.onOff = d.value ? 1 : 0;
    if (q.cmd === 'brightness') S.brightness = Math.max(1, Math.min(100, +d.value || 1));
    if (q.cmd === 'colorwc') { if (d.color) S.color = d.color; S.colorTemInKelvin = +d.colorTemInKelvin || 0; }
    return {ok: true};
  }
  function tapoFound(ip) { return {ip, p: 'klap', adv: 'KLAP', enc: 'klap', mod: TAPO[ip].model + '(EU)', typ: TAPO[ip].type, auth: tapoAcct, who: 'account', f: 'tapo', info: tapoAcct ? tapoInfo(ip) : undefined}; }
  let wizK = false;
  function wizApi(ip, json) {
    const L = WIZ[ip]; if (!L) return null; let q = {}; try { q = JSON.parse(json); } catch (e) { return null; }
    const P = L.P, pr = q.params || {};
    if (q.method === 'getPilot') return {method: 'getPilot', env: 'pro', result: Object.assign({mac: L.mac}, P)};
    if (q.method === 'getSystemConfig') return {method: 'getSystemConfig', env: 'pro', result: {mac: L.mac, homeId: 1, roomId: 1, moduleName: L.mod, fwVersion: L.fw}};
    if (q.method === 'setPilot' || q.method === 'setState') {
      if (pr.temp != null) { delete P.r; delete P.g; delete P.b; delete P.c; delete P.w; P.temp = Math.max(2200, Math.min(6500, +pr.temp)); P.sceneId = 0; }
      if (pr.r != null) { delete P.temp; P.r = +pr.r; P.g = +pr.g; P.b = +pr.b; P.c = 0; P.w = 0; P.sceneId = 0; }
      if (pr.dimming != null) P.dimming = Math.max(10, Math.min(100, +pr.dimming));
      if (pr.state != null) P.state = !!pr.state;
      return {method: q.method, env: 'pro', result: {success: true}};
    }
    // 28.87 fade times (the demo lamp takes them; a real lamp may not)
    if (q.method === 'getUserConfig') return {method: 'getUserConfig', env: 'pro', result: {fadeIn: L.fi == null ? 500 : L.fi, fadeOut: L.fo == null ? 5000 : L.fo, fadeNight: false, dftDim: 100, whiteRange: [2700, 6500], extRange: [2200, 6500], po: false}};
    if (q.method === 'setUserConfig') { if (pr.fadeIn != null) L.fi = +pr.fadeIn; if (pr.fadeOut != null) L.fo = +pr.fadeOut; return {method: q.method, env: 'pro', result: {success: true}}; }
    return {method: q.method, env: 'pro', error: {code: -32601, message: 'Method not found'}};
  }
  // IKEA DIRIGERA hub (28.21): https :8443 in the real app (Ikea.java); here a simulated hub at .60, starts paired
  const IKEAIP = SUBNET + '60';
  try { if (!localStorage.getItem('tas_demo_ikea')) { localStorage.setItem('tas_ikea', JSON.stringify({ip: IKEAIP})); localStorage.setItem('tas_demo_ikea', '1'); } } catch (e) {}
  let ikeaTok = (() => { try { return !!(JSON.parse(localStorage.getItem('tas_ikea') || '{}').ip); } catch (e) { return false; } })(), ikeaCode = 0;
  const ikA = (name, model, extra) => Object.assign({customName: name, model, manufacturer: 'IKEA of Sweden', firmwareVersion: '1.0.17', isOn: false}, extra);
  const ikeaD = [
    {id: 'ik-1', type: 'light', deviceType: 'light', isReachable: true, capabilities: {canSend: [], canReceive: ['customName', 'isOn', 'lightLevel', 'colorTemperature', 'colorHue', 'colorSaturation', 'startupOnOff']},
      attributes: ikA('Sofa lamp', 'KAJPLATS E27 CWS globe 806 lm', {startupOnOff: 'startOn', isOn: true, lightLevel: 70, colorMode: 'color', colorHue: 30, colorSaturation: 0.9, colorTemperature: 2700, colorTemperatureMin: 4000, colorTemperatureMax: 2202})},
    {id: 'ik-2', type: 'light', deviceType: 'light', isReachable: true, capabilities: {canSend: [], canReceive: ['customName', 'isOn', 'lightLevel', 'colorTemperature', 'startupOnOff']},
      attributes: ikA('Hall ceiling', 'KAJPLATS E27 WS globe 1055 lm', {startupOnOff: 'startPrevious', lightLevel: 100, colorMode: 'temperature', colorTemperature: 3000, colorTemperatureMin: 153, colorTemperatureMax: 454})},
    {id: 'ik-3', type: 'outlet', deviceType: 'outlet', isReachable: true, capabilities: {canSend: [], canReceive: ['customName', 'isOn', 'startupOnOff']},
      attributes: ikA('Christmas tree', 'TRETAKT Smart plug', {isOn: true, startupOnOff: 'startOn'})},
    {id: 'ik-9_1', relationId: 'ik-9', type: 'outlet', deviceType: 'outlet', isReachable: true, capabilities: {canSend: [], canReceive: ['customName', 'isOn']},
      attributes: ikA('Washing machine', 'GRILLPLATS Plug', {isOn: true, startupOnOff: 'startPrevious'})},
    {id: 'ik-9_2', relationId: 'ik-9', type: 'unknown', deviceType: 'electricalSensor', isReachable: true, capabilities: {canSend: [], canReceive: []},
      attributes: {customName: '', model: 'GRILLPLATS Plug', manufacturer: 'IKEA of Sweden', currentActivePower: 0, currentVoltage: 230, currentAmps: 0, currentAcFrequency: 50,
        totalEnergyConsumed: 12.48, energyConsumedAtLastReset: 0, timeOfLastEnergyReset: '2026-11-20T10:00:00.000Z'}},
    {id: 'ik-5', type: 'sensor', deviceType: 'environmentSensor', isReachable: true, lastSeen: new Date(Date.now() - 4 * 60000).toISOString(), capabilities: {canSend: [], canReceive: ['customName']},
      attributes: Object.assign(ikA('Bedroom climate', 'TIMMERFLOTTE temp/hmd sensor', {}), {currentTemperature: 19.6, batteryPercentage: 87})},
    // 28.71: the real TIMMERFLOTTE shows up as 2 devices with the same name (temperature + humidity); the app makes one card of them
    {id: 'ik-5b', type: 'sensor', deviceType: 'environmentSensor', isReachable: true, lastSeen: new Date(Date.now() - 4 * 60000).toISOString(), capabilities: {canSend: [], canReceive: ['customName']},
      attributes: Object.assign(ikA('Bedroom climate', 'TIMMERFLOTTE temp/hmd sensor', {}), {currentRH: 54, batteryPercentage: 87})},
    // 29.68: MYGGSPRAY = a motion device + a light sensor; a door sensor; a water sensor
    {id: 'ik-10_1', relationId: 'ik-10', type: 'sensor', deviceType: 'lightSensor', isReachable: true, capabilities: {canSend: [], canReceive: []}, attributes: Object.assign(ikA('Hall', 'MYGGSPRAY wrlss mtn sensor', {}), {illuminance: 12})},
    {id: 'ik-10_2', relationId: 'ik-10', type: 'sensor', deviceType: 'occupancySensor', isReachable: true, get lastSeen() { return new Date(demoMoAt(0)).toISOString(); }, capabilities: {canSend: [], canReceive: ['customName']}, attributes: Object.assign(ikA('Hall', 'MYGGSPRAY wrlss mtn sensor', {}), {isDetected: false, batteryPercentage: 96})},
    {id: 'ik-11', type: 'sensor', deviceType: 'openCloseSensor', isReachable: true, lastSeen: new Date(Date.now() - 50 * 60000).toISOString(), capabilities: {canSend: [], canReceive: ['customName']}, attributes: Object.assign(ikA('Front door', 'MYGGBETT door/window sensor', {}), {isOpen: false, batteryPercentage: 88})},
    {id: 'ik-12', type: 'sensor', deviceType: 'waterSensor', isReachable: true, lastSeen: new Date(Date.now() - 80 * 60000).toISOString(), capabilities: {canSend: [], canReceive: ['customName']}, attributes: Object.assign(ikA('Under the sink', 'KLIPPBOK water leak sensor', {}), {waterLeakDetected: false, batteryPercentage: 93})},
    {id: 'ik-6', type: 'controller', deviceType: 'shortcutController', isReachable: true, lastSeen: new Date(Date.now() - 20 * 60000).toISOString(), capabilities: {canSend: ['isOn'], canReceive: ['customName']},
      attributes: Object.assign(ikA('Door button', 'SOMRIG shortcut button', {}), {batteryPercentage: 92})},
    {id: 'ik-8_1', relationId: 'ik-8', type: 'controller', deviceType: 'genericSwitch', isReachable: true, capabilities: {canSend: [], canReceive: ['customName', 'controlModeLight', 'controlModeShortcutController']},
      attributes: Object.assign(ikA('BILRESA dual button', 'BILRESA dual button', {}), {relativePosition: ['top'], switchLabel: 'button 1', controlMode: 'notConfigured', batteryPercentage: 100})},
    {id: 'ik-8_2', relationId: 'ik-8', type: 'controller', deviceType: 'genericSwitch', isReachable: true, capabilities: {canSend: [], canReceive: ['customName', 'controlModeLight', 'controlModeShortcutController']},
      attributes: Object.assign(ikA('BILRESA dual button', 'BILRESA dual button', {}), {relativePosition: ['bottom'], switchLabel: 'button 2', controlMode: 'notConfigured', batteryPercentage: 100})},
    // 29.69: BILRESA scroll wheel = 3 devices, one per group (turning comes from ids that the hub does not list)
    ...[1, 2, 3].map(g => ({id: 'ik-14_' + 3 * g, relationId: 'ik-14', type: 'controller', deviceType: 'genericSwitch', customIcon: g === 1 ? 'products_rotary_remote' : undefined, isReachable: true, capabilities: {canSend: [], canReceive: ['customName', 'controlModeLight', 'controlModeSpeaker']},
      attributes: Object.assign(ikA('BILRESA scroll wheel', 'BILRESA scroll wheel', {}), {firmwareVersion: '1.9.15', switchGroup: g, switchLabel: 'button', controlMode: 'notConfigured', batteryPercentage: 100})})),
    {id: 'ik-7', type: 'controller', deviceType: 'lightController', isReachable: true, capabilities: {canSend: ['isOn', 'lightLevel'], canReceive: ['customName']},
      attributes: Object.assign(ikA('Sofa remote', 'RODRET Dimmer', {}), {batteryPercentage: 15})},
    {id: 'ik-hub', type: 'gateway', deviceType: 'gateway', isReachable: true, capabilities: {canSend: [], canReceive: ['customName', 'permittingJoin', 'time', 'timezone']},
      attributes: ikA('DIRIGERA', 'DIRIGERA Hub for smart products', {permittingJoin: false, coordinates: {latitude: 52.37, longitude: 4.89}})}];
  // 24 Dec 2026 (29.19): "All on" also switches the Hue, IKEA, WiZ, TP-Link and Govee lamps and plugs (scenes know them now)
  try { if (!localStorage.getItem('tas_demo_sc2')) {
    const sc = JSON.parse(localStorage.getItem('tas_scenes') || '[]'), on = sc.find(x => x.id === 'demo-all-on');
    const L = k => { try { const v = JSON.parse(localStorage.getItem(k) || '[]'); return Array.isArray(v) ? v : []; } catch (e) { return []; } };
    if (on){ const a = on.acts || (on.acts = {});
      Object.keys(hueL).forEach(id => { a['hue:' + id] = 'on'; });
      ikeaD.filter(d => d.type === 'light' || d.type === 'outlet').forEach(d => { a['ikea:' + d.id] = 'on'; });
      L('tas_wiz').forEach(x => { a['wiz:' + x.m] = 'on'; }); L('tas_tapo').forEach(x => { a['tapo:' + x.m] = 'on'; }); L('tas_govee').forEach(x => { a['govee:' + x.m] = 'on'; }); L('tas_lsc').forEach(x => { a['lsc:' + x.m] = 'on'; }); L('tas_snf').forEach(x => { a['snf:' + x.m] = 'on'; });
      localStorage.setItem('tas_scenes', JSON.stringify(sc)); }
    localStorage.setItem('tas_demo_sc2', '1'); } } catch (e) {}
  // 29 Dec 2026 (29.57): rules. The demo plays the house server itself (demoRules): times and sunset run the scene here, sensors only show their value
  try { if (!localStorage.getItem('tas_demo_rules')) {
    const sc = JSON.parse(localStorage.getItem('tas_scenes') || '[]');
    if (!sc.some(x => x.id === 'demo-evening')) sc.push({id: 'demo-evening', name: 'Evening', icon: 'sunset', acts: {'10.10.100.114': 'on', '10.10.100.131': 'on', 'hue:1': 'on', '10.10.100.115': 'off'}, lv: {'hue:1': {b: 40, c: '#ff9a3c'}}, others: false, timers: '', icolor: '#ff9a3c'});
    localStorage.setItem('tas_scenes', JSON.stringify(sc));
    localStorage.setItem('tas_rules', JSON.stringify([
      {id: 'demo-r1', on: true, ts: 1, w: {k: 'sun', M: 2, T: '+00:15', D: '1111111'}, c: [], t: [{s: 'demo-evening'}]},
      {id: 'demo-r2', on: true, ts: 1, w: {k: 'val', key: 'ikea:ik-9_1|w', n: 'Washing machine', op: 'lt', v: 5, u: 'W', m: 3}, c: [{k: 'btw', a: '07:00', b: '23:00'}], t: [{d: '10.10.100.131', a: 'on', m: 10}]},
      {id: 'demo-r3', on: true, ts: 1, w: {k: 'time', T: '23:30', D: '1111111'}, c: [], t: [{s: 'demo-all-off'}]},
      {id: 'demo-r4', on: false, ts: 1, w: {k: 'val', key: 'ikea:ik-5|h', n: 'Bedroom climate', op: 'gt', v: 70, u: '%', m: 0}, c: [], t: [{d: '10.10.100.115', a: 'on', m: 20}]}]));
    localStorage.setItem('tas_demo_rules', '1'); } } catch (e) {}
  try { if (!localStorage.getItem('tas_demo_rules_mo')) { const l = JSON.parse(localStorage.getItem('tas_rules') || '[]');   // 29.68
    l.splice(1, 0, {id: 'demo-r5', on: false, ts: 1, w: {k: 'sw', key: 'ikea:ik-10_2|motion', n: 'Hall', s: 'on', m: 0}, c: [], t: [{d: 'hue:2', a: 'on', m: 1}]});
    localStorage.setItem('tas_rules', JSON.stringify(l)); localStorage.setItem('tas_demo_rules_mo', '1'); } } catch (e) {}
  // 27 Dec 2026: the demo BILRESA (ik-8) runs scenes via this app: top press = All on, bottom press = All off
  try { if (!localStorage.getItem('tas_demo_ikeapx')) {
    localStorage.setItem('tas_ikea_px', JSON.stringify({'ik-8_1': {'ik-8_1|singlePress': {k: ['scene:demo-all-on']}, 'ik-8_2|singlePress': {k: ['scene:demo-all-off']}}}));
    localStorage.setItem('tas_demo_ikeapx', '1'); } } catch (e) {}
  // 29.69: the demo wheel: group 1 dims 3 lamps of 3 brands, group 2 runs scenes
  try { if (!localStorage.getItem('tas_demo_wheel')) { const px = JSON.parse(localStorage.getItem('tas_ikea_px') || '{}'), L = ['10.10.100.131', 'hue:1', 'ikea:ik-1'];
    px['ik-14_3'] = {'g1|dim': {a: 't', k: L}, 'ik-14_3|singlePress': {a: 't', k: L}, 'g2|right': {a: 't', k: ['scene:demo-all-on']}, 'g2|left': {a: 't', k: ['scene:demo-all-off']}};
    localStorage.setItem('tas_ikea_px', JSON.stringify(px)); localStorage.setItem('tas_demo_wheel', '1'); } } catch (e) {}
  let ikeaJoinAt = 0, ikeaScN = 1;
  const ikeaSc = [{id: 'sc-1', type: 'userScene', info: {name: 'SC t1 1|2|-00:15|1111111|1', icon: 'scenes_sun_horizon'},
    triggers: [{type: 'sunriseSunset', disabled: false, trigger: {days: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], type: 'sunset', offset: -15}}],
    actions: [{type: 'device', deviceId: 'ik-3', attributes: {isOn: true}}]},
    {id: 'sc-ia1', type: 'userScene', info: {name: 'Good morning', icon: 'scenes_wake_up'},
      triggers: [{type: 'time', disabled: false, trigger: {days: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'], time: '07:00'}}],
      actions: [{type: 'device', deviceId: 'ik-2', attributes: {isOn: true, lightLevel: 60}}, {type: 'device', deviceId: 'ik-1', attributes: {isOn: true}}]},
    {id: 'sc-ia2', type: 'userScene', info: {name: 'Movie night', icon: 'scenes_tv'}, triggers: [{type: 'app'}],
      actions: [{type: 'device', deviceId: 'ik-1', attributes: {isOn: true, lightLevel: 20}}, {type: 'device', deviceId: 'ik-2', attributes: {isOn: false}}]}];
  function ikeaApi(method, path, body) {
    if (!ikeaTok) return [401, 'not paired'];
    if (path === '/v1/devices' && method === 'GET') {   // demo: a TRÅDFRI bulb joins 8 s after the search starts
      if (ikeaJoinAt && Date.now() - ikeaJoinAt > 8000 && !ikeaD.find(x => x.id === 'ik-4')) ikeaD.push({id: 'ik-4', type: 'light', deviceType: 'light', isReachable: true,
        capabilities: {canSend: [], canReceive: ['customName', 'isOn', 'lightLevel', 'colorTemperature']}, attributes: ikA('TRADFRI bulb', 'TRADFRI bulb E27 WS globe 806lm', {isOn: true, lightLevel: 100, colorMode: 'temperature', colorTemperature: 2700, colorTemperatureMin: 4000, colorTemperatureMax: 2202})});
      { const o = ikeaD.find(x => x.id === 'ik-9_1'), e = ikeaD.find(x => x.id === 'ik-9_2');   // demo GRILLPLATS: a washing machine that uses 380–520 W while on
        if (o && e) { const E = e.attributes, now = Date.now(), w = o.attributes.isOn ? Math.round(380 + Math.random() * 140) : 0;
          E.totalEnergyConsumed = +(E.totalEnergyConsumed + (E.currentActivePower || 0) * ((now - (e._t || now)) / 3600e6) / 1000).toFixed(3); e._t = now;
          E.currentActivePower = w; E.currentVoltage = 229 + Math.round(Math.random() * 3); E.currentAmps = +(w / 230).toFixed(2); } }
      { const h = ikeaD.find(x => x.id === 'ik-10_2'); if (h) h.attributes.isDetected = demoMo(0); }
      return [200, JSON.stringify(ikeaD)]; }
    if (path === '/v1/scenes' && method === 'GET') return [200, JSON.stringify(ikeaSc)];
    if (path === '/v1/scenes' && method === 'POST') { const o = Object.assign({id: 'sc-' + (++ikeaScN)}, JSON.parse(body || '{}')); ikeaSc.push(o); return [201, JSON.stringify({id: o.id})]; }
    const rl = path.match(/^\/v1\/remoteLinks\/([\w-]+)\/targets$/);
    if (rl && method === 'PUT') { const T = JSON.parse(body || '{}').targetIds || []; ikeaD.forEach(x => { x.remoteLinks = (x.remoteLinks || []).filter(b => b !== rl[1]).concat(T.includes(x.id) ? [rl[1]] : []); }); return [202, '']; }
    const sm = path.match(/^\/v1\/scenes\/([\w-]+)$/);
    if (sm) { const i = ikeaSc.findIndex(x => x.id === sm[1]); if (method === 'DELETE') { if (i >= 0) ikeaSc.splice(i, 1); return [202, '']; }
      if (method === 'PUT' && i >= 0) { ikeaSc[i] = Object.assign({id: sm[1]}, JSON.parse(body || '{}')); return [202, '']; } return [404, 'not found']; }
    const m = path.match(/^\/v1\/devices\/([\w-]+)$/), d = m && ikeaD.find(x => x.id === decodeURIComponent(m[1]));
    if (d && method === 'PATCH') { (JSON.parse(body || '[]') || []).forEach(x => { const a = x.attributes || {}; if (a.permittingJoin === true) ikeaJoinAt = Date.now(); Object.assign(d.attributes, a);
      if (a.colorTemperature != null) d.attributes.colorMode = 'temperature'; else if (a.colorHue != null) d.attributes.colorMode = 'color'; }); return [202, '']; }
    if (d) return [200, JSON.stringify(d)];
    return [404, 'not found'];
  }
  // ---- demo house log: values made up from the time of day, so every visit shows a believable house ----
  const HLD = {on: true};
  const hlH = t => { const d = new Date(t * 1000); return d.getHours() + d.getMinutes() / 60; };
  const hlWd = t => new Date(t * 1000).getDay();
  const hlWig = (t, a) => Math.sin(t / 997) * a * .6 + Math.sin(t / 3301 + 1) * a * .4;
  const HL_SER = [
    ['lr', 'Living room', 't:100', '°C', 'sensor 1', t => { const h = hlH(t), set = h >= 7 && h < 23 ? 21 : 17; const ramp = h >= 7 && h < 8.5 ? 17 + 4 * (h - 7) / 1.5 : h >= 23 || h < 3 ? 17 + 4 * Math.exp(-((h + 1) % 24) * .7) : set; return ramp - .25 + .4 * Math.sin(t / 382); }],
    ['lr', 'Living room', 'set', '°C', 'setpoint', t => { const h = hlH(t); return h >= 7 && h < 23 ? 21 : 17; }],
    ['lr', 'Living room', 'heat', 'on', 'heating', t => { const h = hlH(t); return (h >= 7 && h < 8.5) || (h >= 7 && h < 23 && Math.sin(t / 382) < -.05) ? 1 : 0; }],
    ['gar', 'Garage', 't:100', '°C', 'sensor 1', t => 9 + 3 * Math.sin((hlH(t) - 9) / 24 * 2 * Math.PI) + hlWig(t, .6)],
    ['gar', 'Garage', 'on:1', 'on', '', t => { const h = hlH(t); return h >= 18 && h < 18.4 ? 1 : 0; }],
    ['kit', 'Kitchen', 'w', 'W', '', t => { const h = hlH(t); return (h >= 7.15 && h < 7.22) || (h >= 12.5 && h < 12.56) ? 2050 + hlWig(t, 30) : h >= 17.9 && h < 18.6 ? 1450 + hlWig(t, 120) : 3.2 + hlWig(t, .3); }],
    ['kit', 'Kitchen', 'kwh', 'kWh', '', t => 812 + (t - 1.79e9) / 3600 * .055],
    ['kit', 'Kitchen', 't:DS18B20', '°C', 'DS18B20', t => 19 + 1.5 * Math.sin((hlH(t) - 10) / 24 * 2 * Math.PI) + hlWig(t, .3)],
    ['pl', 'Plafond LED', 'w', 'W', '', t => { const h = hlH(t); return h >= 17 || h < .5 ? 9.2 + hlWig(t, .2) : .4; }],
    ['pl', 'Plafond LED', 'kwh', 'kWh', '', t => 31 + (t - 1.79e9) / 3600 * .0035],
    ['pl', 'Plafond LED', 'on:1', 'on', '', t => { const h = hlH(t); return h >= 17 || h < .5 ? 1 : 0; }],
    ['ikea:ik-9_1', 'Washing machine', 'w', 'W', '', t => { const h = hlH(t), wd = hlWd(t); if (![1, 4, 6].includes(wd) || h < 10 || h >= 11.5) return .5; return h < 10.33 ? 2000 + hlWig(t, 40) : h > 11.3 ? 520 + hlWig(t, 60) : 150 + hlWig(t, 40); }],
    ['ikea:ik-9_1', 'Washing machine', 'kwh', 'kWh', '', t => 12.48 + (t - 1.79e9) / 86400 * .45],
    ['ikea:ik-9_1', 'Washing machine', 'on', 'on', '', () => 1],
    ['ikea:ik-5', 'Bedroom climate', 't', '°C', '', t => 18.2 + 1.2 * Math.sin((hlH(t) - 14) / 24 * 2 * Math.PI) + hlWig(t, .2)],
    ['ikea:ik-5', 'Bedroom climate', 'h', '%', '', t => 56 + 6 * Math.sin((hlH(t) - 6) / 24 * 2 * Math.PI) + hlWig(t, 1.5)]];
  const hlKey = x => x[0] + '|' + x[2];
  const hlR = v => Math.round(v * 1000) / 1000;
  function demoHist(path) {
    const u = new URL(path, 'http://x'), q = k => u.searchParams.get(k) || '', now = Math.floor(Date.now() / 1000), since = now - 60 * 86400;
    if (u.pathname === '/api/hist/set') { if (q('on')) HLD.on = q('on') === '1'; if (q('iv')) HLD.iv = +q('iv'); return demoHist('/api/hist/info'); }
    if (u.pathname === '/api/hist/info') return JSON.stringify({on: HLD.on, running: true, server: 'Demo house server', since, last: now - now % 60, took: .4,
      rows: 1234567, bytes: 19.4 * 1048576, series: HL_SER.length, interval: 60 * (HLD.iv || 1), ivs: [1, 2, 5, 10, 15, 30], devs: 5, ikea: true, err: {}});
    if (u.pathname === '/api/hist/series') return JSON.stringify(HL_SER.map(x => ({k: hlKey(x), d: x[0], n: x[1], m: x[2], u: x[3], l: x[4], v: hlR(x[5](now)), t: now - now % 60})));
    if (u.pathname === '/api/hist/kwh') {
      const n = Math.min(400, +q('days') || 30), d0 = new Date(); d0.setHours(0, 0, 0, 0); const out = {};
      HL_SER.filter(x => x[2] === 'w').forEach(x => { const days = [];
        for (let i = 0; i < n; i++) { const a = d0.getTime() / 1000 - i * 86400, b = Math.min(a + 86400, now); let e = 0;
          for (let t = a; t < b; t += 600) e += x[5](t) * 600 / 3600 / 1000;   // W -> kWh in 10-minute steps
          days.push([a, a < since ? null : hlR(e)]); }
        out[x[0]] = {n: x[1], d: days}; });
      return JSON.stringify({days: n, d: out});
    }
    const to = Math.min(+q('to') || now, now), fr = Math.max(+q('from') || to - 86400, since), span = to - fr, want = q('k') ? q('k').split(',') : null;
    const step = span <= 36 * 3600 ? 60 : 600 * Math.max(1, Math.ceil(span / 600 / 1500)), d = {};
    HL_SER.forEach(x => { const k = hlKey(x); if (want && !want.includes(k)) return; const pts = d[k] = [];
      for (let t = Math.ceil(fr / step) * step; t <= to; t += step) {
        if (step === 60) pts.push([t, hlR(x[5](t))]);
        else { let s = 0, mn = Infinity, mx = -Infinity; for (let i = 0; i < 5; i++) { const v = x[5](t + step * i / 5); s += v; mn = Math.min(mn, v); mx = Math.max(mx, v); } pts.push([t, hlR(s / 5), hlR(mn), hlR(mx)]); } } });
    if (u.pathname === '/api/hist.csv') {
      const S = {}; HL_SER.forEach(x => S[hlKey(x)] = x); const W = {w: 'power', kwh: 'energy total', t: 'temperature', h: 'humidity', on: 'on', set: 'setpoint', heat: 'heating'};
      const rows = []; Object.keys(d).forEach(k => d[k].forEach(p => rows.push([p[0], k, p[1]]))); rows.sort((a, b) => a[0] - b[0]);
      const f = t => { const z = new Date(t * 1000), two = n => String(n).padStart(2, '0'); return `${z.getFullYear()}-${two(z.getMonth() + 1)}-${two(z.getDate())} ${two(z.getHours())}:${two(z.getMinutes())}`; };
      return 'time,device,value name,value,unit\n' + rows.map(r => { const x = S[r[1]], b = x[2].split(':')[0]; return [f(r[0]), x[1], (W[b] || b) + (x[4] && !['setpoint', 'heating'].includes(x[4]) ? ' ' + x[4] : ''), r[2], x[3]].join(','); }).join('\n') + '\n';
    }
    return JSON.stringify({step, from: fr, to, d});
  }
  const DR = {st: {'demo-r2': {t: Math.floor(Date.now() / 1000) - 86400, ok: true, x: 'switched'}}, fired: {}};
  setInterval(() => { try {   // the demo's house server: times and sunset
    if (!window.loadRules || document.hidden) return; const now = new Date(), nm = now.getHours() * 60 + now.getMinutes();
    loadRules().forEach(r => { if (!r.on || !['time', 'sun'].includes(r.w.k) || (r.w.D || '1111111')[now.getDay()] !== '1') return; const s = r.w.k === 'sun' ? ruleSun(now) : null, at = (r.w.k === 'sun' ? (s ? s[r.w.M === 1 ? 0 : 1] : NaN) : 0) + ruleOff(r.w.T);
      if (at !== nm || DR.fired[r.id] === at || r.ts > now - now.getSeconds() * 1000 - 1000) return; DR.fired[r.id] = at; r.t.forEach(a => { if (a.s) runScene(a.s); else if (a.d) SCENE_DIRECT.test(a.d) ? sceneDirect(a.d, a.a !== 'off') : keyPower(a.d, a.a !== 'off'); });
      DR.st[r.id] = {t: Math.floor(Date.now() / 1000), ok: true, x: ruleThen(r.t)}; rulesDraw(); }); } catch (e) {} }, 5000);
  const DMOT = () => [['ikea:ik-10_2|motion', 'Hall', 'motion', 'motion', '', demoMo(0) ? 1 : 0], ['ikea:ik-10_2|lux', 'Hall', 'lux', 'lx', '', 12], ['ikea:ik-11|open', 'Front door', 'open', 'open', '', 0], ['ikea:ik-12|leak', 'Under the sink', 'leak', 'leak', '', 0],
    ['hue:s5|motion', 'Stairs', 'motion', 'motion', '', demoMo(40) ? 1 : 0], ['hue:s5|t', 'Stairs', 't', '°C', '', 18.9], ['hue:s5|lux', 'Stairs', 'lux', 'lx', '', 17]];
  DR.edge = {}; DR.off = {};
  setInterval(() => { try {   // motion rules of the demo ("only if" is not looked at)
    if (!window.loadRules || document.hidden) return; const now = Date.now(), V = {}; DMOT().forEach(x => V[x[0]] = x[5]); const sw = (d, on) => { if (SCENE_DIRECT.test(d)) sceneDirect(d, on); else keyPower(d, on); };
    loadRules().forEach(r => { if (!r.on || r.w.k !== 'sw' || V[r.w.key] == null) return; const c = !!V[r.w.key] === (r.w.s !== 'off'), E = DR.edge[r.id] = DR.edge[r.id] || {}, T = r.t || [];
      if (!c) { E.arm = 1; E.t = 0; } else { E.t = E.t || now; if (r.w.s !== 'off') T.forEach(a => { if (DR.off[a.d]) DR.off[a.d] = Math.max(DR.off[a.d], now + a.m * 60000); }); }
      if (c && E.arm && now - E.t >= (+r.w.m || 0) * 60000) { E.arm = 0; T.forEach(a => { if (a.s) runScene(a.s); else if (a.d) { sw(a.d, a.a !== 'off'); if (a.a !== 'off' && +a.m) DR.off[a.d] = now + a.m * 60000; } }); DR.st[r.id] = {t: Math.floor(now / 1000), ok: true, x: 'switched'}; rulesDraw(); } });
    Object.keys(DR.off).forEach(d => { if (now >= DR.off[d]) { delete DR.off[d]; sw(d, false); } }); } catch (e) {} }, 1000);
  const demoRules = read => { const now = Math.floor(Date.now() / 1000), o = {on: true, loc: true, st: DR.st, stop: {}, since: {}}; if (read) o.vals = HL_SER.map(x => [hlKey(x), x[1], x[2], x[3], x[4], Math.round(x[5](now) * 10) / 10]).filter(x => x[3] !== 'kWh').concat(DMOT()); return o; };
  window.Tasmota = {
    rules(read, id) { reply(id, true, JSON.stringify(demoRules(read)), read ? 900 : 60); },
    ikea(ip, method, path, body, id) {
      if (ip !== IKEAIP) return reply(id, false, 'java.net.SocketTimeoutException: failed to connect to /' + ip, 1500);
      const [c, t] = ikeaApi(method, path, body); reply(id, c < 400, c < 400 ? (t || '{}') : 'HTTP ' + c + ' ' + t);
    },
    ikeaPairStart(ip, id) { if (ip !== IKEAIP) return reply(id, false, 'java.net.SocketTimeoutException', 1500); ikeaCode = Date.now(); reply(id, true, '{"ok":true}'); },
    ikeaPairFinish(ip, id) { const ok = ikeaCode && Date.now() - ikeaCode > 5000; if (ok) { ikeaTok = true; ikeaCode = 0; } reply(id, true, JSON.stringify({paired: !!ok})); },   // demo: "button pressed" after 5 s
    ikeaPaired(ip) { return ip === IKEAIP && ikeaTok; },
    ikeaForget() { ikeaTok = false; },
    ikeaFind(prefix, id) { reply(id, true, JSON.stringify({hubs: [{ip: IKEAIP, cn: 'IKEA', mine: ikeaTok}]}), 2500); },
    ikeaWhere(ip, id) { reply(id, true, JSON.stringify({ip, paired: ip === IKEAIP && ikeaTok}), 200); },
    ikeaStream(ip, on) {},   // demo: the hub event stream is a no-op, but its presence makes the "Via this app" (scenes) box show
    ikeaListen(ip, sec, id) { reply(id, true, '{"events":[]}', 300); },
    wiz(ip, json, id) { const r = wizApi(ip, json); if (!r) return reply(id, false, 'no answer from ' + ip + ' (is "Allow local communication" on in the WiZ app?)', 2100); reply(id, true, JSON.stringify(r), 60); },
    wizKey(t) { const m = /"udp_signing_key"\s*:\s*"([0-9a-fA-F]{32})"/.exec(t || ''), k = m ? m[1] : String(t || '').replace(/\s/g, ''); if (!k) { wizK = false; return 'removed'; } if (!/^[0-9a-fA-F]{32}$/.test(k)) return 'bad'; wizK = true; return 'ok'; },   // demo: the key is only remembered as "set"
    wizKeySet() { return wizK; },
    tapo(ip, proto, json, id) { if (!TAPO[ip]) return reply(id, false, 'failed to connect to /' + ip, 1500); if (!tapoAcct) return reply(id, false, 'the TP-Link email or password is wrong (or not saved yet)', 300);
      reply(id, true, JSON.stringify(tapoApi(ip, json)), 80); },
    tapoAcct(e, p) { if (!e) { tapoAcct = false; return 'removed'; } if (!/@/.test(e) || !p) return 'bad'; tapoAcct = true; return 'ok'; },   // demo: any email + password 'works'
    tapoAcctSet() { return tapoAcct; },
    lsc(m, ip, v, set, fresh, want, id) { const a = lscApi(m, set, fresh); if (!a) return reply(id, false, 'no answer from the device', 2100); reply(id, true, JSON.stringify(a), 70); },
    lscFind(m, pre, id) { LSC[m] ? reply(id, true, JSON.stringify({id: m, ip: LSC[m].ip, v: '3.4'}), 2000) : reply(id, false, 'not found on this Wi-Fi', 3000); },
    lscForget() {},
    eweNames() { return JSON.stringify(snfK().filter(i => SNF[i]).map(i => ({id: i, n: SNF[i].n, mod: SNF[i].mod, u: SNF[i].u}))); },   // 29.42 Sonoff, eWeLink firmware. Demo: any 6 digits work
    eweKeys(code, pre, addr, id) { localStorage.setItem('tas_demo_snfk', Object.keys(SNF).join(',')); reply(id, true, JSON.stringify({n: Object.keys(SNF).length}), 1500); },
    eweText(t) { return 0; },
    eweForget() { localStorage.setItem('tas_demo_snfk', '-'); },
    eweFind(pre, addr, id) { reply(id, true, JSON.stringify({devs: Object.keys(SNF).filter(i => !addr || SNF[i].ip === addr).map(snfTell), knock: 0}), 2500); },
    eweRead(l, id) { reply(id, true, JSON.stringify({devs: JSON.parse(l).filter(x => SNF[x.id]).map(x => snfTell(x.id))}), 60); },
    eweSend(dev, ip, port, enc, cmd, json, id) { const D = SNF[dev], p = JSON.parse(json); if (!D || !snfK().includes(dev)) return reply(id, false, 'no key for this Sonoff yet (☰ › Sonoff)', 60);
      if (cmd === 'switches') p.switches.forEach(y => { const x = D.S.switches[y.outlet]; if (y.switch === 'on' && x.switch !== 'on') D.t = Date.now(); x.switch = y.switch; }); if (cmd === 'pulses') D.S.pulses = p.pulses; reply(id, true, '{}', 70); },
    eweCfg(json) { window.__eweCfg = json; },
    govee(ip, json, id) { const a = goveeApi(ip, json); if (!a) return reply(id, false, 'no answer (is LAN Control on in the Govee Home app?)', 2100); reply(id, true, JSON.stringify(a), 60); },
    goveeFind(id) { reply(id, true, JSON.stringify({devs: Object.keys(GOVEE).map(ip => ({ip, device: GOVEE[ip].device, sku: GOVEE[ip].sku, fw: GOVEE[ip].fw, st: GOVEE[ip].st}))}), 3200); },
    tapoFind(prefix, id) { reply(id, true, JSON.stringify({devs: Object.keys(TAPO).map(tapoFound)}), 3000); },
    tapoProbe(ip, id) { reply(id, true, JSON.stringify({dev: TAPO[ip] ? tapoFound(ip) : null}), 900); },
    wizCfg(json) { window.__wizCfg = json; },   // 28.88: the house server would run these; the demo only keeps them
    wizAuto(m, ip, end) { (window.__wizAuto = window.__wizAuto || {})[m] = +end; },
    wizKeyUrl(u, id) { if (!/^https:\/\//.test(u)) return reply(id, true, JSON.stringify({r: 'only an https:// link'})); wizK = true; reply(id, true, JSON.stringify({r: 'ok'}), 1200); },   // demo: any https link 'works'
    wizFind(id) { reply(id, true, JSON.stringify({lamps: Object.keys(WIZ).map(ip => ({ip, mac: WIZ[ip].mac, mod: WIZ[ip].mod, fw: WIZ[ip].fw, pilot: Object.assign({mac: WIZ[ip].mac}, WIZ[ip].P)}))}), 2500); },
    // 28.65: ☰ › House log: a made-up house server with 60 days of values (temperatures, watts, on/off, thermostat)
    histCfg() {},
    hist(path, id) { try { reply(id, true, demoHist(String(path))); } catch (e) { reply(id, false, String(e)); } },
    get(url, id) {
      let u; try { u = new URL(url, 'http://' + SUBNET + '114/'); } catch (e) { return reply(id, false, 'java.net.MalformedURLException'); }
      if (u.hostname === 'docs.google.com') return reply(id, true, demoCsv(), 600);   // the demo's 'Google Sheet'
      if (u.hostname === HUEIP) return reply(id, true, JSON.stringify(hueApi('GET', u)));
      const sh = shellies[u.hostname];
      if (sh) { const r = shellyApi(sh, u); return r && r.__err ? reply(id, false, r.__err) : reply(id, true, r && r.__raw != null ? r.__raw : JSON.stringify(r)); }
      const d = devices[u.hostname];
      if (!d) return reply(id, false, `java.net.SocketTimeoutException: failed to connect to /${u.hostname}`, 1500);
      if (d.protected && u.searchParams.get('password') !== 'demo')
        return reply(id, false, 'HTTP 401 {"WARNING":"Need user=<username>&password=<password>"}');
      if (d.obk && u.pathname.startsWith('/api/lfs/')) { const f = d.files[decodeURIComponent(u.pathname.slice(9))]; return f == null ? reply(id, false, 'HTTP 404') : reply(id, true, f); }
      reply(id, true, JSON.stringify(command(d, u.searchParams.get('cmnd') || '')));
    },
    pinCan() { return true; },   // 29.62: 📌 icon on the Android home screen
    pinHome(kind, n) { demoNote('In the Android app this puts an icon "' + n + '" on your home screen. Android asks you first.'); return true; },
    pendingLink() {   // demo/#thermostat, #tiles, #scenes, #history: open that screen (like tasmotascan:// in the app)
      const h = (location.hash || '').slice(1).toLowerCase();
      if (!['thermostat', 'tiles', 'scenes', 'rules', 'history'].includes(h)) return '';
      try { history.replaceState(null, '', location.pathname); } catch (e) {}
      return h;
    },
    post(url, body, id) {   // Shelly RPC with a JSON body (the app uploads the thermostat script this way)
      const put = url.startsWith('put:'), del = url.startsWith('del:'); if (put || del) url = url.slice(4);   // "put:" = HTTP PUT, "del:" = DELETE (Philips Hue)
      let u; try { u = new URL(url); } catch (e) { return reply(id, false, 'java.net.MalformedURLException'); }
      if (u.hostname === HUEIP) return reply(id, true, JSON.stringify(hueApi(del ? 'DELETE' : put ? 'PUT' : 'POST', u, body)));
      const od = devices[u.hostname];
      if (od && od.obk && u.pathname.startsWith('/api/lfs/')) { const f = decodeURIComponent(u.pathname.slice(9)); od.files[f] = String(body || ''); return reply(id, true, JSON.stringify({ fname: f, size: od.files[f].length })); }
      const sh = shellies[u.hostname];
      if (!sh) return reply(id, false, `java.net.SocketTimeoutException: failed to connect to /${u.hostname}`, 1500);
      let b = {}; try { b = JSON.parse(body || '{}'); } catch (e) {}
      Object.keys(b).forEach(k => u.searchParams.set(k, JSON.stringify(b[k])));
      const r = shellyApi(sh, u); return r && r.__err ? reply(id, false, r.__err) : reply(id, true, JSON.stringify(r));
    },
    scan(id) { this.scanRange('', id); },
    scanRange(range, id) {
      const ips = Object.keys(devices);
      if (ips.some(ip => inRange(range, ip) === null)) return reply(id, false, 'Invalid range: ' + range, 50);
      const found = ips.filter(ip => inRange(range, ip)).map(ip => {
        const d = devices[ip];
        return d.protected ? { ip, protected: true } : { ip, name: d.name, topic: d.topic, friendly: d.friendly, power: d.on ? '1' : '0' };
      }).concat(Object.keys(shellies).filter(ip => inRange(range, ip)).map(ip => {
        const sh = shellies[ip];
        return { ip, kind: 'shelly', gen: sh.gen, comp: sh.comp, protected: false, model: sh.app, name: sh.id, friendly: sh.name || '', mac: sh.mac.replace(/(..)(?!$)/g, '$1:') };
      }));
      const r = (range || '').trim();
      reply(id, true, JSON.stringify({ subnet: r && r !== 'auto' ? r : SUBNET + '0/24', devices: found }), 1800);
    },
    netScan(range, id) {   // ☰ › Network scan: the demo's switches, its Hue Bridge and a few other devices
      const r = (range || '').trim();
      if (inRange(range, SUBNET + '1') === null) return reply(id, false, 'Invalid range: ' + range, 50);
      const extra = [
        {ip: SUBNET + '1', web: true, kind: 'web', title: 'Router', dns: 'router.lan', upnp: 'Home router', maker: 'Demo'},
        {ip: SUBNET + '23', web: false, kind: 'other', dns: 'galaxy-s21.lan'},
        {ip: HUEIP, web: true, kind: 'hue', name: 'Hue Bridge (demo)', model: 'BSB002', mac: 'EC:B5:FA:00:0D:E0', upnp: 'Philips hue (' + HUEIP + ')', umodel: 'Philips hue bridge 2015'},
        {ip: IKEAIP, web: false, kind: 'other', dns: 'gw2-demo0000.lan', ikea: ikeaTok ? 'mine' : 'hub'},   // 29.72
        {ip: SUBNET + '63', web: true, kind: 'web', title: 'Scan & Control', mdns: 'raspberrypi.local', dns: 'raspberrypi.lan', house: 'http://' + SUBNET + '63:8800/', hid: '5c0de0000001', hkind: 'pc', hname: 'raspberrypi', hnet: 'wifi'},
        {ip: SUBNET + '61', web: false, kind: 'other', dns: 'raspberrypi.lan', house: 'http://' + SUBNET + '61:8800/', hid: '5c0de0000001', hkind: 'pc', hname: 'raspberrypi', hnet: 'lan'},   // 29.63: the same Pi, with a cable too
        {ip: SUBNET + '62', web: false, kind: 'other', house: 'http://' + SUBNET + '62:8800/', hid: '5c0de0000002', hkind: 'phone', hname: 'Galaxy A40', hnet: 'wifi'},
        {ip: SUBNET + '70', web: true, kind: 'web', title: 'Printer status', upnp: 'Office printer'},
        {ip: SUBNET + '80', web: false, kind: 'other', upnp: 'Living room TV', umodel: 'Smart TV'},
        {ip: SUBNET + '141', web: true, kind: 'web', title: 'ESP32CAM-RTSP v1.0', mac: 'DC:DA:0C:18:E3:98'},   // 28.93: 📷 Add as camera
        {ip: SUBNET + '118', web: false, kind: 'other', dns: 'old-phone.lan', stream: 'http://' + SUBNET + '118:8080/stream', server: 'CameraStream/2.38', cam: 'Garden'}];   // 29.05: found via SSDP
      const list = extra.concat(
        Object.keys(devices).map(ip => { const d = devices[ip]; return d.protected ? {ip, web: true, kind: 'tasmota', protected: true} : {ip, web: true, kind: 'tasmota', name: d.friendly || d.name, model: d.name}; }),
        Object.keys(shellies).map(ip => { const sh = shellies[ip]; return {ip, web: true, kind: 'shelly', name: sh.name || sh.app, model: sh.app + ' · Gen' + sh.gen, mac: sh.mac.replace(/(..)(?!$)/g, '$1:')}; }))
        .filter(d => inRange(range, d.ip)).sort((a, b) => +a.ip.split('.')[3] - +b.ip.split('.')[3]);
      reply(id, true, JSON.stringify({subnet: r && r !== 'auto' ? r : SUBNET + '0/24', ms: 6400, devices: list}), 2500);
    },
    wifiInfo() { return JSON.stringify({ ssid: 'Demo-WiFi', ip: SUBNET + '23', status: 'ok', perm: true, loc: true }); },
    location(id) { reply(id, true, JSON.stringify({ lat: 52.37, lon: 4.89, acc: 25 }), 600); },
    appInfo() { return JSON.stringify({ version: 'demo', code: 0, date: 'browser demo (simulated switches)' }); },
    brandApps() { return '["com.ikea.inter.homesmart.system2","com.philips.lighting.hue2","com.wizconnected.wiz2","com.tplink.iot","com.govee.home","com.lscsmartconnection.smart","com.coolkit","cloud.shelly.smartcontrol"]'; },
    openApp() { demoNote('On your Android phone this button opens the app of the brand itself.'); },
    openUrl(url) {
      const lm = url.match(/^http:\/\/([\d.]+)\/script\/(\d+)\/log$/), sh0 = lm && shellies[lm[1]];
      if (sh0) {   // the thermostat log: shown from the script running in this page
        const r = shellyApi(sh0, new URL(url)), txt = r && r.__raw != null ? r.__raw : 'No log: the script is not running.';
        const w = window.open('', '_blank');
        if (w) { w.document.title = 'Thermostat log (demo)'; const pre = w.document.createElement('pre'); pre.textContent = txt;
          pre.style.cssText = 'font:13px/1.45 monospace;white-space:pre-wrap;margin:10px;color:#ddd'; w.document.body.style.background = '#111'; w.document.body.appendChild(pre); }
        else demoNote('The log page could not open (pop-up blocked).');
        return;
      }
      if (/\/#\/script\/\d+$/.test(url)) return demoNote('In the app this opens the script page on the Shelly itself, where you can see and stop the script. Not available in the demo.');
      if (/^https:\/\//.test(url)) window.open(url, '_blank', 'noopener');
      else demoNote('In the app this opens the switch\'s own Tasmota web page. Not available in the demo.');
    },
    openWifi() { demoNote('In the app this opens the Android Wi-Fi panel.'); },
    fixName() { demoNote('In the app this asks for location permission (needed to read the Wi-Fi name).'); }
  };

  function demoNote(t) { alert('Demo: ' + t); }

  // The page shows an "https blocks the switch" warning; in the demo that is not true,
  // so swap it for a demo banner once the page has loaded.
  document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('main > .card').forEach(c => {
      if (/running over https/i.test(c.textContent)) c.remove();
    });
    const main = document.querySelector('main');
    if (main) main.insertAdjacentHTML('afterbegin',
      '<button type="button" id="demoInfoBtn" aria-expanded="false" aria-controls="demoInfo" onclick="demoInfoToggle()" style="display:flex;align-items:center;justify-content:center;gap:8px;width:100%;margin:0 0 10px;height:46px;border-radius:12px;border:1.5px solid #3ddc84;background:transparent;color:#3ddc84;font:inherit;font-weight:700">' +
      '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 11v6M12 7.2v.1" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>Info <span id="demoInfoAr">▾</span></button>' +
      '<div class="card" id="demoInfo" hidden style="border-color:var(--ok, #2a7);"><style>#demoInfo{padding:16px}#demoInfo .dh{margin:0;font-size:17px;font-weight:800;display:flex;align-items:center;gap:8px}#demoInfo .dh i{font-style:normal;font-size:10.5px;background:#3ddc84;color:#0b2a17;padding:2px 8px;border-radius:99px;font-weight:800;letter-spacing:.05em}#demoInfo .ds{color:var(--muted);font-size:13px;margin:4px 0 10px}#demoInfo .dt{list-style:none;margin:0 0 14px;padding:0;font-size:13.5px;line-height:1.45}#demoInfo .dt li{display:flex;gap:8px;padding:6px 0;border-top:1px solid var(--line)}#demoInfo .dt li:first-child{border-top:0}#demoInfo code{background:var(--line);padding:1px 6px;border-radius:5px;color:#f0a630}#demoInfo .dg{display:grid;grid-template-columns:1fr 1fr;gap:10px}#demoInfo .dc{display:block;border-radius:12px;overflow:hidden;background:var(--bg);text-decoration:none;color:inherit;border:1px solid var(--line)}#demoInfo .dc img{display:block;width:100%;height:80px;object-fit:cover;object-position:top}#demoInfo .dc b{display:block;font-size:13.5px;padding:8px 10px 0}#demoInfo .dc small{display:block;color:var(--muted);font-size:11.5px;padding:2px 10px 9px}#demoInfo .g b{color:#2bb673}#demoInfo .o b{color:#e0901a}#demoInfo .r b{color:#e5484d}#demoInfo .b b{color:#3b8ee0}#demoInfo .df{display:flex;justify-content:space-between;align-items:center;margin-top:14px}#demoInfo .df a{color:#9b6cff;font-weight:700;text-decoration:none}#demoInfo .df button{background:transparent;border:1px solid var(--line);color:inherit;border-radius:10px;padding:8px 14px;font:inherit;font-size:13px}</style><div class="dh">Live demo <i>SIMULATED</i></div><div class="ds">Fake switches, lamps and a hub. Nothing leaves your browser.</div>' +
      '<ul class="dt"><li>🔎<span>Tap <b>Scan network</b> to find the demo devices.</span></li><li>👆<span>On a phone, <b>swipe left or right</b> to go through the screens (list, Tiles, Scenes, Heating). On a PC: the ‹ › buttons or the ← → keys.</span></li><li>🔑<span>The protected switch uses password <code>demo</code>.</span></li><li>📲<span>Some options only show in the app with real devices.</span></li></ul>' +
      '<div class="dg"><a class="dc g" href="https://github.com/ldijkman/Tasmota-android-test/releases/latest"><img src="../img/poster-new-13-december.jpg" alt="" loading="lazy"><b>Get the Android app</b><small>Free · 479 KB · no account</small></a><a class="dc o" href="../videos.html"><img src="../img/poster-full-tour.jpg" alt="" loading="lazy"><b>Watch the videos</b><small>1–3 min each</small></a><a class="dc r" href="../projects.html#pc-version"><img src="../img/pc-linux-switches.jpg" alt="" loading="lazy"><b>PC version</b><small>Linux · Mac · Windows</small></a><a class="dc b" href="../"><img src="../img/og-thermostat-kit.jpg" alt="" loading="lazy"><b>The website</b><small>Guides, FAQ, nerd stuff</small></a></div>' +
      '<div class="df"><a href="#" onclick="event.preventDefault();demoWhy()">💜 Why free?</a><button type="button" onclick="demoReset()">↺ Reset demo</button></div></div>' +
      '<button type="button" onclick="demoShareMain()" aria-label="Share this demo" style="display:flex;align-items:center;justify-content:center;gap:8px;width:100%;margin:0 0 14px;height:46px;border-radius:12px;border:1.5px solid #f0a630;background:transparent;color:#f0a630;font:inherit;font-weight:700">' +
      '<svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M18 16.1c-.8 0-1.5.3-2 .8l-7.1-4.2c.1-.2.1-.5.1-.7s0-.5-.1-.7L16 7.2c.5.5 1.2.8 2 .8 1.7 0 3-1.3 3-3s-1.3-3-3-3-3 1.3-3 3c0 .2 0 .5.1.7L8 9.8C7.5 9.3 6.8 9 6 9c-1.7 0-3 1.3-3 3s1.3 3 3 3c.8 0 1.5-.3 2-.8l7.1 4.2c-.1.2-.1.4-.1.6 0 1.6 1.3 2.9 2.9 2.9s2.9-1.3 2.9-2.9-1.3-2.9-2.9-2.9z"/></svg>Share this demo</button>');
    // floating menu with handy links (bottom left, so it does not cover the app's own buttons)
    document.body.insertAdjacentHTML('beforeend',
      '<style>.dm-btn{position:fixed;left:14px;bottom:18px;width:52px;height:52px;border-radius:50%;border:2px solid #f0a630;background:#111;color:#f0a630;display:grid;place-items:center;z-index:9000;box-shadow:0 4px 14px rgba(0,0,0,.5);cursor:pointer}' +
      '@media (min-width:600px){body .dm-btn,body .dm-pan{left:calc(50% - 260px)}}' +
      '.dm-pan{position:fixed;left:14px;bottom:80px;z-index:9000;background:#1b1b1b;border:1.5px solid #f0a630;border-radius:16px;padding:8px;min-width:240px;max-height:calc(100vh - 100px);max-height:calc(100dvh - 100px);overflow-y:auto;overscroll-behavior:contain;box-shadow:0 8px 28px rgba(0,0,0,.6)}' +
      '.dm-pan a{display:block;padding:8px 14px;font-size:15px;border-radius:10px;color:#eee;text-decoration:none;font-weight:600}.dm-pan a:hover,.dm-pan a:focus{background:#111;color:#f0a630}</style>' +
      '<button type="button" class="dm-btn" id="dmBtn" aria-label="Handy links" aria-expanded="false"><svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></button>' +
      '<nav class="dm-pan" id="dmPan" hidden>' +
      '<a href="../">🏠 Website</a>' +
      '<a href="../manual.html">📖 How it works</a>' +
      '<a href="../projects.html">🤓 Build it yourself</a>' +
      '<a href="https://github.com/ldijkman/Tasmota-android-test/releases/latest">📲 Download the app</a>' +
      '<a href="thermostat.html">🔥 Live thermostat demo</a>' +
      '<a href="chart.html">📈 Live chart demo</a>' +
      '<a href="../chart-setup.html">🖥️ Chart setup on a PC</a>' +
      '<style>#fmList,#menuPanel,#dmPan{overflow-x:hidden}.huefade{background-image:linear-gradient(90deg,#ff5a5a,#ffd23f,#4ade80,#38bdf8,#a78bfa,#f472b6,#ff5a5a);background-size:300% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-fill-color:transparent;animation:huefade 5s linear infinite}@keyframes huefade{to{background-position:300% 0}}@media (prefers-reduced-motion:reduce){.huefade{animation:none}}.krt{background-image:linear-gradient(90deg,#8a2a2a 0%,#8a2a2a 40%,#ff3030 50%,#8a2a2a 60%,#8a2a2a 100%);background-size:300% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-fill-color:transparent;animation:krt 1.8s ease-in-out infinite alternate}@keyframes krt{from{background-position:100% 0}to{background-position:0 0}}@media (prefers-reduced-motion:reduce){.krt{animation:none;color:#ff5050;-webkit-text-fill-color:#ff5050}}.warnp{display:inline-block;animation:warnp 1.1s ease-in-out infinite}@keyframes warnp{0%,100%{transform:scale(1)}50%{transform:scale(1.4)}}@media (prefers-reduced-motion:reduce){.warnp{animation:none}}.pcnew{color:#ff4d4d!important;font-weight:700;transform-origin:left center;animation:pcbeat 1.3s ease-in-out infinite}@keyframes pcbeat{0%,40%,100%{transform:scale(1)}10%,30%{transform:scale(1.09)}20%{transform:scale(1.02)}}.kitnew{color:#ffb020!important;font-weight:700;transform-origin:left center;animation:pcbeat 1.3s ease-in-out infinite .65s}.pinew{font-weight:800;background:linear-gradient(100deg,#ff5c8a 0%,#ff5c8a 35%,#fff7c2 50%,#ff5c8a 65%,#ff5c8a 100%);background-size:250% 100%;-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;color:#ff5c8a;animation:pisparkle 2.2s linear infinite}@keyframes pisparkle{0%{background-position:120% 0}100%{background-position:-120% 0}}@media (prefers-reduced-motion:reduce){.pcnew,.kitnew,.pinew{animation:none}}</style><a class="pcnew" href="../projects.html#pc-version">💻 PC version</a>' +
      '<a class="pcnew" href="../#video-shelly-tasmota-pc-version">🎬 PC version video</a>' +
      '<a class="pcnew" href="../#video-shelly-tasmota-house-server-on-phone">🎬 House server on the phone video</a>' +
      '<a class="pcnew" href="../#video-shelly-tasmota-iphone-ipad-explained">📱 iPhone &amp; iPad video</a>' +
      '<a href="../projects.html#temp-history">🌡️ My live chart</a>' +
      '<a href="../projects.html#tasmota-thermostat">🌡️ Tasmota thermostat (testing)</a>' +
      '<a href="../projects.html#philips-hue">💡 <span class="huefade">Philips Hue (test)</span></a>' +
      '<a href="#" onclick="event.preventDefault();openHl()">📈 House log (try it here)</a>' +
      '<a href="../projects.html#house-log">📖 House log (how to)</a>' +
      '<a href="../nl-alert.html">🚨 Turn off NL-Alert</a>' +
      '<a href="../factory-reset.html">♻️ Factory reset old phone</a>' +
      '<a href="../projects.html#lsc-tuya">🔌 LSC / Tuya (Action)</a>' +
      '<a href="../projects.html#sonoff-ewelink">🔘 Sonoff without flashing</a>' +
      '<a href="../projects.html#openbeken">🧩 OpenBeken (Action LSC)</a>' +
      '<a href="../projects.html#house-server-flow">🔀 <span class="krt">House server traffic flow</span></a>' +
      '<a class="kitnew" href="../#thermostat-kit">🧰 30 euro thermostat</a>' +
      '<a href="../projects.html#raspberry-pi">🍓 <span class="pinew">Pi house server + Tailscale</span></a>' +
      '<a href="../videos.html">🎬 Videos</a>' +
      '<a href="../one-app.html">💡 One App for every lamp: share it</a>' +
      '<a href="https://github.com/ldijkman/Tasmota-android-test/discussions/3">🏆 Hall of Fame</a>' +
      '<a href="../#cmt">💬 Comments</a>' +
      '<a href="https://github.com/ldijkman/Tasmota-android-test/discussions">🗣️ Discussions</a>' +
      '<a href="https://github.com/ldijkman/Tasmota-android-test/issues">🐞 Issues</a>' +
      '<a href="../#webchanges" style="color:#3ddc84">📰 Latest website changes</a>' +
      '<a href="../safety.html" target="_blank" rel="noopener" style="color:#f0a630">🔒 App safety <span class="warnp">⚠️</span></a>' +
      '<a href="#" onclick="event.preventDefault();document.getElementById(\'dmPan\').hidden=true;demoWhy()">💜 Why free?</a>' +
      '<a href="https://m.facebook.com/luberth.dijkman/" target="_blank" rel="noopener"><img src="../img/facebook.png" alt="Facebook" width="20" height="20" style="vertical-align:-4px;margin-right:8px;border-radius:50%">Lubèrth</a>' +
      '<a href="https://youtube.com/@luberthdijkman" target="_blank" rel="noopener"><img src="../img/youtube.png" alt="" width="20" height="20" style="vertical-align:-4px;margin-right:8px">YouTube</a>' +
      '<a href="https://t.me/Tasmota_Shelly" target="_blank" rel="noopener"><img src="../img/telegram-group.png" alt="" width="20" height="20" style="vertical-align:-4px;margin-right:8px">Telegram t.me/Tasmota_Shelly</a>' +
      '<a href="https://t.me/Shelly_DE" target="_blank" rel="noopener"><img src="../img/telegram-shelly-de.png" alt="" width="20" height="20" style="vertical-align:-4px;margin-right:8px;border-radius:50%">Telegram t.me/Shelly_DE</a></nav>');
    { const b = document.getElementById('dmBtn'), pn = document.getElementById('dmPan');
      b.onclick = e => { e.stopPropagation(); pn.hidden = !pn.hidden; b.setAttribute('aria-expanded', String(!pn.hidden)); };
      document.addEventListener('click', e => { if (!pn.hidden && !pn.contains(e.target)){ pn.hidden = true; b.setAttribute('aria-expanded', 'false'); } });
      document.addEventListener('keydown', e => { if (e.key === 'Escape'){ pn.hidden = true; b.setAttribute('aria-expanded', 'false'); } }); }
    // 📱 Open on phone (only with a mouse: on a phone you are already there): QR code of this demo
    if (matchMedia('(hover:hover) and (pointer:fine)').matches){
      document.body.insertAdjacentHTML('beforeend',
        '<style>#demoQrBtn{position:fixed;right:14px;bottom:14px;z-index:9000;border:0;border-radius:22px;padding:10px 16px;background:#f0a630;color:#111;font:800 15px system-ui,sans-serif;box-shadow:0 6px 18px rgba(0,0,0,.45);cursor:pointer}' +
        '@media (min-width:600px){#demoQrBtn{right:calc(50% - 260px)}}' +
        'body:has(#demoQrBtn) #detFab{bottom:72px}' +
        '#demoQr{position:fixed;inset:0;z-index:9001;background:rgba(5,10,20,.75);display:flex;align-items:center;justify-content:center;padding:14px}' +
        '#demoQr .b{background:#fff;color:#111;border-radius:18px;padding:18px;max-width:340px;width:100%;text-align:center;font:15px/1.45 system-ui,sans-serif}' +
        '#demoQr img{width:100%;max-width:260px;height:auto;display:block;margin:8px auto;background:#fff}' +
        '#demoQr button{margin-top:10px;border:0;border-radius:18px;padding:10px 22px;background:#f0a630;font-weight:800;cursor:pointer}</style>' +
        '<button type="button" id="demoQrBtn">📱 Open on phone</button>');
      document.getElementById('demoQrBtn').onclick = () => {
        const d = document.createElement('div'); d.id = 'demoQr';
        d.innerHTML = '<div class="b"><b style="font-size:18px">Open the live demo on your phone</b>' +
          '<p style="margin:6px 0">Scan with the phone camera.</p><img src="../img/qr-demo.svg" alt="QR code of the live demo" width="260" height="260">' +
          '<p style="margin:4px 0;font-size:13px;word-break:break-all">ldijkman.github.io/Tasmota-android-test/demo/</p>' +
          '<p style="margin:6px 0;font-size:13px;color:#555">The real app: Android, free, no cloud.</p><button type="button">Close</button></div>';
        d.onclick = e => { if (e.target === d || e.target.tagName === 'BUTTON') d.remove(); };
        document.body.appendChild(d);
      };
    }
    // also in the hamburger menu
    const menu = document.getElementById('menu');
    if (menu) menu.insertAdjacentHTML('beforeend',
      '<button role="menuitem" onclick="demoReset()">' +
      '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5"/></svg>' +
      'Reset demo</button>' +
      '<button role="menuitem" onclick="demoWhy()">' +
      '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M12 21s-7-4.5-9.5-9A5.5 5.5 0 0 1 12 6a5.5 5.5 0 0 1 9.5 6c-2.5 4.5-9.5 9-9.5 9z"/></svg>' +
      'Why free?</button>' +
      '<button role="menuitem" onclick="demoShareMain()">' +
      '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M18 16.1c-.8 0-1.5.3-2 .8l-7.1-4.2c.1-.2.1-.5.1-.7s0-.5-.1-.7L16 7.2c.5.5 1.2.8 2 .8 1.7 0 3-1.3 3-3s-1.3-3-3-3-3 1.3-3 3c0 .2 0 .5.1.7L8 9.8C7.5 9.3 6.8 9 6 9c-1.7 0-3 1.3-3 3s1.3 3 3 3c.8 0 1.5-.3 2-.8l7.1 4.2c-.1.2-.1.4-.1.6 0 1.6 1.3 2.9 2.9 2.9s2.9-1.3 2.9-2.9-1.3-2.9-2.9-2.9z"/></svg>' +
      'Share this demo</button>');
  });

  // Share button at the bottom of the Heating screen (demo only)
  window.demoShareThermo = async function () {
    const url = 'https://ldijkman.github.io/Tasmota-android-test/demo/thermostat.html';   // has a preview picture
    const text = 'Try this thermostat in your browser: a Shelly 1 Gen3 with a DS18B20, free Android app, no cloud. ' + url;
    if (navigator.share) {
      try {   // with the picture of the big thermostat, if the phone can share files
        const r = await fetch('../img/og-thermostat-demo.jpg'); const f = new File([await r.blob()], 'live-demo-thermostat.jpg', { type: 'image/jpeg' });
        if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ title: 'Live demo thermostat', text, files: [f] }); return; }
      } catch (e) { if (e && e.name === 'AbortError') return; }
      navigator.share({ title: 'Live demo thermostat', text: text.replace(' ' + url, ''), url }).catch(() => {}); return;
    }
    const ok = () => { if (typeof showToast === 'function') showToast('Link copied'); };
    (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(ok, () => { window.prompt('Copy this link:', url); });
  };
  // a Share button in the top bar of a demo screen
  async function demoShare(url, title, text, img, file) {
    if (navigator.share) {
      try {
        const r = await fetch(img); const f = new File([await r.blob()], file, { type: 'image/jpeg' });
        if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ title, text: text + ' ' + url, files: [f] }); return; }
      } catch (e) { if (e && e.name === 'AbortError') return; }
      navigator.share({ title, text, url }).catch(() => {}); return;
    }
    const ok = () => { if (typeof showToast === 'function') showToast('Link copied'); };
    (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(ok, () => { window.prompt('Copy this link:', url); });
  }
  window.demoInfoToggle = () => { const c = document.getElementById('demoInfo'), b = document.getElementById('demoInfoBtn'); if (!c) return;
    c.hidden = !c.hidden; b.setAttribute('aria-expanded', String(!c.hidden)); document.getElementById('demoInfoAr').textContent = c.hidden ? '▾' : '▴'; };
  window.demoShareMain = () => demoShare('https://ldijkman.github.io/Tasmota-android-test/demo/live.html', 'Live demo: Shelly & Tasmota Scan & Control',
    'Try the whole app in your browser: switches, tiles, scenes, thermostat, schedules and temperature history. Free Android app, no cloud.', '../img/og-live-demo.jpg', 'live-demo.jpg');
  window.demoShareSched = () => demoShare('https://ldijkman.github.io/Tasmota-android-test/demo/schedules.html', 'Live demo: thermostat schedules',
    'Try the thermostat schedules in your browser: Comfort and Eco by the clock, run by the Shelly itself. Free Android app, no cloud.', '../img/og-schedules-demo.jpg', 'live-demo-schedules.jpg');
  document.addEventListener('DOMContentLoaded', () => {
    const head = document.querySelector('#schedView .sv-head'); if (!head || document.getElementById('demoShareSched')) return;
    const b = document.createElement('button'); b.type = 'button'; b.id = 'demoShareSched'; b.onclick = () => demoShareSched();
    b.setAttribute('aria-label', 'Share this demo');
    b.style.cssText = 'margin-left:auto;flex:none;display:inline-flex;align-items:center;gap:6px;height:40px;padding:0 14px;border-radius:12px;border:1.5px solid #f0a630;background:transparent;color:#f0a630;font:inherit;font-weight:700';
    b.innerHTML = '<svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M18 16.1c-.8 0-1.5.3-2 .8l-7.1-4.2c.1-.2.1-.5.1-.7s0-.5-.1-.7L16 7.2c.5.5 1.2.8 2 .8 1.7 0 3-1.3 3-3s-1.3-3-3-3-3 1.3-3 3c0 .2 0 .5.1.7L8 9.8C7.5 9.3 6.8 9 6 9c-1.7 0-3 1.3-3 3s1.3 3 3 3c.8 0 1.5-.3 2-.8l7.1 4.2c-.1.2-.1.4-.1.6 0 1.6 1.3 2.9 2.9 2.9s2.9-1.3 2.9-2.9-1.2-2.9-2.8-2.9z"/></svg>Share';
    head.appendChild(b);
  });
  // Share button in the top bar of the History chart (demo only)
  window.demoShareHist = async function () {
    const url = 'https://ldijkman.github.io/Tasmota-android-test/demo/chart.html';   // has a preview picture
    const text = 'Try this temperature history chart in your browser: a Shelly with DS18B20 sensors, free Android app. ' + url;
    if (navigator.share) {
      try {
        const r = await fetch('../img/og-history-demo.jpg'); const f = new File([await r.blob()], 'live-demo-history.jpg', { type: 'image/jpeg' });
        if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ title: 'Live demo: temperature history', text, files: [f] }); return; }
      } catch (e) { if (e && e.name === 'AbortError') return; }
      navigator.share({ title: 'Live demo: temperature history', text: text.replace(' ' + url, ''), url }).catch(() => {}); return;
    }
    const ok = () => { if (typeof showToast === 'function') showToast('Link copied'); };
    (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(ok, () => { window.prompt('Copy this link:', url); });
  };
  document.addEventListener('DOMContentLoaded', () => {
    const head = document.querySelector('#histView .sv-head'); if (!head || document.getElementById('demoShareHist')) return;
    const t = document.getElementById('demoShareTh'), b = document.createElement('button'); b.type = 'button'; b.id = 'demoShareHist'; b.onclick = () => demoShareHist();
    b.setAttribute('aria-label', 'Share this demo');
    b.style.cssText = 'margin-left:auto;flex:none;display:inline-flex;align-items:center;gap:6px;height:40px;padding:0 14px;border-radius:12px;border:1.5px solid #f0a630;background:transparent;color:#f0a630;font:inherit;font-weight:700';
    b.innerHTML = '<svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M18 16.1c-.8 0-1.5.3-2 .8l-7.1-4.2c.1-.2.1-.5.1-.7s0-.5-.1-.7L16 7.2c.5.5 1.2.8 2 .8 1.7 0 3-1.3 3-3s-1.3-3-3-3-3 1.3-3 3c0 .2 0 .5.1.7L8 9.8C7.5 9.3 6.8 9 6 9c-1.7 0-3 1.3-3 3s1.3 3 3 3c.8 0 1.5-.3 2-.8l7.1 4.2c-.1.2-.1.4-.1.6 0 1.6 1.3 2.9 2.9 2.9s2.9-1.3 2.9-2.9-1.2-2.9-2.8-2.9z"/></svg>Share';
    head.appendChild(b);
  });
  document.addEventListener('DOMContentLoaded', () => {   // in the top bar of the Heating screen: always in view
    const head = document.querySelector('#thermoView .sv-head'); if (!head || document.getElementById('demoShareTh')) return;
    const b = document.createElement('button'); b.type = 'button'; b.id = 'demoShareTh'; b.onclick = () => demoShareThermo();
    b.setAttribute('aria-label', 'Share this demo');
    b.style.cssText = 'margin-left:auto;flex:none;display:inline-flex;align-items:center;gap:6px;height:40px;padding:0 14px;border-radius:12px;border:1.5px solid #f0a630;background:transparent;color:#f0a630;font:inherit;font-weight:700';
    b.innerHTML = '<svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M18 16.1c-.8 0-1.5.3-2 .8l-7.1-4.2c.1-.2.1-.5.1-.7s0-.5-.1-.7L16 7.2c.5.5 1.2.8 2 .8 1.7 0 3-1.3 3-3s-1.3-3-3-3-3 1.3-3 3c0 .2 0 .5.1.7L8 9.8C7.5 9.3 6.8 9 6 9c-1.7 0-3 1.3-3 3s1.3 3 3 3c.8 0 1.5-.3 2-.8l7.1 4.2c-.1.2-.1.4-.1.6 0 1.6 1.3 2.9 2.9 2.9s2.9-1.3 2.9-2.9-1.2-2.9-2.8-2.9z"/></svg>Share';
    head.appendChild(b);
    // at the bottom: back to the website
    const body = document.getElementById('thermoBody');
    if (body && !document.getElementById('demoSiteTh')) {
      const w = document.createElement('p'); w.id = 'demoSiteTh'; w.style.cssText = 'text-align:center;margin:6px 16px 24px';
      w.innerHTML = '<a href="https://ldijkman.github.io/Tasmota-android-test/" style="color:#f0a630;font-weight:700">Shelly &amp; Tasmota Scan &amp; Control: website, videos and download</a>';
      body.insertAdjacentElement('afterend', w);
    }
    // at the bottom of the History chart: the real chart on the website
    const hb = document.getElementById('histBody');
    if (hb && !document.getElementById('demoSiteHist')) {
      const w = document.createElement('p'); w.id = 'demoSiteHist'; w.style.cssText = 'text-align:center;margin:6px 16px 28px;line-height:1.5';
      w.innerHTML = 'These are made-up demo readings.<br><a href="https://ldijkman.github.io/Tasmota-android-test/projects.html#temp-history" style="color:#f0a630;font-weight:700">📈 See my real living-room chart on the website</a>';
      hb.insertAdjacentElement('afterend', w);
    }
  });

  // "Why free?" (same text as on the website)
  // 13 Dec 2026: "Why free?" = the website's terminal pop-up (fetched from the main page, so it stays the same); old dialog if that fails
  window.demoWhy = function () {
    const m = document.getElementById('menu'); if (m && !m.hidden && typeof closeMenu === 'function') try { closeMenu(); } catch (e) {}
    const w = document.getElementById('why'); if (w) { if (!w.open) w.showModal(); return; }
    fetch('../', {cache: 'no-cache'}).then(r => r.text()).then(s => {
      const i = s.indexOf('<dialog id="why"'); if (i < 0) throw 0;
      const c = s.indexOf('Why free? as a Linux Mint terminal'), j = s.lastIndexOf('<style', c >= 0 ? c : i), k = s.indexOf('</dialog>', i) + 9;   /* the why CSS block (other terminal copies sit between it and the dialog) */
      document.head.insertAdjacentHTML('beforeend', s.slice(j, s.indexOf('</style>', j) + 8));
      document.body.insertAdjacentHTML('beforeend', s.slice(i, k));
      ['<script>/* 13 Dec 2026: terminal menus', '<script>/* 13 Dec 2026: Why free? terminal'].forEach(mk => {
        const a = s.indexOf(mk); if (a < 0) return; const e = document.createElement('script'); e.textContent = s.slice(a + 8, s.indexOf('</script>', a)); document.body.appendChild(e); });
      document.getElementById('why').showModal();
    }).catch(() => demoWhyOld());
  };
  window.demoWhyOld = function () {
    let d = document.getElementById('demoWhyDlg');
    if (!d) {
      d = document.createElement('dialog'); d.id = 'demoWhyDlg';
      d.style.cssText = 'max-width:440px;width:calc(100% - 32px);border:1px solid var(--line,#333);border-radius:16px;padding:20px 20px 14px;background:var(--card,#fff);color:var(--ink,#111);line-height:1.5';
      d.innerHTML = '<button type="button" aria-label="Close" style="position:absolute;top:8px;right:10px;width:40px;height:40px;border:0;background:transparent;color:inherit;font-size:1.2rem" onclick="this.closest(\'dialog\').close()">✕</button>' +
        '<h3 style="margin:0 0 8px">Why free?</h3>' +
        '<p class="whystart" style="opacity:.75;font-size:.9em;margin-bottom:6px">(This hobby project started on 9 October 2026 with the first APK release.<br>A gazillion questions to Claude made it what it is now.<br>I smashed my piggy bank 🐷🔨 💶 €$£¥₿ and bought a 💩 load of Tasmota, Shelly, Philips Hue and IKEA devices, and old Android and Apple phones and tablets / iPads for testing.)</p>' +
        '<p>I made this app for my own home, for fun. I’m a handy guy with the lowest possible education, but what I have in mind, Claude makes reality. I like home automation that just works. If it helps you too, that makes me happy.</p>' +
        '<h4 style="margin:12px 0 2px">Why no tracking?</h4><p style="margin:0">The app talks to your own switches on your own Wi-Fi. No analytics: nothing about you or your home is sent anywhere. It only goes online to check GitHub for a new version, and for icon search if you use it.</p>' +
        '<h4 style="margin:12px 0 2px">Why no account?</h4><p style="margin:0">There is no server to log in to. Your switches, your phone, your home.</p>' +
        '<h4 style="margin:12px 0 2px">Why no ads?</h4><p style="margin:0">Ads bring tracking and clutter. The app stays small and quiet.</p>' +
        '<h4 style="margin:12px 0 2px">Why safe?</h4><p style="margin:0">I use this app in my own home too, so I do my best to keep it safe, for me and for you. The code is open on GitHub, and every security tip gets fixed. 🔒 <a href="https://ldijkman.github.io/Tasmota-android-test/safety.html" target="_blank" rel="noopener">App safety</a></p>' +
    '<h4 style="margin:12px 0 2px">I do not need your data</h4><p style="margin:0">I have enough trouble remembering my own data, passwords, logins.</p>' +
        '<p style="margin:16px 0 4px;text-align:center">Like the app? <a href="https://paypal.me/ldijkman" target="_blank" rel="noopener" style="color:#f0a630;font-weight:700">☕ I like coffee</a><br>Can\'t afford it?<br><a href="mailto:?subject=%F0%9F%92%A1%20Yo,%20you%20gotta%20see%20this!&body=I%20just%20tried%20this%20app%20to%20control%20my%20WiFi%20lamps%20and%20switches%20%F0%9F%92%A1%0A%0AYou%20gotta%20take%20a%20look:%0Ahttps://ldijkman.github.io/Tasmota-android-test/%0A%0AFree,%20no%20cloud,%20no%20ads,%20no%20account." class="why-share" style="color:#f0a630;font-weight:700">Spread the word</a>,<br>that\'s worth gold too ✨<br><small style="opacity:.7">Never required, always appreciated.</small></p>' +
        '<p style="margin:10px 0 4px;text-align:center"><a href="https://youtu.be/AmGVAu9lk6I" target="_blank" rel="noopener" style="color:#b48cff">Money didn’t matter yesterday</a></p>' +
        '<p style="margin:10px 0 0;text-align:right;font-style:italic">Lubèrth</p>';
      d.addEventListener('click', e => { if (e.target === d) d.close(); });
      document.body.appendChild(d);
    }
    const m = document.getElementById('menu'); if (m && !m.hidden && typeof closeMenu === 'function') try { closeMenu(); } catch (e) {}
    d.showModal();
  };

  // Forget everything the demo saved in this browser (only this app's own settings, keys starting with "tas_")
  window.demoReset = function () {
    if (!confirm('Reset the demo?\n\nThis forgets all switches, groups, scenes, icons and settings you changed in this demo.')) return;
    clearDemo();
    try { sessionStorage.clear(); sessionStorage.setItem('demo_reset', '1'); } catch (e) {}
    location.reload();
  };

  // 23 Dec 2026: big "Download the Android app" badge at the bottom of every screen (demo only)
  document.addEventListener('DOMContentLoaded', () => {
    const m = document.querySelector('main'); if (!m) return;
    document.head.insertAdjacentHTML('beforeend',
      '<style>.dmApk{display:flex;align-items:center;gap:10px;max-width:440px;margin:26px auto 180px;padding:12px 12px 12px 20px;border-radius:18px;background:#3ddc84;color:#04150b!important;text-decoration:none;font:800 1.15rem/1.2 system-ui,sans-serif;box-shadow:0 6px 22px rgba(61,220,132,.35);flex-shrink:0;box-sizing:border-box}' +
      '.dmApk:has(+ .foot){margin-bottom:26px}.dmApk svg{flex:none}.dmApk small{display:block;font-weight:600;font-size:.8rem;opacity:.8;margin-top:3px}.dmApk a{flex:1;min-width:0;display:flex;align-items:center;gap:14px;color:inherit;text-decoration:none}.dmApk a:active,.dmQ:active{transform:scale(.97)}' +
      '.dmQ{flex:none;width:64px;height:64px;padding:0;border:0;border-radius:9px;background:#fff;overflow:hidden;cursor:zoom-in}.dmQ img{display:block;width:100%;height:100%;image-rendering:pixelated}' +
      '#dmQb{position:fixed;inset:0;z-index:9001;background:rgba(5,10,20,.8);display:flex;align-items:center;justify-content:center;padding:14px;cursor:zoom-out}' +
      '#dmQb>div{background:#fff;color:#111;border-radius:18px;padding:18px;max-width:340px;width:100%;box-sizing:border-box;text-align:center;font:15px/1.45 system-ui,sans-serif}#dmQb b{font-size:18px}#dmQb img{display:block;width:100%;max-width:280px;margin:4px auto;image-rendering:pixelated}' +
      '#dmQb button{border:0;border-radius:18px;padding:10px 24px;background:#3ddc84;color:#04150b;font:800 15px system-ui,sans-serif;cursor:pointer}' +
      '@media (max-width:480px){.dmApk{margin-left:14px;margin-right:14px}}</style>');
    const B = '<div class="dmApk"><a href="https://github.com/ldijkman/Tasmota-android-test/releases/latest/download/PlafondLED.apk" rel="noopener">' +
      '<svg width="44" height="44" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v11m0 0l-4.5-4.5M12 14l4.5-4.5M4 17v3h16v-3" stroke="currentColor" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>' +
      '<span>Download the Android app<small>Latest APK · free · 500 KB · no account</small></span></a>' +
      '<button type="button" class="dmQ" aria-label="QR code of the app download: tap to enlarge" title="Tap to enlarge" onclick="dmQr()"><img src="../img/qr-sc-apk.png" alt=""></button></div>';
    // 25 Dec 2026: small QR code of the latest APK in the badge, tap = big (for scanning with another phone)
    window.dmQr = () => { if (document.getElementById('dmQb')) return; const d = document.createElement('div'); d.id = 'dmQb'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-label', 'QR code of the app download');
      d.innerHTML = '<div><b>Scan &amp; Control for Android</b><img src="../img/qr-sc-apk.png" alt="QR code: download the latest Scan and Control app"><p style="margin:0 0 12px">Scan with your Android phone to download the latest app.</p><button type="button">Close</button></div>';
      const from = document.activeElement, key = e => { if (e.key === 'Escape') { e.stopPropagation(); shut(); } }, shut = () => { d.remove(); document.removeEventListener('keydown', key, true); if (from && from.focus) from.focus({preventScroll: true}); };
      d.onclick = shut; document.addEventListener('keydown', key, true); document.body.appendChild(d); d.querySelector('button').focus({preventScroll: true}); };
    const put = v => { if (v.hidden) return; const last = [...v.children].filter(c => !c.matches('.foot, style, script')).pop();
      if (!last || !last.classList.contains('dmApk')) { const old = v.querySelector(':scope > .dmApk'); if (old) old.remove(); const f = v.querySelector(':scope > .foot');
        if (f) f.insertAdjacentHTML('beforebegin', B); else v.insertAdjacentHTML('beforeend', B); } };
    const vs = [m, ...document.querySelectorAll('.schedview, #camView')];   // inside each screen, so it slides along with a swipe
    const mo = new MutationObserver(() => vs.forEach(put));
    vs.forEach(v => mo.observe(v, {attributes: true, attributeFilter: ['hidden']}));
    put(m); setInterval(() => put(m), 3000);
  });
})();
