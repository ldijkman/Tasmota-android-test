// Shelly thermostat log → Google Form → Google Sheet   (version 5: all Add-on sensors + power lines x1–x10)
// A SECOND script next to the thermostat script. The app installs it (Heating screen → 📈 History),
// or by hand: Shelly web page → Scripts → Create script.
// Every 10 minutes, on round times (:00, :10, :20 …), it sends one row with what this Shelly has:
//   temp (thermostat sensor), target, heating (1/0), level (comfort/eco/off),
//   t2–t5 (more DS18B20), humidity (DHT22), input (digital 1/0), analog (%), volt, shelly_c (own temperature),
//   x1–x10: power (watts) of other Shellys / Tasmotas on the Wi-Fi, chosen in the app (KVS pwr_x1 … pwr_x10).
//   The watts are the AVERAGE of the last 10 minutes (from the device's energy counter), so short use is not missed.
// Sensors that are not there are left out. Only reads; it never switches anything.
// No internet = that row is lost, the thermostat keeps working.

// ▼ by hand: paste the link of YOUR form here (in your Sheet: Tools → Manage form → Go to live form, copy the address) ▼
//   The app does not change this line: it puts the link in KVS "th_glog", which wins over this line.
let FORM  = "https://docs.google.com/forms/d/e/PASTE-YOUR-FORM-ID/viewform";
// ▲ ------------------------------------------------------------------------------------------------------ ▲

// the field numbers of the template form: a copy keeps the same numbers, so these are the same for everyone
let ENTRY = { device: "525109377", temp: "1890615910", target: "858344194", heating: "133537199", level: "247918794",
              t2: "1879753428", t3: "955815247", t4: "1740040625", t5: "1572772288", humidity: "944997455",
              input: "360241412", analog: "834668660", volt: "1369450860", shelly_c: "1867081969",
              x1: "1693813424", x2: "556512299", x3: "1939867479", x4: "798694939", x5: "1871170390",
              x6: "2112468892", x7: "1158282709", x8: "2137431159", x9: "764001602", x10: "16440423" };
// (x1–x10 exist in copies of the template made after 3 December 2026)

// a "viewform" link (with or without ?usp=…) works too: it becomes the "formResponse" link here
function formUrl(f) { if (f.indexOf("?") >= 0) f = f.slice(0, f.indexOf("?")); return f.replace("/viewform", "/formResponse"); }

let EVERY_MINUTES = 10;    // on round times: 10 = at :00, :10, :20 … (not less than 5, please)
let SWITCH_ID     = 0;     // the relay of the thermostat
let SENSOR_DEF    = 100;   // Add-on sensor of the thermostat, used when KVS th_sensor is not set

// simple URL encoding (letters, digits and - _ . stay, the rest becomes %XX)
function enc(s) { s = String(s); let o = "", ok = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.";
  for (let i = 0; i < s.length; i++) { let c = s.charAt(i);
    if (ok.indexOf(c) >= 0) o += c; else { let h = s.charCodeAt(i) & 255; o += "%" + (h < 16 ? "0" : "") + h.toString(16).toUpperCase(); } }
  return o; }

// device column: the Shelly's name + the last 6 characters of its MAC, e.g. "Garage 1ae708".
// The MAC never changes, so the chart still finds its rows after you rename the Shelly. Read on every send.
function devName() { let d = Shelly.getDeviceInfo(); if (!d.name) return d.id;
  let m = d.mac ? String(d.mac).toLowerCase() : ""; return m.length >= 6 ? d.name + " " + m.substring(m.length - 6) : d.name; }

function st(c) { return Shelly.getComponentStatus(c); }        // null when the Shelly does not have it

// ---- power lines x1–x10: KVS pwr_xN =  (own prefix: the th_* list stays short)
//    {"n": name, "k": kind, "u": link} (set by the app) ----
//   k "t" = Tasmota (Status 8 → ENERGY), "s2" = Shelly Gen2+ (apower, aenergy), "s1" = Shelly Gen1 (/meter/0),
//   "self" = this Shelly itself ("c" = component, e.g. "switch:0")
let XP = {};                                                  // previous energy counter per column: {e: Wh, t: seconds, c: config}
let XJ = [], XN = 0, XV = null, XDONE = null;                 // the columns to read, the next one, the row, what to do after
function sum(a) { if (typeof a === "number") return a; let s = 0; if (a && a.length) for (let i = 0; i < a.length; i++) s += Number(a[i]) || 0; return s; }
// one value into the row: the average watts since the last reading (from the energy counter), else the watts of this moment
function xPut(j, w, e) {
  let now = st("sys").unixtime, p = XP[j.i], avg = null;
  if (typeof e === "number") {
    if (p && p.c === j.c && e >= p.e && now - p.t >= 60 && now - p.t <= 3 * EVERY_MINUTES * 60) avg = (e - p.e) * 3600 / (now - p.t);
    XP[j.i] = { e: e, t: now, c: j.c };                       // c: another switch on this column = start again
  }
  if (avg === null && typeof w === "number") avg = w;
  if (avg !== null) XV["x" + j.i] = avg < 10 ? avg.toFixed(1) : avg.toFixed(0);
}
// read the columns one after the other. No recursion: every next step starts from a timer or an HTTP answer
// (the Shelly has a very small stack: a chain of calls stops the script with "Too much recursion").
function xNext() {
  if (XN >= XJ.length) { Timer.set(20, false, XDONE); return; }
  let j = XJ[XN]; XN++;
  if (j.o.k === "self") {
    let s = st(j.o.c); xPut(j, s ? s.apower : null, s && s.aenergy ? s.aenergy.total : null);
    Timer.set(20, false, xNext); return;
  }
  Shelly.call("HTTP.GET", { url: j.o.u, timeout: 5 }, function (res) {
    let w = null, e = null, d = null;
    if (res && res.code === 200) { try { d = JSON.parse(res.body); } catch (x) { d = null; } }
    if (d && j.o.k === "t") { let E = d.StatusSNS ? d.StatusSNS.ENERGY : null; if (E) { w = sum(E.Power); if (E.Total !== undefined) e = sum(E.Total) * 1000; } }
    else if (d && j.o.k === "s1") { w = d.power; if (typeof d.total === "number") e = d.total / 60; }   // Gen1: watt-minutes
    else if (d) { w = d.apower; if (d.aenergy) e = d.aenergy.total; }
    if (w === null || w === undefined) print("log: x" + j.i + " (" + j.o.n + ") no answer");
    xPut(j, w, e);
    Timer.set(20, false, xNext);
  });
}
function xRead(kv, v, done) {
  XJ = []; XN = 0; XV = v; XDONE = done;
  for (let i = 1; i <= 10; i++) {
    let c = kv["pwr_x" + i], o = null;
    if (c) { try { o = JSON.parse(c); } catch (e) { o = null; } }
    if (o && o.k) XJ.push({ i: i, o: o, c: c });
  }
  xNext();
}

function send() {
  Shelly.call("KVS.GetMany", { match: "th_*" }, function (r, err) {
    let kv = {};
    if (!err && r && r.items) {
      if (r.items.length !== undefined) { for (let i = 0; i < r.items.length; i++) kv[r.items[i].key] = String(r.items[i].value); }
      else { for (let k in r.items) kv[k] = String(r.items[k].value); }
    }
    let sensor = kv.th_sensor !== undefined ? Number(kv.th_sensor) : SENSOR_DEF;
    let v = {};                                               // column → value

    // thermostat sensor
    let t = st("temperature:" + sensor);
    if (!t || typeof t.tC !== "number") { print("log: no temperature from sensor " + sensor + ", skip"); return; }
    v.temp = t.tC.toFixed(1);

    // the other DS18B20s (100–104), in order, become t2–t5
    let k = 2;
    for (let id = 100; id <= 104 && k <= 5; id++) {
      if (id === sensor) continue;
      let o = st("temperature:" + id);
      if (o && typeof o.tC === "number") { v["t" + k] = o.tC.toFixed(1); k++; }
    }

    // DHT22 humidity
    let h = st("humidity:100");
    if (h && typeof h.rh === "number") v.humidity = h.rh.toFixed(0);

    // Add-on input: digital (state true/false) or analog (percent)
    let inp = st("input:100");
    if (inp) {
      if (typeof inp.percent === "number") v.analog = inp.percent.toFixed(1);
      else if (typeof inp.state === "boolean") v.input = inp.state ? 1 : 0;
    }

    // voltmeter
    let vm = st("voltmeter:100");
    if (vm && typeof vm.voltage === "number") v.volt = vm.voltage.toFixed(2);

    // relay + the Shelly's own temperature
    let sw = st("switch:" + SWITCH_ID);
    v.heating = sw && sw.output ? 1 : 0;
    if (sw && sw.temperature && typeof sw.temperature.tC === "number") v.shelly_c = sw.temperature.tC.toFixed(1);

    // thermostat settings
    if (kv.th_level !== undefined || kv.th_comfort !== undefined) {   // only when this Shelly is a thermostat
      let level = kv.th_level === "eco" ? "eco" : "comfort";
      let target = level === "eco" ? kv.th_eco : kv.th_comfort;
      if (target !== undefined) v.target = target;
      v.level = kv.th_mode === "off" ? "off" : level;
    }
    v.device = devName();

    Shelly.call("KVS.GetMany", { match: "pwr_x*" }, function (r2, err2) {   // power lines first (other devices answer one by one)
    if (!err2 && r2 && r2.items) {
      if (r2.items.length !== undefined) { for (let i = 0; i < r2.items.length; i++) kv[r2.items[i].key] = String(r2.items[i].value); }
      else { for (let q in r2.items) kv[q] = String(r2.items[q].value); }
    }
    xRead(kv, v, function () {
    // build the link: only fields that are in ENTRY and have a value
    let form = formUrl(kv.th_glog ? kv.th_glog : FORM);
    if (form.indexOf("PASTE-YOUR") >= 0) { print("log: no form link yet (KVS th_glog or FORM at the top)"); return; }
    let url = form, sep = "?";
    for (let f in ENTRY) {
      if (v[f] === undefined || v[f] === "") continue;
      url += sep + "entry." + ENTRY[f] + "=" + enc(v[f]); sep = "&";
    }

    Shelly.call("HTTP.GET", { url: url, timeout: 20 }, function (res, e, msg) {
      // Google answers with a big page; the row is saved even if the Shelly says the answer is too long
      if (res && res.code === 200) print("log: sent " + v.temp + " °C");
      else print("log: send failed (" + (res ? res.code : e) + " " + (msg || "") + ")");
    });
    });
    });
  });
}

// send on round times: with 5 minutes at :00, :05, :10 ... (the Shelly clock comes from the internet)
function plan() {
  let step = EVERY_MINUTES * 60;
  let now  = st("sys").unixtime;
  let wait = now ? (step - (now % step)) : step;           // no clock yet: just wait one step and try again
  if (wait < 5) wait += step;                               // too close: take the next one
  Timer.set(wait * 1000 + 500, false, function () {         // +0.5 s so we are surely past the round time
    if (st("sys").unixtime) send();
    plan();                                                 // plan the next one again from the clock: no drift
  });
}

send();                                                     // one row right away, to test
plan();
