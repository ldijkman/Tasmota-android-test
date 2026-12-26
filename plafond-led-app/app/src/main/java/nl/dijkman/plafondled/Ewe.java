package nl.dijkman.plafondled;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.InterfaceAddress;
import java.net.MulticastSocket;
import java.net.NetworkInterface;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import javax.crypto.Cipher;
import javax.crypto.Mac;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.IvParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * Sonoff with its ORIGINAL eWeLink firmware, over the home Wi-Fi (test, 29.42): no cloud, no flashing.
 * Written after SonoffLAN (MIT License, AlexxIT) https://github.com/AlexxIT/SonoffLAN
 *  - the Sonoff tells its state over mDNS (_ewelink._tcp): AES-128-CBC, key = md5(device key); in DIY mode plain JSON
 *  - on / off / auto-off: http POST to port 8081, /zeroconf/switch | switches | pulse | pulses
 * The device keys come from site/sonoff-key.py (a small program on the user's PC that asks eWeLink once). They stay in the prefs "ewe",
 * never in the page. DIY mode needs no key.
 */
final class Ewe {
    static int MDNS = 5353, PC = 8802;            // not final: the PC test
    private static final String TYPE = "_ewelink._tcp.local";
    private static final String[] PRIVATE = {"ssid", "bssid", "staMac", "mac", "p2pinfo", "bindInfos", "devicekey", "apikey", "selfApikey"};
    private static final SecureRandom RND = new SecureRandom();

    private static byte[] b(String s) { return s.getBytes(StandardCharsets.UTF_8); }
    private static String hex(byte[] x) { StringBuilder s = new StringBuilder(); for (byte v : x) s.append(String.format("%02x", v & 255)); return s.toString(); }
    private static byte[] unhex(String s) { byte[] x = new byte[s.length() / 2]; for (int i = 0; i < x.length; i++) x[i] = (byte) Integer.parseInt(s.substring(2 * i, 2 * i + 2), 16); return x; }
    static boolean okId(String s) { return s != null && s.matches("[0-9a-zA-Z]{6,20}"); }

    // ---------- keys ----------
    private static SharedPreferences prefs(Context c) { return c.getApplicationContext().getSharedPreferences("ewe", Context.MODE_PRIVATE); }
    private static JSONObject keys(Context c) { try { return new JSONObject(prefs(c).getString("keys", "{}")); } catch (Exception e) { return new JSONObject(); } }
    static String key(Context c, String id) { JSONObject o = keys(c).optJSONObject(id); return o == null ? "" : o.optString("k"); }
    /** [{id, n, mod, u}]: which Sonoffs we have a key for, without the keys */
    static JSONArray names(Context c) {
        JSONArray a = new JSONArray(); JSONObject k = keys(c);
        for (Iterator<String> i = k.keys(); i.hasNext(); ) try {
            String id = i.next(); JSONObject o = k.getJSONObject(id);
            a.put(new JSONObject().put("id", id).put("n", o.optString("n")).put("mod", o.optString("mod")).put("u", o.optInt("u")));
        } catch (Exception ignored) { }
        return a;
    }
    static void forget(Context c, String id) {
        if (id == null || id.isEmpty()) { prefs(c).edit().remove("keys").apply(); return; }
        JSONObject k = keys(c); k.remove(id); prefs(c).edit().putString("keys", k.toString()).apply();
    }
    private static int add(Context c, List<JSONObject> l) throws Exception {
        JSONObject k = keys(c); int n = 0;
        for (JSONObject o : l) {
            String id = o.optString("id"), v = o.optString("k").trim();
            if (!okId(id) || v.length() < 8 || v.length() > 80) continue;
            k.put(id, new JSONObject().put("k", v).put("n", o.optString("n")).put("mod", o.optString("mod")).put("u", o.optInt("u"))); n++;
        }
        if (n > 0) prefs(c).edit().putString("keys", k.toString()).apply();
        return n;
    }
    /** Keys as text: lines "1000abcdef key-of-the-device [name]", or the file sonoff.json of our PC program */
    static int text(Context c, String t) throws Exception {
        List<JSONObject> l = new ArrayList<>();
        t = t == null ? "" : t.trim();
        if (t.startsWith("{")) {
            JSONObject o = new JSONObject(t);
            for (Iterator<String> i = o.keys(); i.hasNext(); ) { String id = i.next(); JSONObject d = o.optJSONObject(id); if (d != null) l.add(new JSONObject().put("id", id).put("k", d.optString("key")).put("n", d.optString("name")).put("mod", d.optString("model")).put("u", d.optInt("uiid"))); }
        } else {
            Matcher m = Pattern.compile("(?m)^\\s*(10[0-9a-f]{8})[\\s:,;=]+([0-9a-fA-F-]{16,40})[ \\t]*(.*)$").matcher(t);
            while (m.find()) l.add(new JSONObject().put("id", m.group(1)).put("k", m.group(2)).put("n", m.group(3).trim()));
        }
        return add(c, l);
    }

    // ---------- keys from the PC program: 6 digits, on the same Wi-Fi ----------
    private static byte[] hmac(byte[] key, String s) throws Exception { Mac m = Mac.getInstance("HmacSHA256"); m.init(new SecretKeySpec(key, "HmacSHA256")); return m.doFinal(b(s)); }
    private static String http(String url, byte[] body, int ms) throws Exception {
        HttpURLConnection h = (HttpURLConnection) new URL(url).openConnection();
        h.setConnectTimeout(Math.min(ms, 3000)); h.setReadTimeout(ms); h.setUseCaches(false); h.setInstanceFollowRedirects(false);
        h.setRequestProperty("Connection", "close");
        try {
            if (body != null) {
                h.setRequestMethod("POST"); h.setDoOutput(true); h.setRequestProperty("Content-Type", "application/json");
                h.setFixedLengthStreamingMode(body.length); h.getOutputStream().write(body); h.getOutputStream().close();
            }
            int code = h.getResponseCode();
            InputStream in = code >= 400 ? h.getErrorStream() : h.getInputStream();
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            if (in != null) { byte[] x = new byte[4096]; for (int n; (n = in.read(x)) > 0 && o.size() < 200_000; ) o.write(x, 0, n); }
            String t = new String(o.toByteArray(), StandardCharsets.UTF_8);
            if (code != 200) throw new Status(code, t);
            return t;
        } finally { h.disconnect(); }
    }
    static final class Status extends Exception { final int code; Status(int c, String t) { super("HTTP " + c + (t.isEmpty() ? "" : ": " + (t.length() > 80 ? t.substring(0, 80) : t))); code = c; } }

    /** code = the 6 digits on the PC screen; addr = the PC's address, or "" = look for it on prefix ("192.168.1.") → {n: keys saved} */
    static JSONObject fromPc(Context c, String code, String prefix, String addr) throws Exception {
        code = code == null ? "" : code.replaceAll("\\D", "");
        if (code.length() != 6) throw new Exception("type the 6 digits that your PC shows");
        List<String> pcs = new ArrayList<>();
        if (addr != null && !addr.trim().isEmpty()) pcs.add(addr.trim()); else pcs = open(prefix, PC, 600);
        if (pcs.isEmpty()) throw new Exception("no PC found that shows a number. Is the program on your PC still running, and is the PC on the same network as this phone? A firewall on the PC can block it too.");
        byte[] dk = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA1").generateSecret(new PBEKeySpec(code.toCharArray(), b("scan-control-sonoff"), 60000, 256)).getEncoded();
        Exception last = null;
        for (String ip : pcs) try {
            if (!Ikea.isPrivate(ip)) throw new Exception("not a home network address");
            Home.check(ip);
            byte[] r = new byte[16]; RND.nextBytes(r); String n = hex(r);
            JSONObject o = new JSONObject(http("http://" + ip + ":" + PC + "/sonoff?n=" + n + "&p=" + hex(hmac(dk, "ask:" + n)), null, 8000));
            String iv = o.getString("iv"), d = o.getString("d");
            if (!MessageDigest.isEqual(hmac(dk, "m:" + n + ":" + iv + ":" + d), unhex(o.getString("m")))) throw new Exception("the answer of the PC does not fit");
            byte[] x = unhex(d);
            for (int i = 0; i < x.length; i += 32) { byte[] s = hmac(dk, "k:" + n + ":" + iv + ":" + i / 32); for (int j = 0; j < 32 && i + j < x.length; j++) x[i + j] ^= s[j]; }
            JSONArray a = new JSONObject(new String(x, StandardCharsets.UTF_8)).getJSONArray("devs");
            List<JSONObject> l = new ArrayList<>(); for (int i = 0; i < a.length(); i++) l.add(a.getJSONObject(i));
            return new JSONObject().put("n", add(c, l));
        } catch (Status e) { last = new Exception(e.code == 403 ? "that is not the number on your PC. Look again." : e.getMessage()); }
        catch (Exception e) { last = e; }
        throw last;
    }

    /** Which addresses of this /24 have this port open? */
    private static List<String> open(String prefix, final int port, final int ms) throws Exception {
        final List<String> out = Collections.synchronizedList(new ArrayList<String>());
        if (prefix == null || !prefix.matches("\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.") || !Ikea.isPrivate(prefix + "1")) return out;
        Home.check(prefix + "1");
        ExecutorService p = Executors.newFixedThreadPool(64);
        for (int i = 1; i < 255; i++) { final String ip = prefix + i; p.execute(() -> { try (Socket s = new Socket()) { s.connect(new InetSocketAddress(ip, port), ms); out.add(ip); } catch (Exception ignored) { } }); }
        p.shutdown(); p.awaitTermination(15, TimeUnit.SECONDS);
        return out;
    }

    // ---------- mDNS: who is there, and what state ----------
    static final class Dev { String id, ip; int port = 8081; final Map<String, String> txt = new LinkedHashMap<>(); }

    private static void name(ByteArrayOutputStream o, String n) { for (String s : n.split("\\.")) { byte[] x = b(s); o.write(x.length); o.write(x, 0, x.length); } o.write(0); }
    /** names: "TYPE" = PTR question for everybody, else SRV + TXT of one Sonoff */
    private static byte[] ask(Collection<String> ids) {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        int n = 1 + ids.size() * 2;
        o.write(new byte[]{0, 0, 0, 0, 0, (byte) n, 0, 0, 0, 0, 0, 0}, 0, 12);
        name(o, TYPE); o.write(new byte[]{0, 12, (byte) 0x80, 1}, 0, 4);   // PTR, "a direct answer is fine"
        for (String id : ids) for (int t : new int[]{16, 33}) { name(o, "eWeLink_" + id + "." + TYPE); o.write(new byte[]{0, (byte) t, (byte) 0x80, 1}, 0, 4); }
        return o.toByteArray();
    }
    private static int u16(byte[] x, int i) { return (x[i] & 255) << 8 | x[i + 1] & 255; }
    private static int read(byte[] x, int at, int end, StringBuilder o) {   // a DNS name; returns where it ends
        int back = -1, hops = 0;
        while (at < end) {
            int l = x[at] & 255;
            if (l == 0) { at++; break; }
            if ((l & 0xC0) == 0xC0) { if (at + 1 >= end || ++hops > 20) return -1; if (back < 0) back = at + 2; at = (l & 63) << 8 | x[at + 1] & 255; continue; }
            if (at + 1 + l > end) return -1;
            if (o.length() > 0) o.append('.');
            o.append(new String(x, at + 1, l, StandardCharsets.UTF_8)); at += 1 + l;
        }
        return back >= 0 ? back : at;
    }
    private static final Pattern INST = Pattern.compile("(?i)^ewelink_([0-9a-z]+)\\._ewelink\\._tcp\\.local$");
    /** One answer → devices (new values win). Package visible for the PC test. */
    static void heard(byte[] x, int len, String from, Map<String, Dev> all) {
        try {
            if (len < 12 || (x[2] & 0x80) == 0) return;   // a question of somebody else
            int at = 12, q = u16(x, 4), rr = u16(x, 6) + u16(x, 8) + u16(x, 10);
            for (int i = 0; i < q; i++) { at = read(x, at, len, new StringBuilder()); if (at < 0) return; at += 4; }
            String a4 = null; Set<Dev> mine = new HashSet<>();
            for (int i = 0; i < rr && at < len; i++) {
                StringBuilder nm = new StringBuilder(); at = read(x, at, len, nm);
                if (at < 0 || at + 10 > len) break;
                int type = u16(x, at), n = u16(x, at + 8), d = at + 10; at = d + n;
                if (at > len) break;
                if (type == 1 && n == 4) a4 = (x[d] & 255) + "." + (x[d + 1] & 255) + "." + (x[d + 2] & 255) + "." + (x[d + 3] & 255);
                String inst = nm.toString();
                if (type == 12 && inst.equalsIgnoreCase(TYPE)) { StringBuilder s = new StringBuilder(); read(x, d, len, s); inst = s.toString(); }
                Matcher m = INST.matcher(inst); if (!m.find()) continue;
                Dev v = all.get(m.group(1)); if (v == null) { v = new Dev(); v.id = m.group(1); all.put(v.id, v); }
                mine.add(v);
                if (type == 33 && n > 6) { int p = u16(x, d + 4); if (p > 0) v.port = p; }
                if (type == 16) {
                    Map<String, String> t = new LinkedHashMap<>();
                    for (int k = d; k < d + n; ) { int l = x[k++] & 255; if (k + l > d + n) break; String s = new String(x, k, l, StandardCharsets.UTF_8); k += l; int e = s.indexOf('='); if (e > 0) t.put(s.substring(0, e), s.substring(e + 1)); }
                    if (t.isEmpty()) continue;
                    long was = num(v.txt.get("seq")), now = num(t.get("seq"));
                    if (v.txt.isEmpty() || now >= was || now < 3) { v.txt.clear(); v.txt.putAll(t); }
                }
            }
            for (Dev v : mine) v.ip = Ikea.isPrivate(from) || a4 == null ? from : a4;
        } catch (Exception ignored) { }
    }
    private static long num(String s) { try { return Long.parseLong(s); } catch (Exception e) { return -1; } }

    /** Ask and listen. direct = known addresses (also asked straight), want = stop as soon as all these have told their state */
    static Map<String, Dev> gather(Collection<String> direct, Set<String> want, int ms) throws Exception {
        Map<String, Dev> all = new LinkedHashMap<>();
        List<DatagramSocket> socks = new ArrayList<>(); List<NetworkInterface> nets = new ArrayList<>();
        InetAddress group = InetAddress.getByName("224.0.0.251");
        for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) try {
            if (!ni.isUp() || ni.isLoopback() || !ni.supportsMulticast() || ni.getName().startsWith("tun") || ni.getName().startsWith("rmnet")) continue;
            for (InterfaceAddress a : ni.getInterfaceAddresses()) if (a.getAddress() instanceof Inet4Address && Ikea.isPrivate(a.getAddress().getHostAddress())) { nets.add(ni); break; }
        } catch (Exception ignored) { }
        MulticastSocket in = null;   // on 5353 itself: hears every answer and what the Sonoffs call out. Not always allowed, then only the direct answers
        try { in = new MulticastSocket(null); in.setReuseAddress(true); in.bind(new InetSocketAddress(MDNS)); for (NetworkInterface ni : nets) try { in.joinGroup(new InetSocketAddress(group, MDNS), ni); } catch (Exception ignored) { } socks.add(in); }
        catch (Exception e) { if (in != null) in.close(); in = null; }
        MulticastSocket own = new MulticastSocket(0); socks.add(own);
        try {
            for (DatagramSocket s : socks) s.setSoTimeout(25);
            own.setTimeToLive(255); if (in != null) in.setTimeToLive(255);
            byte[] q = ask(want.size() > 6 ? Collections.<String>emptySet() : want), buf = new byte[9000];
            long t0 = System.currentTimeMillis(); int round = 0; final int[] at = {0, 350, 900, 1800, 3000};
            while (System.currentTimeMillis() - t0 < ms) {
                if (round < at.length && System.currentTimeMillis() - t0 >= at[round]) {
                    round++;
                    for (NetworkInterface ni : nets) for (DatagramSocket s : socks) try { ((MulticastSocket) s).setNetworkInterface(ni); s.send(new DatagramPacket(q, q.length, group, MDNS)); } catch (Exception ignored) { }
                    for (String ip : direct) try { own.send(new DatagramPacket(q, q.length, InetAddress.getByName(ip), MDNS)); } catch (Exception ignored) { }
                    Set<String> half = new HashSet<>(); for (Dev v : all.values()) if (v.txt.isEmpty()) half.add(v.id);   // only a name so far: ask that one for its state
                    if (!half.isEmpty()) { byte[] h = ask(half); for (Dev v : all.values()) if (half.contains(v.id) && v.ip != null) try { own.send(new DatagramPacket(h, h.length, InetAddress.getByName(v.ip), MDNS)); if (in != null) in.send(new DatagramPacket(h, h.length, group, MDNS)); } catch (Exception ignored) { } }
                }
                for (DatagramSocket s : socks) try { DatagramPacket p = new DatagramPacket(buf, buf.length); s.receive(p); heard(buf, p.getLength(), p.getAddress().getHostAddress(), all); }
                catch (SocketTimeoutException ignored) { } catch (java.io.IOException ignored) { }
                if (!want.isEmpty()) { boolean ok = true; for (String id : want) { Dev v = all.get(id); if (v == null || v.txt.isEmpty()) { ok = false; break; } } if (ok) break; }
            }
        } finally { for (DatagramSocket s : socks) s.close(); }
        return all;
    }

    // ---------- the state, unscrambled ----------
    private static byte[] aes(int mode, String key, byte[] iv, byte[] x) throws Exception {
        Cipher c = Cipher.getInstance("AES/CBC/PKCS5Padding");
        c.init(mode, new SecretKeySpec(MessageDigest.getInstance("MD5").digest(b(key)), "AES"), new IvParameterSpec(iv));
        return c.doFinal(x);
    }
    /** {id, ip, port, ty, enc, S: state} or {…, err: "key" | "badkey" | "text"} */
    static JSONObject tell(Dev v, String key) throws Exception {
        boolean enc = "true".equals(v.txt.get("encrypt"));
        JSONObject o = new JSONObject().put("id", v.id).put("ip", v.ip).put("port", v.port).put("ty", v.txt.containsKey("type") ? v.txt.get("type") : "").put("enc", enc);
        StringBuilder d = new StringBuilder(); for (int i = 1; i <= 4; i++) if (v.txt.get("data" + i) != null) d.append(v.txt.get("data" + i));
        if (d.length() == 0) return o.put("err", "text");
        String t = d.toString();
        if (enc) {
            if (key.isEmpty()) return o.put("err", "key");
            try { t = new String(aes(Cipher.DECRYPT_MODE, key, Base64.decode(v.txt.get("iv"), Base64.DEFAULT), Base64.decode(t, Base64.DEFAULT)), StandardCharsets.UTF_8); }
            catch (Exception e) { return o.put("err", "badkey"); }
            int e = t.lastIndexOf('}'); if (e > 0) t = t.substring(0, e + 1);
        }
        JSONObject s;
        try { s = new JSONObject(t); } catch (Exception e) { return o.put("err", enc ? "badkey" : "text"); }
        for (String p : PRIVATE) s.remove(p);
        return o.put("S", s);
    }

    /** Read saved Sonoffs: [{id, ip}] → {devs: [tell()]}. One that does not answer is missing in the list. */
    static JSONObject read(Context c, JSONArray l) throws Exception {
        Set<String> want = new HashSet<>(), ips = new HashSet<>(); Home.Away away = null;
        for (int i = 0; i < l.length(); i++) {
            JSONObject o = l.getJSONObject(i); String ip = o.optString("ip"), id = o.optString("id");
            if (!okId(id) || !Ikea.isPrivate(ip)) continue;
            try { Home.check(ip); ips.add(ip); want.add(id); } catch (Home.Away e) { away = e; }
        }
        if (want.isEmpty()) { if (away != null) throw away; return new JSONObject().put("devs", new JSONArray()); }
        JSONArray out = new JSONArray(); Map<String, Dev> m = gather(ips, want, 2600);
        for (String id : want) { Dev v = m.get(id); if (v != null && !v.txt.isEmpty()) out.put(tell(v, key(c, id))); }
        return new JSONObject().put("devs", out);
    }

    /** Search. prefix = "192.168.1.", addr = one address typed by the user or "" */
    static JSONObject find(Context c, String prefix, String addr) throws Exception {
        List<String> ips = new ArrayList<>();
        if (addr != null && !addr.trim().isEmpty()) { if (!Ikea.isPrivate(addr.trim())) throw new Exception("not a home network address"); Home.check(addr.trim()); ips.add(addr.trim()); }
        Map<String, Dev> m = gather(ips, Collections.<String>emptySet(), ips.isEmpty() ? 4200 : 2500);
        int knock = 0;
        if (ips.isEmpty()) {   // phones or routers that lose these calls: knock on every door and ask there
            List<String> o = open(prefix, 8081, 500); for (Dev v : m.values()) if (!v.txt.isEmpty()) o.remove(v.ip);
            knock = o.size();
            if (!o.isEmpty()) for (Map.Entry<String, Dev> e : gather(o, Collections.<String>emptySet(), 2500).entrySet()) if (!m.containsKey(e.getKey()) || m.get(e.getKey()).txt.isEmpty()) m.put(e.getKey(), e.getValue());
        }
        JSONArray out = new JSONArray();
        for (Dev v : m.values()) if (v.ip != null && !v.txt.isEmpty() && (ips.isEmpty() || ips.contains(v.ip))) out.put(tell(v, key(c, v.id)));
        return new JSONObject().put("devs", out).put("knock", knock);
    }

    /** 29.43: the message as text, exactly like the one that works from a PC. Android's own JSON writes "/" as "\\/", and a real BASIC R4
     *  can't read that: "HTTP 500 Failed to exec handler" (our data and iv are base64, so there is nearly always a "/" in them) */
    static String text(String id, String key, JSONObject p) throws Exception {
        String d = p.toString().replace("\\/", "/"), h = "{\"sequence\": \"" + System.currentTimeMillis() + "\", \"deviceid\": \"" + id + "\", \"selfApikey\": \"123\", \"data\": ";
        if (key.isEmpty()) return h + d + "}";
        byte[] iv = new byte[16]; RND.nextBytes(iv);
        return h + "\"" + Base64.encodeToString(aes(Cipher.ENCRYPT_MODE, key, iv, b(d)), Base64.NO_WRAP) + "\", \"encrypt\": true, \"iv\": \"" + Base64.encodeToString(iv, Base64.NO_WRAP) + "\"}";
    }
    /** One question to the Sonoff's own small web server: head and body in one go, a new connection each time */
    private static String post(String ip, int port, String cmd, String body) throws Exception {
        try (Socket s = new Socket()) {
            s.connect(new InetSocketAddress(ip, port), 3000); s.setSoTimeout(5000); s.setTcpNoDelay(true);
            byte[] x = b(body), h = b("POST /zeroconf/" + cmd + " HTTP/1.1\r\nHost: " + ip + ":" + port + "\r\nConnection: close\r\nAccept: */*\r\nUser-Agent: ScanControl\r\nContent-Length: " + x.length + "\r\nContent-Type: application/json\r\n\r\n");
            ByteArrayOutputStream o = new ByteArrayOutputStream(); o.write(h, 0, h.length); o.write(x, 0, x.length);
            s.getOutputStream().write(o.toByteArray()); s.getOutputStream().flush();
            InputStream in = s.getInputStream(); o.reset(); byte[] buf = new byte[4096]; int head = -1, need = -1; String t = "";
            while (o.size() < 100_000) {
                int n; try { n = in.read(buf); } catch (SocketTimeoutException e) { if (head < 0) throw e; break; }
                if (n < 0) break;
                o.write(buf, 0, n); t = new String(o.toByteArray(), StandardCharsets.ISO_8859_1);
                if (head < 0 && (head = t.indexOf("\r\n\r\n")) >= 0) { Matcher m = Pattern.compile("(?i)\r\ncontent-length:\\s*(\\d+)").matcher(t.substring(0, head)); if (m.find()) need = head + 4 + Integer.parseInt(m.group(1)); }
                if (head >= 0 && need >= 0 && t.length() >= need) break;
            }
            Matcher m = Pattern.compile("^HTTP/1\\.\\d (\\d{3})").matcher(t);
            if (head < 0 || !m.find()) throw new java.io.IOException("hung up");
            int code = Integer.parseInt(m.group(1)); t = new String(o.toByteArray(), head + 4, o.size() - head - 4, StandardCharsets.UTF_8);
            if (code != 200) throw new Status(code, t.trim());
            int a = t.indexOf('{'), z = t.lastIndexOf('}');   // also when it comes in chunks
            return a >= 0 && z > a ? t.substring(a, z + 1) : t;
        }
    }

    /** One command: cmd = switch | switches | pulse | pulses, p = {"switches":[…]}. enc = false: DIY mode */
    static void send(Context c, String id, String ip, int port, boolean enc, String cmd, JSONObject p) throws Exception {
        if (!okId(id)) throw new Exception("which Sonoff?");
        if (!cmd.matches("switch|switches|pulse|pulses")) throw new Exception("not allowed: " + cmd);
        if (!Ikea.isPrivate(ip)) throw new Exception("not a home network address");
        Home.check(ip);
        String key = enc ? key(c, id) : "";
        if (enc && key.isEmpty()) throw new Exception("no key for this Sonoff yet (☰ › Sonoff)");
        Exception last = null;
        synchronized (("ewe" + id).intern()) {   // it takes one question at a time
            for (int n = 0; n < 7; n++) {
                String t;
                try { t = post(ip, port > 0 && port < 65536 ? port : 8081, cmd, text(id, key, p)); }
                catch (Status e) {
                    if (e.code >= 500 && n < 3) { last = e; Thread.sleep(300); continue; }   // it could not read it: once more, scrambled anew
                    throw new Exception((e.code == 404 ? "the Sonoff does not know this command (" : "the Sonoff can't handle this command (") + e.getMessage() + ")");
                }
                catch (java.net.ConnectException | SocketTimeoutException | java.net.NoRouteToHostException e) { if (n >= 1) throw new Exception("no answer from the Sonoff"); last = e; continue; }
                catch (java.io.IOException e) { last = e; Thread.sleep(250); continue; }   // busy: it hangs up. Ask again
                int err; try { err = new JSONObject(t).optInt("error", -1); } catch (Exception e) { throw new Exception("strange answer from the Sonoff"); }
                if (err == 0) return;
                throw new Exception(err == 400 || err == 401 || err == 422 ? "the Sonoff refuses it (error " + err + "). Paired again in the eWeLink app? Then get the key again." : "the Sonoff says error " + err);
            }
        }
        throw new Exception("the Sonoff keeps hanging up" + (last == null ? "" : " (" + last.getClass().getSimpleName() + ")"));
    }

    /** On / off for the outlets o ([0], or null for the old kind with one 'switch'). on = null: the other way round */
    static void power(Context c, String id, String ip, int port, boolean enc, JSONArray o, Boolean on) throws Exception {
        if (on == null) {
            JSONArray r = read(c, new JSONArray().put(new JSONObject().put("id", id).put("ip", ip))).getJSONArray("devs");
            JSONObject s = r.length() == 0 ? null : r.getJSONObject(0).optJSONObject("S");
            if (s == null) throw new Exception("no answer from the Sonoff");
            on = !isOn(s, o);
        }
        String v = on ? "on" : "off";
        if (o == null) { send(c, id, ip, port, enc, "switch", new JSONObject().put("switch", v)); return; }
        JSONArray l = new JSONArray(); for (int i = 0; i < o.length(); i++) l.put(new JSONObject().put("outlet", o.getInt(i)).put("switch", v));
        send(c, id, ip, port, enc, "switches", new JSONObject().put("switches", l));
    }
    static boolean isOn(JSONObject s, JSONArray o) {
        if (o == null) return "on".equals(s.optString("switch"));
        JSONArray l = s.optJSONArray("switches"); if (l == null) return false;
        for (int i = 0; i < l.length(); i++) { JSONObject x = l.optJSONObject(i); if (x == null || !"on".equals(x.optString("switch"))) continue; for (int j = 0; j < o.length(); j++) if (o.optInt(j) == x.optInt("outlet", i)) return true; }
        return false;
    }

    private Ewe() { }
}
