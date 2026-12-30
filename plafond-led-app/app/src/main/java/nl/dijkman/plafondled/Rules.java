package nl.dijkman.plafondled;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 29.57 Rules (When / Then), run by the house server on this phone (HouseService); the same as the rules part of pc/scan-control.py, where the format is explained.
 * Times, sunrise and sunset every 15 s; sensors, watts, switches and "gone" every 30 s, only the devices that a rule looks at.
 * A value, switch or gone rule runs once when it becomes true, and again only after it went back (no flapping, nothing at start-up).
 */
final class Rules {
    private static final Object L = new Object();
    private static volatile Thread clock, watch, fast;
    private static JSONObject st, fired, off;            // what each rule did last / the time it ran for / {switch: when it goes off again (s)}
    private static final Map<String, Object[]> EDGE = new HashMap<>();   // id -> {signature, armed, since}
    private static final Map<String, List<Long>> RUNS = new HashMap<>();
    private static final Map<String, String> STOP = new HashMap<>();
    private static final Map<String, Integer> AGAIN = new HashMap<>();
    static boolean SYNC = false;                          // the PC test: no threads

    private static SharedPreferences prefs(Context c) { return c.getApplicationContext().getSharedPreferences("rules", Context.MODE_PRIVATE); }
    private static JSONObject js(String s) { try { return new JSONObject(s); } catch (Exception e) { return new JSONObject(); } }
    static void load(Context c) { synchronized (L) { if (st != null) return; SharedPreferences p = prefs(c); st = js(p.getString("st", "{}")); fired = js(p.getString("fired", "{}")); off = js(p.getString("off", "{}")); } }
    private static void save(Context c) { synchronized (L) { prefs(c).edit().putString("st", st.toString()).putString("fired", fired.toString()).putString("off", off.toString()).apply(); } }
    static void reset() { synchronized (L) { st = null; EDGE.clear(); RUNS.clear(); STOP.clear(); AGAIN.clear(); NOW.clear(); EV.clear(); ikeaAt = 0; ikeaBad = hueBad = 0; } }

    static synchronized void start(Context c0) {
        if (clock != null) return;
        final Context c = c0.getApplicationContext(); load(c);
        clock = new Thread(() -> { while (clock == Thread.currentThread()) { try { tick(c, Calendar.getInstance()); } catch (Throwable ignored) { }
            try { Thread.sleep(15100 - System.currentTimeMillis() % 15000); } catch (InterruptedException e) { break; } } }, "rules");
        watch = new Thread(() -> { while (watch == Thread.currentThread()) { long t = System.currentTimeMillis(); try { look(c, t / 1000.0); } catch (Throwable ignored) { }
            try { Thread.sleep(Math.max(5000, 30000 - (System.currentTimeMillis() - t))); } catch (InterruptedException e) { break; } } }, "rules-watch");
        fast = new Thread(() -> { while (fast == Thread.currentThread()) { long t = System.currentTimeMillis(); boolean on = false; try { on = sense(c, t / 1000.0, true); } catch (Throwable ignored) { }
            try { Thread.sleep(Math.max(200, (on ? 1000 : 5000) - (System.currentTimeMillis() - t))); } catch (InterruptedException e) { break; } } }, "rules-sensors");   // 29.68: motion, doors, water: at once
        clock.setDaemon(true); watch.setDaemon(true); fast.setDaemon(true); clock.start(); watch.start(); fast.start();
    }
    static synchronized void stop() { Thread[] l = {clock, watch, fast}; clock = watch = fast = null; hangUp(); for (Thread a : l) if (a != null) a.interrupt(); }

    static List<JSONObject> list(JSONObject store) {
        List<JSONObject> o = new ArrayList<>(); JSONArray a = Scenes.arr(store, "tas_rules");
        for (int i = 0; i < a.length(); i++) { JSONObject r = a.optJSONObject(i); if (r != null && !Scenes.str(r, "id").isEmpty() && r.optJSONObject("w") != null) o.add(r); }
        return o;
    }
    private static boolean on(JSONObject r) { return r.optBoolean("on") || r.optInt("on") > 0; }
    private static double[] loc(JSONObject store) {
        for (String k : new String[]{"tas_wiz_loc", "tas_hue"}) { JSONObject o = Scenes.obj(store, k); Double a = Scenes.num(o.opt("lat")), b = Scenes.num(o.opt("lon")); if (a != null && b != null) return new double[]{a, b}; }
        return null;
    }
    static int[] sun(JSONObject store, Calendar k) { double[] ll = loc(store); return ll == null ? null : WizSched.sun(k, ll[0], ll[1]); }
    private static int minNow(Calendar k) { return k.get(Calendar.HOUR_OF_DAY) * 60 + k.get(Calendar.MINUTE); }
    private static String dev(String key) { int i = key.lastIndexOf('|'); return i < 0 ? key : key.substring(0, i); }

    // ---------- the values now, asked straight from the devices: '<device>|<metric>' -> {name, metric, unit, label, value} ----------
    private interface Job { void go() throws Exception; }
    private static final class Rows {
        final Map<String, Object[]> m = Collections.synchronizedMap(new TreeMap<>());
        void put(String dk, String name, String metric, String unit, String label, Object v) { Double d = Scenes.num(v); if (d != null) m.put(dk + "|" + metric, new Object[]{name, metric, unit, label, d}); }
    }
    static Map<String, Object[]> read(final Context c, final JSONObject store, final Set<String> need) {
        final Rows out = new Rows(); List<Job> jobs = new ArrayList<>();
        final JSONObject cfg = Hist.cfg(c); JSONArray devs = cfg.optJSONArray("devs");
        for (int i = 0; devs != null && i < devs.length(); i++) {
            final JSONObject d = devs.optJSONObject(i); if (d == null || need != null && !need.contains(d.optString("k"))) continue;
            jobs.add(() -> { for (Object[] r : Hist.readDev(c, d)) out.put(d.optString("k"), d.optString("n"), (String) r[0], (String) r[1], (String) r[2], r[3]); });
        }
        String ik = Scenes.str(cfg, "ikea"); if (ik.isEmpty()) ik = Scenes.str(Scenes.obj(store, "tas_ikea"), "ip"); final String hub = ik;
        if (!hub.isEmpty() && any(need, "ikea:") && Ikea.paired(c, hub)) jobs.add(() -> { for (Object[] r : Hist.readIkea(c, hub)) if (need == null || need.contains((String) r[0])) out.put((String) r[0], (String) r[1], (String) r[2], (String) r[3], (String) r[4], r[5]); });
        if (!hub.isEmpty() && any(need, "ikea:") && Ikea.paired(c, hub)) jobs.add(() -> sort(ikeaSense(Scenes.ikeaDevs(c, hub)), need, out));   // 29.68
        final JSONObject H = Scenes.obj(store, "tas_hue");
        if (!Scenes.str(H, "ip").isEmpty() && !Scenes.str(H, "key").isEmpty() && any(need, "hue:s")) jobs.add(() -> sort(hueSense(new JSONObject(Scenes.text(c, Scenes.hueUrl(H, "/sensors"), null))), need, out));
        if (!Scenes.str(H, "ip").isEmpty() && !Scenes.str(H, "key").isEmpty() && any(need, "hue:")) jobs.add(() -> {
            JSONObject G = Scenes.hueLights(c, H);
            for (Iterator<String> i = G.keys(); i.hasNext(); ) { String k = i.next(); JSONObject l = G.optJSONObject(k), s = l == null ? null : l.optJSONObject("state");
                if (s != null && s.optBoolean("reachable", true) && (need == null || need.contains("hue:" + k))) out.put("hue:" + k, l.optString("name", "Lamp " + k), "on", "on", "", s.optBoolean("on")); } });
        for (final String p : new String[]{"wiz", "tapo", "lsc"}) {
            JSONArray l = Scenes.arr(store, "tas_" + p);
            for (int i = 0; i < l.length(); i++) {
                final JSONObject x = l.optJSONObject(i); if (x == null || Scenes.str(x, "m").isEmpty() || Scenes.str(x, "ip").isEmpty()) continue;
                final String dk = p + ":" + x.optString("m"); if (need != null && !need.contains(dk)) continue;
                jobs.add(() -> { if (p.equals("wiz")) wiz(c, x, dk, out); else if (p.equals("tapo")) tapo(c, x, dk, out); else lsc(c, x, dk, out); });
            }
        }
        if (jobs.isEmpty()) return out.m;
        ExecutorService ex = Executors.newFixedThreadPool(Math.min(16, jobs.size()));
        for (final Job j : jobs) ex.execute(() -> { try { j.go(); } catch (Throwable ignored) { } });
        ex.shutdown(); try { ex.awaitTermination(25, TimeUnit.SECONDS); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        synchronized (out.m) { return new TreeMap<>(out.m); }
    }
    private static boolean any(Set<String> need, String p) { if (need == null) return true; for (String k : need) if (k.startsWith(p)) return true; return false; }
    private static String nm(JSONObject x, String d) { String n = Scenes.str(x, "n", "mod"); return n.isEmpty() ? d : n; }
    private static void wiz(Context c, JSONObject x, String dk, Rows out) throws Exception {
        JSONObject r = new JSONObject(Scenes.NET.wiz(c, x.optString("m").toLowerCase(Locale.ROOT), x.optString("ip"), "{\"method\":\"getPilot\",\"params\":{}}")).optJSONObject("result");
        if (r != null && r.has("state")) out.put(dk, nm(x, "WiZ lamp"), "on", "on", "", r.optBoolean("state"));
    }
    private static void tapo(Context c, JSONObject x, String dk, Rows out) throws Exception {
        String ip = x.optString("ip"), p = Scenes.str(x, "p"), n = nm(x, "TP-Link"); if (p.isEmpty()) p = "klap";
        if ("kasa".equals(x.optString("f"))) {
            JSONObject r = new JSONObject(Scenes.NET.tapo(c, ip, p, "{\"system\":{\"get_sysinfo\":{}},\"emeter\":{\"get_realtime\":{}}}")), I = o(o(r, "system"), "get_sysinfo"), E = o(o(r, "emeter"), "get_realtime");
            out.put(dk, n, "on", "on", "", I.has("relay_state") ? I.opt("relay_state") : o(I, "light_state").opt("on_off"));
            Double mw = Scenes.num(E.opt("power_mw")); if (E.optInt("err_code") == 0) out.put(dk, n, "w", "W", "", mw != null ? (Object) (mw / 1000) : E.opt("power")); return;
        }
        JSONObject I = o(new JSONObject(Scenes.NET.tapo(c, ip, p, "{\"method\":\"get_device_info\"}")), "result"); if (!I.has("device_on")) return;
        out.put(dk, n, "on", "on", "", I.optBoolean("device_on"));
        if ("plug".equals(x.optString("k")) && x.optBoolean("e", true)) { Double w = Scenes.num(o(new JSONObject(Scenes.NET.tapo(c, ip, p, "{\"method\":\"get_energy_usage\"}")), "result").opt("current_power")); if (w != null) out.put(dk, n, "w", "W", "", w / 1000); }
    }
    private static JSONObject o(JSONObject x, String k) { JSONObject r = x.optJSONObject(k); return r == null ? new JSONObject() : r; }
    private static void lsc(Context c, JSONObject x, String dk, Rows out) throws Exception {
        JSONObject C = o(x, "c"); String P = null; for (Iterator<String> i = C.keys(); i.hasNext(); ) { String k = i.next(); if ("cur_power".equals(o(C, k).optString("c"))) P = k; }
        StringBuilder want = new StringBuilder(); JSONArray sw = x.optJSONArray("sw"); if (sw == null) sw = new JSONArray();
        for (int i = 0; i < sw.length(); i++) want.append(want.length() > 0 ? "," : "").append(sw.optString(i));
        if (P != null) want.append(want.length() > 0 ? "," : "").append(P);
        JSONObject D = Scenes.NET.lsc(c, x.optString("ip"), x.optString("m"), Scenes.str(x, "v"), null, P == null ? null : new JSONArray().put(Integer.parseInt(P)), want.toString()).getJSONObject("dps");
        boolean known = false, on = false; for (int i = 0; i < sw.length(); i++) if (D.has(sw.optString(i))) { known = true; on |= D.optBoolean(sw.optString(i)); }
        if (known) out.put(dk, nm(x, "LSC"), "on", "on", "", on);
        Double w = P == null ? null : Scenes.num(D.opt(P)); if (w != null) out.put(dk, nm(x, "LSC"), "w", "W", "", w / Math.pow(10, o(C, P).optInt("s")));
    }

    // ---------- 29.68: motion, door and water sensors of the IKEA hub and the Hue Bridge (the same as in pc/scan-control.py) ----------
    private static final String[][] IK = {{"isDetected", "motion"}, {"isOpen", "open"}, {"waterLeakDetected", "leak"}};
    private static final Map<String, Object[]> NOW = new ConcurrentHashMap<>(); private static final Map<String, Double> EV = new ConcurrentHashMap<>();   // the sensors now / when the hub told us
    private static final Object FL = new Object(); private static double ikeaAt; private static int ikeaBad, hueBad; private static volatile String wsHub = ""; private static volatile Thread ws; private static volatile double wsSince;

    private static boolean isFast(JSONObject r) { JSONObject w = r.optJSONObject("w"); return "sw".equals(w.optString("k")) && w.optString("key").matches(".*\\|(motion|open|leak)"); }
    private static List<JSONObject> fastRules(JSONObject store) { List<JSONObject> o = new ArrayList<>(); for (JSONObject r : list(store)) if (on(r) && isFast(r) && !halted(r)) o.add(r); return o; }
    private static void sort(Rows in, Set<String> need, Rows out) { for (Map.Entry<String, Object[]> e : in.m.entrySet()) if (need == null || need.contains(dev(e.getKey()))) out.m.put(e.getKey(), e.getValue()); }

    static Rows ikeaSense(JSONArray l) {
        Rows out = new Rows(); Map<String, Object> lux = new HashMap<>();
        for (int i = 0; i < l.length(); i++) { JSONObject d = l.optJSONObject(i); if (d != null && !Scenes.str(d, "relationId").isEmpty() && Scenes.num(o(d, "attributes").opt("illuminance")) != null) lux.put(d.optString("relationId"), o(d, "attributes").opt("illuminance")); }
        for (int i = 0; i < l.length(); i++) {
            JSONObject d = l.optJSONObject(i); if (d == null || !d.optBoolean("isReachable", true) || "light".equals(d.optString("type")) || d.optString("deviceType").matches("light|outlet")) continue;
            JSONObject a = o(d, "attributes"); String n = Scenes.str(a, "customName", "model"), k = "ikea:" + d.optString("id"); if (n.isEmpty()) n = d.optString("id"); if (n.length() > 60) n = n.substring(0, 60); boolean got = false;
            for (String[] f : IK) if (a.opt(f[0]) instanceof Boolean) { out.put(k, n, f[1], f[1], "", a.optBoolean(f[0])); got = true; }
            Object x = Scenes.num(a.opt("illuminance")) != null ? a.opt("illuminance") : lux.get(d.optString("relationId")); if (got && x != null) out.put(k, n, "lux", "lx", "", x);   // MYGGSPRAY = two devices with one relationId
        }
        return out;
    }
    private static String mac(JSONObject x) { String u = Scenes.str(x, "uniqueid"); return u.length() > 23 ? u.substring(0, 23) : u; }
    static Rows hueSense(JSONObject S) {
        Rows out = new Rows();
        for (Iterator<String> i = S.keys(); i.hasNext(); ) {
            String id = i.next(); JSONObject x = S.optJSONObject(id); if (x == null || !"ZLLPresence".equals(x.optString("type")) || !o(x, "config").optBoolean("reachable", true)) continue;
            String k = "hue:s" + id, n = x.optString("name", "Motion sensor " + id); Object v = o(x, "state").opt("presence"); if (n.length() > 60) n = n.substring(0, 60);
            if (v instanceof Boolean) out.put(k, n, "motion", "motion", "", v);
            for (Iterator<String> j = S.keys(); j.hasNext(); ) {
                JSONObject y = S.optJSONObject(j.next()); if (y == null || mac(x).isEmpty() || !mac(x).equals(mac(y))) continue; Double t = Scenes.num(o(y, "state").opt("temperature")), b = Scenes.num(o(y, "state").opt("lightlevel"));
                if ("ZLLTemperature".equals(y.optString("type")) && t != null) out.put(k, n, "t", "°C", "", t / 100);
                if ("ZLLLightLevel".equals(y.optString("type")) && b != null) out.put(k, n, "lux", "lx", "", (double) Math.round(Math.pow(10, (b - 1) / 10000)));
            }
        }
        return out;
    }
    /** new values: run the rules that became true. t0 = when this reading was asked (an event that came later wins); all = "hue:" / "ikea:" when rows holds every sensor of that box */
    private static void feed(Context c, JSONObject store, Map<String, Object[]> rows, double now, double t0, String all) {
        synchronized (FL) {
            if (all != null) for (String k : new ArrayList<>(NOW.keySet())) if (k.startsWith(all) && !rows.containsKey(k)) NOW.remove(k);
            Set<String> fresh = new HashSet<>(); for (Map.Entry<String, Object[]> e : rows.entrySet()) { Double x = EV.get(e.getKey()); if (t0 > 0 && x != null && x > t0) continue; NOW.put(e.getKey(), e.getValue()); fresh.add(e.getKey()); }
            for (JSONObject r : fastRules(store)) try { if (fresh.contains(r.optJSONObject("w").optString("key")) && edge(r, NOW, now)) go(c, store, r, Calendar.getInstance(), new HashMap<>(NOW)); } catch (Exception ignored) { }
        }
    }
    /** a text of the IKEA hub: {type: deviceStateChanged, data: {id, attributes: {isDetected: true}}} (only what changed) */
    static void event(Context c, String t) {
        if (!t.contains("\"deviceStateChanged\"")) return; JSONObject d = o(js(t), "data"), a = o(d, "attributes"); Map<String, Object[]> rows = new HashMap<>(); double now = System.currentTimeMillis() / 1000.0;
        for (String[] f : IK) if (a.opt(f[0]) instanceof Boolean) { String k = "ikea:" + d.optString("id") + "|" + f[1]; Object[] old = NOW.get(k); rows.put(k, new Object[]{old == null ? "Sensor" : old[0], f[1], f[1], "", a.optBoolean(f[0]) ? 1.0 : 0.0}); EV.put(k, now); }
        if (!rows.isEmpty()) feed(c, Scenes.store(c), rows, now, 0, null);
    }
    private static String hub(Context c, JSONObject store) { String ip = Scenes.str(Hist.cfg(c), "ikea"); if (ip.isEmpty()) ip = Scenes.str(Scenes.obj(store, "tas_ikea"), "ip"); return !ip.isEmpty() && Ikea.paired(c, ip) ? ip : ""; }
    private static void socket(final Context c, final String ip) {
        wsHub = ip; Thread t = new Thread(() -> { long wait = 2000; final Thread me = Thread.currentThread();
            while (ws == me) { long t0 = System.currentTimeMillis(); wsSince = t0 / 1000.0; try { Ikea.ws(c, ip, () -> ws == me, x -> { try { event(c, x); } catch (Throwable ignored) { } }); } catch (Throwable ignored) { }
                if (ws != me) break; wsSince = 0; if (System.currentTimeMillis() - t0 > 60000) wait = 2000; try { Thread.sleep(wait); } catch (InterruptedException e) { break; } wait = Math.min(wait * 2, 60000); }
        }, "ikea-sensors"); t.setDaemon(true); ws = t; t.start();
    }
    private static void hangUp() { ws = null; wsHub = ""; wsSince = 0; }
    /** every second, only when a rule looks at such a sensor. Hue: asks the Bridge. IKEA: the hub tells us; all of them again every 30 s (every 3 s without the websocket) */
    static boolean sense(Context c, double now, boolean live) {
        load(c); JSONObject store = Scenes.store(c); List<JSONObject> R = fastRules(store); if (R.isEmpty()) { NOW.clear(); hangUp(); return false; }
        Set<String> hue = new HashSet<>(); boolean ikea = false; for (JSONObject r : R) { String k = r.optJSONObject("w").optString("key"); if (k.startsWith("hue:s")) hue.add(dev(k).substring(5)); ikea |= k.startsWith("ikea:"); }
        JSONObject H = Scenes.obj(store, "tas_hue"); double t0 = System.currentTimeMillis() / 1000.0;
        if (!hue.isEmpty() && !Scenes.str(H, "ip").isEmpty() && !Scenes.str(H, "key").isEmpty()) try {
            String one = hue.size() == 1 ? hue.iterator().next() : ""; JSONObject g = new JSONObject(Scenes.text(c, Scenes.hueUrl(H, "/sensors" + (one.isEmpty() ? "" : "/" + one)), null));
            Rows q = hueSense(one.isEmpty() ? g : new JSONObject().put(one, g)); hueBad = 0; feed(c, store, q.m, now, t0, "hue:");
        } catch (Exception e) { if (++hueBad > 20) feed(c, store, new HashMap<>(), now, 0, "hue:"); }
        String ip = ikea ? hub(c, store) : ""; if (ip.isEmpty()) hangUp();
        else {
            if (live && !wsHub.equals(ip)) socket(c, ip);
            if (now - ikeaAt >= (wsSince > 0 && t0 - wsSince > 3 ? 30 : 3)) { ikeaAt = now; t0 = System.currentTimeMillis() / 1000.0;
                try { Rows q = ikeaSense(Scenes.ikeaDevs(c, ip)); ikeaBad = 0; feed(c, store, q.m, now, t0, "ikea:"); } catch (Exception e) { if (++ikeaBad > 3) feed(c, store, new HashMap<>(), now, 0, "ikea:"); } }
        }
        feed(c, store, new HashMap<>(NOW), now, 0, null);   // "no motion for 5 minutes": the time goes on without news
        synchronized (L) { for (JSONObject r : R) { JSONObject w = r.optJSONObject("w"); Object[] v = NOW.get(w.optString("key")); JSONArray l = r.optJSONArray("t"); if ("off".equals(w.optString("s")) || v == null || (Double) v[4] <= .5 || l == null) continue;   // still motion: the lamp stays on, its minutes start again
            for (int i = 0; i < l.length(); i++) { JSONObject a = l.optJSONObject(i); Double m = a == null ? null : Scenes.num(a.opt("m")); String d = a == null ? "" : a.optString("d"); if (m != null && m > 0 && !"off".equals(a.optString("a")) && off.has(d)) try { off.put(d, Math.max(off.optLong(d), (long) (now + m * 60))); } catch (Exception ignored) { } } } }
        return true;
    }

    // ---------- may it run, does it run ----------
    private static double hys(String u, double v) { return u.contains("°") ? .3 : u.equals("%") ? 2 : u.equals("W") ? Math.max(1, Math.abs(v) * .05) : u.equals("lx") ? Math.max(1, Math.abs(v) * .1) : 0; }
    static boolean edge(JSONObject r, Map<String, Object[]> rows, double now) {
        JSONObject w = r.optJSONObject("w"); String key = w.optString("key"), k = w.optString("k"), id = r.optString("id"); Object[] row = rows.get(key); Double m = Scenes.num(w.opt("m")); boolean cond, back;
        if (k.equals("gone")) {
            boolean seen = false; for (String x : rows.keySet()) if (x.startsWith(dev(key) + "|")) seen = true;
            if (!seen && rows.isEmpty()) return false;   // nothing answers at all: this phone has no Wi-Fi, not a device that is gone
            cond = !seen; back = seen;
        } else if (row == null) return false;   // no answer: wait for the next one
        else if (k.equals("sw")) { cond = (Double) row[4] > .5 == !"off".equals(w.optString("s")); back = !cond; }
        else {
            double v = (Double) row[4]; Double lim = Scenes.num(w.opt("v")); if (lim == null) return false;
            double h = hys(w.optString("u"), lim); boolean up = !"lt".equals(w.optString("op")); cond = up ? v > lim : v < lim; back = up ? v <= lim - h : v >= lim + h;
        }
        String sig = w + "|" + r.opt("ts");
        synchronized (L) {
            Object[] E = EDGE.get(id); if (E == null || !E[0].equals(sig)) EDGE.put(id, E = new Object[]{sig, false, 0.0});
            if (back) { E[1] = true; E[2] = 0.0; } else if (!cond) E[2] = 0.0;
            else if ((Boolean) E[1]) { if ((Double) E[2] == 0) E[2] = now; if (now - (Double) E[2] >= (m == null ? 0 : m) * 60 - 1) { E[1] = false; E[2] = 0.0; return true; } }
        }
        return false;
    }
    private static int hm(String s) { String[] a = s.split(":"); return Integer.parseInt(a[0]) * 60 + Integer.parseInt(a[1]); }
    /** "" when the rule may run now, else why not (its "only if" checks) */
    static String stopped(Context c, JSONObject store, JSONObject r, Calendar k, Map<String, Object[]> rows) {
        int nm = minNow(k); JSONArray l = r.optJSONArray("c");
        for (int i = 0; l != null && i < l.length(); i++) {
            JSONObject q = l.optJSONObject(i); if (q == null) continue; String kind = q.optString("k");
            if (kind.equals("btw")) { int a = hm(q.optString("a")), b = hm(q.optString("b")); if (a != b && !(a < b ? a <= nm && nm < b : nm >= a || nm < b)) return "not between " + q.optString("a") + " and " + q.optString("b"); }
            else if (kind.equals("dark") || kind.equals("light")) { int[] s = sun(store, k); if (s == null) return "no location for sunset"; if ((nm < s[0] || nm >= s[1]) != kind.equals("dark")) return kind.equals("dark") ? "it is not dark" : "it is dark"; }
            else if (kind.equals("dev")) {
                String key = q.optString("key"); Object[] v = rows == null ? null : rows.get(key); if (v == null) v = read(c, store, Collections.singleton(dev(key))).get(key);
                if (v == null) return (Scenes.str(q, "n").isEmpty() ? "the switch" : q.optString("n")) + " does not answer";
                boolean on = (Double) v[4] > .5; if (on == "off".equals(q.optString("s"))) return v[0] + " is " + (on ? "on" : "off");
            }
        }
        return "";
    }
    /** The Then part: scenes first, then the single switches */
    private static Object[] act(Context c, JSONObject store, JSONObject r) throws Exception {
        boolean ok = true; List<String> tx = new ArrayList<>(); JSONObject acts = new JSONObject(); JSONArray l = r.optJSONArray("t"); if (l == null) l = new JSONArray();
        for (int i = 0; i < l.length(); i++) {
            JSONObject t = l.optJSONObject(i); if (t == null) continue; String s = Scenes.str(t, "s"), d = Scenes.str(t, "d");
            if (!s.isEmpty()) try {
                if (Scenes.find(store, s) == null) { ok = false; tx.add("that scene is deleted"); continue; }
                Scenes.Result x = Scenes.run(c, s); ok &= x.bad.isEmpty(); tx.add(x.name + ": " + x.done() + " of " + x.n + " done" + (x.bad.isEmpty() ? "" : " · not reachable: " + join(x.bad.subList(0, Math.min(4, x.bad.size())))));
            } catch (Exception e) { ok = false; tx.add(Scenes.why(Scenes.msg(e))); }
            else if (!d.isEmpty()) acts.put(d, "off".equals(t.optString("a")) ? "off" : "on");
        }
        if (acts.length() > 0) {
            Scenes.Result x = Scenes.run(c, store, new JSONObject().put("id", "rule").put("acts", acts)); ok &= x.n > 0 && x.bad.isEmpty();
            if (x.n == 0) tx.add("that switch is not saved any more"); else if (x.bad.isEmpty()) tx.add("switched");
            else { List<String> b = new ArrayList<>(); for (String n : x.bad) b.add(n + " (" + Scenes.why(x.why.get(n)) + ")"); tx.add("not done: " + join(b)); }
            synchronized (L) { for (int i = 0; i < l.length(); i++) { JSONObject t = l.optJSONObject(i); if (t == null || Scenes.str(t, "d").isEmpty()) continue; Double m = Scenes.num(t.opt("m"));
                if (!"off".equals(t.optString("a")) && m != null && m > 0) off.put(t.optString("d"), System.currentTimeMillis() / 1000 + (long) (m * 60)); else off.remove(t.optString("d")); } }
        }
        return new Object[]{ok, tx.isEmpty() ? "nothing to do" : android.text.TextUtils.join(" · ", tx)};
    }
    private static String join(List<String> l) { return android.text.TextUtils.join(", ", l); }
    static void fire(Context c, JSONObject store, JSONObject r, Calendar k, Map<String, Object[]> rows) {
        String id = r.optString("id"), tx; Boolean ok; long t = System.currentTimeMillis() / 1000;
        try { tx = stopped(c, store, r, k, rows); } catch (Exception e) { tx = Scenes.why(Scenes.msg(e)); }
        if (!tx.isEmpty()) { ok = null; tx = "Not run: " + tx; }
        else {
            int n; synchronized (L) { List<Long> q = RUNS.get(id); if (q == null) RUNS.put(id, q = new ArrayList<>()); for (Iterator<Long> i = q.iterator(); i.hasNext(); ) if (t - i.next() >= 600) i.remove(); q.add(t); n = q.size(); }
            int top = isFast(r) ? 60 : 10;   // people walk by more often
            if (n > top) { synchronized (L) { STOP.put(id, String.valueOf(r.opt("ts"))); } ok = false; tx = "Stopped: it ran " + top + " times in 10 minutes. Switch it off and on again."; }   // two rules that keep switching each other
            else try { Object[] a = act(c, store, r); ok = (Boolean) a[0]; tx = (String) a[1]; } catch (Exception e) { ok = false; tx = Scenes.why(Scenes.msg(e)); }
        }
        synchronized (L) { try { st.put(id, new JSONObject().put("t", t).put("ok", ok == null ? JSONObject.NULL : ok).put("x", tx.length() > 300 ? tx.substring(0, 300) : tx)); } catch (Exception ignored) { } }
        save(c);
    }
    private static void go(final Context c, final JSONObject store, final JSONObject r, final Calendar k, final Map<String, Object[]> rows) {
        if (SYNC) { fire(c, store, r, k, rows); return; }
        Thread t = new Thread(() -> { try { fire(c, store, r, k, rows); } catch (Throwable ignored) { } }, "rule"); t.setDaemon(true); t.start();
    }
    private static boolean halted(JSONObject r) { synchronized (L) { return String.valueOf(r.opt("ts")).equals(STOP.get(r.optString("id"))); } }

    /** Times, sunrise / sunset and "off again after" */
    static void tick(Context c, Calendar k) throws Exception {
        load(c); JSONObject store = Scenes.store(c); int nm = minNow(k), dow = k.get(Calendar.DAY_OF_WEEK) - 1; int[] sun = null; Set<String> ids = new HashSet<>();
        String day = String.format(Locale.ROOT, "%04d-%02d-%02d", k.get(Calendar.YEAR), k.get(Calendar.MONTH) + 1, k.get(Calendar.DAY_OF_MONTH));
        Calendar mid = (Calendar) k.clone(); mid.set(Calendar.HOUR_OF_DAY, 0); mid.set(Calendar.MINUTE, 0); mid.set(Calendar.SECOND, 0); mid.set(Calendar.MILLISECOND, 0);
        for (JSONObject r : list(store)) try {
            String id = r.optString("id"); ids.add(id); JSONObject w = r.optJSONObject("w"); String kind = w.optString("k"), D = w.optString("D", "1111111");
            if (!on(r) || !kind.matches("time|sun") || halted(r) || D.length() <= dow || D.charAt(dow) != '1') continue;
            if (kind.equals("sun") && sun == null) sun = sun(store, k);
            int at = WizSched.minute(new JSONObject(w.toString()).put("M", kind.equals("sun") ? w.optInt("M") : 0), sun);
            if (at < 0 || nm < at || nm >= at + 3) continue;   // its minute, or up to 2 min late
            if (r.optDouble("ts", 0) > mid.getTimeInMillis() + (at * 60 + 59) * 1000L) continue;   // made after that moment
            String key = day + "|" + at; synchronized (L) { if (key.equals(fired.optString(id))) continue; fired.put(id, key); }
            go(c, store, r, k, null);
        } catch (Exception ignored) { }   // one odd rule never stops the others
        JSONObject due = new JSONObject(); List<String> ks = new ArrayList<>(); long t = System.currentTimeMillis() / 1000;
        synchronized (L) {
            for (Iterator<String> i = off.keys(); i.hasNext(); ) { String q = i.next(); if (t >= off.optLong(q)) ks.add(q); }
            for (String q : ks) { off.remove(q); due.put(q, "off"); }
            for (JSONObject o : new JSONObject[]{st, fired}) { List<String> gone = new ArrayList<>(); for (Iterator<String> i = o.keys(); i.hasNext(); ) { String q = i.next(); if (!ids.contains(q)) gone.add(q); } for (String q : gone) o.remove(q); }   // rules that were deleted
        }
        if (ks.isEmpty()) return;
        save(c); Scenes.Result x = Scenes.run(c, store, new JSONObject().put("id", "rule").put("acts", due));
        synchronized (L) { for (String q : ks) { Integer a = AGAIN.remove(q); int n = a == null ? 1 : a + 1; if (!x.bad.isEmpty() && n <= 5 && !off.has(q)) { AGAIN.put(q, n); off.put(q, System.currentTimeMillis() / 1000 + 60); } } }   // no answer: again in a minute, 5 times
        save(c);
    }
    /** Sensors, watts, switches and devices that are gone */
    static void look(Context c, double now) {
        load(c); JSONObject store = Scenes.store(c); List<JSONObject> R = new ArrayList<>(); Set<String> need = new HashSet<>(); boolean gone = false;
        for (JSONObject r : list(store)) { JSONObject w = r.optJSONObject("w"); if (!on(r) || !w.optString("k").matches("val|sw|gone") || Scenes.str(w, "key").isEmpty() || halted(r) || isFast(r)) continue; R.add(r); need.add(dev(w.optString("key"))); gone |= w.optString("k").equals("gone"); }
        if (R.isEmpty()) return;
        JSONArray devs = Hist.cfg(c).optJSONArray("devs"); for (int i = 0; gone && devs != null && i < 4 && i < devs.length(); i++) need.add(devs.optJSONObject(i).optString("k"));   // does anything answer at all?
        Map<String, Object[]> rows = read(c, store, need);
        for (JSONObject r : R) try { if (edge(r, rows, now)) go(c, store, r, Calendar.getInstance(), rows); } catch (Exception ignored) { }
    }

    /** For the page: is it running, what did each rule do last, and (read) the values of now */
    static JSONObject api(Context c, boolean read) throws Exception {
        load(c); JSONObject store = Scenes.store(c), o = new JSONObject().put("on", HouseServer.running()).put("loc", loc(store) != null), since = new JSONObject();
        synchronized (L) { o.put("st", new JSONObject(st.toString())).put("stop", new JSONObject(STOP)); for (Map.Entry<String, Object[]> e : EDGE.entrySet()) if ((Double) e.getValue()[2] > 0) since.put(e.getKey(), ((Double) e.getValue()[2]).longValue()); }
        o.put("since", since);
        if (read) { JSONArray v = new JSONArray(); for (Map.Entry<String, Object[]> e : read(c, store, null).entrySet()) { Object[] x = e.getValue(); v.put(new JSONArray().put(e.getKey()).put(x[0]).put(x[1]).put(x[2]).put(x[3]).put(Math.round((Double) x[4] * 100) / 100.0)); } o.put("vals", v); }
        return o;
    }
    private Rules() { }
}
