package nl.dijkman.plafondled;

import android.content.Context;
import android.content.SharedPreferences;
import android.net.wifi.WifiInfo;
import android.net.wifi.WifiManager;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.URL;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/**
 * Home Wi-Fi check (safety, from Wolf's "mobile device" point).
 * Saved switches (app, widgets, house server) only get requests on the home Wi-Fi or with Tailscale on,
 * so no passwords leave the phone on a hotel or café Wi-Fi with the same kind of addresses.
 *
 * Home = a saved Wi-Fi (name + router BSSID), or a Wi-Fi where one of your own switches proves itself:
 * it answers with its saved MAC address, asked without a password (Shelly /shelly, Tasmota Status 5).
 * Until a home is known (just installed, or updated from an older version) nothing is blocked.
 * Internet addresses are never blocked; only private addresses (10.x, 172.16–31.x, 192.168.x, 169.254.x).
 */
final class Home {
    private Home() { }

    /** Thrown instead of a request: not on the home Wi-Fi. */
    static final class Away extends java.io.IOException {
        Away() { super("AWAY not on your home Wi-Fi: switches paused"); }
    }

    private static volatile Context app;

    static void init(Context c) { if (app == null && c != null) app = c.getApplicationContext(); }

    private static SharedPreferences prefs() { return app.getSharedPreferences("home", Context.MODE_PRIVATE); }

    static boolean on() { return app == null || prefs().getBoolean("on", true); }
    static boolean armed() { return app != null && prefs().getBoolean("armed", false); }

    // ---- network state, forgotten when the network changes ----
    private static String netKey = "";
    private static int verdict = 0;            // 1 = home (proved or saved), -1 = not home, 0 = not known yet
    private static long triedAt = 0;
    private static boolean proving = false;
    private static final Set<String> verified = new HashSet<>();
    private static final Map<String, Long> failed = new HashMap<>();

    /** {ssid or null, bssid or null, wifi ip or null} */
    static String[] wifi() {
        String ssid = null, bssid = null, ip = null;
        try {
            WifiManager wm = (WifiManager) app.getSystemService(Context.WIFI_SERVICE);
            if (wm != null && wm.isWifiEnabled()) {
                WifiInfo wi = wm.getConnectionInfo();
                int a = wi == null ? 0 : wi.getIpAddress();
                if (a != 0) {
                    ip = (a & 255) + "." + ((a >> 8) & 255) + "." + ((a >> 16) & 255) + "." + ((a >> 24) & 255);
                    String s = wi.getSSID();
                    if (s != null && !s.contains("unknown ssid") && !s.equals("0x") && !s.isEmpty()) ssid = s.replace("\"", "");
                    String b = wi.getBSSID();
                    if (b != null && !b.equals("02:00:00:00:00:00") && !b.equals("00:00:00:00:00:00")) bssid = b.toLowerCase(java.util.Locale.ROOT);
                }
            }
        } catch (Exception ignored) { }
        return new String[]{ssid, bssid, ip};
    }

    /** Tailscale on: a VPN interface with a 100.64.0.0/10 address */
    static boolean tsOn() {
        try {
            java.util.Enumeration<java.net.NetworkInterface> en = java.net.NetworkInterface.getNetworkInterfaces();
            while (en != null && en.hasMoreElements()) {
                java.net.NetworkInterface ni = en.nextElement();
                String n = ni.getName();
                if (n == null || !(n.startsWith("tun") || n.startsWith("tailscale")) || !ni.isUp()) continue;
                java.util.Enumeration<InetAddress> ad = ni.getInetAddresses();
                while (ad.hasMoreElements()) {
                    byte[] b = ad.nextElement().getAddress();
                    if (b.length == 4 && (b[0] & 0xff) == 100 && (b[1] & 0xc0) == 64) return true;
                }
            }
        } catch (Exception ignored) { }
        return false;
    }

    private static boolean isPrivate(byte[] b) {
        if (b == null || b.length != 4) return false;
        int x = b[0] & 0xff, y = b[1] & 0xff;
        return x == 10 || (x == 172 && y >= 16 && y <= 31) || (x == 192 && y == 168) || (x == 169 && y == 254);
    }

    private static byte[] addr(String host) {
        try {
            if (host == null || host.isEmpty()) return null;
            if (host.matches("\\d{1,3}(\\.\\d{1,3}){3}")) {
                String[] p = host.split("\\.");
                return new byte[]{(byte) Integer.parseInt(p[0]), (byte) Integer.parseInt(p[1]), (byte) Integer.parseInt(p[2]), (byte) Integer.parseInt(p[3])};
            }
            return InetAddress.getByName(host).getAddress();   // e.g. shelly-kitchen.local
        } catch (Exception e) { return null; }
    }

    private static String prefix(String ip) { int i = ip == null ? -1 : ip.lastIndexOf('.'); return i < 0 ? "" : ip.substring(0, i + 1); }

    private static synchronized void follow(String[] w, boolean ts) {
        String k = w[0] + "|" + w[1] + "|" + w[2] + "|" + ts;
        if (k.equals(netKey)) return;
        netKey = k; verdict = 0; triedAt = 0; verified.clear(); failed.clear();
    }

    private static JSONArray homes() { try { return new JSONArray(prefs().getString("homes", "[]")); } catch (Exception e) { return new JSONArray(); } }

    private static boolean isHomeWifi(String[] w) {
        if (w[0] == null) return false;
        JSONArray h = homes();
        for (int i = 0; i < h.length(); i++) {
            JSONObject o = h.optJSONObject(i);
            if (o == null || !w[0].equals(o.optString("s"))) continue;
            String b = o.optString("b", "");
            if (b.isEmpty() || w[1] == null || b.equals(w[1])) return true;
        }
        return false;
    }

    /** Remember the current Wi-Fi as home (name + BSSID). false when Android doesn't tell the name. */
    private static synchronized boolean addCurrent(String[] w) {
        prefs().edit().putBoolean("armed", true).apply();
        verdict = 1;
        if (w[0] == null) return false;
        if (isHomeWifi(w)) return true;
        JSONArray h = homes();
        try { h.put(new JSONObject().put("s", w[0]).put("b", w[1] == null ? "" : w[1])); } catch (Exception ignored) { }
        while (h.length() > 12) h.remove(0);
        prefs().edit().putString("homes", h.toString()).apply();
        return true;
    }

    /**
     * May the app send a request to this host now? Blocks only private addresses when away.
     * Can take a second or two once per network (asking a switch its MAC address).
     */
    static boolean allow(String host) {
        if (app == null || !on()) return true;
        byte[] b = addr(host);
        if (!isPrivate(b)) return true;   // internet, Tailscale 100.x, or unknown name
        String[] w = wifi();
        boolean ts = tsOn();
        follow(w, ts);
        if (!armed()) {                    // no home known yet: as before, and learn home in the background
            if (!ts && w[2] != null) proveLater();
            return true;
        }
        if (isHomeWifi(w)) return true;
        if (ts) {   // away with Tailscale: fine, unless this Wi-Fi uses the same addresses (then ask the MAC first)
            if (w[2] == null || !prefix(w[2]).equals(prefix(host))) return true;
            return verifyHost(host);
        }
        if (w[2] == null) return false;    // mobile data without Tailscale
        synchronized (Home.class) { if (verdict == 1 || verified.contains(host)) return true; }
        return prove(w);
    }

    /** Same, as an exception for Auth.request */
    static void check(String host) throws Away { if (!allow(host)) throw new Away(); }

    /** Saved switches: {host: {m: mac, k: kind}} (from the app page) */
    static void sync(Context c, String json) {
        init(c);
        try { new JSONObject(json); prefs().edit().putString("devs", json).apply(); } catch (Exception ignored) { }
    }

    private static JSONObject devs() { try { return new JSONObject(prefs().getString("devs", "{}")); } catch (Exception e) { return new JSONObject(); } }

    /** Ask one switch its MAC without a password; true when it is the saved switch. */
    private static boolean verifyHost(String host) {
        synchronized (Home.class) {
            if (verified.contains(host)) return true;
            Long f = failed.get(host);
            if (f != null && System.currentTimeMillis() - f < 30000) return false;
        }
        JSONObject d = devs().optJSONObject(host);
        String want = d == null ? "" : norm(d.optString("m"));
        boolean ok = false;
        if (want.length() == 12) {
            String k = d.optString("k");
            if (!"tasmota".equals(k)) ok = want.equals(macShelly(host));
            if (!ok && !"shelly".equals(k)) ok = want.equals(macTasmota(host));
        }
        synchronized (Home.class) { if (ok) verified.add(host); else failed.put(host, System.currentTimeMillis()); }
        return ok;
    }

    /** Is this Wi-Fi home? Up to 4 saved switches are asked their MAC; one right answer is enough. */
    private static final Object PROOF = new Object();
    private static boolean prove(String[] w) {
        synchronized (PROOF) {
            synchronized (Home.class) {
                if (verdict == 1) return true;
                if (verdict == -1 && System.currentTimeMillis() - triedAt < 30000) return false;
            }
            JSONObject d = devs();
            java.util.List<String> same = new java.util.ArrayList<>(), other = new java.util.ArrayList<>();
            java.util.Iterator<String> it = d.keys();
            while (it.hasNext()) {
                String h = it.next(); JSONObject o = d.optJSONObject(h);
                if (o == null || norm(o.optString("m")).length() != 12) continue;
                boolean sh = "shelly".equals(o.optString("k"));   // Shellys answer /shelly without a password: ask them first
                if (prefix(h).equals(prefix(w[2]))) { if (sh) same.add(0, h); else same.add(h); }
                else other.add(h);
            }
            same.addAll(other);
            boolean ok = false;
            for (int i = 0; i < Math.min(4, same.size()) && !ok; i++) ok = verifyHost(same.get(i));
            synchronized (Home.class) {
                verdict = ok ? 1 : -1; triedAt = System.currentTimeMillis();
            }
            if (ok) addCurrent(w);
            return ok;
        }
    }

    private static void proveLater() {
        synchronized (Home.class) { if (proving || verdict != 0) return; proving = true; }
        new Thread(() -> {
            try {
                String[] w = wifi();
                if (w[2] != null && !tsOn()) prove(w);
            } finally { synchronized (Home.class) { proving = false; } }
        }).start();
    }

    private static String norm(String m) { return m == null ? "" : m.replaceAll("[^0-9A-Fa-f]", "").toUpperCase(java.util.Locale.ROOT); }

    private static String macShelly(String host) {
        try { return norm(new JSONObject(get("http://" + host + "/shelly")).optString("mac")); } catch (Exception e) { return ""; }
    }

    private static String macTasmota(String host) {
        try {
            JSONObject n = new JSONObject(get("http://" + host + "/cm?cmnd=Status%205")).optJSONObject("StatusNET");
            return n == null ? "" : norm(n.optString("Mac"));
        } catch (Exception e) { return ""; }
    }

    /** Plain GET without a password (the check itself never sends one) */
    private static String get(String url) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        try {
            c.setConnectTimeout(1500); c.setReadTimeout(2500);
            if (c.getResponseCode() != 200) return "";
            try (InputStream in = c.getInputStream()) {
                ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[2048]; int n;
                while ((n = in.read(b)) > 0 && o.size() < 16384) o.write(b, 0, n);
                return o.toString("UTF-8");
            }
        } finally { c.disconnect(); }
    }

    // ---- for the app page ----

    /** {on, armed, state, ssid, named, homes:[{s,b}]}; state: off | new | home | ts | away | data | checking */
    static String info(Context c) {
        init(c);
        JSONObject o = new JSONObject();
        try {
            String[] w = wifi();
            boolean ts = tsOn();
            follow(w, ts);
            int v; synchronized (Home.class) { v = verdict; }
            String st = !on() ? "off" : !armed() ? "new" : isHomeWifi(w) || v == 1 ? "home" : ts ? "ts"
                    : w[2] == null ? "data" : v == -1 ? "away" : "checking";
            if ("checking".equals(st) || ("new".equals(st) && w[2] != null && !ts)) proveLater();
            o.put("on", on()); o.put("armed", armed()); o.put("state", st);
            o.put("ssid", w[0] == null ? "" : w[0]); o.put("named", w[0] != null);
            o.put("homes", homes());
        } catch (Exception ignored) { }
        return o.toString();
    }

    /** "This is home too": {ok, named} */
    static String addHere(Context c) {
        init(c);
        String[] w = wifi();
        follow(w, tsOn());
        boolean named = addCurrent(w);
        return "{\"ok\":" + (w[2] != null) + ",\"named\":" + named + "}";
    }

    /** After a scan that found switches: the first home (only when no home is known yet) */
    static void firstScan(Context c) {
        init(c);
        if (armed()) return;
        String[] w = wifi();
        if (w[2] != null && !tsOn()) { follow(w, false); addCurrent(w); }
    }

    static void setOn(Context c, boolean on) { init(c); prefs().edit().putBoolean("on", on).apply(); }

    static void forget(Context c, int i) {
        init(c);
        JSONArray h = homes();
        if (i >= 0 && i < h.length()) h.remove(i);
        prefs().edit().putString("homes", h.toString()).apply();
        synchronized (Home.class) { netKey = ""; }
    }
}
