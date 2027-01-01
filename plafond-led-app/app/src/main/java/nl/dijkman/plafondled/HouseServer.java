package nl.dijkman.plafondled;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.Drawable;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/**
 * House server on this phone: the same idea as the PC version (pc/scan-control.py --lan).
 * Other phones, iPads and PCs on the home Wi-Fi open http://<this phone>:8800, enter the PIN once,
 * and get the app in their browser. The bridge, PIN page and web-app files come from assets/house/
 * (copied from the PC version by tools/make_house.py), so both behave the same.
 * The switches are reached through this app (HouseServer.api = HouseApi, also without an open screen).
 */
final class HouseServer {
    static final int PORT = 8800;

    /** What the server needs from the app: talking to the switches, Wi-Fi and Tailscale info. */
    interface Api {
        void call(String what, String[] args, Ble.Done d);   // "get" [url], "post" [url, body], "scan" [range, hints]
        String wifi();
        String ts();
        void setAuth(String json);
    }

    static volatile Api api;
    private static volatile ServerSocket server;
    private static volatile String token;
    private static Context app;
    private static byte[] indexHtml;
    private static final ExecutorService pool = Executors.newCachedThreadPool();
    private static final Map<String, long[]> fails = new ConcurrentHashMap<>();
    private static final Map<Integer, byte[]> icons = new HashMap<>();
    private static final Object storeLock = new Object();

    private static SharedPreferences prefs(Context c) { return c.getSharedPreferences("house", Context.MODE_PRIVATE); }

    static boolean wanted(Context c) { return prefs(c).getBoolean("on", false); }
    static void setWanted(Context c, boolean on) { prefs(c).edit().putBoolean("on", on).apply(); }
    /** 29.67: start by itself after a restart of the phone (BootReceiver) */
    static boolean auto(Context c) { return prefs(c).getBoolean("auto", false); }
    static void setAuto(Context c, boolean on) { prefs(c).edit().putBoolean("auto", on).apply(); }
    static boolean running() { ServerSocket s = server; return s != null && !s.isClosed(); }

    // ---------- PIN and sessions ----------
    private static String sha(String s) {
        try {
            byte[] h = MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8));
            StringBuilder b = new StringBuilder(); for (byte x : h) b.append(String.format(Locale.ROOT, "%02x", x)); return b.toString();
        } catch (Exception e) { return ""; }
    }
    private static String rnd(int n) {
        byte[] b = new byte[n]; new SecureRandom().nextBytes(b);
        StringBuilder s = new StringBuilder(); for (byte x : b) s.append(String.format(Locale.ROOT, "%02x", x)); return s.toString();
    }
    static boolean hasPin(Context c) { return !prefs(c).getString("pin", "").isEmpty(); }
    /** New PIN (4 to 8 digits): old logins stop working, every device asks again. */
    static boolean setPin(Context c, String pin) {
        if (pin == null || !pin.matches("\\d{4,8}")) return false;
        String salt = rnd(16);
        prefs(c).edit().putString("salt", salt).putString("pin", sha(salt + pin)).putStringSet("sess", new HashSet<>()).apply();
        return true;
    }
    private static boolean pinOk(String pin) {
        SharedPreferences p = prefs(app);
        String h = p.getString("pin", "");
        return !h.isEmpty() && MessageDigest.isEqual(h.getBytes(StandardCharsets.UTF_8), sha(p.getString("salt", "") + pin).getBytes(StandardCharsets.UTF_8));
    }
    private static String newSession() {
        String s = rnd(24);
        synchronized (HouseServer.class) {
            Set<String> set = new HashSet<>(prefs(app).getStringSet("sess", new HashSet<>()));
            if (set.size() > 200) set.clear();
            set.add(sha(s));
            prefs(app).edit().putStringSet("sess", set).apply();
        }
        return s;
    }
    private static boolean sessionOk(String cookie) {
        if (cookie == null) return false;
        for (String part : cookie.split(";")) {
            String p = part.trim();
            if (p.startsWith("sc_lan=")) return prefs(app).getStringSet("sess", new HashSet<>()).contains(sha(p.substring(7)));
        }
        return false;
    }

    // ---------- shared setup (switches, groups, scenes … the same on every device) ----------
    private static File storeFile(Context c) { return new File(c.getFilesDir(), "house-store.json"); }
    static String storeGet(Context c) {
        synchronized (storeLock) {
            try (InputStream in = new java.io.FileInputStream(storeFile(c))) { return new String(readAll(in), StandardCharsets.UTF_8); }
            catch (Exception e) { return "{}"; }
        }
    }
    /** set = {"key": "value" or null}, all = replace everything */
    static void storeSet(Context c, String setJson, boolean all) {
        synchronized (storeLock) {
            try {
                JSONObject st = all ? new JSONObject() : new JSONObject(storeGet(c));
                JSONObject set = new JSONObject(setJson == null ? "{}" : setJson);
                for (Iterator<String> it = set.keys(); it.hasNext(); ) {
                    String k = it.next();
                    if (set.isNull(k)) st.remove(k); else st.put(k, set.optString(k));
                }
                File f = storeFile(c), tmp = new File(f.getPath() + ".tmp");
                try (OutputStream o = new FileOutputStream(tmp)) { o.write(st.toString().getBytes(StandardCharsets.UTF_8)); }
                if (!tmp.renameTo(f)) { f.delete(); tmp.renameTo(f); }
            } catch (Exception ignored) { }
        }
    }

    /** Addresses other devices can use: http://192.168.1.23:8800 (home Wi-Fi) and the Tailscale address (100.x). */
    static List<String> urls() {
        List<String> l = new ArrayList<>();
        try {
            for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!ni.isUp() || ni.isLoopback()) continue;
                for (InetAddress a : Collections.list(ni.getInetAddresses())) {
                    if (!(a instanceof Inet4Address)) continue;
                    String ip = a.getHostAddress();
                    boolean ts = ip.startsWith("100.") && Integer.parseInt(ip.split("\\.")[1]) >= 64 && Integer.parseInt(ip.split("\\.")[1]) <= 127;
                    if (a.isSiteLocalAddress() || ts) l.add("http://" + ip + ":" + PORT + (ts ? "  (Tailscale)" : ""));
                }
            }
        } catch (Exception ignored) { }
        Collections.sort(l, (x, y) -> Boolean.compare(x.contains("Tailscale"), y.contains("Tailscale")));
        return l;
    }

    // ---------- start / stop ----------
    static synchronized boolean start(Context c) {
        if (running()) return true;
        app = c.getApplicationContext();
        if (!hasPin(app)) return false;
        token = rnd(16);
        indexHtml = null;
        try {
            ServerSocket s = new ServerSocket();
            s.setReuseAddress(true);
            s.bind(new InetSocketAddress(PORT), 50);
            server = s;
        } catch (Exception e) { server = null; return false; }
        final ServerSocket s = server;
        new Thread(() -> {
            while (!s.isClosed()) {
                try {
                    final Socket k = s.accept();
                    pool.execute(() -> handle(k));
                } catch (Exception e) { if (s.isClosed()) break; }
            }
        }, "house-server").start();
        return true;
    }
    static synchronized void stop() {
        try { if (server != null) server.close(); } catch (Exception ignored) { }
        server = null;
    }

    // ---------- one request ----------
    private static final class Req {
        InetAddress at;   // our own address that was asked
        String method = "", path = "", query = "", body = "", ip = "";
        final Map<String, String> h = new HashMap<>();
        String hd(String k) { String v = h.get(k); return v == null ? "" : v; }
    }

    private static void handle(Socket k) {
        try (Socket sock = k) {
            sock.setSoTimeout(20000);
            InputStream in = sock.getInputStream();
            OutputStream out = sock.getOutputStream();
            Req r = read(in);
            if (r == null) return;
            r.ip = sock.getInetAddress().getHostAddress();
            r.at = sock.getLocalAddress();
            route(r, out);
            out.flush();
        } catch (Exception ignored) { }
    }

    private static Req read(InputStream in) throws Exception {
        ByteArrayOutputStream head = new ByteArrayOutputStream();
        int c, w = 0;
        while ((c = in.read()) != -1) {
            head.write(c);
            if (head.size() > 32768) return null;
            w = (w << 8) | (c & 0xff);
            if (w == 0x0D0A0D0A || (w & 0xFFFF) == 0x0A0A) break;   // end of the headers
        }
        String[] lines = head.toString("ISO-8859-1").split("\r?\n");
        if (lines.length == 0 || lines[0].isEmpty()) return null;
        String[] first = lines[0].split(" ");
        if (first.length < 2) return null;
        Req r = new Req();
        r.method = first[0].toUpperCase(Locale.ROOT);
        String target = first[1];
        int q = target.indexOf('?');
        r.path = q >= 0 ? target.substring(0, q) : target;
        r.query = q >= 0 ? target.substring(q + 1) : "";
        int hash = r.path.indexOf('#'); if (hash >= 0) r.path = r.path.substring(0, hash);
        for (int i = 1; i < lines.length; i++) {
            int p = lines[i].indexOf(':');
            if (p > 0) r.h.put(lines[i].substring(0, p).trim().toLowerCase(Locale.ROOT), lines[i].substring(p + 1).trim());
        }
        int len = 0;
        try { len = Integer.parseInt(r.hd("content-length")); } catch (Exception ignored) { }
        if (len > 0) {
            if (len > 4 * 1024 * 1024) return null;
            byte[] b = new byte[len]; int got = 0;
            while (got < len) { int n = in.read(b, got, len - got); if (n < 0) break; got += n; }
            r.body = new String(b, 0, got, StandardCharsets.UTF_8);
        }
        return r;
    }

    private static void send(OutputStream out, int code, String ctype, byte[] body, String extra) throws Exception {
        String status = code == 200 ? "OK" : code == 302 ? "Found" : code == 303 ? "See Other" : code == 403 ? "Forbidden" : code == 404 ? "Not Found" : code == 429 ? "Too Many Requests" : "Error";
        String h = "HTTP/1.1 " + code + " " + status + "\r\n"
                + (ctype != null ? "Content-Type: " + ctype + "\r\n" : "")
                + "Content-Length: " + body.length + "\r\n"
                + "Cache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nConnection: close\r\n"
                + (extra == null ? "" : extra) + "\r\n";
        out.write(h.getBytes(StandardCharsets.ISO_8859_1));
        out.write(body);
    }
    private static void send(OutputStream out, int code, String ctype, String body) throws Exception {
        send(out, code, ctype, body.getBytes(StandardCharsets.UTF_8), null);
    }

    private static boolean local(Req r) { return r.ip.equals("127.0.0.1") || r.ip.equals("::1") || r.ip.endsWith(":127.0.0.1"); }
    private static boolean okHost(Req r) {
        if (local(r)) { String host = r.hd("host").split(":")[0]; return host.equals("127.0.0.1") || host.equals("localhost"); }
        return sessionOk(r.hd("cookie"));
    }
    private static boolean tokenOk(Req r) { String t = token; return t != null && MessageDigest.isEqual(t.getBytes(), r.hd("x-pc-token").getBytes()); }

    private static void route(Req r, OutputStream out) throws Exception {
        String p = r.path;
        if (r.method.equals("GET")) {
            if (p.equals("/manifest.json")) { send(out, 200, "application/manifest+json", manifest(r.at), null); return; }
            if (p.equals("/icon-180.png") || p.equals("/icon-192.png") || p.equals("/icon-512.png")) { send(out, 200, "image/png", icon(Integer.parseInt(p.substring(6, 9))), null); return; }
            if (p.equals("/sw.js")) { send(out, 200, "text/javascript; charset=utf-8", asset("house/sw.js"), null); return; }
            if (p.startsWith("/api/hist")) {   // 28.65: the house log (Hist.java)
                boolean ok = okHost(r) && tokenOk(r);
                Map<String, String> qq = Hist.parse(r.query);
                if (!ok && !local(r) && qq.containsKey("pin")) {   // the app on another phone: the house server PIN
                    long[] f = fails.get(r.ip); if (f == null) f = new long[]{0, 0};
                    if (System.currentTimeMillis() < f[1]) { send(out, 429, "application/json", "{\"err\":\"Too many tries. Wait a minute.\"}"); return; }
                    if (pinOk(qq.get("pin"))) { fails.remove(r.ip); ok = true; }
                    else {
                        f[0]++;
                        if (f[0] >= 5) { f[0] = 0; f[1] = System.currentTimeMillis() + 60000; }
                        fails.put(r.ip, f);
                        send(out, 403, "application/json", "{\"err\":\"Wrong PIN.\"}"); return;
                    }
                }
                if (!ok) { send(out, 403, "application/json", "{\"err\":\"forbidden\"}"); return; }
                try {
                    String body = Hist.api(app, p + (r.query.isEmpty() ? "" : "?" + r.query));
                    send(out, 200, p.equals("/api/hist.csv") ? "text/csv; charset=utf-8" : "application/json; charset=utf-8", body);
                } catch (Exception e) { send(out, 500, "application/json", "{\"err\":" + JSONObject.quote(String.valueOf(e)) + "}"); }
                return;
            }
            if (!okHost(r)) {
                if (p.equals("/") || p.equals("/index.html")) { pinPage(out, ""); return; }
                send(out, 403, "text/plain", "Forbidden"); return;
            }
            if (p.equals("/") || p.equals("/index.html")) { send(out, 200, "text/html; charset=utf-8", index(), null); return; }
            if (p.equals("/pc-bridge.js")) { send(out, 200, "text/javascript; charset=utf-8", asset("house/pc-bridge.js"), null); return; }
            if (p.equals("/thermostat-script.js")) { send(out, 200, "text/javascript; charset=utf-8", asset("thermostat-script.js"), null); return; }
            if (p.equals("/api/store")) { if (!tokenOk(r)) { send(out, 403, "application/json", "{}"); return; } String s = storeGet(app);
                if (r.query.equals("k=tas_lsc")) try { JSONObject a = new JSONObject(s), o = new JSONObject(); if (a.has("tas_lsc")) o.put("tas_lsc", a.get("tas_lsc")); s = o.toString(); } catch (Exception e) { s = "{}"; }   // 29.36: asked every 5 s
                send(out, 200, "application/json; charset=utf-8", s); return; }
            if (p.equals("/api/wifi")) { if (!tokenOk(r)) { send(out, 403, "application/json", "{}"); return; } Api a = api; send(out, 200, "application/json; charset=utf-8", a == null ? "{}" : a.wifi()); return; }
            if (p.equals("/api/ts")) { if (!tokenOk(r)) { send(out, 403, "application/json", "{}"); return; } Api a = api; send(out, 200, "application/json; charset=utf-8", a == null ? "{}" : a.ts()); return; }
            if (p.startsWith("/img/")) { send(out, 302, null, new byte[0], "Location: https://ldijkman.github.io/Tasmota-android-test" + p + "\r\n"); return; }
            send(out, 404, "text/plain", "Not found");
            return;
        }
        if (!r.method.equals("POST")) { send(out, 404, "text/plain", "Not found"); return; }
        if (p.equals("/login") && !local(r)) { login(r, out); return; }
        if (!okHost(r) || !tokenOk(r)) { send(out, 403, "application/json", "{\"ok\":false,\"body\":\"forbidden\"}"); return; }
        JSONObject q;
        try { q = new JSONObject(r.body.isEmpty() ? "{}" : r.body); } catch (Exception e) { send(out, 400, "application/json", "{\"ok\":false,\"body\":\"bad request\"}"); return; }
        switch (p) {
            case "/api/get":
                if (!allowed(q.optString("url"))) { reply(out, new Object[]{false, "Blocked: only addresses in your own network (or https)"}); return; }
                reply(out, call("get", q.optString("url"))); return;
            case "/api/post":
                if (!allowed(q.optString("url"))) { reply(out, new Object[]{false, "Blocked: only addresses in your own network (or https)"}); return; }
                reply(out, call("post", q.optString("url"), q.isNull("body") ? "{}" : q.optString("body", "{}"))); return;
            case "/api/scan": reply(out, call("scan", q.optString("range"), q.optString("hints"))); return;
            case "/api/auth": { Api a = api; if (a != null) a.setAuth(r.body); reply(out, new Object[]{true, ""}); return; }
            // 28.43: IKEA DIRIGERA through this phone. Token + certificate pin stay in this phone's prefs; other devices only get the hub's answers.
            case "/api/ikea":
                try {
                    String[] x = Ikea.request(app, q.optString("ip"), q.optString("method", "GET"), q.optString("path"), q.isNull("body") ? null : q.optString("body", null));
                    int code = Integer.parseInt(x[0]);
                    reply(out, new Object[]{code < 400, code < 400 ? (x[1].isEmpty() ? "{}" : x[1]) : "HTTP " + code + " " + (x[1].length() > 300 ? x[1].substring(0, 300) : x[1])});
                } catch (Exception e) { reply(out, new Object[]{false, e.toString()}); }
                return;
            case "/api/ikeawhere":
                try { reply(out, new Object[]{true, Ikea.where(app, q.optString("ip")).toString()}); } catch (Exception e) { reply(out, new Object[]{false, e.toString()}); }
                return;
            case "/api/ikeapaired": reply(out, new Object[]{true, Ikea.paired(app, q.optString("ip")) ? "yes" : "no"}); return;
            case "/api/ikeapairstart":
                try { Ikea.pairStart(app, q.optString("ip")); reply(out, new Object[]{true, "{\"ok\":true}"}); } catch (Exception e) { reply(out, new Object[]{false, e.toString()}); }
                return;
            case "/api/ikeapairfinish":
                try { String nm = ("Scan & Control " + android.os.Build.MODEL).replaceAll("[^A-Za-z0-9 &._-]", "");
                    reply(out, new Object[]{true, "{\"paired\":" + Ikea.pairFinish(app, q.optString("ip"), nm) + "}"}); } catch (Exception e) { reply(out, new Object[]{false, e.toString()}); }
                return;
            case "/api/ikeafind":
                try { String pf = q.optString("prefix");
                    if (!pf.matches("\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.") || !Ikea.isPrivate(pf + "1")) { reply(out, new Object[]{false, "bad range"}); return; }
                    reply(out, new Object[]{true, "{\"hubs\":" + Ikea.find(app, pf) + "}"}); } catch (Exception e) { reply(out, new Object[]{false, e.toString()}); }
                return;
            // 28.87: WiZ lamps through this phone (UDP 38899); the signing key stays in this phone's prefs
            case "/api/wiz":
                try { Wiz.load(app); reply(out, new Object[]{true, Wiz.request(q.optString("ip"), q.optString("json", "{}"))}); } catch (Exception e) { reply(out, new Object[]{false, e.getMessage() == null ? e.toString() : e.getMessage()}); }
                return;
            case "/api/wizfind":
                try { Wiz.load(app); reply(out, new Object[]{true, "{\"lamps\":" + Wiz.find(2500) + "}"}); } catch (Exception e) { reply(out, new Object[]{false, e.toString()}); }
                return;
            case "/api/wizcfg": WizSched.setCfg(app, r.body); reply(out, new Object[]{true, ""}); return;   // 28.88
            case "/api/wizauto": WizSched.setAuto(app, q.optString("m"), q.optString("ip"), q.optLong("end")); reply(out, new Object[]{true, ""}); return;
            case "/api/wizhas": Wiz.load(app); reply(out, new Object[]{true, Wiz.hasKey() ? "yes" : "no"}); return;
            case "/api/wizkey": reply(out, new Object[]{true, Wiz.setKey(app, q.optString("text"))}); return;
            case "/api/wizkeyurl":
                try { reply(out, new Object[]{true, new JSONObject().put("r", Wiz.keyFromUrl(app, q.optString("url"))).toString()}); } catch (Exception e) { reply(out, new Object[]{false, e.toString()}); }
                return;
            // 29.45: TP-Link Tapo / Kasa through this phone; the TP-Link account stays in this phone's prefs, other devices only get the answers
            case "/api/tapo":
                try { reply(out, new Object[]{true, Tapo.request(app, q.optString("ip"), q.optString("proto"), q.optString("json", "{}"))}); } catch (Exception e) { reply(out, new Object[]{false, e.getMessage() == null ? e.toString() : e.getMessage()}); }
                return;
            case "/api/tapofind":
                try { reply(out, new Object[]{true, "{\"devs\":" + Tapo.find(app, q.optString("prefix")) + "}"}); } catch (Exception e) { reply(out, new Object[]{false, e.toString()}); }
                return;
            case "/api/tapoprobe": { org.json.JSONObject to = Tapo.one(app, q.optString("ip")); reply(out, new Object[]{true, "{\"dev\":" + (to == null ? "null" : to.toString()) + "}"}); return; }
            case "/api/tapoacct": reply(out, new Object[]{true, Tapo.setCreds(app, q.optString("email"), q.optString("pw"))}); return;
            case "/api/tapoacctset": reply(out, new Object[]{true, Tapo.hasCreds(app) ? "yes" : "no"}); return;
            // 29.36: LSC / Tuya plugs and lamps through this phone; the Tuya login and the device keys stay here
            case "/api/tuyahas": case "/api/tuyastart": case "/api/tuyacheck": case "/api/tuyacams": case "/api/tuyaout":
            case "/api/lsc": case "/api/lscadd": case "/api/lscfind": case "/api/lscforget": case "/api/lsccfg":
                try { reply(out, new Object[]{true, lsc(p, q, r.body)}); } catch (Exception e) { reply(out, new Object[]{false, Tuya.clean(e)}); }
                return;
            case "/api/rules":   // 29.57: rules (When / Then): what they did, and the values of now
                try { reply(out, new Object[]{true, Rules.api(app, q.optBoolean("read")).toString()}); } catch (Exception e) { reply(out, new Object[]{false, e.toString()}); }
                return;
            case "/api/scene":
                try { reply(out, new Object[]{true, Scenes.run(app, q.optString("id")).json().toString()}); } catch (Exception e) { reply(out, new Object[]{false, Scenes.msg(e)}); }
                return;
            case "/api/ikeaforget": reply(out, new Object[]{true, ""}); return;   // the pairing stays on the server phone; forget it there
            case "/api/tsset": reply(out, new Object[]{true, ""}); return;   // Tailscale: switch it on the server phone itself
            case "/api/histcfg": Hist.setCfg(app, r.body); reply(out, new Object[]{true, ""}); return;   // 28.65: the devices the house log reads
            case "/api/store":
                storeSet(app, q.has("set") ? String.valueOf(q.optJSONObject("set")) : "{}", q.optBoolean("all"));
                reply(out, new Object[]{true, ""}); return;
            default: send(out, 404, "application/json", "{\"ok\":false,\"body\":\"unknown\"}");
        }
    }

    /** Like the PC version: http only to the home network (and Tailscale); https anywhere (Google Sheets, GitHub, icons). */
    static boolean allowed(String url) {
        if (url != null && (url.startsWith("put:") || url.startsWith("del:"))) url = url.substring(4);   // PUT / DELETE for Philips Hue
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("^(https?)://(\\[[^\\]]+\\]|[^/:?#]+)", java.util.regex.Pattern.CASE_INSENSITIVE).matcher(url == null ? "" : url);
        if (!m.find()) return false;
        if (m.group(1).equalsIgnoreCase("https")) return true;
        String host = m.group(2).replace("[", "").replace("]", "");
        if (!host.matches("[0-9.]+") && !host.contains(":")) return host.endsWith(".local") || !host.contains(".");
        try {
            InetAddress a = InetAddress.getByName(host);   // a literal address: no DNS lookup
            if (a.isSiteLocalAddress() || a.isLoopbackAddress() || a.isLinkLocalAddress()) return true;
            byte[] b = a.getAddress();
            return b.length == 4 && (b[0] & 0xff) == 100 && (b[1] & 0xff) >= 64 && (b[1] & 0xff) <= 127;
        } catch (Exception e) { return false; }
    }

    private static Object[] call(String what, String... args) {
        Api a = api;
        if (a == null) return new Object[]{false, "Open the app on the phone that runs the house server."};
        final Object[] res = {false, "No answer"};
        final CountDownLatch l = new CountDownLatch(1);
        a.call(what, args, (ok, body) -> { res[0] = ok; res[1] = body; l.countDown(); });
        try { if (!l.await(what.equals("scan") ? 90 : 45, TimeUnit.SECONDS)) res[1] = "Timeout"; } catch (InterruptedException ignored) { }
        return res;
    }
    private static void reply(OutputStream out, Object[] r) throws Exception {
        JSONObject o = new JSONObject();
        o.put("ok", (Boolean) r[0]); o.put("body", r[1] == null ? "" : String.valueOf(r[1]));
        send(out, 200, "application/json; charset=utf-8", o.toString());
    }

    private static void pinPage(OutputStream out, String err) throws Exception {
        String html = new String(asset("house/pin.html"), StandardCharsets.UTF_8).replace("%ERR%", err);
        send(out, 200, "text/html; charset=utf-8", html);
    }
    private static void login(Req r, OutputStream out) throws Exception {
        long[] f = fails.get(r.ip); if (f == null) f = new long[]{0, 0};
        if (System.currentTimeMillis() < f[1]) { pinPage(out, "Too many tries. Wait a minute."); return; }
        String pin = "";
        for (String kv : r.body.split("&")) if (kv.startsWith("pin=")) pin = URLDecoder.decode(kv.substring(4), "UTF-8").trim();
        if (!pinOk(pin)) {
            f[0]++;
            if (f[0] >= 5) { f[0] = 0; f[1] = System.currentTimeMillis() + 60000; }
            fails.put(r.ip, f);
            pinPage(out, "Wrong PIN."); return;
        }
        fails.remove(r.ip);
        send(out, 303, null, new byte[0], "Set-Cookie: sc_lan=" + newSession() + "; Max-Age=31536000; Path=/; HttpOnly; SameSite=Strict\r\nLocation: /\r\n");
    }

    // ---------- files ----------
    private static byte[] readAll(InputStream in) throws Exception {
        ByteArrayOutputStream b = new ByteArrayOutputStream(); byte[] buf = new byte[16384]; int n;
        while ((n = in.read(buf)) > 0) b.write(buf, 0, n);
        return b.toByteArray();
    }
    /** 29.63: the manifest (no PIN needed) also says who this house server is, so a network scan can show its name, "phone" and Wi-Fi or cable.
     *  The id is new at every start: only to see that two addresses are the same server. */
    private static final String ID = String.format(Locale.ROOT, "%012x", new SecureRandom().nextLong() & 0xffffffffffffL);
    private static byte[] manifest(InetAddress at) {
        byte[] a = asset("house/manifest.json");
        try {
            JSONObject h = new JSONObject().put("id", ID).put("kind", "phone").put("name", phoneName()).put("net", net(at));
            return new JSONObject(new String(a, StandardCharsets.UTF_8)).put("house", h).toString().getBytes(StandardCharsets.UTF_8);
        } catch (Exception e) { return a; }
    }
    private static String net(InetAddress at) {
        try {
            NetworkInterface n = NetworkInterface.getByInetAddress(at);
            String s = n == null ? "" : n.getName();
            return s.startsWith("wlan") || s.startsWith("swlan") || s.startsWith("ap") ? "wifi" : s.startsWith("eth") ? "lan" : "";
        } catch (Exception e) { return ""; }
    }
    /** the name in Android's settings ("Galaxy A40"), else brand + model */
    static String phoneName() {
        String s = null;
        try { if (android.os.Build.VERSION.SDK_INT >= 25) s = android.provider.Settings.Global.getString(app.getContentResolver(), "device_name"); } catch (Exception ignored) { }
        if (s == null || s.trim().isEmpty()) {
            String mk = android.os.Build.MANUFACTURER == null ? "" : android.os.Build.MANUFACTURER;
            s = android.os.Build.MODEL == null ? "" : android.os.Build.MODEL;
            if (!mk.isEmpty() && !s.toLowerCase(Locale.ROOT).startsWith(mk.toLowerCase(Locale.ROOT))) s = Character.toUpperCase(mk.charAt(0)) + mk.substring(1) + " " + s;
        }
        s = s.trim();
        return s.length() > 60 ? s.substring(0, 60) : s;
    }

    private static byte[] asset(String name) {
        try (InputStream in = app.getAssets().open(name)) { return readAll(in); } catch (Exception e) { return new byte[0]; }
    }
    /** 29.36: the same answers as lsc_api in pc/scan-control.py. Never a key or an address of Tuya. */
    private static String lsc(String p, JSONObject q, String raw) throws Exception {
        String dev = q.optString("dev");
        switch (p) {
            case "/api/tuyahas": return "{\"ok\":" + Tuya.ready(app) + "}";
            case "/api/tuyastart": return new JSONObject().put("qr", Tuya.start(q.optString("code"))).toString();
            case "/api/tuyacheck": return "{\"ok\":" + Tuya.check(app) + "}";
            case "/api/tuyacams": return "{\"devs\":" + Tuya.devices(app) + "}";
            case "/api/tuyaout": throw new Exception("Log out in the app on the phone that runs the house server: its Tuya cameras use the same login");
            case "/api/lscforget": TuyaLan.forget(app, dev); return "{}";
            case "/api/lsccfg": WizSched.setLsc(app, raw); return "{}";
            case "/api/lsc": {
                String set = q.optString("set"), fresh = q.optString("fresh");
                return TuyaLan.talk(q.optString("ip"), dev, TuyaLan.key(app, dev), q.optString("ver"), set.isEmpty() ? null : new JSONObject(set), fresh.isEmpty() ? null : new org.json.JSONArray(fresh), q.optString("want")).toString();
            }
        }
        android.net.wifi.WifiManager.MulticastLock l = null;
        try {   // some phones drop the devices' calls on the Wi-Fi without this
            l = ((android.net.wifi.WifiManager) app.getApplicationContext().getSystemService(Context.WIFI_SERVICE)).createMulticastLock("lsc");
            l.acquire();
        } catch (Exception e) { l = null; }
        try { return (p.equals("/api/lscadd") ? TuyaLan.add(app, dev, q.optString("prefix")) : TuyaLan.locate(dev, TuyaLan.key(app, dev), q.optString("prefix"))).toString(); }
        finally { try { if (l != null) l.release(); } catch (Exception e) { } }
    }

    /** The app page, with the bridge in front of it (the same changes as the PC version makes). */
    private static synchronized byte[] index() throws Exception {
        if (indexHtml != null) return indexHtml;
        String html = new String(asset("index.html"), StandardCharsets.UTF_8);
        html = html.replace("if (location.protocol === 'http:') return `/cm?", "if (!APP && location.protocol === 'http:') return `/cm?");
        String ver = "?", date = "?";
        try {
            android.content.pm.PackageInfo pi = app.getPackageManager().getPackageInfo(app.getPackageName(), 0);
            ver = pi.versionName;
            date = new java.text.SimpleDateFormat("yyyy-MM-dd", Locale.ROOT).format(new java.util.Date(pi.lastUpdateTime));
        } catch (Exception ignored) { }
        JSONObject pc = new JSONObject();
        pc.put("token", token); pc.put("version", "Phone " + ver); pc.put("date", date); pc.put("lan", true); pc.put("ikea", true); pc.put("hist", true); pc.put("wiz", true); pc.put("lsc", true); pc.put("tapo", true); pc.put("rules", true);   // 28.43: IKEA through this phone (the token stays here)
        String mk = android.os.Build.MANUFACTURER == null ? "" : android.os.Build.MANUFACTURER, md = android.os.Build.MODEL == null ? "" : android.os.Build.MODEL;
        if (!md.toLowerCase(Locale.ROOT).startsWith(mk.toLowerCase(Locale.ROOT)) && !mk.isEmpty()) md = Character.toUpperCase(mk.charAt(0)) + mk.substring(1) + " " + md;
        pc.put("server", md.trim() + " · Android " + android.os.Build.VERSION.RELEASE);   // shown at the bottom of the page on the other devices
        html = html.replaceFirst("<script>", java.util.regex.Matcher.quoteReplacement("<script>window.__PC=" + pc + "</script><script src=\"/pc-bridge.js\"></script>\n<script>"));
        html = html.replaceFirst("<title>", "<title>House · ");
        html = html.replaceFirst("<meta charset=\"utf-8\">", java.util.regex.Matcher.quoteReplacement("<meta charset=\"utf-8\">\n<link rel=\"manifest\" href=\"/manifest.json\"><link rel=\"apple-touch-icon\" href=\"/icon-180.png\">"
                + "<meta name=\"apple-mobile-web-app-capable\" content=\"yes\"><meta name=\"mobile-web-app-capable\" content=\"yes\">"
                + "<meta name=\"apple-mobile-web-app-title\" content=\"Scan & Control\"><meta name=\"theme-color\" content=\"#0e1525\">"
                + "<script>if ('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('/sw.js').catch(function(){});</script>"));
        indexHtml = html.getBytes(StandardCharsets.UTF_8);
        return indexHtml;
    }
    /** The app's own launcher icon as a PNG (home-screen icon on iPhone/iPad and Android). */
    private static synchronized byte[] icon(int n) {
        byte[] b = icons.get(n);
        if (b != null) return b;
        try {
            Drawable d = app.getPackageManager().getApplicationIcon(app.getPackageName());
            Bitmap bm = Bitmap.createBitmap(n, n, Bitmap.Config.ARGB_8888);
            Canvas cv = new Canvas(bm);
            cv.drawColor(0xff0e1525);
            d.setBounds(0, 0, n, n); d.draw(cv);
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            bm.compress(Bitmap.CompressFormat.PNG, 100, o);
            b = o.toByteArray();
        } catch (Exception e) { b = new byte[0]; }
        icons.put(n, b);
        return b;
    }
}
