package nl.dijkman.plafondled;

import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;

/**
 * "Copy from a phone on this Wi-Fi" (28.11): a tiny server on port 8801 that runs for a short time.
 * GET /share/hello            → {"app":"scancontrol-share","name":"…","left":s}   (no setup data)
 * GET /share/get?code=1234    → the setup JSON, only with the right 4-digit code; 5 wrong codes = stop.
 * Only answers addresses on the local network (private / Tailscale), stops by itself after the time.
 */
final class ShareServer {
    static final int PORT = 8801;
    private static ServerSocket ss;
    private static volatile String json = "", code = "", name = "";
    private static volatile long until = 0;
    private static volatile int wrong = 0;

    static synchronized String start(String j, String c, String n, int secs) {
        stop();
        json = j == null ? "" : j; code = c == null ? "" : c; name = n == null ? "" : n;
        wrong = 0; until = System.currentTimeMillis() + Math.max(30, Math.min(600, secs)) * 1000L;
        try {
            ss = new ServerSocket();
            ss.setReuseAddress(true);
            ss.bind(new InetSocketAddress(PORT));
        } catch (Exception e) { ss = null; return "error: " + e.getMessage(); }
        final ServerSocket me = ss;
        Thread t = new Thread(() -> {
            while (!me.isClosed()) {
                if (System.currentTimeMillis() > until) { stop(); break; }
                try {
                    me.setSoTimeout(1000);
                    Socket s = me.accept();
                    new Thread(() -> handle(s)).start();
                } catch (java.net.SocketTimeoutException e) { /* check the time again */ }
                catch (Exception e) { break; }
            }
        }, "share-8801");
        t.setDaemon(true); t.start();
        return "ok";
    }

    static synchronized void stop() {
        until = 0; json = ""; code = "";
        try { if (ss != null) ss.close(); } catch (Exception ignored) {}
        ss = null;
    }

    static int left() { long l = until - System.currentTimeMillis(); return ss == null || l <= 0 ? 0 : (int) (l / 1000); }

    private static boolean local(Socket s) {
        try {
            byte[] a = s.getInetAddress().getAddress();
            if (a.length != 4) return false;
            int b0 = a[0] & 255, b1 = a[1] & 255;
            return b0 == 10 || (b0 == 172 && b1 >= 16 && b1 <= 31) || (b0 == 192 && b1 == 168) || (b0 == 100 && b1 >= 64 && b1 <= 127) || b0 == 127;
        } catch (Exception e) { return false; }
    }

    private static void handle(Socket s) {
        try (Socket so = s) {
            so.setSoTimeout(5000);
            InputStream in = so.getInputStream();
            byte[] buf = new byte[2048]; int n = 0, r;
            while (n < buf.length && (r = in.read(buf, n, buf.length - n)) > 0) { n += r; if (new String(buf, 0, n, StandardCharsets.ISO_8859_1).contains("\r\n\r\n")) break; }
            String req = new String(buf, 0, n, StandardCharsets.ISO_8859_1);
            String line = req.split("\r\n", 2)[0];
            String path = line.split(" ").length > 1 ? line.split(" ")[1] : "/";
            int st = 404; String body = "{\"error\":\"not found\"}";
            if (!local(so) || left() <= 0) { st = 403; body = "{\"error\":\"closed\"}"; }
            else if (path.startsWith("/share/hello")) {
                st = 200;
                body = "{\"app\":\"scancontrol-share\",\"name\":" + org.json.JSONObject.quote(name) + ",\"left\":" + left() + "}";
            } else if (path.startsWith("/share/get")) {
                String c = "";
                int q = path.indexOf("code=");
                if (q >= 0) { c = path.substring(q + 5); int amp = c.indexOf('&'); if (amp >= 0) c = c.substring(0, amp); }
                if (!code.isEmpty() && code.equals(c)) { st = 200; body = json; }
                else { st = 401; body = "{\"error\":\"wrong code\"}"; if (++wrong >= 5) stop(); }
            }
            byte[] b = body.getBytes(StandardCharsets.UTF_8);
            OutputStream out = so.getOutputStream();
            out.write(("HTTP/1.1 " + st + " X\r\nContent-Type: application/json; charset=utf-8\r\nContent-Length: " + b.length
                    + "\r\nAccess-Control-Allow-Origin: *\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n").getBytes(StandardCharsets.ISO_8859_1));
            out.write(b); out.flush();
        } catch (Exception ignored) {}
    }
}
