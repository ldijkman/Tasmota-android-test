package nl.dijkman.plafondled;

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

/**
 * WiZ lamps and plugs (also sold as "Philips Smart LED, connected by WiZ"), test 28.82.
 * Each lamp is on the Wi-Fi itself (no hub) and answers small JSON messages over UDP on port 38899:
 * getPilot (state), setPilot (on/off, dimming, temp, r/g/b, sceneId), getSystemConfig (moduleName, mac, fwVersion).
 * Needs "Allow local communication" in the WiZ app (Settings › Security; on by default). No password, no pairing.
 * Only private (home network) addresses; nothing leaves the home network.
 */
final class Wiz {
    static final int PORT = 38899;

    /** One message to one lamp, the answer as text. UDP can drop a packet, so it is sent up to 3 times. */
    static String request(String ip, String json) throws Exception {
        if (!Ikea.isPrivate(ip)) throw new Exception("not a home network address");
        Home.check(ip);
        new JSONObject(json);   // only JSON goes out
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
