package nl.dijkman.plafondled;

import org.json.JSONArray;
import org.json.JSONObject;

import java.net.DatagramPacket;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.InterfaceAddress;
import java.net.MulticastSocket;
import java.net.NetworkInterface;
import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Govee lamps and LED strips, test 29.15. Govee's official "LAN API": each device is on the Wi-Fi itself (no hub)
 * and takes small JSON messages over UDP. Needs "LAN Control" switched on per device in the Govee Home app.
 *   scan      → multicast 239.255.255.250 port 4001, devices answer to our port 4002 (ip, device id, sku)
 *   devStatus → device port 4003, answer to our port 4002 (onOff, brightness, color r/g/b, colorTemInKelvin)
 *   turn / brightness / colorwc → device port 4003, no answer
 * No password, no account, no cloud. Only private (home network) addresses.
 */
final class Govee {
    static final int SCAN = 4001, LISTEN = 4002, CMD = 4003;
    static final String GROUP = "239.255.255.250";
    private static MulticastSocket sock;

    /** The one socket on port 4002 (the devices always answer there). Shared, so every use is synchronized on Govee.class. */
    private static MulticastSocket sock() throws Exception {
        if (sock != null && !sock.isClosed()) return sock;
        MulticastSocket s = new MulticastSocket(null);
        s.setReuseAddress(true);
        try { s.bind(new InetSocketAddress(LISTEN)); }
        catch (Exception e) { s.close(); throw new Exception("port 4002 is in use by another app"); }
        s.setTimeToLive(2);
        sock = s;
        return s;
    }

    private static void drain(MulticastSocket s) {   // old answers that came late
        byte[] b = new byte[2048];
        try { s.setSoTimeout(1); while (true) s.receive(new DatagramPacket(b, b.length)); } catch (Exception ignored) { }
    }

    private static JSONObject read(MulticastSocket s, String fromIp, String cmd, long until) throws Exception {
        byte[] b = new byte[2048];
        while (true) {
            long left = until - System.currentTimeMillis();
            if (left <= 0) return null;
            s.setSoTimeout((int) Math.max(1, left));
            DatagramPacket p = new DatagramPacket(b, b.length);
            try { s.receive(p); } catch (SocketTimeoutException t) { return null; }
            if (fromIp != null && !fromIp.equals(p.getAddress().getHostAddress())) continue;
            try {
                JSONObject m = new JSONObject(new String(p.getData(), 0, p.getLength(), StandardCharsets.UTF_8)).optJSONObject("msg");
                if (m != null && cmd.equals(m.optString("cmd"))) {
                    JSONObject d = m.optJSONObject("data");
                    if (d == null) d = new JSONObject();
                    if (!d.has("ip")) d.put("ip", p.getAddress().getHostAddress());
                    return d;
                }
            } catch (Exception ignored) { }
        }
    }

    /** One message to one device: {"msg":{"cmd":…,"data":{…}}}. devStatus waits for the answer (3 tries); others are sent twice. */
    static String request(String ip, String json) throws Exception {
        if (!Ikea.isPrivate(ip)) throw new Exception("not a home network address");
        Home.check(ip);
        JSONObject m = new JSONObject(json).getJSONObject("msg");
        String cmd = m.getString("cmd");
        if (!cmd.matches("devStatus|turn|brightness|colorwc")) throw new Exception("not allowed: " + cmd);
        byte[] out = json.getBytes(StandardCharsets.UTF_8);
        InetAddress to = InetAddress.getByName(ip);
        synchronized (Govee.class) {
            MulticastSocket s = sock();
            if (!"devStatus".equals(cmd)) {
                s.send(new DatagramPacket(out, out.length, to, CMD));
                Thread.sleep(40);
                s.send(new DatagramPacket(out, out.length, to, CMD));
                return "{\"ok\":true}";
            }
            drain(s);
            for (int i = 0; i < 3; i++) {
                s.send(new DatagramPacket(out, out.length, to, CMD));
                JSONObject d = read(s, ip, "devStatus", System.currentTimeMillis() + 700);
                if (d != null) { d.remove("ip"); return d.toString(); }
            }
        }
        throw new Exception("no answer (is LAN Control on in the Govee Home app?)");
    }

    /** Scan: [{ip, device, sku, fw, st: devStatus}] for every device that answers (about ms milliseconds). */
    static String find(int ms) throws Exception {
        byte[] q = "{\"msg\":{\"cmd\":\"scan\",\"data\":{\"account_topic\":\"reserve\"}}}".getBytes(StandardCharsets.UTF_8);
        Map<String, JSONObject> got = new LinkedHashMap<>();
        synchronized (Govee.class) {
            MulticastSocket s = sock();
            drain(s);
            InetAddress grp = InetAddress.getByName(GROUP);
            long end = System.currentTimeMillis() + ms;
            for (int round = 0; round < 3; round++) {
                boolean sent = false;
                for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                    try {
                        if (!ni.isUp() || ni.isLoopback() || !ni.supportsMulticast()) continue;
                        boolean v4 = false;
                        for (InterfaceAddress a : ni.getInterfaceAddresses()) if (a.getAddress() instanceof Inet4Address && Ikea.isPrivate(a.getAddress().getHostAddress())) v4 = true;
                        if (!v4) continue;
                        s.setNetworkInterface(ni);
                        s.send(new DatagramPacket(q, q.length, grp, SCAN));
                        sent = true;
                    } catch (Exception ignored) { }
                }
                if (!sent) s.send(new DatagramPacket(q, q.length, grp, SCAN));
                long stop = Math.min(end, System.currentTimeMillis() + ms / 3);
                JSONObject d;
                while ((d = read(s, null, "scan", stop)) != null) {
                    String ip = d.optString("ip");
                    if (Ikea.isPrivate(ip) && d.has("device")) got.put(d.optString("device"), d);
                }
            }
        }
        JSONArray out = new JSONArray();
        for (JSONObject d : got.values()) {
            JSONObject o = new JSONObject();
            o.put("ip", d.optString("ip"));
            o.put("device", d.optString("device"));
            o.put("sku", d.optString("sku"));
            o.put("fw", d.optString("wifiVersionSoft", d.optString("bleVersionSoft", "")));
            try { o.put("st", new JSONObject(request(d.optString("ip"), "{\"msg\":{\"cmd\":\"devStatus\",\"data\":{}}}"))); } catch (Exception ignored) { }
            out.put(o);
        }
        return out.toString();
    }
}
