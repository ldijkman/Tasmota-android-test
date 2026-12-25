package nl.dijkman.plafondled;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.LinkedHashSet;
import java.util.Set;
import java.util.UUID;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import javax.crypto.Cipher;
import javax.crypto.Mac;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * LSC Smart Connect / Tuya cameras (test, 29.27). NOT local: the picture comes through Tuya's cloud.
 * The same way in as Home Assistant's Tuya integration (https://www.home-assistant.io/integrations/tuya/, maintained by
 * @Tuya and @zlinoliver), written after Tuya's Python library tuya-device-sharing-sdk 0.2.15 (MIT License, Copyright (c) 2023 Tuya).
 * CLIENT is Home Assistant's public id: Tuya may close it for us. How it works:
 *  1. the User Code from the Tuya Smart / Smart Life app gives a QR code, which the user scans with that app = login;
 *  2. every question to Tuya is AES-GCM encrypted and HMAC signed with a key made from the request id + refresh token;
 *  3. /stream/actions/allocate gives a temporary video address; "hls" is a kind that Android plays by itself.
 * The login (tokens) stays here in the app-private prefs "tuya", never in the page.
 */
final class Tuya {
    static String LOGIN = "https://apigw.iotbing.com";                       // not final: the PC test uses a fake server
    private static final String CLIENT = "HA_3y9q4ak7g4ephrvke", SCHEMA = "haauthorize";
    private static final SecureRandom RND = new SecureRandom();
    private static String waitCode = null, waitToken = null;                 // a QR code that is not scanned yet

    private static SharedPreferences prefs(Context c) { return c.getApplicationContext().getSharedPreferences("tuya", Context.MODE_PRIVATE); }

    private static JSONObject login(Context c) throws Exception {
        String s = prefs(c).getString("login", "");
        if (s.isEmpty()) throw new Exception("Log in to Tuya first");
        return new JSONObject(s);
    }
    static boolean ready(Context c) { return !prefs(c).getString("login", "").isEmpty(); }

    // ---------- login with a QR code ----------
    /** The text for the QR code */
    static synchronized String start(String userCode) throws Exception {
        String u = userCode == null ? "" : userCode.trim();
        if (!u.matches("[A-Za-z0-9]{3,40}")) throw new Exception("Fill in the User Code from the app (letters and numbers)");
        JSONObject r = new JSONObject(text(http("POST", LOGIN + "/v1.0/m/life/home-assistant/qrcode/tokens?clientid=" + CLIENT + "&usercode=" + u + "&schema=" + SCHEMA, null, null)));
        if (!r.optBoolean("success")) throw new Exception("Tuya refused the User Code: " + why(r));
        waitToken = r.getJSONObject("result").getString("qrcode");
        waitCode = u;
        return "tuyaSmart--qrLogin?token=" + waitToken;
    }

    /** Scanned already? */
    static synchronized boolean check(Context c) throws Exception {
        if (waitToken == null) throw new Exception("Get a QR code first");
        JSONObject r = new JSONObject(text(http("GET", LOGIN + "/v1.0/m/life/home-assistant/qrcode/tokens/" + URLEncoder.encode(waitToken, "UTF-8") + "?clientid=" + CLIENT + "&usercode=" + waitCode, null, null)));
        if (!r.optBoolean("success")) return false;
        JSONObject a = r.getJSONObject("result"), s = new JSONObject();
        String end = a.getString("endpoint");
        if (!end.startsWith("https://") && !end.startsWith("http://127.0.0.1:")) throw new Exception("Unknown Tuya address");
        s.put("end", end).put("term", a.optString("terminal_id")).put("t", r.optLong("t")).put("exp", a.optLong("expire_time"))
                .put("uid", a.optString("uid")).put("acc", a.getString("access_token")).put("ref", a.getString("refresh_token"));
        prefs(c).edit().putString("login", s.toString()).commit();
        waitToken = waitCode = null;
        return true;
    }

    static synchronized void logout(Context c) {
        try {
            JSONObject s = login(c);
            call(c, "POST", "/v1.0/m/token/terminal/expire", null, new JSONObject().put("accessToken", s.optString("acc")).put("terminalId", s.optString("term")));
        } catch (Exception e) { }   // no internet: forget it here anyway
        prefs(c).edit().clear().commit();
        waitToken = waitCode = null;
    }

    // ---------- questions ----------
    /** [{id, n, on, cam}] of all homes in the Tuya account */
    static JSONArray devices(Context c) throws Exception {
        JSONArray out = new JSONArray(), homes = arr(call(c, "GET", "/v1.0/m/life/users/homes", null, null));
        for (int i = 0; i < homes.length(); i++) {
            JSONArray l = arr(call(c, "GET", "/v1.0/m/life/ha/home/devices", new JSONObject().put("homeId", homes.getJSONObject(i).get("ownerId").toString()), null));
            for (int j = 0; j < l.length(); j++) {
                JSONObject d = l.getJSONObject(j);
                String k = d.optString("category");
                out.put(new JSONObject().put("sub", d.optBoolean("sub")).put("id", d.optString("id")).put("n", d.optString("name")).put("on", d.optBoolean("online"))
                        .put("cam", k.equals("sp") || k.equals("dghsxj")).put("cat", k));
            }
        }
        return out;
    }
    /** One device as Tuya knows it, with its local_key (29.30, only for TuyaLan.java; never to the page) */
    static JSONObject device(Context c, String id) throws Exception {
        JSONArray homes = arr(call(c, "GET", "/v1.0/m/life/users/homes", null, null));
        for (int i = 0; i < homes.length(); i++) {
            JSONArray l = arr(call(c, "GET", "/v1.0/m/life/ha/home/devices", new JSONObject().put("homeId", homes.getJSONObject(i).get("ownerId").toString()), null));
            for (int j = 0; j < l.length(); j++) if (id.equals(l.getJSONObject(j).optString("id"))) return l.getJSONObject(j);
        }
        throw new Exception("this device is not in your Tuya account (any more)");
    }
    /** What the numbered values of a device mean: {"19":{c:"cur_power", s:1}} (s = digits behind the point) */
    static JSONObject codes(Context c, String id) throws Exception {
        if (!id.matches("[\\w-]+")) throw new Exception("bad id");
        JSONArray l = ((JSONObject) call(c, "GET", "/v1.0/m/life/devices/" + id + "/status", null, null)).getJSONArray("dpStatusRelationDTOS");
        JSONObject o = new JSONObject();
        for (int i = 0; i < l.length(); i++) {
            JSONObject d = l.getJSONObject(i);
            int s = 0;
            try { s = new JSONObject(d.optString("valueDesc")).optInt("scale"); } catch (Exception e) { }
            o.put(d.get("dpId").toString(), new JSONObject().put("c", d.optString("statusCode")).put("s", s));
        }
        return o;
    }
    private static JSONArray arr(Object o) { return o instanceof JSONArray ? (JSONArray) o : new JSONArray(); }

    /** A temporary address of the live picture. kind: hls | rtsp | flv | rtmp */
    static String stream(Context c, String id, String kind) throws Exception {
        if (id == null || !id.matches("[\\w-]{6,64}")) throw new Exception("Unknown camera");
        Object r = call(c, "POST", "/v1.0/m/ipc/" + id + "/stream/actions/allocate", null, new JSONObject().put("type", kind));
        String u = r instanceof JSONObject ? ((JSONObject) r).optString("url") : "";
        if (u.isEmpty()) throw new Exception("Tuya gave no " + kind.toUpperCase(java.util.Locale.ROOT) + " address for this camera");
        return u;
    }

    /** 29.28: the live picture, when it can really start. The camera only begins to send when we ask, so the list of pieces (3 s each) is still
     *  short; the player in newer WebViews (Chrome 158 measured) stops with "could not parse" when it gets a live list of fewer than 3 pieces. */
    static String live(Context c, String id) throws Exception {
        String u = stream(c, id, "hls"), at = u;
        for (long t0 = System.currentTimeMillis(); System.currentTimeMillis() - t0 < 30000; ) {
            try {
                String t = new String(http("GET", at, null, null, 300_000).data, StandardCharsets.UTF_8);
                Matcher m = INNER.matcher(t);
                if (m.find()) { at = new URL(new URL(at), m.group(2).trim()).toString(); continue; }
                int n = pieces(t);
                if (t.contains("#EXT-X-ENDLIST") || n >= 4 || n == 3 && System.currentTimeMillis() - t0 > 12000) break;
            } catch (java.io.IOException e) { }   // not there yet
            Thread.sleep(1000);
        }
        return u;
    }
    private static final Pattern INNER = Pattern.compile("#EXT-X-STREAM-INF:([^\\r\\n]*)[\\r\\n]+([^#\\r\\n]+)");
    private static int pieces(String t) { return t.split("#EXTINF", -1).length - 1; }

    private static synchronized Object call(Context c, String method, String path, JSONObject query, JSONObject body) throws Exception {
        JSONObject s = login(c);
        if (s.optLong("t") + s.optLong("exp") * 1000 - 60000 < System.currentTimeMillis() && !path.startsWith("/v1.0/m/token/")) {   // renew the login
            long[] t = new long[1];
            JSONObject n = (JSONObject) ask(s, "GET", "/v1.0/m/token/" + URLEncoder.encode(s.getString("ref"), "UTF-8"), null, null, t);
            s.put("t", t[0]).put("exp", n.getLong("expireTime")).put("uid", n.optString("uid")).put("acc", n.getString("accessToken")).put("ref", n.getString("refreshToken"));
            prefs(c).edit().putString("login", s.toString()).commit();
        }
        return ask(s, method, path, query, body, null);
    }

    private static Object ask(JSONObject s, String method, String path, JSONObject query, JSONObject body, long[] time) throws Exception {
        String rid = UUID.randomUUID().toString();
        String key = hex(MessageDigest.getInstance("MD5").digest(b(rid + s.getString("ref"))));
        byte[] secret = b(hex(hmac(b(rid), b(key))).substring(0, 16));
        String q = query == null ? "" : seal(query.toString(), secret), d = body == null ? "" : seal(body.toString(), secret);
        String now = String.valueOf(System.currentTimeMillis()), acc = s.getString("acc");
        String sign = hex(hmac(b(key), b("X-appKey=" + CLIENT + "||X-requestId=" + rid + "||X-time=" + now + (acc.isEmpty() ? "" : "||X-token=" + acc) + q + d)));
        String[] head = {"X-appKey", CLIENT, "X-requestId", rid, "X-sid", "", "X-time", now, "X-token", acc, "X-sign", sign};
        String url = s.getString("end") + path + (q.isEmpty() ? "" : "?encdata=" + URLEncoder.encode(q, "UTF-8"));
        JSONObject r = new JSONObject(text(http(method, url, head, d.isEmpty() ? null : b(new JSONObject().put("encdata", d).toString()))));
        if (!r.optBoolean("success")) throw new Exception("Tuya: " + why(r));
        if (time != null) time[0] = r.optLong("t", System.currentTimeMillis());
        Object x = r.opt("result");
        if (!(x instanceof String) || ((String) x).isEmpty()) return x;
        String t = open((String) x, secret).trim();
        return t.startsWith("{") ? new JSONObject(t) : t.startsWith("[") ? new JSONArray(t) : t;
    }
    private static String why(JSONObject r) { return r.optString("msg", "unknown error") + (r.has("code") ? " (" + r.opt("code") + ")" : ""); }

    // ---------- the envelope ----------
    private static byte[] b(String s) { return s.getBytes(StandardCharsets.UTF_8); }
    private static String hex(byte[] x) { StringBuilder o = new StringBuilder(); for (byte v : x) o.append(String.format("%02x", v & 255)); return o.toString(); }
    private static byte[] hmac(byte[] key, byte[] msg) throws Exception { Mac m = Mac.getInstance("HmacSHA256"); m.init(new SecretKeySpec(key, "HmacSHA256")); return m.doFinal(msg); }
    private static String seal(String t, byte[] secret) throws Exception {
        String abc = "ABCDEFGHJKMNPQRSTWXYZabcdefhijkmnprstwxyz2345678";
        byte[] n = new byte[12];
        for (int i = 0; i < 12; i++) n[i] = (byte) abc.charAt(RND.nextInt(abc.length()));
        Cipher k = Cipher.getInstance("AES/GCM/NoPadding");
        k.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(secret, "AES"), new GCMParameterSpec(128, n));
        return Base64.encodeToString(n, Base64.NO_WRAP) + Base64.encodeToString(k.doFinal(b(t)), Base64.NO_WRAP);
    }
    private static String open(String t, byte[] secret) throws Exception {
        byte[] x = Base64.decode(t, Base64.DEFAULT);
        Cipher k = Cipher.getInstance("AES/GCM/NoPadding");
        k.init(Cipher.DECRYPT_MODE, new SecretKeySpec(secret, "AES"), new GCMParameterSpec(128, x, 0, 12));
        return new String(k.doFinal(x, 12, x.length - 12), StandardCharsets.UTF_8);
    }

    private static final class Http { int code; String type = ""; byte[] data = new byte[0]; }
    private static String text(Http h) throws Exception {
        String t = new String(h.data, StandardCharsets.UTF_8);
        if (!t.trim().startsWith("{")) throw new Exception("Tuya answers with HTTP " + h.code);
        return t;
    }
    private static Http http(String method, String url, String[] head, byte[] body) throws Exception { return http(method, url, head, body, 2_000_000); }
    private static Http http(String method, String url, String[] head, byte[] body, int max) throws Exception {
        HttpURLConnection h = (HttpURLConnection) new URL(url).openConnection();
        try {
            h.setConnectTimeout(12000);
            h.setReadTimeout(20000);
            h.setRequestMethod(method);
            h.setUseCaches(false);
            if (head != null) for (int i = 0; i < head.length; i += 2) h.setRequestProperty(head[i], head[i + 1]);
            if (body != null || method.equals("POST")) {
                h.setDoOutput(true);
                if (body != null) h.setRequestProperty("Content-Type", "application/json");
                byte[] x = body == null ? new byte[0] : body;
                h.setFixedLengthStreamingMode(x.length);
                try (OutputStream o = h.getOutputStream()) { o.write(x); }
            }
            Http r = new Http();
            r.code = h.getResponseCode();
            r.type = String.valueOf(h.getContentType());
            InputStream in = r.code >= 400 ? h.getErrorStream() : h.getInputStream();
            if (in != null) try {
                ByteArrayOutputStream o = new ByteArrayOutputStream();
                byte[] buf = new byte[16384];
                int n;
                while (o.size() < max && (n = in.read(buf)) > 0) o.write(buf, 0, n);
                r.data = o.toByteArray();
            } finally { in.close(); }
            return r;
        } finally { h.disconnect(); }
    }

    // ---------- 🧪 test: what does this camera give? No addresses or keys in the answer ----------
    static String test(Context c, String id) throws Exception {
        StringBuilder o = new StringBuilder();
        String hls = null;
        for (String k : new String[]{"hls", "rtsp", "flv", "rtmp"}) {
            try {
                String u = stream(c, id, k);
                if (k.equals("hls")) hls = u;
                o.append(k).append(": yes (").append(u.replaceAll(":.*", "")).append(")\n");
            } catch (Exception e) { o.append(k).append(": no, ").append(clean(e)).append('\n'); }
        }
        if (hls != null) try { o.append(look(hls)); } catch (Exception e) { o.append("HLS check: ").append(clean(e)).append('\n'); }
        return o.toString();
    }
    static String clean(Exception e) { return String.valueOf(e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage()).replaceAll("(?i)[a-z]+://\\S+", "(address)"); }

    static String look(String url) throws Exception {
        StringBuilder o = new StringBuilder();
        String base = url, t = "";
        for (int level = 0; level < 3; level++) {
            Http h = null;
            for (int go = 0; go < 6; go++) {   // the camera needs a moment to start sending
                h = http("GET", base, null, null, 300_000);
                t = new String(h.data, StandardCharsets.UTF_8);
                if (h.code == 200 && t.contains("#EXTINF") || t.contains("#EXT-X-STREAM-INF")) break;
                Thread.sleep(2500);
            }
            o.append("playlist: HTTP ").append(h.code).append(", ").append(h.type).append(t.startsWith("#EXTM3U") ? "" : ", not a playlist").append('\n');
            if (!t.startsWith("#EXTM3U")) return o.toString();
            Matcher m = INNER.matcher(t);
            if (!m.find()) break;
            o.append("stream: ").append(m.group(1)).append('\n');
            base = new URL(new URL(base), m.group(2).trim()).toString();
        }
        Matcher v = Pattern.compile("#EXT-X-VERSION:(\\d+)").matcher(t), d = Pattern.compile("#EXT-X-TARGETDURATION:(\\d+)").matcher(t);
        o.append("version ").append(v.find() ? v.group(1) : "?").append(", pieces of ").append(d.find() ? d.group(1) : "?").append(" s").append(t.contains("#EXT-X-KEY") ? ", encrypted" : "").append(t.contains("#EXT-X-ENDLIST") ? "" : ", live").append(", ").append(pieces(t)).append(" in the list\n");
        for (int i = 0; i < 3 && !t.contains("#EXT-X-ENDLIST"); i++) {   // how fast does the list grow?
            Thread.sleep(4000);
            t = new String(http("GET", base, null, null, 300_000).data, StandardCharsets.UTF_8);
            o.append(i == 0 ? "then " : ", ").append(pieces(t)).append(i == 2 ? "\n" : "");
        }
        Matcher key = Pattern.compile("#EXT-X-KEY:METHOD=([A-Z0-9-]+)(?:.*?URI=\"([^\"]+)\")?(?:.*?IV=0x([0-9A-Fa-f]{32}))?").matcher(t), sq = Pattern.compile("#EXT-X-MEDIA-SEQUENCE:(\\d+)").matcher(t);
        Matcher map = Pattern.compile("#EXT-X-MAP:URI=\"([^\"]+)\"").matcher(t), seg = Pattern.compile("#EXTINF[^\\r\\n]*[\\r\\n]+(?:#[^\\r\\n]*[\\r\\n]+)*([^#\\r\\n]+)").matcher(t);
        String p = map.find() ? map.group(1) : seg.find() ? seg.group(1).trim() : null;
        if (p == null) { o.append("no video pieces yet\n"); return o.toString(); }
        Http h = http("GET", new URL(new URL(base), p).toString(), null, null, 400_000);
        if (key.find() && key.group(1).equals("AES-128") && key.group(2) != null) try {   // look inside: the codec is only visible after decryption
            byte[] k = http("GET", new URL(new URL(base), key.group(2)).toString(), null, null).data, iv = new byte[16];
            if (key.group(3) != null) for (int i = 0; i < 16; i++) iv[i] = (byte) Integer.parseInt(key.group(3).substring(2 * i, 2 * i + 2), 16);
            else { long q = sq.find() ? Long.parseLong(sq.group(1)) : 0; for (int i = 15; q > 0; i--, q >>= 8) iv[i] = (byte) q; }
            Cipher a = Cipher.getInstance("AES/CBC/NoPadding");
            a.init(Cipher.DECRYPT_MODE, new SecretKeySpec(k, "AES"), new javax.crypto.spec.IvParameterSpec(iv));
            h.data = a.doFinal(h.data, 0, h.data.length / 16 * 16);
        } catch (Exception e) { o.append("key: ").append(clean(e)).append('\n'); }
        else if (t.contains("#EXT-X-KEY")) o.append("key: ").append(key.reset().find() ? key.group(1) : "?").append('\n');
        o.append("video: HTTP ").append(h.code).append(", ").append(h.type).append(", ").append(codecs(h.data)).append('\n');
        return o.toString();
    }

    /** H.264 / H.265 / sound in a piece of MPEG-TS or fMP4 */
    static String codecs(byte[] x) {
        Set<String> s = new LinkedHashSet<>();
        int at = 0;
        while (at + 376 < x.length && !(x[at] == 0x47 && x[at + 188] == 0x47 && x[at + 376] == 0x47)) at++;
        if (at + 376 < x.length) {
            Set<Integer> pmt = new LinkedHashSet<>();
            for (; at + 188 <= x.length && x[at] == 0x47; at += 188) {
                int pid = (x[at + 1] & 31) << 8 | x[at + 2] & 255;
                boolean first = (x[at + 1] & 64) != 0;
                if (!first || pid != 0 && !pmt.contains(pid) || (x[at + 3] & 16) == 0) continue;
                int i = at + 4;
                if ((x[at + 3] & 32) != 0) i += 1 + (x[i] & 255);
                if (i >= at + 188) continue;
                i += 1 + (x[i] & 255);
                if (i + 12 > at + 188) continue;
                int end = Math.min(at + 188, i + 3 + ((x[i + 1] & 15) << 8 | x[i + 2] & 255) - 4);
                if (pid == 0) for (int j = i + 8; j + 4 <= end; j += 4) { if ((x[j] | x[j + 1]) != 0) pmt.add((x[j + 2] & 31) << 8 | x[j + 3] & 255); }
                else for (int j = i + 12 + ((x[i + 10] & 15) << 8 | x[i + 11] & 255); j + 5 <= end; j += 5 + ((x[j + 3] & 15) << 8 | x[j + 4] & 255)) {
                    int k = x[j] & 255;
                    s.add(k == 0x1b ? "H.264" : k == 0x24 ? "H.265" : k == 0x0f || k == 0x11 ? "AAC sound" : k == 3 || k == 4 ? "MP3 sound" : k == 0x90 || k == 0x91 ? "G.711 sound" : "type 0x" + Integer.toHexString(k));
                }
            }
            return "MPEG-TS " + s;
        }
        String t = new String(x, StandardCharsets.ISO_8859_1);
        if (t.contains("avcC")) s.add("H.264");
        if (t.contains("hvcC")) s.add("H.265");
        if (t.contains("mp4a")) s.add("AAC sound");
        return (t.contains("ftyp") || t.contains("moof") ? "fMP4 " : "unknown ") + s;
    }
}
