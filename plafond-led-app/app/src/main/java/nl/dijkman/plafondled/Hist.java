package nl.dijkman.plafondled;

import android.content.ContentValues;
import android.content.Context;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.net.URLDecoder;
import java.net.URLEncoder;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Collections;
import java.util.Date;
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
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 28.65: the house log of the house server on this phone. The same as the PC version (pc/scan-control.py, hist_*):
 * while the house server runs, every saved device is read once a minute (watts, kWh, temperatures, humidity,
 * on/off, our thermostat's setpoint and heating, IKEA plugs and sensors). The values go into SQLite (history.db):
 * one per minute for 7 days, then 10-minute min/average/max. The app shows them in ☰ › House log (/api/hist…).
 */
final class Hist {
    private Hist() { }

    static final int RAW_DAYS = 7;
    private static final Object L = new Object();
    private static final Map<String, Long> IDS = new HashMap<>();
    private static final ExecutorService POOL = Executors.newFixedThreadPool(6);
    private static DB helper;
    private static volatile Thread loop;
    private static volatile boolean run;
    private static volatile long last;
    private static volatile double took;
    private static volatile JSONObject err = new JSONObject();
    private static long pruned;

    private static SharedPreferences prefs(Context c) { return c.getApplicationContext().getSharedPreferences("hist", Context.MODE_PRIVATE); }
    static boolean on(Context c) { return prefs(c).getBoolean("on", true); }
    // 28.89: read every 1, 2, 5, 10, 15 or 30 minutes (Lubèrth: logging time setting)
    static final int[] IVS = {1, 2, 5, 10, 15, 30};
    static int iv(Context c) { int v = prefs(c).getInt("iv", 1); for (int x : IVS) if (x == v) return v; return 1; }

    private static final class DB extends SQLiteOpenHelper {
        DB(Context c) { super(c.getApplicationContext(), "history.db", null, 1); }
        @Override public void onCreate(SQLiteDatabase d) {
            d.execSQL("CREATE TABLE IF NOT EXISTS series (id INTEGER PRIMARY KEY, k TEXT UNIQUE, d TEXT, n TEXT, m TEXT, u TEXT, l TEXT, v REAL, t INTEGER)");
            d.execSQL("CREATE TABLE IF NOT EXISTS raw (s INTEGER, t INTEGER, v REAL)");
            d.execSQL("CREATE INDEX IF NOT EXISTS raw_st ON raw(s, t)");
            d.execSQL("CREATE INDEX IF NOT EXISTS raw_t ON raw(t)");
            d.execSQL("CREATE TABLE IF NOT EXISTS agg (s INTEGER, t INTEGER, mn REAL, av REAL, mx REAL, PRIMARY KEY (s, t))");
            d.execSQL("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)");
        }
        @Override public void onUpgrade(SQLiteDatabase d, int a, int b) { }
    }

    private static SQLiteDatabase db(Context c) {
        synchronized (L) {
            if (helper == null) {
                helper = new DB(c);
                helper.setWriteAheadLoggingEnabled(true);
                try (Cursor q = helper.getWritableDatabase().rawQuery("SELECT id, k FROM series", null)) {
                    while (q.moveToNext()) IDS.put(q.getString(1), q.getLong(0));
                }
            }
            return helper.getWritableDatabase();
        }
    }

    // ---------- the devices to read (sent by the app: Tasmota.histCfg, or /api/histcfg from a page of this house server) ----------
    static void setCfg(Context c, String json) {
        try {
            JSONObject q = new JSONObject(json == null || json.isEmpty() ? "{}" : json), out = new JSONObject();
            JSONArray in = q.optJSONArray("devs"), devs = new JSONArray();
            for (int i = 0; in != null && i < in.length() && i < 200; i++) {
                JSONObject d = in.optJSONObject(i);
                if (d == null) continue;
                String h = d.optString("h", "");
                if (!h.matches("[\\w.:-]{1,64}") || !HouseServer.allowed("http://" + h + "/")) continue;
                String k = d.optString("k", h).replaceAll("[^\\w:.#-]", "");
                if (k.length() > 40) k = k.substring(0, 40);
                if (k.isEmpty()) k = h;
                String n = d.optString("n", h);
                JSONObject e = new JSONObject();
                e.put("k", k); e.put("h", h); e.put("t", "s".equals(d.optString("t")) ? "s" : "t"); e.put("g", d.optInt("g", 1));
                e.put("n", n.length() > 60 ? n.substring(0, 60) : n); e.put("th", d.optInt("th", 0));
                JSONArray rl = d.optJSONArray("rl"), rl2 = new JSONArray();
                for (int j = 0; rl != null && j < rl.length() && j < 8; j++) {
                    JSONArray p = rl.optJSONArray(j);
                    if (p != null && p.length() == 2) rl2.put(new JSONArray().put(p.optString(0)).put(p.optString(1)));
                }
                e.put("rl", rl2);
                devs.put(e);
            }
            String ik = q.optString("ikea", "");
            out.put("devs", devs); out.put("ikea", Ikea.isPrivate(ik) ? ik : "");
            prefs(c).edit().putString("cfg", out.toString()).apply();
        } catch (Exception ignored) { }
    }
    private static JSONObject cfg(Context c) {
        try { return new JSONObject(prefs(c).getString("cfg", "{}")); } catch (Exception e) { return new JSONObject(); }
    }

    // ---------- once a minute, while the house server runs (HouseService) ----------
    static synchronized void start(Context c) {
        run = true;
        if (loop != null && loop.isAlive()) return;
        final Context app = c.getApplicationContext();
        Thread t = new Thread(() -> {
            while (run) {
                long now = System.currentTimeMillis(), next = (now / 60000 + 1) * 60000;   // on the whole minute
                try { Thread.sleep(Math.max(500, next - now)); } catch (InterruptedException e) { if (!run) break; }
                if (!run) break;
                if (!on(app) || (next / 60000) % iv(app) != 0) continue;
                try { cycle(app, next / 1000); }
                catch (Throwable e) { try { err = new JSONObject().put("log", String.valueOf(e)); } catch (Exception ignored) { } }
            }
        }, "house-log");
        loop = t;
        t.start();
    }
    static synchronized void stop() {
        run = false;
        Thread t = loop;
        if (t != null) t.interrupt();
        loop = null;
    }

    private static String shortErr(Throwable e) {
        String s = e.getClass().getSimpleName() + ": " + e.getMessage();
        return s.length() > 140 ? s.substring(0, 140) : s;
    }

    private static void cycle(final Context c, long t) throws Exception {
        long t0 = System.currentTimeMillis();
        JSONObject cf = cfg(c);
        final JSONObject er = new JSONObject();
        final List<Object[]> rows = Collections.synchronizedList(new ArrayList<>());
        JSONArray devs = cf.optJSONArray("devs");
        List<Future<?>> fs = new ArrayList<>();
        for (int i = 0; devs != null && i < devs.length(); i++) {
            final JSONObject d = devs.optJSONObject(i);
            if (d == null) continue;
            fs.add(POOL.submit(() -> {
                try {
                    for (Object[] r : readDev(c, d)) rows.add(new Object[]{d.optString("k"), d.optString("n"), r[0], r[1], r[2], r[3]});
                } catch (Exception e) {
                    synchronized (er) { try { er.put(d.optString("n", d.optString("h")), shortErr(e)); } catch (Exception ignored) { } }
                }
            }));
        }
        for (Future<?> f : fs) { try { f.get(20, TimeUnit.SECONDS); } catch (Exception ignored) { } }
        String ik = cf.optString("ikea", "");
        if (!ik.isEmpty() && Ikea.paired(c, ik)) {
            try { rows.addAll(readIkea(c, ik)); } catch (Exception e) { synchronized (er) { er.put("IKEA hub", shortErr(e)); } }
        }
        if (!rows.isEmpty()) store(c, t, new ArrayList<>(rows));
        err = er; last = t; took = (System.currentTimeMillis() - t0) / 1000.0;
    }

    private static Double num(Object v) {
        try {
            if (v == null || v == JSONObject.NULL) return null;
            if (v instanceof Boolean) return (Boolean) v ? 1.0 : 0.0;
            if (v instanceof JSONArray) {
                JSONArray a = (JSONArray) v; double s = 0;
                for (int i = 0; i < a.length(); i++) { Object x = a.opt(i); if (x instanceof Number) s += ((Number) x).doubleValue(); }
                return s;
            }
            double d = v instanceof Number ? ((Number) v).doubleValue() : Double.parseDouble(String.valueOf(v));
            return Double.isNaN(d) || Double.isInfinite(d) || Math.abs(d) > 1e12 ? null : d;
        } catch (Exception e) { return null; }
    }
    private static void add(List<Object[]> out, String m, String u, String l, Object v) {
        Double d = num(v);
        if (d != null) out.add(new Object[]{m, u, l, d});
    }
    private static JSONObject getj(Context c, String url) throws Exception {
        String[] r = Auth.request(url, null, 2500, 5000, Auth.pwFor(c, Auth.hostOf(url)));
        int code = Integer.parseInt(r[0]);
        if (code >= 400) throw new Exception("HTTP " + code);
        String s = r[1] == null ? "" : r[1].trim();
        return s.isEmpty() ? new JSONObject() : new JSONObject(s);
    }

    private static final Pattern POWER = Pattern.compile("POWER(\\d*)");

    /** The values of one saved switch: {metric, unit, label, value} */
    private static List<Object[]> readDev(Context c, JSONObject d) throws Exception {
        String h = d.optString("h");
        List<Object[]> out = new ArrayList<>();
        Map<String, String> names = new HashMap<>();
        JSONArray rl = d.optJSONArray("rl");
        for (int i = 0; rl != null && i < rl.length(); i++) { JSONArray p = rl.optJSONArray(i); if (p != null) names.put(p.optString(0), p.optString(1)); }
        if ("t".equals(d.optString("t"))) {   // Tasmota: sensors + energy (Status 8), relays (State); a device password goes in the URL
            String pw = Auth.pwFor(c, h);
            String base = "http://" + h + "/cm?" + (pw != null && !pw.isEmpty() ? "user=admin&password=" + URLEncoder.encode(pw, "UTF-8") + "&" : "") + "cmnd=";
            JSONObject sns = getj(c, base + "Status%208").optJSONObject("StatusSNS");
            if (sns == null) sns = new JSONObject();
            String tu = "F".equalsIgnoreCase(sns.optString("TempUnit", "C")) ? "°F" : "°C";
            for (Iterator<String> it = sns.keys(); it.hasNext(); ) {
                String k = it.next();
                JSONObject v = sns.optJSONObject(k);
                if (v == null) continue;
                if (k.equals("ENERGY")) { add(out, "w", "W", "", v.opt("Power")); add(out, "kwh", "kWh", "", v.opt("Total")); }
                else {
                    if (v.has("Temperature")) add(out, "t:" + k, tu, k, v.opt("Temperature"));
                    if (v.has("Humidity")) add(out, "h:" + k, "%", k, v.opt("Humidity"));
                }
            }
            JSONObject st = getj(c, base + "State");
            for (Iterator<String> it = st.keys(); it.hasNext(); ) {
                String k = it.next();
                Matcher m = POWER.matcher(k);
                if (!m.matches()) continue;
                String v = st.optString(k);
                if (!v.equals("ON") && !v.equals("OFF")) continue;
                String n = m.group(1).isEmpty() ? "1" : m.group(1);
                add(out, "on:" + n, "on", names.containsKey(n) ? names.get(n) : "", v.equals("ON"));
            }
        } else if (d.optInt("g", 1) >= 2) {   // Shelly Gen2+: one Shelly.GetStatus
            JSONObject j = getj(c, "http://" + h + "/rpc/Shelly.GetStatus");
            Double w = null, kwh = null;
            for (Iterator<String> it = j.keys(); it.hasNext(); ) {
                String key = it.next();
                JSONObject v = j.optJSONObject(key);
                if (v == null) continue;
                int p = key.indexOf(':');
                String comp = p < 0 ? key : key.substring(0, p), idx = p < 0 ? "" : key.substring(p + 1);
                int ix = 0;
                try { ix = Integer.parseInt(idx); } catch (Exception ignored) { }
                boolean sw = comp.equals("switch") || comp.equals("light");
                if (sw && v.has("output")) { String n = String.valueOf(ix + 1); add(out, "on:" + n, "on", names.containsKey(n) ? names.get(n) : "", v.opt("output")); }
                if (sw || comp.equals("pm1") || comp.equals("em1") || comp.equals("em")) {
                    Double pw = num(v.has("apower") ? v.opt("apower") : v.has("act_power") ? v.opt("act_power") : v.opt("total_act_power"));
                    if (pw != null) w = (w == null ? 0 : w) + pw;
                }
                JSONObject e = v.optJSONObject("aenergy");
                if ((sw || comp.equals("pm1")) && e != null && num(e.opt("total")) != null) kwh = (kwh == null ? 0 : kwh) + num(e.opt("total")) / 1000;
                if (comp.equals("emdata") || comp.equals("em1data")) {
                    Double te = num(v.has("total_act") ? v.opt("total_act") : v.opt("total_act_energy"));
                    if (te != null) kwh = (kwh == null ? 0 : kwh) + te / 1000;
                }
                if (comp.equals("temperature") && ix >= 100) add(out, "t:" + idx, "°C", "sensor " + (ix - 99), v.opt("tC"));   // Add-on sensors
                if (comp.equals("humidity") && ix >= 100) add(out, "h:" + idx, "%", "sensor " + (ix - 99), v.opt("rh"));
            }
            if (w != null) add(out, "w", "W", "", w);
            if (kwh != null) add(out, "kwh", "kWh", "", kwh);
            int th = d.optInt("th", 0);
            if (th > 0) {   // our thermostat script: setpoint and heating
                try {
                    JSONObject s = getj(c, "http://" + h + "/script/" + th + "/state");
                    add(out, "set", "°C", "setpoint", s.opt("set"));
                    add(out, "heat", "on", "heating", s.optBoolean("heating"));
                } catch (Exception ignored) { }
            }
        } else {   // Shelly Gen1: /status
            JSONObject j = getj(c, "http://" + h + "/status");
            JSONArray rel = j.optJSONArray("relays");
            for (int i = 0; rel != null && i < rel.length(); i++) {
                JSONObject r = rel.optJSONObject(i); String n = String.valueOf(i + 1);
                if (r != null) add(out, "on:" + n, "on", names.containsKey(n) ? names.get(n) : "", r.opt("ison"));
            }
            JSONArray ms = j.optJSONArray("meters"), em = j.optJSONArray("emeters");
            double pw = 0, tot = 0; boolean any = false, anyTot = false;
            for (int i = 0; ms != null && i < ms.length(); i++) {
                JSONObject m = ms.optJSONObject(i);
                if (m == null || !m.optBoolean("is_valid", true)) continue;
                any = true; Double x = num(m.opt("power")); if (x != null) pw += x;
                if (m.has("total")) { anyTot = true; Double y = num(m.opt("total")); if (y != null) tot += y; }
            }
            if (any) { add(out, "w", "W", "", pw); if (anyTot) add(out, "kwh", "kWh", "", tot / 60000); }   // watt-minutes
            else if (em != null && em.length() > 0) {
                for (int i = 0; i < em.length(); i++) {
                    JSONObject m = em.optJSONObject(i);
                    if (m == null || !m.optBoolean("is_valid", true)) continue;
                    Double x = num(m.opt("power")); if (x != null) pw += x;
                    Double y = num(m.opt("total")); if (y != null) tot += y;
                }
                add(out, "w", "W", "", pw); add(out, "kwh", "kWh", "", tot / 1000);
            }
            JSONObject et = j.optJSONObject("ext_temperature"), eh = j.optJSONObject("ext_humidity");
            for (Iterator<String> it = et == null ? Collections.<String>emptyIterator() : et.keys(); it.hasNext(); ) {
                String k = it.next(); JSONObject v = et.optJSONObject(k);
                if (v != null) add(out, "t:ext" + k, "°C", k.matches("\\d+") ? "sensor " + (Integer.parseInt(k) + 1) : k, v.opt("tC"));
            }
            for (Iterator<String> it = eh == null ? Collections.<String>emptyIterator() : eh.keys(); it.hasNext(); ) {
                String k = it.next(); JSONObject v = eh.optJSONObject(k);
                if (v != null) add(out, "h:ext" + k, "%", k.matches("\\d+") ? "sensor " + (Integer.parseInt(k) + 1) : k, v.opt("hum"));
            }
        }
        return out;
    }

    private static void addI(List<Object[]> out, JSONObject d, String m, String u, String l, Object v) {
        Double x = num(v);
        if (x == null) return;
        JSONObject a = d.optJSONObject("attributes");
        String name = a == null ? "" : a.optString("customName", "");
        if (name.isEmpty() && a != null) name = a.optString("model", "");
        if (name.isEmpty()) name = d.optString("id");
        out.add(new Object[]{"ikea:" + d.optString("id"), name.length() > 60 ? name.substring(0, 60) : name, m, u, l, x});
    }
    /** IKEA hub: lamps and plugs on/off, plug watts + kWh (electricalSensor), TIMMERFLOTTE temperature + humidity */
    private static List<Object[]> readIkea(Context c, String ip) throws Exception {
        String[] r = Ikea.request(c, ip, "GET", "/v1/devices", null);
        if (Integer.parseInt(r[0]) >= 400) throw new Exception("HTTP " + r[0]);
        JSONArray lst = new JSONArray(r[1] == null || r[1].isEmpty() ? "[]" : r[1]);
        Map<String, JSONObject> rel = new HashMap<>();
        for (int i = 0; i < lst.length(); i++) {
            JSONObject d = lst.optJSONObject(i);
            if (d != null && "outlet".equals(d.optString("deviceType")) && !d.optString("relationId").isEmpty()) rel.put(d.optString("relationId"), d);
        }
        List<Object[]> out = new ArrayList<>();
        for (int i = 0; i < lst.length(); i++) {
            JSONObject d = lst.optJSONObject(i);
            if (d == null || (d.has("isReachable") && !d.optBoolean("isReachable", true))) continue;
            JSONObject a = d.optJSONObject("attributes");
            if (a == null) a = new JSONObject();
            String dt = d.optString("deviceType");
            if (dt.equals("outlet") || dt.equals("light") || "light".equals(d.optString("type"))) {
                addI(out, d, "on", "on", "", a.opt("isOn"));
                if (dt.equals("outlet") && a.has("currentActivePower")) { addI(out, d, "w", "W", "", a.opt("currentActivePower")); addI(out, d, "kwh", "kWh", "", a.opt("totalEnergyConsumed")); }
                continue;
            }
            if (dt.equals("electricalSensor")) {   // GRILLPLATS, TOFSMYGGA: a sibling of the outlet (same relationId)
                JSONObject o = rel.get(d.optString("relationId"));
                if (o == null) o = d;
                addI(out, o, "w", "W", "", a.opt("currentActivePower")); addI(out, o, "kwh", "kWh", "", a.opt("totalEnergyConsumed"));
                continue;
            }
            Double t = num(a.opt("currentTemperature")), hu = num(a.opt("currentRH"));
            if (t != null) addI(out, d, "t", "°C", "", Math.abs(t) > 100 ? t / 100 : t);
            if (hu != null) addI(out, d, "h", "%", "", hu > 100 ? hu / 100 : hu);
        }
        return out;
    }

    private static long metaLong(SQLiteDatabase d, String k) {
        try (Cursor q = d.rawQuery("SELECT v FROM meta WHERE k=?", new String[]{k})) {
            return q.moveToFirst() ? Long.parseLong(q.getString(0)) : 0;
        } catch (Exception e) { return 0; }
    }

    /** rows: {device key, name, metric, unit, label, value}, all at minute t */
    private static void store(Context c, long t, List<Object[]> rows) {
        SQLiteDatabase d = db(c);
        synchronized (L) {
            d.beginTransaction();
            try {
                for (Object[] r : rows) {
                    String k = r[0] + "|" + r[2];
                    Long sid = IDS.get(k);
                    if (sid == null) {
                        ContentValues cv = new ContentValues();
                        cv.put("k", k); cv.put("d", (String) r[0]); cv.put("n", (String) r[1]); cv.put("m", (String) r[2]); cv.put("u", (String) r[3]); cv.put("l", (String) r[4]);
                        d.insertWithOnConflict("series", null, cv, SQLiteDatabase.CONFLICT_IGNORE);
                        try (Cursor q = d.rawQuery("SELECT id FROM series WHERE k=?", new String[]{k})) { if (q.moveToFirst()) sid = q.getLong(0); }
                        if (sid == null) continue;
                        IDS.put(k, sid);
                    }
                    d.execSQL("UPDATE series SET n=?, u=?, l=?, v=?, t=? WHERE id=?", new Object[]{r[1], r[3], r[4], r[5], t, sid});
                    d.execSQL("INSERT INTO raw(s, t, v) VALUES(?, ?, ?)", new Object[]{sid, t, r[5]});
                }
                // 10-minute min / average / max of every finished block; raw values older than 7 days go
                long lastAgg = metaLong(d, "agg");
                if (lastAgg == 0) {
                    try (Cursor q = d.rawQuery("SELECT MIN(t) FROM raw", null)) { if (q.moveToFirst() && !q.isNull(0)) lastAgg = q.getLong(0) / 600 * 600; }
                }
                long end = t / 600 * 600;
                if (lastAgg > 0 && end > lastAgg) {
                    d.execSQL("INSERT OR REPLACE INTO agg(s, t, mn, av, mx) SELECT s, (t / 600) * 600, MIN(v), AVG(v), MAX(v) FROM raw WHERE t >= " + lastAgg + " AND t < " + end + " GROUP BY s, t / 600");
                    d.execSQL("INSERT OR REPLACE INTO meta(k, v) VALUES('agg', '" + end + "')");
                }
                if (System.currentTimeMillis() - pruned > 3600_000L) {
                    pruned = System.currentTimeMillis();
                    d.execSQL("DELETE FROM raw WHERE t < " + (t - (RAW_DAYS + 1) * 86400L));
                }
                d.setTransactionSuccessful();
            } finally { d.endTransaction(); }
        }
    }

    // ---------- /api/hist… (the same answers as the PC version) ----------
    static Map<String, String> parse(String query) {
        Map<String, String> m = new HashMap<>();
        if (query == null) return m;
        for (String kv : query.split("&")) {
            if (kv.isEmpty()) continue;
            int i = kv.indexOf('=');
            try {
                String k = URLDecoder.decode(i < 0 ? kv : kv.substring(0, i), "UTF-8"), v = i < 0 ? "" : URLDecoder.decode(kv.substring(i + 1), "UTF-8");
                if (!m.containsKey(k)) m.put(k, v);
            } catch (Exception ignored) { }
        }
        return m;
    }
    private static long num(String s, long dflt) {
        try { return s == null || s.isEmpty() ? dflt : (long) Double.parseDouble(s); } catch (Exception e) { return dflt; }
    }
    private static double r3(double v) { return Math.round(v * 1000) / 1000.0; }
    private static String join(Set<Long> ids) {
        StringBuilder b = new StringBuilder();
        for (Long x : ids) { if (b.length() > 0) b.append(','); b.append(x.longValue()); }
        return b.toString();
    }
    private static JSONArray arr(Map<String, JSONArray> m, String k) { JSONArray a = m.get(k); if (a == null) { a = new JSONArray(); m.put(k, a); } return a; }
    /** Local midnights: [today 00:00, yesterday 00:00, …] (n days), unix seconds */
    private static long[] days(int n) {
        long[] r = new long[n];
        Calendar cal = Calendar.getInstance();
        cal.set(Calendar.HOUR_OF_DAY, 0); cal.set(Calendar.MINUTE, 0); cal.set(Calendar.SECOND, 0); cal.set(Calendar.MILLISECOND, 0);
        for (int i = 0; i < n; i++) { r[i] = cal.getTimeInMillis() / 1000; cal.add(Calendar.DAY_OF_MONTH, -1); }
        return r;
    }
    private static String serverName() {
        String mk = android.os.Build.MANUFACTURER == null ? "" : android.os.Build.MANUFACTURER, md = android.os.Build.MODEL == null ? "" : android.os.Build.MODEL;
        if (!mk.isEmpty() && !md.toLowerCase(Locale.ROOT).startsWith(mk.toLowerCase(Locale.ROOT))) md = Character.toUpperCase(mk.charAt(0)) + mk.substring(1) + " " + md;
        return md.trim().isEmpty() ? "phone house server" : md.trim();
    }

    /** pathQ = "/api/hist…?query". JSON text, or CSV for /api/hist.csv */
    static String api(Context c, String pathQ) throws Exception {
        if (pathQ == null || !pathQ.startsWith("/api/hist")) throw new Exception("bad path");
        String path = pathQ, query = "";
        int qi = pathQ.indexOf('?');
        if (qi >= 0) { path = pathQ.substring(0, qi); query = pathQ.substring(qi + 1); }
        Map<String, String> q = parse(query);
        SQLiteDatabase d = db(c);
        long now = System.currentTimeMillis() / 1000;
        if (path.equals("/api/hist/set")) {
            String o = q.get("on");
            if ("0".equals(o) || "1".equals(o)) prefs(c).edit().putBoolean("on", "1".equals(o)).apply();
            String v = q.get("iv");
            if (v != null) for (int x : IVS) if (String.valueOf(x).equals(v)) prefs(c).edit().putInt("iv", x).apply();
            if ("1".equals(q.get("clear"))) synchronized (L) {
                d.execSQL("DELETE FROM raw"); d.execSQL("DELETE FROM agg"); d.execSQL("DELETE FROM series"); d.execSQL("DELETE FROM meta"); IDS.clear();
            }
            path = "/api/hist/info";
        }
        if (path.equals("/api/hist/info")) {
            long rows = 0, since = 0, ns = 0;
            synchronized (L) {
                try (Cursor x = d.rawQuery("SELECT COUNT(*), MIN(t) FROM raw", null)) { if (x.moveToFirst()) { rows += x.getLong(0); if (!x.isNull(1)) since = x.getLong(1); } }
                try (Cursor x = d.rawQuery("SELECT COUNT(*), MIN(t) FROM agg", null)) { if (x.moveToFirst()) { rows += x.getLong(0); if (!x.isNull(1)) since = since == 0 ? x.getLong(1) : Math.min(since, x.getLong(1)); } }
                try (Cursor x = d.rawQuery("SELECT COUNT(*) FROM series", null)) { if (x.moveToFirst()) ns = x.getLong(0); }
            }
            File f = c.getDatabasePath("history.db");
            long size = f.length();
            File wal = new File(f.getPath() + "-wal");
            if (wal.exists()) size += wal.length();
            JSONObject cf = cfg(c), o = new JSONObject();
            JSONArray dv = cf.optJSONArray("devs");
            o.put("on", on(c)); o.put("running", run && HouseServer.running()); o.put("server", serverName());
            o.put("since", since); o.put("last", last); o.put("took", took); o.put("rows", rows); o.put("bytes", size); o.put("series", ns);
            o.put("interval", 60 * iv(c)); o.put("ivs", new JSONArray(IVS)); o.put("devs", dv == null ? 0 : dv.length()); o.put("ikea", !cf.optString("ikea", "").isEmpty()); o.put("err", err);
            return o.toString();
        }
        if (path.equals("/api/hist/series")) {
            JSONArray a = new JSONArray();
            synchronized (L) {
                try (Cursor x = d.rawQuery("SELECT k, d, n, m, u, l, v, t FROM series ORDER BY n, m", null)) {
                    while (x.moveToNext()) {
                        JSONObject o = new JSONObject();
                        o.put("k", x.getString(0)); o.put("d", x.getString(1)); o.put("n", x.getString(2)); o.put("m", x.getString(3));
                        o.put("u", x.getString(4)); o.put("l", x.getString(5)); o.put("v", x.isNull(6) ? JSONObject.NULL : x.getDouble(6)); o.put("t", x.getLong(7));
                        a.put(o);
                    }
                }
            }
            return a.toString();
        }
        long to = num(q.get("to"), now), fr = num(q.get("from"), to - 86400);
        if (fr >= to) fr = to - 3600;
        Map<Long, String> sids = new HashMap<>();
        synchronized (L) { for (Map.Entry<String, Long> e : IDS.entrySet()) sids.put(e.getValue(), e.getKey()); }
        String want = q.get("k");
        if (want != null && !want.isEmpty()) {
            Set<String> w = new HashSet<>(Arrays.asList(want.split(",")));
            sids.entrySet().removeIf(e -> !w.contains(e.getValue()));
        }
        if (path.equals("/api/hist/kwh")) {
            int n = (int) Math.max(1, Math.min(400, num(q.get("days"), 30)));
            long[] starts = days(n);
            long lo = starts[n - 1];
            Map<Long, String> kid = new HashMap<>();
            for (Map.Entry<Long, String> e : sids.entrySet()) if (e.getValue().endsWith("|kwh")) kid.put(e.getKey(), e.getValue());
            Map<String, double[]> mm = new HashMap<>();   // "series:day" -> {min, max}
            Map<String, String> names = new HashMap<>();
            if (!kid.isEmpty()) {
                String in = join(kid.keySet());
                synchronized (L) {
                    long aggd = metaLong(d, "agg");
                    try (Cursor x = d.rawQuery("SELECT s, t, mn, mx FROM agg WHERE t >= " + lo + " AND t < " + (aggd > 0 ? aggd : lo) + " AND s IN (" + in + ")", null)) {
                        while (x.moveToNext()) put(mm, starts, x.getLong(0), x.getLong(1), x.getDouble(2), x.getDouble(3));
                    }
                    try (Cursor x = d.rawQuery("SELECT s, t, v FROM raw WHERE t >= " + Math.max(lo, aggd) + " AND s IN (" + in + ")", null)) {
                        while (x.moveToNext()) put(mm, starts, x.getLong(0), x.getLong(1), x.getDouble(2), x.getDouble(2));
                    }
                    try (Cursor x = d.rawQuery("SELECT k, n FROM series", null)) { while (x.moveToNext()) names.put(x.getString(0), x.getString(1)); }
                }
            }
            JSONObject out = new JSONObject();
            for (Map.Entry<Long, String> e : kid.entrySet()) {
                JSONArray ds = new JSONArray();
                boolean any = false;
                for (int i = 0; i < n; i++) {
                    double[] v = mm.get(e.getKey() + ":" + i);
                    boolean ok = v != null && v[1] >= v[0];
                    any |= ok;
                    ds.put(new JSONArray().put(starts[i]).put(ok ? r3(v[1] - v[0]) : JSONObject.NULL));
                }
                if (!any) continue;
                String k = e.getValue();
                out.put(k.substring(0, k.lastIndexOf('|')), new JSONObject().put("n", names.containsKey(k) ? names.get(k) : k).put("d", ds));
            }
            return new JSONObject().put("days", n).put("d", out).toString();
        }
        Map<String, JSONArray> out = new HashMap<>();
        long step = 60L * iv(c);
        if (!sids.isEmpty()) {
            String in = join(sids.keySet());
            synchronized (L) {
                long aggd = metaLong(d, "agg");
                if (to - fr <= 36 * 3600 && fr >= now - RAW_DAYS * 86400L) {
                    try (Cursor x = d.rawQuery("SELECT s, t, v FROM raw WHERE t >= " + fr + " AND t <= " + to + " AND s IN (" + in + ") ORDER BY t", null)) {
                        while (x.moveToNext()) arr(out, sids.get(x.getLong(0))).put(new JSONArray().put(x.getLong(1)).put(r3(x.getDouble(2))));
                    }
                } else {
                    step = Math.max(60L * iv(c), 600 * Math.max(1, (long) Math.ceil((to - fr) / 600.0 / 1500)));   // at most ~1500 points per line
                    Map<Long, TreeMap<Long, double[]>> got = new HashMap<>();   // series -> block -> {average, min, max}
                    try (Cursor x = d.rawQuery("SELECT s, (t / " + step + ") * " + step + " AS tb, MIN(mn), AVG(av), MAX(mx) FROM agg WHERE t >= " + fr + " AND t < " + to
                            + " AND t < " + (aggd > 0 ? aggd : to) + " AND s IN (" + in + ") GROUP BY s, tb", null)) {
                        while (x.moveToNext()) {
                            TreeMap<Long, double[]> g = got.get(x.getLong(0)); if (g == null) { g = new TreeMap<>(); got.put(x.getLong(0), g); }
                            g.put(x.getLong(1), new double[]{x.getDouble(3), x.getDouble(2), x.getDouble(4)});
                        }
                    }
                    try (Cursor x = d.rawQuery("SELECT s, (t / " + step + ") * " + step + " AS tb, MIN(v), AVG(v), MAX(v) FROM raw WHERE t >= " + Math.max(fr, aggd) + " AND t <= " + to
                            + " AND s IN (" + in + ") GROUP BY s, tb", null)) {
                        while (x.moveToNext()) {
                            TreeMap<Long, double[]> g = got.get(x.getLong(0)); if (g == null) { g = new TreeMap<>(); got.put(x.getLong(0), g); }
                            double[] old = g.get(x.getLong(1)), nw = {x.getDouble(3), x.getDouble(2), x.getDouble(4)};
                            g.put(x.getLong(1), old == null ? nw : new double[]{(old[0] + nw[0]) / 2, Math.min(old[1], nw[1]), Math.max(old[2], nw[2])});
                        }
                    }
                    for (Map.Entry<Long, TreeMap<Long, double[]>> e : got.entrySet())
                        for (Map.Entry<Long, double[]> b : e.getValue().entrySet())
                            arr(out, sids.get(e.getKey())).put(new JSONArray().put(b.getKey()).put(r3(b.getValue()[0])).put(r3(b.getValue()[1])).put(r3(b.getValue()[2])));
                }
            }
        }
        if (path.equals("/api/hist.csv")) {
            Map<String, String[]> meta = new HashMap<>();
            synchronized (L) {
                try (Cursor x = d.rawQuery("SELECT k, n, m, u, l FROM series", null)) {
                    while (x.moveToNext()) meta.put(x.getString(0), new String[]{x.getString(1), x.getString(2), x.getString(3), x.getString(4)});
                }
            }
            Map<String, String> what = new HashMap<>();
            what.put("w", "power"); what.put("kwh", "energy total"); what.put("t", "temperature"); what.put("h", "humidity");
            what.put("on", "on"); what.put("set", "setpoint"); what.put("heat", "heating");
            List<Object[]> rows = new ArrayList<>();
            for (Map.Entry<String, JSONArray> e : out.entrySet())
                for (int i = 0; i < e.getValue().length(); i++) { JSONArray p = e.getValue().optJSONArray(i); rows.add(new Object[]{p.optLong(0), e.getKey(), p.optDouble(1)}); }
            Collections.sort(rows, (a, b) -> { int x = Long.compare((Long) a[0], (Long) b[0]); return x != 0 ? x : ((String) a[1]).compareTo((String) b[1]); });
            SimpleDateFormat fm = new SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.ROOT);
            StringBuilder sb = new StringBuilder("time,device,value name,value,unit\n");
            for (Object[] r : rows) {
                String[] m = meta.get((String) r[1]);
                if (m == null) m = new String[]{(String) r[1], "", "", ""};
                String base = m[1] == null ? "" : m[1].split(":")[0], l = m[3] == null ? "" : m[3];
                String w = (what.containsKey(base) ? what.get(base) : base) + (!l.isEmpty() && !l.equals("setpoint") && !l.equals("heating") ? " " + l : "");
                sb.append(fm.format(new Date((Long) r[0] * 1000))).append(',').append(cell(m[0])).append(',').append(cell(w)).append(',')
                        .append(r[2]).append(',').append(cell(m[2])).append('\n');
            }
            return sb.toString();
        }
        if (path.equals("/api/hist")) {
            JSONObject dd = new JSONObject();
            for (Map.Entry<String, JSONArray> e : out.entrySet()) dd.put(e.getKey(), e.getValue());
            return new JSONObject().put("step", step).put("from", fr).put("to", to).put("d", dd).toString();
        }
        throw new Exception("unknown");
    }
    private static void put(Map<String, double[]> mm, long[] starts, long s, long t, double mn, double mx) {
        int di = -1;
        for (int i = 0; i < starts.length; i++) if (t >= starts[i]) { di = i; break; }
        if (di < 0) return;
        String key = s + ":" + di;
        double[] v = mm.get(key);
        if (v == null) mm.put(key, new double[]{mn, mx});
        else { v[0] = Math.min(v[0], mn); v[1] = Math.max(v[1], mx); }
    }
    private static String cell(String x) {
        if (x == null) return "";
        return x.contains(",") || x.contains("\"") || x.contains("\n") ? "\"" + x.replace("\"", "\"\"") + "\"" : x;
    }
}
