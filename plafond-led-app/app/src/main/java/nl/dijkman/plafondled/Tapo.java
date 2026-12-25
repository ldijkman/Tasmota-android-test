package nl.dijkman.plafondled;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.zip.CRC32;

import javax.crypto.Cipher;
import javax.crypto.spec.IvParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * TP-Link Tapo and Kasa plugs, switches and bulbs on the home Wi-Fi (test 29.08). No cloud:
 *  - "klap" (Tapo, and Kasa with newer firmware): http port 80, /app/handshake1 + /app/handshake2 prove that both sides
 *    know the TP-Link account email + password (hashed), then every message is AES-128-CBC encrypted and signed
 *    (/app/request?seq=N). Done like python-kasa's KlapTransport (v1: md5, Kasa) and KlapTransportV2 (sha1+sha256, Tapo).
 *    Tapo messages: {"method":"get_device_info"|"set_device_info"|"get_energy_usage", "params":{…}}.
 *    Kasa messages: {"system":{"get_sysinfo":{}}} etc.
 *  - the older Tapo login "AES" (29.23, e.g. a P110 with firmware 1.2.3 and older), also http port 80, also called "klap" in the
 *    page (this class finds out itself which one a device talks): /app {"method":"handshake"} with our RSA key, the device sends
 *    back an AES key, then "securePassthrough" messages: first login_device (gives a token), then the same Tapo messages.
 *    Done like python-kasa's AesTransport.
 *  - "TPAP" (new firmware, e.g. P110 1.4): not possible; the device answers but refuses = BlockedException, unless
 *    "Third-Party Compatibility" is on in the Tapo app.
 *  - "xor" (older Kasa): tcp port 9999, 4-byte length + the JSON "encrypted" with the autokey 171. No password.
 * Search (after 29.24): besides the port sweep also TP-Link's own UDP question (ports 20002 + 20004, like python-kasa's
 *    _AesDiscoveryQuery). Every device answers with its model and the login it wants (AES, KLAP, TPAP), without a password.
 * The email and password stay here (app-private prefs "tapo"), never in the page. Only home network addresses.
 */
final class Tapo {
    private static final SecureRandom RND = new SecureRandom();
    private static final String UUID_STR = Base64.encodeToString(UUID.randomUUID().toString().getBytes(StandardCharsets.UTF_8), Base64.NO_WRAP);
    private static volatile String USER = null, PASS = null;
    private static volatile boolean loaded = false;

    private static SharedPreferences prefs(Context c) { return c.getApplicationContext().getSharedPreferences("tapo", Context.MODE_PRIVATE); }

    static void load(Context c) {
        if (loaded) return;
        loaded = true;
        SharedPreferences p = prefs(c);
        String u = p.getString("u", ""), w = p.getString("p", "");
        USER = u.isEmpty() ? null : u;
        PASS = u.isEmpty() ? null : w;
    }

    static boolean hasCreds(Context c) { load(c); return USER != null; }

    /** The TP-Link account (the one used in the Tapo / Kasa app). Empty email = remove. ok | removed | bad */
    static String setCreds(Context c, String email, String pw) {
        load(c);
        String u = email == null ? "" : email.trim();
        if (u.isEmpty()) { prefs(c).edit().clear().apply(); USER = null; PASS = null; synchronized (SESS) { SESS.clear(); BAD.clear(); } return "removed"; }
        if (!u.contains("@") || u.length() > 120 || pw == null || pw.isEmpty() || pw.length() > 120) return "bad";
        prefs(c).edit().putString("u", u).putString("p", pw).apply();
        USER = u; PASS = pw;
        synchronized (SESS) { SESS.clear(); BAD.clear(); }
        return "ok";
    }

    // ---------- hashes ----------
    private static byte[] dig(String alg, byte[]... parts) throws Exception {
        MessageDigest d = MessageDigest.getInstance(alg);
        for (byte[] p : parts) d.update(p);
        return d.digest();
    }
    private static byte[] b(String s) { return (s == null ? "" : s).getBytes(StandardCharsets.UTF_8); }
    private static byte[] cat(byte[]... parts) {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        for (byte[] p : parts) o.write(p, 0, p.length);
        return o.toByteArray();
    }
    /** v1 (Kasa): md5(md5(user) + md5(pass)); v2 (Tapo): sha256(sha1(user) + sha1(pass)) */
    private static byte[] authHash(int v, String u, String p) throws Exception {
        return v == 1 ? dig("MD5", dig("MD5", b(u)), dig("MD5", b(p))) : dig("SHA-256", dig("SHA-1", b(u)), dig("SHA-1", b(p)));
    }

    // ---------- one KLAP session per address ----------
    private static final class Sess {
        String cookie; byte[] key, iv, sig; int seq; long until; int ver; String who;
        String token;   // older "AES" login: not null
    }
    private static final Map<String, Sess> SESS = new HashMap<>();
    private static final Map<String, Long> BAD = new HashMap<>();   // login refused: ask again after 5 minutes, not every 15 s

    private static final class Res { int code; byte[] body; String cookie; }

    private static Res post(String ip, String path, byte[] body, String cookie, int timeout) throws Exception { return post(ip, path, body, cookie, timeout, false); }

    private static Res post(String ip, String path, byte[] body, String cookie, int timeout, boolean json) throws Exception {
        HttpURLConnection h = (HttpURLConnection) new URL("http://" + ip + ":80" + path).openConnection();
        try {
            h.setConnectTimeout(timeout); h.setReadTimeout(timeout);
            h.setRequestMethod("POST"); h.setDoOutput(true); h.setUseCaches(false);
            h.setRequestProperty("Content-Type", json ? "application/json" : "application/octet-stream");
            if (json) { h.setRequestProperty("requestByApp", "true"); h.setRequestProperty("Accept", "application/json"); }
            if (cookie != null) h.setRequestProperty("Cookie", cookie);
            h.setFixedLengthStreamingMode(body.length);
            try (OutputStream o = h.getOutputStream()) { o.write(body); }
            Res r = new Res();
            r.code = h.getResponseCode();
            String sc = h.getHeaderField("Set-Cookie");
            if (sc != null) {
                for (String part : sc.split(";")) { String t = part.trim(); if (t.startsWith("TP_SESSIONID=")) r.cookie = t; else if (t.startsWith("SESSIONID=")) r.cookie = "TP_" + t; }
            }
            InputStream in = r.code >= 400 ? h.getErrorStream() : h.getInputStream();
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            if (in != null) { byte[] buf = new byte[4096]; int n; while ((n = in.read(buf)) > 0 && o.size() < 200000) o.write(buf, 0, n); in.close(); }
            r.body = o.toByteArray();
            return r;
        } finally { h.disconnect(); }
    }

    private static Sess handshake(String ip) throws Exception {
        byte[] local = new byte[16]; RND.nextBytes(local);
        Res r1 = post(ip, "/app/handshake1", local, null, 4000);
        if (r1.code != 200 || r1.body.length != 48) return aesLogin(ip);   // older firmware (or a device that refuses us)
        byte[] remote = Arrays.copyOfRange(r1.body, 0, 16), server = Arrays.copyOfRange(r1.body, 16, 48);
        // which account does the device know? the user's, blank, or the factory test account
        List<Object[]> cand = new ArrayList<>();
        if (USER != null) { cand.add(new Object[]{2, USER, PASS, "account"}); cand.add(new Object[]{1, USER, PASS, "account"}); }
        cand.add(new Object[]{2, "", "", "blank"}); cand.add(new Object[]{1, "", "", "blank"});
        cand.add(new Object[]{2, "test@tp-link.net", "test", "default"}); cand.add(new Object[]{1, "kasa@tp-link.net", "kasaSetup", "default"});
        for (Object[] c : cand) {
            int v = (Integer) c[0];
            byte[] ah = authHash(v, (String) c[1], (String) c[2]);
            byte[] want = v == 1 ? dig("SHA-256", local, ah) : dig("SHA-256", local, remote, ah);
            if (!MessageDigest.isEqual(want, server)) continue;
            byte[] h2 = v == 1 ? dig("SHA-256", remote, ah) : dig("SHA-256", remote, local, ah);
            Res r2 = post(ip, "/app/handshake2", h2, r1.cookie, 4000);
            if (r2.code != 200) throw new Exception("handshake2 " + r2.code);
            Sess s = new Sess();
            s.cookie = r1.cookie; s.ver = v; s.who = (String) c[3];
            byte[] ls = cat(local, remote, ah);
            s.key = Arrays.copyOf(dig("SHA-256", b("lsk"), ls), 16);
            byte[] iv = dig("SHA-256", b("iv"), ls);
            s.iv = Arrays.copyOf(iv, 12);
            s.seq = ((iv[28] & 0xff) << 24) | ((iv[29] & 0xff) << 16) | ((iv[30] & 0xff) << 8) | (iv[31] & 0xff);
            s.sig = Arrays.copyOf(dig("SHA-256", b("ldk"), ls), 28);
            s.until = System.currentTimeMillis() + 20 * 3600_000L;
            return s;
        }
        throw new AuthException();
    }

    static final class AuthException extends Exception {
        AuthException() { super("the TP-Link email or password is wrong (or not saved yet)"); }
    }

    /** The device is a TP-Link device, but its (new) firmware lets no other app in */
    static final class BlockedException extends Exception {
        BlockedException() { super("this TP-Link device blocks other apps (new firmware). In the Tapo app: Me > Third-Party Services > Third-Party Compatibility on"); }
    }

    // ---------- the older "AES" login ----------
    private static KeyPair rsa;
    private static synchronized KeyPair rsa() throws Exception {
        if (rsa == null) { KeyPairGenerator g = KeyPairGenerator.getInstance("RSA"); g.initialize(1024); rsa = g.generateKeyPair(); }   // 1024: what these devices speak
        return rsa;
    }
    private static String b64(byte[] x) { return Base64.encodeToString(x, Base64.NO_WRAP); }
    private static String hex(byte[] x) { StringBuilder o = new StringBuilder(); for (byte v : x) o.append(String.format("%02x", v & 0xff)); return o.toString(); }

    /** Step 1. Answers the device's JSON, or null when this is not a TP-Link device. The JSON is written by hand: Android's JSONObject writes "/" as "\/" */
    private static JSONObject aesHello(String ip, Sess s) throws Exception {
        String pem = "-----BEGIN PUBLIC KEY-----\\n" + b64(rsa().getPublic().getEncoded()) + "\\n-----END PUBLIC KEY-----\\n";
        Res r = post(ip, "/app", b("{\"method\":\"handshake\",\"params\":{\"key\":\"" + pem + "\"}}"), null, 4000, true);
        if (r.code != 200) return null;
        s.cookie = r.cookie;
        try { JSONObject j = new JSONObject(new String(r.body, StandardCharsets.UTF_8)); return j.has("error_code") ? j : null; }
        catch (Exception e) { return null; }
    }

    private static Sess aesLogin(String ip) throws Exception {
        List<String[]> cand = new ArrayList<>();
        if (USER != null) { cand.add(new String[]{"2", USER, PASS, "account"}); cand.add(new String[]{"1", USER, PASS, "account"}); }
        cand.add(new String[]{"2", "test@tp-link.net", "test", "default"});
        for (String[] c : cand) {   // after a refused login the device wants a new handshake
            Sess s = new Sess();
            JSONObject j = aesHello(ip, s);
            if (j == null) throw new Exception("not a TP-Link device");
            JSONObject res = j.optJSONObject("result");
            if (j.optInt("error_code", -1) != 0 || res == null || !res.has("key")) throw new BlockedException();
            Cipher rc = Cipher.getInstance("RSA/ECB/PKCS1Padding");
            rc.init(Cipher.DECRYPT_MODE, rsa().getPrivate());
            byte[] k = rc.doFinal(Base64.decode(res.getString("key"), Base64.DEFAULT));
            if (k.length < 32) throw new Exception("bad handshake");
            s.key = Arrays.copyOf(k, 16); s.iv = Arrays.copyOfRange(k, 16, 32); s.token = ""; s.who = c[3];
            boolean v2 = "2".equals(c[0]);
            String un = b64(b(hex(dig("SHA-1", b(c[1]))))), pw = v2 ? b64(b(hex(dig("SHA-1", b(c[2]))))) : b64(b(c[2]));
            JSONObject a = new JSONObject(aesOnce(ip, s, b("{\"method\":\"login_device\",\"params\":{\"" + (v2 ? "password2" : "password") + "\":\"" + pw + "\",\"username\":\"" + un
                + "\"},\"request_time_milis\":" + System.currentTimeMillis() + "}")));
            JSONObject ok = a.optJSONObject("result");
            if (a.optInt("error_code", -1) != 0 || ok == null || ok.optString("token").isEmpty()) continue;
            s.token = ok.getString("token");
            s.until = System.currentTimeMillis() + 20 * 3600_000L;
            return s;
        }
        throw new AuthException();
    }

    private static String aesOnce(String ip, Sess s, byte[] msg) throws Exception {
        synchronized (s) {
            Cipher ci = Cipher.getInstance("AES/CBC/PKCS5Padding");
            ci.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(s.key, "AES"), new IvParameterSpec(s.iv));
            Res r = post(ip, s.token.isEmpty() ? "/app" : "/app?token=" + s.token, b("{\"method\":\"securePassthrough\",\"params\":{\"request\":\"" + b64(ci.doFinal(msg)) + "\"}}"), s.cookie, 5000, true);
            if (r.code != 200) throw new IllegalStateException("session " + r.code);
            JSONObject j = new JSONObject(new String(r.body, StandardCharsets.UTF_8));
            if (j.optInt("error_code", -1) != 0) throw new IllegalStateException("session " + j.optInt("error_code", -1));   // 9999 = ran out
            String x = j.getJSONObject("result").getString("response");
            if (x.startsWith("{")) return x;
            Cipher de = Cipher.getInstance("AES/CBC/PKCS5Padding");
            de.init(Cipher.DECRYPT_MODE, new SecretKeySpec(s.key, "AES"), new IvParameterSpec(s.iv));
            return new String(de.doFinal(Base64.decode(x, Base64.DEFAULT)), StandardCharsets.UTF_8);
        }
    }

    private static byte[] seqB(int seq) { return new byte[]{(byte) (seq >> 24), (byte) (seq >> 16), (byte) (seq >> 8), (byte) seq}; }

    private static String klapOnce(String ip, Sess s, byte[] msg) throws Exception {
        if (s.token != null) return aesOnce(ip, s, msg);
        synchronized (s) {
            s.seq++;
            byte[] sq = seqB(s.seq), ivs = cat(s.iv, sq);
            Cipher ci = Cipher.getInstance("AES/CBC/PKCS5Padding");
            ci.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(s.key, "AES"), new IvParameterSpec(ivs));
            byte[] ct = ci.doFinal(msg);
            byte[] body = cat(dig("SHA-256", s.sig, sq, ct), ct);
            Res r = post(ip, "/app/request?seq=" + s.seq, body, s.cookie, 5000);
            if (r.code != 200 || r.body.length <= 32) throw new IllegalStateException("session " + r.code);
            Cipher de = Cipher.getInstance("AES/CBC/PKCS5Padding");
            de.init(Cipher.DECRYPT_MODE, new SecretKeySpec(s.key, "AES"), new IvParameterSpec(ivs));
            return new String(de.doFinal(r.body, 32, r.body.length - 32), StandardCharsets.UTF_8);
        }
    }

    private static Sess sess(String ip, boolean fresh) throws Exception {
        Sess s;
        synchronized (SESS) { s = SESS.get(ip); if (fresh || (s != null && System.currentTimeMillis() > s.until)) { SESS.remove(ip); s = null; }
            Long t = BAD.get(ip); if (s == null && !fresh && t != null && System.currentTimeMillis() - t < 300_000L) throw new AuthException(); }
        if (s != null) return s;
        try { s = handshake(ip); }
        catch (AuthException e) { synchronized (SESS) { BAD.put(ip, System.currentTimeMillis()); } throw e; }
        synchronized (SESS) { SESS.put(ip, s); BAD.remove(ip); }
        return s;
    }

    /** Tapo messages ({"method":…}) get request_time_milis and terminal_uuid, like the Tapo app sends them */
    private static String stamp(String json) {
        try {
            JSONObject o = new JSONObject(json);
            if (o.has("method")) {
                if (!o.has("request_time_milis")) o.put("request_time_milis", System.currentTimeMillis());
                if (!o.has("terminal_uuid")) o.put("terminal_uuid", UUID_STR);
                return o.toString();
            }
        } catch (Exception ignored) { }
        return json;
    }

    static void check(String ip) throws Exception {
        if (!Ikea.isPrivate(ip)) throw new Exception("not a home network address");
        Home.check(ip);
    }

    /** One message to one device. proto = klap | xor. Returns the device's JSON answer as text. */
    static String request(Context c, String ip, String proto, String json) throws Exception {
        load(c);
        check(ip);
        if ("xor".equals(proto)) return xor(ip, json, 4000);
        byte[] msg = b(stamp(json));
        try { return klapOnce(ip, sess(ip, false), msg); }
        catch (AuthException | BlockedException e) { throw e; }
        catch (Exception e) { return klapOnce(ip, sess(ip, true), msg); }   // session ran out (403) or the device restarted: once more
    }

    // ---------- older Kasa: tcp 9999 ----------
    static String xor(String ip, String json, int timeout) throws Exception {
        byte[] p = b(json), e = new byte[p.length];
        int k = 171;
        for (int i = 0; i < p.length; i++) { k = k ^ (p[i] & 0xff); e[i] = (byte) k; }
        try (Socket s = new Socket()) {
            s.connect(new InetSocketAddress(ip, 9999), timeout);
            s.setSoTimeout(timeout);
            OutputStream o = s.getOutputStream();
            o.write(seqB(e.length)); o.write(e); o.flush();
            DataInputStream in = new DataInputStream(s.getInputStream());
            int n = in.readInt();
            if (n < 0 || n > 200000) throw new Exception("bad answer");
            byte[] r = new byte[n]; in.readFully(r);
            byte[] out = new byte[n]; k = 171;
            for (int i = 0; i < n; i++) { int c = r[i] & 0xff; out[i] = (byte) (k ^ c); k = c; }
            return new String(out, StandardCharsets.UTF_8);
        }
    }

    private static boolean open(String ip, int port, int ms) {
        try (Socket s = new Socket()) { s.connect(new InetSocketAddress(ip, port), ms); return true; } catch (Exception e) { return false; }
    }

    /** One device by address: {ip, p, auth, f, info} or null when it is not a TP-Link device */
    static JSONObject probe(Context c, String ip) {
        load(c);
        JSONObject o = new JSONObject();
        try {
            check(ip);
            o.put("ip", ip);
            if (open(ip, 80, 900)) {
                try {
                    Sess s = sess(ip, true);
                    o.put("p", "klap"); o.put("auth", true); o.put("who", s.who); o.put("enc", s.token != null ? "aes" : "klap");
                    String a = klapOnce(ip, s, b(stamp("{\"method\":\"get_device_info\"}")));
                    JSONObject j = new JSONObject(a);
                    if (j.optInt("error_code", -1) == 0 && j.has("result")) { o.put("f", "tapo"); o.put("info", j.getJSONObject("result")); return o; }
                    a = klapOnce(ip, s, b("{\"system\":{\"get_sysinfo\":{}}}"));
                    j = new JSONObject(a);
                    o.put("f", "kasa"); o.put("info", j.getJSONObject("system").getJSONObject("get_sysinfo"));
                    return o;
                } catch (AuthException e) { o.put("p", "klap"); o.put("auth", false); return o; }
                catch (BlockedException e) { if (!open(ip, 9999, 900)) { o.put("p", "klap"); o.put("auth", false); o.put("blocked", true); return o; } }
                catch (Exception ignored) { }
            }
            if (open(ip, 9999, 900)) {
                JSONObject j = new JSONObject(xor(ip, "{\"system\":{\"get_sysinfo\":{}}}", 3000));
                o.put("p", "xor"); o.put("auth", true); o.put("f", "kasa");
                o.put("info", j.getJSONObject("system").getJSONObject("get_sysinfo"));
                return o;
            }
        } catch (Exception ignored) { }
        return null;
    }

    // ---------- TP-Link's own search question (UDP) ----------
    private static byte[] ask;
    /** 16-byte header (version 2, probe, length, flags 17, a random number, CRC32) + {"params":{"rsa_key": a public key}} */
    private static synchronized byte[] ask() throws Exception {
        if (ask != null) return ask;
        KeyPairGenerator g = KeyPairGenerator.getInstance("RSA"); g.initialize(2048);
        String k = b64(g.generateKeyPair().getPublic().getEncoded());
        StringBuilder pem = new StringBuilder("-----BEGIN PUBLIC KEY-----\\n");
        for (int i = 0; i < k.length(); i += 64) pem.append(k, i, Math.min(k.length(), i + 64)).append("\\n");
        byte[] body = b("{\"params\":{\"rsa_key\":\"" + pem + "-----END PUBLIC KEY-----\\n\"}}");
        byte[] ser = new byte[4]; RND.nextBytes(ser);
        byte[] q = cat(new byte[]{2, 0, 0, 1, (byte) (body.length >> 8), (byte) body.length, 17, 0}, ser, seqB(0x5A6B7C8D), body);
        CRC32 c = new CRC32(); c.update(q);
        System.arraycopy(seqB((int) c.getValue()), 0, q, 12, 4);
        return ask = q;
    }

    /** Asks these addresses (broadcast or one device) for ms: ip -> {adv: AES|KLAP|TPAP, mod, typ}. Plugs, lamps, hubs, cameras; no routers */
    static Map<String, JSONObject> udp(List<InetAddress> to, int ms) {
        Map<String, JSONObject> out = new HashMap<>();
        try (DatagramSocket s = new DatagramSocket()) {
            s.setBroadcast(true); s.setSoTimeout(200);
            byte[] q = ask(), buf = new byte[8192];
            long t0 = System.currentTimeMillis(), next = t0;
            int round = 0;
            while (System.currentTimeMillis() - t0 < ms) {
                if (round < 3 && System.currentTimeMillis() >= next) {
                    round++; next += ms / 4;
                    for (InetAddress a : to) for (int port : new int[]{20002, 20004}) {
                        try { s.send(new DatagramPacket(q, q.length, a, port)); } catch (Exception ignored) { }
                    }
                }
                DatagramPacket p = new DatagramPacket(buf, buf.length);
                try { s.receive(p); } catch (SocketTimeoutException e) { continue; } catch (Exception e) { continue; }   // "port unreachable" comes here too
                String ip = p.getAddress().getHostAddress();
                if (p.getLength() < 18 || !Ikea.isPrivate(ip) || out.containsKey(ip)) continue;
                try {
                    JSONObject r = new JSONObject(new String(buf, 16, p.getLength() - 16, StandardCharsets.UTF_8)).getJSONObject("result");
                    String typ = r.optString("device_type");
                    if (!typ.startsWith("SMART.") && !typ.startsWith("IOT.")) continue;
                    JSONObject m = r.optJSONObject("mgt_encrypt_schm"), e = r.optJSONObject("encrypt_info");
                    String adv = m == null ? "" : m.optString("encrypt_type");
                    if (adv.isEmpty() && e != null) adv = e.optString("sym_schm");
                    out.put(ip, new JSONObject().put("adv", adv).put("mod", r.optString("device_model")).put("typ", typ));
                } catch (Exception ignored) { }
            }
        } catch (Exception ignored) { }
        return out;
    }

    /** The probe answer + what the device said itself; a device that only answered the UDP question counts too */
    private static JSONObject both(String ip, JSONObject o, JSONObject u) {
        if (u == null) return o;
        try {
            if (o == null) { o = new JSONObject().put("ip", ip).put("p", "klap").put("auth", false).put("quiet", true); if ("TPAP".equals(u.optString("adv"))) o.put("blocked", true); }
            for (String k : new String[]{"adv", "mod", "typ"}) o.put(k, u.optString(k));
        } catch (Exception ignored) { }
        return o;
    }

    /** One address, for "Add" and the Test button */
    static JSONObject one(Context c, String ip) {
        Map<String, JSONObject> u = new HashMap<>();
        try { check(ip); u = udp(Collections.singletonList(InetAddress.getByName(ip)), 1200); } catch (Exception ignored) { }
        return both(ip, probe(c, ip), u.get(ip));
    }

    /** All TP-Link devices in prefix (e.g. "192.168.1."): a quick port check, then probe */
    static JSONArray find(Context c, String prefix) throws Exception {
        if (prefix == null || !prefix.matches("\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.") || !Ikea.isPrivate(prefix + "1")) throw new Exception("bad range");
        load(c);
        final List<JSONObject> out = Collections.synchronizedList(new ArrayList<>());
        final List<InetAddress> bc = new ArrayList<>(Wiz.broadcasts());
        bc.add(InetAddress.getByName(prefix + "255"));
        ExecutorService pool = Executors.newFixedThreadPool(48);
        Future<Map<String, JSONObject>> ud = pool.submit(() -> udp(bc, 4000));
        for (int i = 1; i < 255; i++) {
            final String ip = prefix + i;
            pool.execute(() -> {
                boolean k = open(ip, 80, 600), x = !k && open(ip, 9999, 600);
                if (!k && !x) return;
                if (k) {   // only TP-Link answers handshake1 with 48 bytes; older or blocked ones answer /app with their own JSON
                    try { byte[] l = new byte[16]; RND.nextBytes(l); Res r = post(ip, "/app/handshake1", l, null, 2500); if ((r.code != 200 || r.body.length != 48) && aesHello(ip, new Sess()) == null) return; }
                    catch (Exception e) { return; }
                }
                JSONObject o = probe(c, ip);
                if (o != null) out.add(o);
            });
        }
        pool.shutdown();
        pool.awaitTermination(40, TimeUnit.SECONDS);
        Map<String, JSONObject> u = ud.isDone() ? ud.get() : new HashMap<>();
        JSONArray a = new JSONArray();
        synchronized (out) { for (JSONObject o : out) { String ip = o.optString("ip"); a.put(both(ip, o, u.remove(ip))); } }
        for (Map.Entry<String, JSONObject> e : u.entrySet()) {   // answered the question, but the port sweep missed it
            try { check(e.getKey()); } catch (Exception x) { continue; }
            a.put(both(e.getKey(), probe(c, e.getKey()), e.getValue()));
        }
        return a;
    }
}
