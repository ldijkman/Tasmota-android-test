package nl.dijkman.plafondled;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;

/**
 * IKEA DIRIGERA hub (test, 12 Dec 2026). Unofficial local API: https://<hub>:8443/v1/…, self-signed certificate.
 * - Pairing (PKCE, like the community libraries): GET /v1/oauth/authorize → code; press the action button under the hub;
 *   POST /v1/oauth/token → access token. The hub's certificate is remembered at the first step (trust on first use)
 *   and after that only that exact certificate is trusted for that address.
 * - The token and the certificate fingerprint stay here (app-private prefs "ikea"), never in the page.
 * - Raw HTTP/1.1 over a TLS socket, because HttpURLConnection can't do PATCH.
 * - Only home network addresses (10.x, 172.16–31.x, 192.168.x), only paths under /v1/.
 */
final class Ikea {
    private Ikea() { }

    static final int PORT = 8443;
    private static final String ALPHA = "_-~.ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
    private static final Map<String, String[]> PENDING = new HashMap<>();   // ip -> {code, verifier} while waiting for the button

    private static SharedPreferences prefs(Context c) {
        return c.getApplicationContext().getSharedPreferences("ikea", Context.MODE_PRIVATE);
    }

    static boolean isPrivate(String ip) {
        if (ip == null || !ip.matches("\\d{1,3}(\\.\\d{1,3}){3}")) return false;
        String[] p = ip.split("\\.");
        int a = Integer.parseInt(p[0]), b = Integer.parseInt(p[1]);
        for (String x : p) if (Integer.parseInt(x) > 255) return false;
        return a == 10 || (a == 172 && b >= 16 && b <= 31) || (a == 192 && b == 168);
    }

    static boolean paired(Context c, String ip) {
        SharedPreferences p = prefs(c);
        return !p.getString("tok_" + ip, "").isEmpty() && !p.getString("pin_" + ip, "").isEmpty();
    }

    static void forget(Context c, String ip) {
        prefs(c).edit().remove("tok_" + ip).remove("pin_" + ip).apply();
        synchronized (PENDING) { PENDING.remove(ip); }
    }

    /** Step 1: ask the hub for a pairing code. Remembers the hub's certificate (first contact). */
    static void pairStart(Context c, String ip) throws Exception {
        if (!isPrivate(ip)) throw new Exception("not a home network address");
        Home.check(ip);
        byte[] rnd = new byte[128];
        new SecureRandom().nextBytes(rnd);
        StringBuilder v = new StringBuilder();
        for (byte x : rnd) v.append(ALPHA.charAt((x & 0xff) % ALPHA.length()));
        String verifier = v.toString();
        String challenge = Base64.encodeToString(MessageDigest.getInstance("SHA-256").digest(verifier.getBytes(StandardCharsets.US_ASCII)),
                Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING);
        String[] pin = new String[1];
        String[] r = raw(ip, "GET", "/v1/oauth/authorize?audience=homesmart.local&response_type=code&code_challenge=" + challenge
                + "&code_challenge_method=S256", null, null, false, null, pin);
        if (!r[0].startsWith("2")) throw new Exception("HTTP " + r[0] + " " + r[1]);
        String code = new JSONObject(r[1]).getString("code");
        prefs(c).edit().putString("pin_" + ip, pin[0]).remove("tok_" + ip).apply();
        synchronized (PENDING) { PENDING.put(ip, new String[]{code, verifier}); }
    }

    /** Step 2 (repeat every few seconds): after the button press the hub hands out the token. Returns true when paired. */
    static boolean pairFinish(Context c, String ip, String name) throws Exception {
        String[] p;
        synchronized (PENDING) { p = PENDING.get(ip); }
        if (p == null) throw new Exception("start pairing first");
        String pin = prefs(c).getString("pin_" + ip, "");
        String form = "code=" + enc(p[0]) + "&name=" + enc(name) + "&grant_type=authorization_code&code_verifier=" + enc(p[1]);
        String[] r = raw(ip, "POST", "/v1/oauth/token", form, null, true, pin, null);
        if (!r[0].startsWith("2")) return false;   // button not pressed yet
        String tok = new JSONObject(r[1]).optString("access_token", "");
        if (tok.isEmpty()) return false;
        prefs(c).edit().putString("tok_" + ip, tok).apply();
        synchronized (PENDING) { PENDING.remove(ip); }
        return true;
    }

    /** A call with the saved token: {status, text}. Only paths under /v1/. */
    static String[] request(Context c, String ip, String method, String path, String body) throws Exception {
        if (!isPrivate(ip)) throw new Exception("not a home network address");
        if (path == null || !path.startsWith("/v1/") || path.contains("\r") || path.contains("\n") || path.contains(" ")) throw new Exception("bad path");
        String m = method == null ? "GET" : method.toUpperCase(Locale.ROOT);
        if (!m.matches("GET|PATCH|POST|PUT|DELETE")) throw new Exception("bad method");
        Home.check(ip);
        String tok = prefs(c).getString("tok_" + ip, ""), pin = prefs(c).getString("pin_" + ip, "");
        if (tok.isEmpty() || pin.isEmpty()) return new String[]{"401", "not paired"};
        return raw(ip, m, path, body, tok, false, pin, null);
    }

    /** Hosts in prefix (e.g. "192.168.1.") with port 8443 open and a TLS answer: [{ip, cn}] */
    static JSONArray find(String prefix) throws Exception {
        if (prefix == null || !prefix.matches("\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.") || !isPrivate(prefix + "1")) throw new Exception("bad range");
        final List<JSONObject> out = Collections.synchronizedList(new ArrayList<>());
        ExecutorService pool = Executors.newFixedThreadPool(64);
        for (int i = 1; i < 255; i++) {
            final String ip = prefix + i;
            pool.execute(() -> {
                try (Socket s = new Socket()) {
                    s.connect(new InetSocketAddress(ip, PORT), 700);
                } catch (Exception e) { return; }
                try {
                    String[] cn = new String[1];
                    SSLSocket t = tls(ip, null, null, cn, 2500);
                    t.close();
                    JSONObject o = new JSONObject();
                    o.put("ip", ip);
                    o.put("cn", cn[0] == null ? "" : cn[0]);
                    out.add(o);
                } catch (Exception ignored) { }
            });
        }
        pool.shutdown();
        pool.awaitTermination(25, TimeUnit.SECONDS);
        JSONArray a = new JSONArray();
        for (JSONObject o : out) a.put(o);
        return a;
    }

    /** Listen to the hub's event stream (websocket wss://ip:8443/v1) for some seconds.
     *  Returns the text messages as a JSON array (max 300, each max 4000 chars). Read only: we send nothing but pongs. */
    static JSONArray listen(Context c, String ip, int seconds) throws Exception {
        final JSONArray out = new JSONArray();
        seconds = Math.max(5, Math.min(120, seconds));
        long end = System.currentTimeMillis() + seconds * 1000L;
        ws(c, ip, () -> System.currentTimeMillis() < end && out.length() < 300, t -> out.put(t.length() > 4000 ? t.substring(0, 4000) : t));
        return out;
    }

    interface Go { boolean go(); }
    interface Msg { void msg(String t); }

    /** 28.55: the event stream as long as go() says yes; every text message goes to m. Returns when go() is false or the hub closes. */
    static void ws(Context c, String ip, Go go, Msg m) throws Exception {
        Home.check(ip);
        if (!isPrivate(ip)) throw new Exception("not a private address");
        String tok = prefs(c).getString("tok_" + ip, ""), pin = prefs(c).getString("pin_" + ip, "");
        if (tok.isEmpty() || pin.isEmpty()) throw new Exception("not paired");
        SSLSocket s = tls(ip, pin, null, null, 1000);
        try {
            byte[] kb = new byte[16]; new SecureRandom().nextBytes(kb);
            String key = Base64.encodeToString(kb, Base64.NO_WRAP);
            String h = "GET /v1 HTTP/1.1\r\nHost: " + ip + ":" + PORT + "\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                    + "Sec-WebSocket-Key: " + key + "\r\nSec-WebSocket-Version: 13\r\nAuthorization: Bearer " + tok + "\r\n\r\n";
            OutputStream o = s.getOutputStream();
            o.write(h.getBytes(StandardCharsets.UTF_8)); o.flush();
            InputStream in = new java.io.BufferedInputStream(s.getInputStream());
            long t0 = System.currentTimeMillis();
            StringBuilder hd = new StringBuilder();
            while (hd.indexOf("\r\n\r\n") < 0) {
                int b; try { b = in.read(); } catch (java.net.SocketTimeoutException e) { if (!go.go() || System.currentTimeMillis() - t0 > 10000) throw new Exception("no answer"); continue; }
                if (b < 0) throw new Exception("closed"); hd.append((char) b);
                if (hd.length() > 8000) throw new Exception("bad answer");
            }
            if (!hd.toString().startsWith("HTTP/1.1 101")) throw new Exception(hd.toString().split("\r\n")[0]);
            ByteArrayOutputStream msg = new ByteArrayOutputStream();
            long last = System.currentTimeMillis();
            while (go.go()) {
                int b0;
                try { b0 = in.read(); } catch (java.net.SocketTimeoutException e) {
                    if (System.currentTimeMillis() - last > 50000) {   // quiet for 50 s: our own ping keeps the line open
                        o.write(new byte[]{(byte) 0x89, (byte) 0x80, 0, 0, 0, 0}); o.flush(); last = System.currentTimeMillis();
                    }
                    continue;
                }
                if (b0 < 0) break;
                last = System.currentTimeMillis();
                s.setSoTimeout(5000);
                int b1 = in.read(); if (b1 < 0) break;
                long len = b1 & 0x7f;
                if (len == 126) len = (in.read() << 8) | in.read();
                else if (len == 127) { len = 0; for (int i = 0; i < 8; i++) len = (len << 8) | in.read(); }
                if (len > 1 << 20) break;
                byte[] mask = null;
                if ((b1 & 0x80) != 0) { mask = new byte[4]; for (int i = 0; i < 4; i++) mask[i] = (byte) in.read(); }
                byte[] pl = new byte[(int) len]; int got = 0;
                while (got < len) { int n = in.read(pl, got, (int) len - got); if (n < 0) break; got += n; }
                if (mask != null) for (int i = 0; i < pl.length; i++) pl[i] ^= mask[i & 3];
                s.setSoTimeout(1000);
                int op = b0 & 0x0f;
                if (op == 8) break;                               // close
                if (op == 9) {                                    // ping -> pong (client frames must be masked)
                    if (pl.length < 126) { byte[] f = new byte[6 + pl.length]; f[0] = (byte) 0x8a; f[1] = (byte) (0x80 | pl.length);
                        System.arraycopy(pl, 0, f, 6, pl.length); o.write(f); o.flush(); }
                    continue;
                }
                if (op == 10) continue;                           // pong
                if (op == 1 || op == 0) msg.write(pl);
                if ((b0 & 0x80) != 0 && msg.size() > 0) {
                    String t = new String(msg.toByteArray(), StandardCharsets.UTF_8); msg.reset();
                    m.msg(t);
                }
            }
        } finally {
            try { s.close(); } catch (Exception ignored) { }
        }
    }

    // ---- TLS with a pinned certificate ----

    private static String sha256(byte[] b) throws Exception {
        StringBuilder sb = new StringBuilder();
        for (byte x : MessageDigest.getInstance("SHA-256").digest(b)) sb.append(String.format("%02x", x));
        return sb.toString();
    }

    /** pin == null: accept any certificate (first contact / find) and report its fingerprint in seen[0]. */
    private static SSLSocket tls(String ip, final String pin, final String[] seen, final String[] cn, int timeout) throws Exception {
        TrustManager tm = new X509TrustManager() {
            public void checkClientTrusted(X509Certificate[] ch, String a) throws CertificateException { throw new CertificateException("no"); }
            public void checkServerTrusted(X509Certificate[] ch, String a) throws CertificateException {
                if (ch == null || ch.length == 0) throw new CertificateException("no certificate");
                String fp;
                try { fp = sha256(ch[0].getEncoded()); } catch (Exception e) { throw new CertificateException(e); }
                if (seen != null) seen[0] = fp;
                if (cn != null) cn[0] = ch[0].getSubjectX500Principal().getName();
                if (pin != null && !pin.equals(fp)) throw new CertificateException("this is not the hub you paired with (certificate changed)");
            }
            public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
        };
        SSLContext ctx = SSLContext.getInstance("TLS");
        ctx.init(null, new TrustManager[]{tm}, new SecureRandom());
        Socket plain = new Socket();
        plain.connect(new InetSocketAddress(ip, PORT), 4000);
        plain.setSoTimeout(timeout);
        SSLSocket s = (SSLSocket) ctx.getSocketFactory().createSocket(plain, ip, PORT, true);
        s.startHandshake();
        return s;
    }

    /** One HTTP/1.1 request. pin == null only for the first pairing step. Returns {status, text}. */
    private static String[] raw(String ip, String method, String path, String body, String token, boolean form, String pin, String[] seenPin) throws Exception {
        if (pin == null && seenPin == null) throw new Exception("not paired");
        String[] seen = new String[1];
        SSLSocket s = tls(ip, pin, seen, null, 9000);
        try {
            byte[] b = body == null ? null : body.getBytes(StandardCharsets.UTF_8);
            StringBuilder h = new StringBuilder();
            h.append(method).append(' ').append(path).append(" HTTP/1.1\r\n")
             .append("Host: ").append(ip).append(':').append(PORT).append("\r\n")
             .append("User-Agent: TasmotaScanControl/").append(BuildConfig.VERSION_NAME).append(" (Android)\r\n")
             .append("Accept: application/json\r\nConnection: close\r\n");
            if (token != null) h.append("Authorization: Bearer ").append(token).append("\r\n");
            if (b != null) h.append("Content-Type: ").append(form ? "application/x-www-form-urlencoded" : "application/json").append("\r\n")
                            .append("Content-Length: ").append(b.length).append("\r\n");
            else if (!"GET".equals(method) && !"DELETE".equals(method)) h.append("Content-Length: 0\r\n");
            h.append("\r\n");
            OutputStream o = s.getOutputStream();
            o.write(h.toString().getBytes(StandardCharsets.UTF_8));
            if (b != null) o.write(b);
            o.flush();
            byte[] all = readAll(s.getInputStream());
            if (seenPin != null) seenPin[0] = seen[0];
            return parse(all);
        } finally {
            try { s.close(); } catch (Exception ignored) { }
        }
    }

    private static String[] parse(byte[] all) throws Exception {
        int end = -1;
        for (int i = 0; i + 3 < all.length; i++) if (all[i] == '\r' && all[i + 1] == '\n' && all[i + 2] == '\r' && all[i + 3] == '\n') { end = i; break; }
        if (end < 0) throw new Exception("no answer");
        String head = new String(all, 0, end, StandardCharsets.ISO_8859_1);
        String[] lines = head.split("\r\n");
        String[] st = lines[0].split(" ");
        if (st.length < 2) throw new Exception("bad answer");
        boolean chunked = false;
        for (String l : lines) if (l.toLowerCase(Locale.ROOT).startsWith("transfer-encoding:") && l.toLowerCase(Locale.ROOT).contains("chunked")) chunked = true;
        byte[] rest = java.util.Arrays.copyOfRange(all, end + 4, all.length);
        if (chunked) rest = dechunk(rest);
        return new String[]{st[1], new String(rest, StandardCharsets.UTF_8)};
    }

    private static byte[] dechunk(byte[] in) {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        int i = 0;
        while (i < in.length) {
            int nl = i;
            while (nl + 1 < in.length && !(in[nl] == '\r' && in[nl + 1] == '\n')) nl++;
            String sz = new String(in, i, nl - i, StandardCharsets.ISO_8859_1).split(";")[0].trim();
            int n;
            try { n = Integer.parseInt(sz, 16); } catch (Exception e) { break; }
            if (n == 0) break;
            int start = nl + 2;
            if (start + n > in.length) { out.write(in, start, Math.max(0, in.length - start)); break; }
            out.write(in, start, n);
            i = start + n + 2;
        }
        return out.toByteArray();
    }

    /** Reads one answer: stops at Content-Length, at the last chunk, or when the hub closes the line. */
    private static byte[] readAll(InputStream in) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int n, headEnd = -1, len = -1;
        boolean chunked = false;
        try {
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
                if (out.size() > 4_000_000) break;
                byte[] a = out.toByteArray();
                if (headEnd < 0) {
                    for (int i = 0; i + 3 < a.length; i++) if (a[i] == '\r' && a[i + 1] == '\n' && a[i + 2] == '\r' && a[i + 3] == '\n') { headEnd = i + 4; break; }
                    if (headEnd < 0) continue;
                    for (String l : new String(a, 0, headEnd, StandardCharsets.ISO_8859_1).split("\r\n")) {
                        String k = l.toLowerCase(Locale.ROOT);
                        if (k.startsWith("content-length:")) try { len = Integer.parseInt(k.substring(15).trim()); } catch (Exception ignored) { }
                        if (k.startsWith("transfer-encoding:") && k.contains("chunked")) chunked = true;
                    }
                }
                if (!chunked && len >= 0 && a.length - headEnd >= len) break;
                if (chunked && a.length >= 5 && new String(a, a.length - 5, 5, StandardCharsets.ISO_8859_1).equals("0\r\n\r\n")) break;
            }
        } catch (java.net.SocketTimeoutException e) { if (headEnd < 0) throw e; }
        return out.toByteArray();
    }

    private static String enc(String s) throws Exception { return java.net.URLEncoder.encode(s, "UTF-8"); }
}
