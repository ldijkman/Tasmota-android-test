package nl.dijkman.plafondled;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * HTTP to the switches, with the device password when a switch asks for one:
 * Shelly Gen2/3/4 (digest login, SHA-256), Shelly Gen1 (basic login). User name "admin".
 * Tasmota keeps its password in the URL (user=admin&password=…), so it never comes here with a login question.
 * The passwords per address come from the app (Tasmota.setAuth) and stay in the app's private storage.
 */
final class Auth {
    private Auth() { }

    private static final Map<String, String> PW = new HashMap<>();   // host -> password; "*" = default
    private static boolean loaded = false;

    /** From the app: {"10.0.0.5":"secret", "*":"default"} */
    static synchronized void setAll(Context c, String json) {
        PW.clear();
        try {
            JSONObject o = new JSONObject(json);
            java.util.Iterator<String> it = o.keys();
            while (it.hasNext()) { String k = it.next(); String v = o.optString(k, ""); if (!v.isEmpty()) PW.put(k, v); }
        } catch (Exception ignored) { }
        loaded = true;
        try { prefs(c).edit().putString("map", json == null ? "{}" : json).apply(); } catch (Exception ignored) { }
    }

    static synchronized String pwFor(Context c, String host) {
        if (!loaded && c != null) {
            loaded = true;
            try {
                JSONObject o = new JSONObject(prefs(c).getString("map", "{}"));
                java.util.Iterator<String> it = o.keys();
                while (it.hasNext()) { String k = it.next(); String v = o.optString(k, ""); if (!v.isEmpty()) PW.put(k, v); }
            } catch (Exception ignored) { }
        }
        String p = PW.get(host);
        return p != null ? p : PW.get("*");
    }

    private static SharedPreferences prefs(Context c) {
        return c.getApplicationContext().getSharedPreferences("auth", Context.MODE_PRIVATE);
    }

    static String hostOf(String url) {
        try { return new URL(url.startsWith("put:") || url.startsWith("del:") ? url.substring(4) : url).getHost(); } catch (Exception e) { return ""; }
    }

    // the last login question per switch: the next request sends the password straight away
    // (one request instead of two; a Shelly can only handle a few connections at once)
    private static final Map<String, String> CHAL = new HashMap<>();
    private static final Map<String, Integer> NC = new HashMap<>();

    private static synchronized int nextNc(String host) { int n = NC.containsKey(host) ? NC.get(host) + 1 : 1; NC.put(host, n); return n; }
    private static synchronized void remember(String host, String ch) { CHAL.put(host, ch); NC.put(host, 0); }
    private static synchronized String challengeOf(String host) { return CHAL.get(host); }

    /** GET (body == null) or POST with JSON. Returns {status code, text}. Logs in when the switch asks for it. */
    static String[] request(String url, String body, int connectMs, int readMs, String pw) throws Exception {
        Home.check(hostOf(url));   // home Wi-Fi check: nothing to a switch when away
        return requestRaw(url, body, connectMs, readMs, pw);
    }

    /** Without the home Wi-Fi check (the network scan; it sends no password when away) */
    static String[] requestRaw(String url, String body, int connectMs, int readMs, String pw) throws Exception {
        boolean put = url.startsWith("put:"), del = url.startsWith("del:");   // "put:http://…" = HTTP PUT, "del:http://…" = HTTP DELETE (Philips Hue)
        if (put || del) url = url.substring(4);
        String host = hostOf(url), method = del ? "DELETE" : body == null ? "GET" : (put ? "PUT" : "POST");
        if (del) body = null;   // DELETE sends no body
        boolean hasPw = pw != null && !pw.isEmpty();
        String known = hasPw ? challengeOf(host) : null;
        String[] first = new String[3];
        String[] r = once(url, body, method, connectMs, readMs, known == null ? null : authHeader(known, method, url, pw, nextNc(host)), first);
        if (!"401".equals(r[0]) || !hasPw || first[2] == null) return r;
        remember(host, first[2]);   // new (or expired) login question: answer it once
        String hdr = authHeader(first[2], method, url, pw, nextNc(host));
        if (hdr == null) return r;
        return once(url, body, method, connectMs, readMs, hdr, null);
    }

    private static String[] once(String url, String body, String method, int connectMs, int readMs, String auth, String[] out) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        try {
            c.setConnectTimeout(connectMs);
            c.setReadTimeout(readMs);
            c.setInstanceFollowRedirects(true);
            c.setRequestProperty("User-Agent", "TasmotaScanControl/" + BuildConfig.VERSION_NAME + " (Android)");
            if (auth != null) c.setRequestProperty("Authorization", auth);
            if (!"GET".equals(method)) c.setRequestMethod(method);
            if (body != null) {
                c.setDoOutput(true);
                c.setRequestProperty("Content-Type", "application/json");
                byte[] b = body.getBytes("UTF-8");
                c.setFixedLengthStreamingMode(b.length);
                java.io.OutputStream o = c.getOutputStream();
                o.write(b);
                o.close();
            }
            int code = c.getResponseCode();
            if (out != null) out[2] = c.getHeaderField("WWW-Authenticate");
            InputStream in = code < 400 ? c.getInputStream() : c.getErrorStream();
            return new String[]{String.valueOf(code), in == null ? "" : readAll(in)};
        } finally {
            c.disconnect();
        }
    }

    /** The answer to the login question: Digest (Shelly Gen2+, SHA-256 or MD5) or Basic (Shelly Gen1). */
    static String authHeader(String challenge, String method, String url, String pw, int ncNum) {
        try {
            String ch = challenge.trim();
            String user = "admin";
            if (ch.regionMatches(true, 0, "Basic", 0, 5)) {
                return "Basic " + android.util.Base64.encodeToString((user + ":" + pw).getBytes("UTF-8"), android.util.Base64.NO_WRAP);
            }
            if (!ch.regionMatches(true, 0, "Digest", 0, 6)) return null;
            Map<String, String> p = new HashMap<>();
            Matcher m = Pattern.compile("(\\w+)=(?:\"([^\"]*)\"|([^,\\s]*))").matcher(ch.substring(6));
            while (m.find()) p.put(m.group(1).toLowerCase(Locale.ROOT), m.group(2) != null ? m.group(2) : m.group(3));
            String realm = p.get("realm"), nonce = p.get("nonce");
            if (realm == null || nonce == null) return null;
            String alg = p.containsKey("algorithm") ? p.get("algorithm") : "MD5";
            String h = alg.toUpperCase(Locale.ROOT).startsWith("SHA-256") ? "SHA-256" : "MD5";
            URL u = new URL(url);
            String uri = u.getFile() == null || u.getFile().isEmpty() ? "/" : u.getFile();   // exactly what goes in the request line
            String ha1 = hash(h, user + ":" + realm + ":" + pw);
            String ha2 = hash(h, method + ":" + uri);
            String qop = p.get("qop");
            StringBuilder sb = new StringBuilder("Digest username=\"").append(user).append("\", realm=\"").append(realm)
                    .append("\", nonce=\"").append(nonce).append("\", uri=\"").append(uri).append("\", algorithm=").append(alg);
            String resp;
            if (qop != null && qop.toLowerCase(Locale.ROOT).contains("auth")) {
                byte[] cb = new byte[8]; new SecureRandom().nextBytes(cb);
                StringBuilder cn = new StringBuilder(); for (byte x : cb) cn.append(String.format("%02x", x));
                String nc = String.format(Locale.ROOT, "%08x", Math.max(1, ncNum));
                resp = hash(h, ha1 + ":" + nonce + ":" + nc + ":" + cn + ":auth:" + ha2);
                sb.append(", qop=auth, nc=").append(nc).append(", cnonce=\"").append(cn).append("\"");
            } else {
                resp = hash(h, ha1 + ":" + nonce + ":" + ha2);
            }
            sb.append(", response=\"").append(resp).append("\"");
            if (p.containsKey("opaque")) sb.append(", opaque=\"").append(p.get("opaque")).append("\"");
            return sb.toString();
        } catch (Exception e) {
            return null;
        }
    }

    private static String hash(String alg, String s) throws Exception {
        byte[] d = MessageDigest.getInstance(alg).digest(s.getBytes("UTF-8"));
        StringBuilder sb = new StringBuilder();
        for (byte x : d) sb.append(String.format("%02x", x));
        return sb.toString();
    }

    private static String readAll(InputStream in) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buf = new byte[4096];
        int n;
        while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
        return out.toString("UTF-8");
    }
}
