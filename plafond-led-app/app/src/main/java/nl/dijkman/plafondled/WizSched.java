package nl.dijkman.plafondled;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Calendar;
import java.util.HashSet;
import java.util.Iterator;
import java.util.Set;
import java.util.TimeZone;

/**
 * 28.88 WiZ schedules and auto-off, run by the house server on this phone (HouseService), like PC 1.30 wiz_loop.
 * WiZ lamps keep the WiZ app's schedules from the WiZ cloud (encrypted, format unknown), so we can't put ours in the lamp:
 * this thread switches them at the set times, while the house server runs.
 * Config from the app (Tasmota.wizCfg / POST /api/wizcfg): {"loc":[lat,lon]|null,"lamps":[{"m","ip","on","t":[{"n","E","M","T","D","A","B"}]}]}
 *   M 0 = clock time T "HH:MM", 1 = sunrise, 2 = sunset with offset T "+HH:MM" / "-HH:MM"; D = 7 × 0/1, Sunday first; A 0 off, 1 on, 2 toggle; B = brightness at on (0 = keep).
 * Auto-off (Tasmota.wizAuto / POST /api/wizauto): mac → [ip, end ms]; at the end the lamp goes off.
 */
final class WizSched {
    private static volatile Thread th = null;
    private static final Set<String> fired = new HashSet<>();
    private static final Object L = new Object();

    private static SharedPreferences prefs(Context c) { return c.getApplicationContext().getSharedPreferences("wiz", Context.MODE_PRIVATE); }

    static void setCfg(Context c, String json) {
        try { new JSONObject(json); } catch (Exception e) { return; }
        if (json.length() > 100_000) return;
        prefs(c).edit().putString("sched", json).apply();
    }

    /** end = ms since 1970, 0 = cancel */
    static void setAuto(Context c, String mac, String ip, long end) {
        if (mac == null || !mac.matches("[0-9a-f]{12}")) return;
        synchronized (L) {
            JSONObject a = auto(c);
            try { if (end > 0 && Ikea.isPrivate(ip)) a.put(mac, new JSONArray().put(ip).put(end)); else a.remove(mac); } catch (Exception ignored) { }
            prefs(c).edit().putString("auto", a.toString()).apply();
        }
    }

    private static JSONObject auto(Context c) {
        try { return new JSONObject(prefs(c).getString("auto", "{}")); } catch (Exception e) { return new JSONObject(); }
    }

    static synchronized void start(final Context c) {
        if (th != null) return;
        final Context app = c.getApplicationContext();
        Thread t = new Thread(() -> {
            while (th == Thread.currentThread()) {
                try { cycle(app); } catch (Throwable ignored) { }
                try { Thread.sleep(15050 - System.currentTimeMillis() % 15000); } catch (InterruptedException e) { break; }
            }
        }, "wiz-sched");
        t.setDaemon(true);
        th = t;
        t.start();
    }

    static synchronized void stop() { Thread t = th; th = null; if (t != null) t.interrupt(); }

    private static void cycle(Context c) throws Exception {
        Wiz.load(c);
        long now = System.currentTimeMillis();
        // auto-off
        JSONObject a;
        synchronized (L) { a = auto(c); }
        for (Iterator<String> it = a.keys(); it.hasNext(); ) {
            String m = it.next(); JSONArray v = a.optJSONArray(m); if (v == null) continue;
            if (now >= v.optLong(1)) {
                send(c, m, v.optString(0), "{\"method\":\"setPilot\",\"params\":{\"state\":false}}");
                setAuto(c, m, "", 0);
            }
        }
        try { local(c, "lsc"); } catch (Throwable ignored) { }
        try { local(c, "ewe"); } catch (Throwable ignored) { }
        // schedules
        JSONObject cfg;
        try { cfg = new JSONObject(prefs(c).getString("sched", "{}")); } catch (Exception e) { return; }
        JSONArray lamps = cfg.optJSONArray("lamps"); if (lamps == null) return;
        Calendar k = Calendar.getInstance();
        int nowMin = k.get(Calendar.HOUR_OF_DAY) * 60 + k.get(Calendar.MINUTE), dow = k.get(Calendar.DAY_OF_WEEK) - 1;   // 0 = Sunday
        String day = k.get(Calendar.YEAR) + "-" + (k.get(Calendar.MONTH) + 1) + "-" + k.get(Calendar.DAY_OF_MONTH);
        int[] sun = null;
        JSONArray loc = cfg.optJSONArray("loc");
        if (loc != null && loc.length() == 2) sun = sun(k, loc.optDouble(0), loc.optDouble(1));
        clean(day);
        for (int i = 0; i < lamps.length(); i++) {
            JSONObject l = lamps.optJSONObject(i); if (l == null || !l.optBoolean("on", true)) continue;
            JSONArray ts = l.optJSONArray("t"); if (ts == null) continue;
            for (int j = 0; j < ts.length(); j++) {
                JSONObject t = ts.optJSONObject(j); if (t == null || t.optInt("E") != 1) continue;
                String d = t.optString("D", ""); if (d.length() < 7 || d.charAt(dow) != '1') continue;
                int at = minute(t, sun); if (at < 0) continue;
                if (nowMin < at || nowMin >= at + 3) continue;   // in its minute (or up to 2 min late, after a sleep)
                String key = l.optString("m") + "|" + t.optInt("n") + "|" + day;
                synchronized (fired) { if (!fired.add(key)) continue; }
                int act = t.optInt("A", 1), b = t.optInt("B", 0);
                String ip = l.optString("ip"), m = l.optString("m");
                if (act == 2) {
                    boolean on = false;
                    try { on = new JSONObject(Wiz.request(ip, "{\"method\":\"getPilot\",\"params\":{}}")).optJSONObject("result").optBoolean("state"); } catch (Exception ignored) { }
                    act = on ? 0 : 1; b = 0;
                }
                String p = act == 0 ? "{\"state\":false}" : b > 0 ? "{\"state\":true,\"dimming\":" + Math.max(10, Math.min(100, b)) + "}" : "{\"state\":true}";
                send(c, m, ip, "{\"method\":\"setPilot\",\"params\":" + p + "}");
            }
        }
    }

    private static void clean(String day) { synchronized (fired) { for (Iterator<String> i = fired.iterator(); i.hasNext(); ) if (!i.next().endsWith("|" + day)) i.remove(); } }

    /** 29.31 LSC / Tuya plugs and lamps: only the times that the device itself can't keep (or the user wants them here).
     *  {"loc":[lat,lon]|null,"devs":[{"m","ip","v","t":[{"n","M","T","D","A","S":{…},"X":"20"}]}]}: S = the values to set, X = the value to look at for a toggle */
    static void setLsc(Context c, String json) { set(c, "lsc", json); }
    /** 29.42 Sonoffs with eWeLink firmware: the same, each time {"n","M","T","D","A"}, the device {"m","ip","port","enc","o":[outlets] | none} */
    static void setEwe(Context c, String json) { set(c, "ewe", json); }
    private static void set(Context c, String what, String json) {
        try { new JSONObject(json); } catch (Exception e) { return; }
        if (json.length() <= 100_000) prefs(c).edit().putString(what, json).apply();
    }
    private static void local(final Context c, final String what) throws Exception {
        JSONObject cfg = new JSONObject(prefs(c).getString(what, "{}"));
        JSONArray devs = cfg.optJSONArray("devs"); if (devs == null) return;
        Calendar k = Calendar.getInstance();
        int nowMin = k.get(Calendar.HOUR_OF_DAY) * 60 + k.get(Calendar.MINUTE), dow = k.get(Calendar.DAY_OF_WEEK) - 1;
        final String day = k.get(Calendar.YEAR) + "-" + (k.get(Calendar.MONTH) + 1) + "-" + k.get(Calendar.DAY_OF_MONTH);
        JSONArray loc = cfg.optJSONArray("loc");
        int[] sun = loc != null && loc.length() == 2 ? sun(k, loc.optDouble(0), loc.optDouble(1)) : null;
        clean(day);
        for (int i = 0; i < devs.length(); i++) {
            final JSONObject d = devs.optJSONObject(i); JSONArray ts = d == null ? null : d.optJSONArray("t"); if (ts == null) continue;
            for (int j = 0; j < ts.length(); j++) {
                final JSONObject t = ts.optJSONObject(j); if (t == null) continue;
                String w = t.optString("D", ""); if (w.length() < 7 || w.charAt(dow) != '1') continue;
                int at = minute(t, sun); if (at < 0 || nowMin < at || nowMin >= at + 3) continue;
                final String key = what + "|" + d.optString("m") + "|" + t.optInt("n") + "|" + day;
                synchronized (fired) { if (!fired.add(key)) continue; }
                Thread s = new Thread(() -> { if (!(what.equals("ewe") ? eweSend(c, d, t) : lscSend(c, d, t))) synchronized (fired) { fired.remove(key); } }, what + "-send");   // no answer: again in the next round, up to 2 minutes
                s.setDaemon(true); s.start();
            }
        }
    }
    private static boolean lscSend(Context c, JSONObject d, JSONObject t) {
        String m = d.optString("m"), ip = d.optString("ip"), v = d.optString("v");
        for (int n = 0; n < 2; n++) try {
            String key = TuyaLan.key(c, m);
            JSONObject set = t.optJSONObject("S"); if (set == null) return true;
            if (t.optInt("A") == 2) {
                String x = t.optString("X"); boolean on = TuyaLan.talk(ip, m, key, v, null, null, x).getJSONObject("dps").optBoolean(x);
                JSONObject q = new JSONObject(); for (Iterator<String> i = set.keys(); i.hasNext(); ) q.put(i.next(), !on); set = q;
            }
            TuyaLan.talk(ip, m, key, v, set, null, null);
            return true;
        } catch (Exception e) {
            if (n == 0) try { JSONObject f = TuyaLan.locate(m, TuyaLan.key(c, m), ""); ip = f.getString("ip"); if (!f.optString("v").isEmpty()) v = f.optString("v"); } catch (Exception x) { }   // a new address?
        }
        return false;
    }

    private static boolean eweSend(Context c, JSONObject d, JSONObject t) {
        String m = d.optString("m"), ip = d.optString("ip"); int port = d.optInt("port", 8081);
        for (int n = 0; n < 2; n++) try {
            Ewe.power(c, m, ip, port, d.optBoolean("enc", true), d.optJSONArray("o"), t.optInt("A") == 2 ? null : t.optInt("A") == 1);
            return true;
        } catch (Exception e) {
            if (n == 0) try {   // a new address? It tells it itself
                JSONObject f = Ewe.read(c, new JSONArray().put(new JSONObject().put("id", m).put("ip", ip))).getJSONArray("devs").getJSONObject(0);
                ip = f.getString("ip"); port = f.optInt("port", port);
            } catch (Exception x) { }
        }
        return false;
    }

    /** minute of the day for this slot, -1 = no sun time (no location / polar day) */
    private static int minute(JSONObject t, int[] sun) {
        String s = t.optString("T", "00:00"); int sg = s.startsWith("-") ? -1 : 1; s = s.replaceFirst("^[+-]", "");
        String[] hm = s.split(":"); if (hm.length != 2) return -1;
        int off; try { off = Integer.parseInt(hm[0]) * 60 + Integer.parseInt(hm[1]); } catch (Exception e) { return -1; }
        int mode = t.optInt("M");
        if (mode == 0) return off;
        if (sun == null) return -1;
        int v = (mode == 1 ? sun[0] : sun[1]) + sg * off;
        return v < 0 || v >= 1440 ? -1 : v;
    }

    /** send; when the lamp does not answer, look for it again (the router may have given it a new address) */
    private static void send(Context c, String mac, String ip, String json) {
        try { Wiz.request(ip, json); return; } catch (Exception ignored) { }
        try {
            JSONArray f = Wiz.find(2500);
            for (int i = 0; i < f.length(); i++) {
                JSONObject o = f.optJSONObject(i);
                if (o != null && mac.equalsIgnoreCase(o.optString("mac").replaceAll("[^0-9a-fA-F]", ""))) { Wiz.request(o.optString("ip"), json); return; }
            }
        } catch (Exception ignored) { }
    }

    /** sunrise and sunset in minutes of the local day (same formula as sunRiseSet in the app) */
    static int[] sun(Calendar day, double lat, double lon) {
        double r = Math.PI / 180;
        Calendar u = Calendar.getInstance(TimeZone.getTimeZone("UTC"));
        u.clear(); u.set(day.get(Calendar.YEAR), day.get(Calendar.MONTH), day.get(Calendar.DAY_OF_MONTH), 12, 0, 0);
        double J = u.getTimeInMillis() / 86400000.0 + 2440587.5; long n = Math.round(J - 2451545 + 0.0008);
        double Js = n - lon / 360, M = (357.5291 + 0.98560028 * Js) % 360;
        double C = 1.9148 * Math.sin(M * r) + 0.02 * Math.sin(2 * M * r) + 0.0003 * Math.sin(3 * M * r);
        double lam = (M + C + 180 + 102.9372) % 360;
        double Jt = 2451545 + Js + 0.0053 * Math.sin(M * r) - 0.0069 * Math.sin(2 * lam * r);
        double dec = Math.asin(Math.sin(lam * r) * Math.sin(23.4397 * r));
        double cw = (Math.sin(-0.833 * r) - Math.sin(lat * r) * Math.sin(dec)) / (Math.cos(lat * r) * Math.cos(dec));
        if (cw < -1 || cw > 1) return null;
        double w = Math.acos(cw) / r / 360;
        return new int[]{localMin((long) ((Jt - w - 2440587.5) * 86400000)), localMin((long) ((Jt + w - 2440587.5) * 86400000))};
    }

    private static int localMin(long ms) {
        Calendar k = Calendar.getInstance(); k.setTimeInMillis(ms);
        return k.get(Calendar.HOUR_OF_DAY) * 60 + k.get(Calendar.MINUTE);
    }

    private WizSched() { }
}
