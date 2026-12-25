package nl.dijkman.plafondled;

import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.zip.CRC32;

import javax.crypto.Cipher;
import javax.crypto.Mac;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * LSC Smart Connect / Tuya plugs on the home Wi-Fi, LOCAL (test, 29.30): straight to the device on tcp port 6668, no cloud.
 * Only the device's own "local key" is needed; Tuya.java gets it once from the user's Tuya account.
 * Written after tinytuya 1.22 (MIT License, Copyright (c) Jason Cox) https://github.com/jasonacox/tinytuya
 *  - 3.1: questions in plain JSON, commands AES-ECB + md5;  3.2 / 3.3: AES-ECB with the local key, CRC32
 *  - 3.4: first a session key (nonces + HMAC), then AES-ECB + HMAC;  3.5: session key, then AES-GCM (frames start with 6699)
 * A device takes only one connection at a time, so every talk is short: connect, ask, close.
 * Search: the devices call out every few seconds on udp 6666 (plain), 6667 (encrypted) and, when asked, 7000 (3.5).
 */
final class TuyaLan {
    static int PORT = 6668;                       // not final: the PC test
    private static final int CONTROL = 7, STATUS = 8, QUERY = 10, CONTROL_NEW = 13, QUERY_NEW = 16, UPDATE = 18, START = 3, RESP = 4, FINISH = 5, ASK = 0x25;
    private static final int P55 = 0x55AA, P66 = 0x6699;
    static final String[] VERSIONS = {"3.3", "3.4", "3.5", "3.1"};
    private static final SecureRandom RND = new SecureRandom();
    private static byte[] udpKey() throws Exception { return MessageDigest.getInstance("MD5").digest(b("yGAdlopoPVldABfn")); }

    // ---------- small tools ----------
    private static byte[] b(String s) { return s.getBytes(StandardCharsets.UTF_8); }
    private static byte[] cat(byte[]... p) { ByteArrayOutputStream o = new ByteArrayOutputStream(); for (byte[] x : p) o.write(x, 0, x.length); return o.toByteArray(); }
    private static byte[] ecb(int mode, byte[] key, byte[] x, boolean pad) throws Exception {
        Cipher c = Cipher.getInstance(pad ? "AES/ECB/PKCS5Padding" : "AES/ECB/NoPadding");
        c.init(mode, new SecretKeySpec(key, "AES"));
        return c.doFinal(x);
    }
    private static byte[] gcm(int mode, byte[] key, byte[] iv, byte[] aad, byte[] x) throws Exception {
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(mode, new SecretKeySpec(key, "AES"), new GCMParameterSpec(128, iv));
        if (aad != null) c.updateAAD(aad);
        return c.doFinal(x);
    }
    private static byte[] hmac(byte[] key, byte[] x) throws Exception { Mac m = Mac.getInstance("HmacSHA256"); m.init(new SecretKeySpec(key, "HmacSHA256")); return m.doFinal(x); }
    private static byte[] random(int n) { byte[] r = new byte[n]; RND.nextBytes(r); return r; }

    private static final class Msg { int cmd, code; byte[] data; }

    /** One frame. key = HMAC / GCM key, null = CRC32 */
    private static byte[] pack(int prefix, int seq, int cmd, byte[] data, byte[] key) throws Exception {
        if (prefix == P66) {
            byte[] iv = random(12), head = ByteBuffer.allocate(18).putInt(P66).putShort((short) 0).putInt(seq).putInt(cmd).putInt(data.length + 28).array();
            return cat(head, iv, gcm(Cipher.ENCRYPT_MODE, key, iv, Arrays.copyOfRange(head, 4, 18), data), new byte[]{0, 0, (byte) 0x99, 0x66});
        }
        byte[] x = cat(ByteBuffer.allocate(16).putInt(P55).putInt(seq).putInt(cmd).putInt(data.length + (key == null ? 8 : 36)).array(), data), sum;
        if (key != null) sum = hmac(key, x);
        else { CRC32 c = new CRC32(); c.update(x); sum = ByteBuffer.allocate(4).putInt((int) c.getValue()).array(); }
        return cat(x, sum, new byte[]{0, 0, (byte) 0xAA, 0x55});
    }

    /** body = everything after the length field, without the end mark */
    private static Msg unpack55(byte[] head, byte[] body, byte[] key) throws Exception {
        int n = body.length - (key == null ? 8 : 36);
        if (n < 0) throw new Exception("short answer");
        if (key != null && !Arrays.equals(hmac(key, cat(head, Arrays.copyOf(body, n))), Arrays.copyOfRange(body, n, n + 32))) throw new WrongKey();
        Msg m = new Msg();
        m.cmd = ByteBuffer.wrap(head).getInt(8);
        int at = n >= 4 && body[0] == 0 && body[1] == 0 && body[2] == 0 ? 4 : 0;   // a result code is in front of most answers
        if (at == 4) m.code = body[3] & 255;
        m.data = Arrays.copyOfRange(body, at, n);
        return m;
    }

    static final class WrongKey extends Exception { WrongKey() { super("the device does not accept this key (paired again? Then add it again)"); } }

    /** One conversation */
    private static final class Talk implements AutoCloseable {
        final String id, ver;
        final byte[] real;
        byte[] key;
        final boolean v34, v35;
        int seq = 1;
        final Socket s = new Socket();
        DataInputStream in;

        Talk(String ip, String id, String key, String ver) throws Exception {
            this.id = id; this.ver = ver; this.real = this.key = key.getBytes(StandardCharsets.ISO_8859_1);
            v34 = ver.equals("3.4"); v35 = ver.equals("3.5");
            try {
                s.connect(new InetSocketAddress(ip, PORT), 2500);
                s.setTcpNoDelay(true);
                s.setSoTimeout(3000);
                in = new DataInputStream(s.getInputStream());
                if (v34 || v35) session();
            } catch (Exception e) { close(); throw e; }
        }
        @Override public void close() { try { s.close(); } catch (Exception e) { } }

        private void session() throws Exception {
            byte[] mine = random(16);
            send(START, mine);
            Msg m = read();
            if (m.cmd != RESP || m.data.length < 48) throw new WrongKey();
            if (!Arrays.equals(hmac(real, mine), Arrays.copyOfRange(m.data, 16, 48))) throw new WrongKey();
            byte[] its = Arrays.copyOf(m.data, 16), x = new byte[16];
            send(FINISH, hmac(real, its));
            for (int i = 0; i < 16; i++) x[i] = (byte) (mine[i] ^ its[i]);
            key = v34 ? ecb(Cipher.ENCRYPT_MODE, real, x, false) : Arrays.copyOf(gcm(Cipher.ENCRYPT_MODE, real, Arrays.copyOf(mine, 12), null, x), 16);
        }

        void send(int cmd, byte[] x) throws Exception {
            boolean plainHead = cmd == QUERY || cmd == QUERY_NEW || cmd == UPDATE || cmd == START || cmd == FINISH;
            byte[] head = plainHead ? new byte[0] : cat(b(ver), new byte[12]), f;
            if (v35) f = pack(P66, seq++, cmd, cat(head, x), key);
            else if (v34) f = pack(P55, seq++, cmd, ecb(Cipher.ENCRYPT_MODE, key, cat(head, x), true), key);
            else if (!ver.equals("3.1")) f = pack(P55, seq++, cmd, cat(head, ecb(Cipher.ENCRYPT_MODE, key, x, true)), null);
            else if (cmd == CONTROL) {
                String e = Base64.encodeToString(ecb(Cipher.ENCRYPT_MODE, key, x, true), Base64.NO_WRAP);
                StringBuilder h = new StringBuilder();
                for (byte v : MessageDigest.getInstance("MD5").digest(cat(b("data=" + e + "||lpv=3.1||"), key))) h.append(String.format("%02x", v & 255));
                f = pack(P55, seq++, cmd, b("3.1" + h.substring(8, 24) + e), null);
            } else f = pack(P55, seq++, cmd, x, null);
            s.getOutputStream().write(f);
            s.getOutputStream().flush();
        }

        Msg read() throws Exception {
            int p = in.readInt();
            for (int i = 0; p != P55 && p != P66; i++) { if (i > 4000) throw new Exception("strange answer"); p = p << 8 | in.readUnsignedByte(); }
            byte[] head = new byte[p == P66 ? 18 : 16];
            ByteBuffer.wrap(head).putInt(p);
            in.readFully(head, 4, head.length - 4);
            int n = ByteBuffer.wrap(head).getInt(head.length - 4);
            if (n < 0 || n > 20000) throw new Exception("strange answer");
            byte[] body = new byte[n];
            in.readFully(body);
            if (p == P66) {
                in.readInt();   // end mark
                if (!v35 || n < 28) throw new WrongKey();
                Msg m = new Msg();
                m.cmd = ByteBuffer.wrap(head).getInt(10);
                try { m.data = gcm(Cipher.DECRYPT_MODE, key, Arrays.copyOf(body, 12), Arrays.copyOfRange(head, 4, 18), Arrays.copyOfRange(body, 12, n)); }
                catch (javax.crypto.AEADBadTagException e) { throw new WrongKey(); }
                if (m.data.length >= 4 && m.data[0] == 0 && m.data[1] == 0 && m.data[2] == 0 && m.cmd != STATUS) { m.code = m.data[3] & 255; m.data = Arrays.copyOfRange(m.data, 4, m.data.length); }
                return m;
            }
            if (v35) throw new WrongKey();
            Msg m = unpack55(head, body, v34 ? key : null);
            if (m.data.length == 0) return m;
            if (v34) { try { m.data = ecb(Cipher.DECRYPT_MODE, key, m.data, m.cmd != RESP || m.data.length % 48 != 0); } catch (javax.crypto.BadPaddingException e) { throw new WrongKey(); } }
            else {
                String t = new String(m.data, 0, Math.min(3, m.data.length), StandardCharsets.ISO_8859_1);
                if (t.equals("3.1") && m.data.length > 19) m.data = ecb(Cipher.DECRYPT_MODE, key, Base64.decode(new String(m.data, 19, m.data.length - 19, StandardCharsets.ISO_8859_1), Base64.DEFAULT), true);
                else {
                    if (t.matches("3\\.[23]") && m.data.length > 15) m.data = Arrays.copyOfRange(m.data, 15, m.data.length);
                    if (m.data.length > 0 && m.data.length % 16 == 0) try { m.data = ecb(Cipher.DECRYPT_MODE, key, m.data, true); }
                    catch (javax.crypto.BadPaddingException e) { throw new WrongKey(); }
                }
            }
            return m;
        }
        /** The JSON in an answer (behind a version mark or result code), or null */
        static JSONObject json(Msg m) {
            String t = new String(m.data, StandardCharsets.UTF_8);
            int i = t.indexOf('{');
            if (i < 0 || i > 24) return null;
            try { return new JSONObject(t.substring(i, t.lastIndexOf('}') + 1)); } catch (Exception e) { return null; }
        }
        static JSONObject dps(Msg m) {
            JSONObject o = json(m);
            if (o == null) return null;
            if (o.optJSONObject("dps") != null) return o.optJSONObject("dps");
            return o.optJSONObject("data") == null ? null : o.optJSONObject("data").optJSONObject("dps");
        }

        private String now() { return String.valueOf(System.currentTimeMillis() / 1000); }

        /** All values: {"1":true,"19":421,…}. fresh = the energy meter's values that must be measured now */
        JSONObject query(JSONArray fresh, String want) throws Exception {
            JSONObject got = new JSONObject(), who = new JSONObject().put("gwId", id).put("devId", id).put("uid", id).put("t", now());
            send(v34 || v35 ? QUERY_NEW : QUERY, v34 || v35 ? b("{}") : b(who.toString()));
            boolean again = false;
            for (long end = System.currentTimeMillis() + 5000; System.currentTimeMillis() < end; ) {
                Msg m;
                try { m = read(); } catch (SocketTimeoutException e) { if (got.length() > 0) break; throw e; }
                JSONObject d = dps(m);
                if (d != null) { merge(got, d); if (m.cmd != STATUS || again) break; s.setSoTimeout(900); continue; }
                String t = new String(m.data, StandardCharsets.UTF_8);
                if (!again && t.contains("unvalid")) {   // some devices want to hear which values ("device22")
                    again = true;
                    JSONObject w = new JSONObject();
                    for (String k : (want == null || want.isEmpty() ? "1" : want).split(",")) w.put(k, JSONObject.NULL);
                    send(CONTROL_NEW, b(new JSONObject().put("devId", id).put("uid", id).put("t", now()).put("dps", w).toString()));
                } else if (m.cmd == QUERY || m.cmd == QUERY_NEW) { if (m.data.length > 0 && !t.contains("{")) throw new WrongKey(); if (m.code != 0) throw new Exception("the device refuses (code " + m.code + ")"); }
            }
            if (got.length() == 0) throw new Exception("no values from the device");
            if (fresh != null && fresh.length() > 0) try {
                send(UPDATE, b(new JSONObject().put("dpId", fresh).toString()));
                s.setSoTimeout(700);
                for (int i = 0; i < 4; i++) { JSONObject d = dps(read()); if (d != null) { merge(got, d); break; } }
            } catch (Exception e) { }   // not every plug knows this question
            return got;
        }

        JSONObject set(JSONObject want) throws Exception {
            JSONObject got = new JSONObject();
            if (v34 || v35) send(CONTROL_NEW, b(new JSONObject().put("protocol", 5).put("t", System.currentTimeMillis() / 1000).put("data", new JSONObject().put("dps", want)).toString()));
            else send(CONTROL, b(new JSONObject().put("devId", id).put("uid", id).put("t", now()).put("dps", want).toString()));
            boolean ack = false;
            s.setSoTimeout(2500);
            try {
                for (int i = 0; i < 6; i++) {
                    Msg m = read();
                    if (m.code != 0) throw new Exception("the device refuses (code " + m.code + ")");
                    JSONObject d = dps(m);
                    if (d != null) { merge(got, d); if (got.has(want.keys().next())) break; }
                    else if (!ack) { ack = true; s.setSoTimeout(900); }
                }
            } catch (SocketTimeoutException | java.io.EOFException e) { if (!ack && got.length() == 0) throw e; }
            return got;
        }
        private static void merge(JSONObject a, JSONObject d) throws Exception { for (java.util.Iterator<String> i = d.keys(); i.hasNext(); ) { String k = i.next(); a.put(k, d.get(k)); } }
    }

    private static final Map<String, Object> LOCKS = new LinkedHashMap<>();
    private static Object lock(String ip) { synchronized (LOCKS) { Object o = LOCKS.get(ip); if (o == null) LOCKS.put(ip, o = new Object()); return o; } }

    /** set = null / {}: only read. ver "" = find out. → {dps:{…}, v:"3.3"} */
    static JSONObject talk(String ip, String id, String key, String ver, JSONObject set, JSONArray fresh, String want) throws Exception {
        if (!Ikea.isPrivate(ip)) throw new Exception("not a home network address");
        Home.check(ip);
        if (key == null || key.length() != 16) throw new Exception("no local key: add the device again");
        List<String> v = new ArrayList<>();
        if (ver != null && ver.matches("3\\.[1-5]")) v.add(ver);
        else v.addAll(Arrays.asList(VERSIONS));
        Exception last = null;
        synchronized (lock(ip)) {
            for (String x : v) {
                try (Talk t = new Talk(ip, id, key, x)) {
                    JSONObject d = set == null || set.length() == 0 ? t.query(fresh, want) : t.set(set);
                    return new JSONObject().put("dps", d).put("v", x);
                } catch (java.net.ConnectException | java.net.NoRouteToHostException e) { throw new Exception("not reachable at " + ip + " (off, or the Tuya app is using it?)"); }
                catch (SocketTimeoutException e) { last = new Exception("no answer from the device"); }
                catch (java.io.IOException e) { last = new Exception("the device closed the connection (Tuya app open? Or paired again: then add it again)"); }
                catch (Exception e) { last = e; }
                if (v.size() > 1) Thread.sleep(250);
            }
        }
        throw last;
    }

    // ---------- search ----------
    /** [{id, ip, v}] of the Tuya devices that call out within ms */
    static JSONArray find(int ms) { return find(ms, null); }
    /** stop as soon as this id is heard (null = listen the whole time) */
    private static JSONArray find(int ms, final String only) {
        final Map<String, JSONObject> got = Collections.synchronizedMap(new LinkedHashMap<String, JSONObject>());
        List<Thread> all = new ArrayList<>();
        final long end = System.currentTimeMillis() + ms;
        for (final int port : new int[]{6666, 6667, 7000}) {
            Thread t = new Thread(() -> {
                try (DatagramSocket s = new DatagramSocket(null)) {
                    s.setReuseAddress(true);
                    s.setBroadcast(true);
                    s.bind(new InetSocketAddress(port));
                    byte[] buf = new byte[2048];
                    long asked = 0;
                    while (System.currentTimeMillis() < end && (only == null || !got.containsKey(only))) {
                        if (port == 7000 && System.currentTimeMillis() - asked > 2500) { asked = System.currentTimeMillis(); try { ask(s); } catch (Exception e) { } }
                        s.setSoTimeout((int) Math.max(1, Math.min(1000, end - System.currentTimeMillis())));
                        DatagramPacket p = new DatagramPacket(buf, buf.length);
                        try { s.receive(p); } catch (SocketTimeoutException e) { continue; }
                        JSONObject o = heard(Arrays.copyOf(buf, p.getLength()));
                        if (o == null || o.optString("gwId").isEmpty()) continue;   // also our own question
                        String ip = p.getAddress().getHostAddress();
                        if (Ikea.isPrivate(ip)) got.put(o.optString("gwId"), new JSONObject().put("id", o.optString("gwId")).put("ip", ip).put("v", o.optString("version")));
                    }
                } catch (Exception e) { }   // this port is in use: the others still listen
            });
            t.start();
            all.add(t);
        }
        for (Thread t : all) try { t.join(ms + 1500); } catch (InterruptedException e) { }
        return new JSONArray(got.values());
    }
    private static void ask(DatagramSocket s) throws Exception {
        for (java.util.Enumeration<java.net.NetworkInterface> e = java.net.NetworkInterface.getNetworkInterfaces(); e.hasMoreElements(); )
            for (java.net.InterfaceAddress a : e.nextElement().getInterfaceAddresses()) {
                if (a.getBroadcast() == null || !Ikea.isPrivate(a.getAddress().getHostAddress())) continue;
                byte[] q = pack(P66, 0, ASK, b(new JSONObject().put("from", "app").put("ip", a.getAddress().getHostAddress()).toString()), udpKey());
                s.send(new DatagramPacket(q, q.length, a.getBroadcast(), 7000));
            }
    }
    static JSONObject heard(byte[] x) {
        try {
            byte[] d = x;
            if (x.length > 28 && ByteBuffer.wrap(x).getInt() == P55) {
                d = Arrays.copyOfRange(x, 16, x.length - 8);
                if (d.length > 4 && d[0] == 0 && d[1] == 0 && d[2] == 0) d = Arrays.copyOfRange(d, 4, d.length);
                if (d[0] != '{') d = ecb(Cipher.DECRYPT_MODE, udpKey(), d, true);
            } else if (x.length > 50 && ByteBuffer.wrap(x).getInt() == P66) d = gcm(Cipher.DECRYPT_MODE, udpKey(), Arrays.copyOfRange(x, 18, 30), Arrays.copyOfRange(x, 4, 18), Arrays.copyOfRange(x, 30, x.length - 4));
            else if (x[0] != '{') d = ecb(Cipher.DECRYPT_MODE, udpKey(), x, true);
            String t = new String(d, StandardCharsets.UTF_8);
            return new JSONObject(t.substring(t.indexOf('{'), t.lastIndexOf('}') + 1));
        } catch (Exception e) { return null; }
    }

    /** Where is this device? First listen, then knock on port 6668 of the whole network and try the key. {ip, v} */
    static JSONObject locate(final String id, String key, String prefix) throws Exception {
        JSONArray l = find(9000, id);
        for (int i = 0; i < l.length(); i++) if (id.equals(l.getJSONObject(i).optString("id"))) return l.getJSONObject(i);
        if (prefix == null || !prefix.matches("\\d+\\.\\d+\\.\\d+\\.")) throw new Exception("not found on this Wi-Fi");   // no prefix = only listen
        final List<String> open = Collections.synchronizedList(new ArrayList<String>());
        ExecutorService ex = Executors.newFixedThreadPool(48);
        for (int i = 1; i < 255; i++) {
            final String ip = prefix + i;
            ex.execute(() -> { try (Socket s = new Socket()) { s.connect(new InetSocketAddress(ip, PORT), 900); open.add(ip); } catch (Exception e) { } });
        }
        ex.shutdown();
        ex.awaitTermination(15, TimeUnit.SECONDS);
        Thread.sleep(400);
        for (long end = System.currentTimeMillis() + 45000; !open.isEmpty() && System.currentTimeMillis() < end; ) {
            String ip = open.remove(0);
            try { return new JSONObject().put("id", id).put("ip", ip).put("v", talk(ip, id, key, "", null, null, null).getString("v")); } catch (Exception e) { }
        }
        throw new Exception("not found on this Wi-Fi: is it on, and on the same network as this phone (not the guest Wi-Fi)?");
    }

    // ---------- the saved keys: only in this app's private storage, the page never sees them ----------
    private static android.content.SharedPreferences prefs(android.content.Context c) { return c.getApplicationContext().getSharedPreferences("tuyalan", android.content.Context.MODE_PRIVATE); }
    static String key(android.content.Context c, String id) throws Exception {
        String k = prefs(c).getString(id, "");
        if (k.isEmpty()) throw new Exception("no key saved for this device: add it again (☰ › LSC / Tuya)");
        return k;
    }
    static void forget(android.content.Context c, String id) { prefs(c).edit().remove(id).commit(); }

    /** Get this device's key and its list of values from Tuya (once), find it on the Wi-Fi and try it.
     *  → {id, n, cat, mod, ip, v, codes:{"1":{c:"switch_1", s:0}, "19":{c:"cur_power", s:1}}, dps:{…}} */
    static JSONObject add(android.content.Context c, String id, String prefix) throws Exception {
        JSONObject d = Tuya.device(c, id);
        String key = d.optString("local_key");
        if (key.length() != 16) throw new Exception("Tuya gives no local key for this device");
        JSONObject codes = new JSONObject();
        try { codes = Tuya.codes(c, id); } catch (Exception e) { }   // then the page guesses from the values
        JSONObject at = locate(id, key, prefix);
        JSONObject a = talk(at.getString("ip"), id, key, at.optString("v"), null, null, join(codes));
        prefs(c).edit().putString(id, key).commit();
        return new JSONObject().put("id", id).put("n", d.optString("name")).put("cat", d.optString("category")).put("mod", d.optString("product_name"))
                .put("ip", at.getString("ip")).put("v", a.getString("v")).put("codes", codes).put("dps", a.getJSONObject("dps"));
    }
    private static String join(JSONObject o) { StringBuilder s = new StringBuilder(); for (java.util.Iterator<String> i = o.keys(); i.hasNext(); ) s.append(s.length() > 0 ? "," : "").append(i.next()); return s.toString(); }
}
