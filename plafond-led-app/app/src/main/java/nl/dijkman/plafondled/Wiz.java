package nl.dijkman.plafondled;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * WiZ lamps and plugs (also sold as "Philips Smart LED, connected by WiZ"), test 28.82.
 * Each lamp is on the Wi-Fi itself (no hub) and answers small JSON messages over UDP on port 38899:
 * getPilot (state), setPilot (on/off, dimming, temp, r/g/b, sceneId), getSystemConfig (moduleName, mac, fwVersion).
 * Needs "Allow local communication" in the WiZ app (Settings › Security; on by default). No password, no pairing.
 * Only private (home network) addresses; nothing leaves the home network.
 */
final class Wiz {
    static final int PORT = 38899;

    // ---- 28.85 signed commands: WiZ firmware 1.38+ (or "Only verified controls" in the WiZ app) refuses an unsigned
    // setPilot with -32602 "Invalid params". The home's udp_signing_key (32 hex, WiZ app › Settings › Integrations ›
    // Local Integrations export) signs them like pywizlight 0.6.7: params get sigTs (unix s), then
    // {"method", "env":"pro", "params", "hmac": base64 HMAC-SHA256(compact params JSON, hex-decoded key)}.
    // The key stays here (app-private prefs "wiz"), never in the page.
    private static volatile byte[] KEY = null;
    private static volatile boolean loaded = false;

    private static SharedPreferences prefs(Context c) { return c.getApplicationContext().getSharedPreferences("wiz", Context.MODE_PRIVATE); }

    static void load(Context c) {
        if (loaded) return;
        loaded = true;
        String k = prefs(c).getString("k", "");
        KEY = k.matches("[0-9a-f]{32}") ? hex(k) : null;
    }

    static boolean hasKey() { return KEY != null; }

    /** Paste = the 32 hex characters, or the whole exported JSON with "udp_signing_key". Empty = remove. ok | removed | bad */
    static String setKey(Context c, String in) {
        load(c);
        String s = in == null ? "" : in.trim();
        if (s.isEmpty()) { prefs(c).edit().remove("k").apply(); KEY = null; return "removed"; }
        Matcher m = Pattern.compile("\"udp_signing_key\"\\s*:\\s*\"([0-9a-fA-F]{32})\"").matcher(s);
        String k = m.find() ? m.group(1) : s.replaceAll("\\s", "");
        if (!k.matches("[0-9a-fA-F]{32}")) return "bad";
        k = k.toLowerCase(java.util.Locale.ROOT);
        prefs(c).edit().putString("k", k).apply();
        KEY = hex(k);
        return "ok";
    }

    /** 28.86: the WiZ app's 15-minute "Local Integrations" export link: download it (https only, max 512 KB) and take
     *  udp_signing_key out of it. The key never goes to the page. ok | nokey | <error text> */
    static String keyFromUrl(Context c, String url) {
        try {
            String u = url == null ? "" : url.trim();
            if (!u.matches("https://[^\\s]+")) return "only an https:// link";
            java.net.HttpURLConnection h = (java.net.HttpURLConnection) new java.net.URL(u).openConnection();
            h.setConnectTimeout(8000); h.setReadTimeout(10000);
            h.setInstanceFollowRedirects(true);
            h.setRequestProperty("Accept", "application/json, text/plain, */*");
            int code = h.getResponseCode();
            if (code >= 400) return "the link answered HTTP " + code + " (it only works for 15 minutes)";
            if (!"https".equals(h.getURL().getProtocol())) return "the link went to a non-https page";
            java.io.InputStream in = h.getInputStream();
            java.io.ByteArrayOutputStream b = new java.io.ByteArrayOutputStream();
            byte[] buf = new byte[8192]; int n;
            while ((n = in.read(buf)) > 0) { b.write(buf, 0, n); if (b.size() > 512 * 1024) break; }
            in.close(); h.disconnect();
            String body = b.toString("UTF-8");
            Matcher m = Pattern.compile("udp_signing_key\\\\?\"\\s*:\\s*\\\\?\"([0-9a-fA-F]{32})").matcher(body);
            if (!m.find()) return "nokey";
            return setKey(c, m.group(1));
        } catch (Exception e) { return e.getMessage() == null ? e.toString() : e.getMessage(); }
    }

    private static byte[] hex(String h) {
        byte[] b = new byte[h.length() / 2];
        for (int i = 0; i < b.length; i++) b[i] = (byte) Integer.parseInt(h.substring(2 * i, 2 * i + 2), 16);
        return b;
    }

    /** Signs set… commands when a key is saved; other messages go out as they are. */
    static String sign(String json) throws Exception {
        JSONObject o = new JSONObject(json);
        String m = o.optString("method", "");
        byte[] key = KEY;
        if (key == null || !m.startsWith("set")) return json;
        JSONObject p = o.optJSONObject("params");
        if (p == null) p = new JSONObject();
        p.put("sigTs", System.currentTimeMillis() / 1000);
        String ps = p.toString();
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(key, "HmacSHA256"));
        String h = Base64.encodeToString(mac.doFinal(ps.getBytes(StandardCharsets.UTF_8)), Base64.NO_WRAP);
        return "{\"method\":" + JSONObject.quote(m) + ",\"env\":\"pro\",\"params\":" + ps + ",\"hmac\":\"" + h + "\"}";
    }

    /** One message to one lamp, the answer as text. UDP can drop a packet, so it is sent up to 3 times. */
    static String request(String ip, String json) throws Exception {
        if (!Ikea.isPrivate(ip)) throw new Exception("not a home network address");
        Home.check(ip);
        new JSONObject(json);   // only JSON goes out
        json = sign(json);
        byte[] out = json.getBytes(StandardCharsets.UTF_8);
        InetAddress to = InetAddress.getByName(ip);
        try (DatagramSocket s = new DatagramSocket()) {
            s.setSoTimeout(700);
            byte[] buf = new byte[2048];
            for (int i = 0; i < 3; i++) {
                s.send(new DatagramPacket(out, out.length, to, PORT));
                long end = System.currentTimeMillis() + 700;
                while (System.currentTimeMillis() < end) {
                    DatagramPacket in = new DatagramPacket(buf, buf.length);
                    try { s.receive(in); } catch (SocketTimeoutException e) { break; }
                    if (!to.equals(in.getAddress())) continue;
                    return new String(in.getData(), 0, in.getLength(), StandardCharsets.UTF_8);
                }
            }
        }
        throw new Exception("no answer from " + ip + " (is \"Allow local communication\" on in the WiZ app?)");
    }

    /** Broadcast getPilot on every home network the phone is on; then ask each lamp that answered for its model.
     *  [{ip, mac, mod, fw, pilot}] */
    static JSONArray find(int ms) throws Exception {
        byte[] out = "{\"method\":\"getPilot\",\"params\":{}}".getBytes(StandardCharsets.UTF_8);
        // 28.83: the usual WiZ search message (pywizlight, Home Assistant): some lamps only answer this one to a broadcast
        byte[] reg = "{\"method\":\"registration\",\"params\":{\"phoneMac\":\"AAAAAAAAAAAA\",\"register\":false,\"phoneIp\":\"1.2.3.4\",\"id\":\"1\"}}".getBytes(StandardCharsets.UTF_8);
        Map<String, JSONObject> got = new LinkedHashMap<>();
        try (DatagramSocket s = new DatagramSocket()) {
            s.setBroadcast(true);
            s.setSoTimeout(300);
            long end = System.currentTimeMillis() + ms, next = 0;
            byte[] buf = new byte[2048];
            int sent = 0;
            while (System.currentTimeMillis() < end) {
                if (sent < 3 && System.currentTimeMillis() >= next) {   // 3 rounds, 0.8 s apart (UDP can drop a packet)
                    for (InetAddress b : broadcasts()) {
                        try { s.send(new DatagramPacket(reg, reg.length, b, PORT)); } catch (Exception ignored) { }
                        try { s.send(new DatagramPacket(out, out.length, b, PORT)); } catch (Exception ignored) { }
                    }
                    sent++; next = System.currentTimeMillis() + 800;
                }
                DatagramPacket in = new DatagramPacket(buf, buf.length);
                try { s.receive(in); } catch (SocketTimeoutException e) { continue; }
                String ip = in.getAddress().getHostAddress();
                if (!Ikea.isPrivate(ip) || got.containsKey(ip)) continue;
                try {
                    JSONObject r = new JSONObject(new String(in.getData(), 0, in.getLength(), StandardCharsets.UTF_8));
                    if (r.has("result")) got.put(ip, r.getJSONObject("result"));
                } catch (Exception ignored) { }
            }
        }
        JSONArray a = new JSONArray();
        for (Map.Entry<String, JSONObject> e : got.entrySet()) {
            JSONObject o = new JSONObject();
            o.put("ip", e.getKey());
            o.put("mac", e.getValue().optString("mac", ""));
            JSONObject pl = e.getValue();
            if (!pl.has("state")) { try { JSONObject r = new JSONObject(request(e.getKey(), "{\"method\":\"getPilot\",\"params\":{}}")).optJSONObject("result"); if (r != null) pl = r; } catch (Exception ignored) { } }
            if (pl.has("state")) o.put("pilot", pl);
            try {
                JSONObject c = new JSONObject(request(e.getKey(), "{\"method\":\"getSystemConfig\",\"params\":{}}")).optJSONObject("result");
                if (c != null) { o.put("mod", c.optString("moduleName", "")); o.put("fw", c.optString("fwVersion", ""));
                    if (o.optString("mac").isEmpty()) o.put("mac", c.optString("mac", "")); }
            } catch (Exception ignored) { }
            a.put(o);
        }
        return a;
    }

    /** 255.255.255.255 plus the broadcast address of each home network the phone is on (Wi-Fi, hotspot) */
    private static java.util.List<InetAddress> broadcasts() {
        java.util.List<InetAddress> l = new java.util.ArrayList<>();
        try { l.add(InetAddress.getByName("255.255.255.255")); } catch (Exception ignored) { }
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!n.isUp() || n.isLoopback()) continue;
                for (InterfaceAddress ia : n.getInterfaceAddresses()) {
                    InetAddress b = ia.getBroadcast();
                    if (b instanceof Inet4Address && ia.getAddress() instanceof Inet4Address
                            && Ikea.isPrivate(ia.getAddress().getHostAddress()) && !l.contains(b)) l.add(b);
                }
            }
        } catch (Exception ignored) { }
        return l;
    }

    private Wiz() { }
}
