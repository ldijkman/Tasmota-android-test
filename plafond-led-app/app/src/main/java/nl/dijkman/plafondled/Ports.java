package nl.dijkman.plafondled;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.URL;

/**
 * 29.62 Network scan / Find cameras: two more doors at every address.
 * 8080 = Camera Stream (an old phone as camera), 8800 = our house server (phone, PC or Pi).
 * Plain questions to one address, so it also works through Tailscale, where a call to the whole Wi-Fi (SSDP) does not arrive.
 * An open port is not enough (other things use 8080, a Tailscale router can seem to answer for an empty address): the answer must be ours.
 * Never sends a password or a PIN.
 */
final class Ports {
    static final int CAM = 8080, HOUSE = 8800;
    private Ports() { }

    /** {stream, cam, server} and / or {house, hid, hkind, hnet, hname}, or null when neither is there */
    static JSONObject look(String ip) { return look(ip, CAM, HOUSE); }

    static JSONObject look(String ip, int cam, int house) {
        JSONObject o = new JSONObject();
        try {
            if (open(ip, cam)) {
                JSONObject j = json("http://" + ip + ":" + cam + "/status");
                if (j != null && "Camera Stream".equals(j.optString("name"))) {
                    o.put("stream", "http://" + ip + ":" + cam + "/stream");
                    String n = j.isNull("camera") ? "" : j.optString("camera", "").trim();
                    if (!n.isEmpty()) o.put("cam", n.length() > 60 ? n.substring(0, 60) : n);
                    o.put("server", "CameraStream/" + j.optString("version", "?"));
                }
            }
            if (open(ip, house)) {
                JSONObject j = json("http://" + ip + ":" + house + "/manifest.json");   // the house server gives this one without its PIN
                if (j != null && "Scan & Control".equals(j.optString("short_name"))) {
                    o.put("house", "http://" + ip + ":" + house + "/");
                    who(j.optJSONObject("house"), o);
                }
            }
        } catch (Exception ignored) { }
        return o.length() == 0 ? null : o;
    }

    /** 29.63: what a house server says about itself (id, PC or phone, cable or Wi-Fi, name); only known words, short names. Same as house_info in the PC version */
    private static void who(JSONObject h, JSONObject o) throws Exception {
        if (h == null) return;
        String id = text(h, "id", 20), kind = text(h, "kind", 9), net = text(h, "net", 9), name = text(h, "name", 60);
        if (id.matches("[0-9a-f]{12}")) o.put("hid", id);
        if (kind.equals("pc") || kind.equals("phone")) o.put("hkind", kind);
        if (net.equals("lan") || net.equals("wifi")) o.put("hnet", net);
        if (!name.isEmpty()) o.put("hname", name);
    }
    private static String text(JSONObject h, String k, int max) {
        Object v = h.opt(k);
        if (!(v instanceof String)) return "";
        String s = ((String) v).trim();
        return s.length() > max ? s.substring(0, max) : s;
    }

    private static boolean open(String ip, int port) {
        Socket s = new Socket();
        try { s.connect(new InetSocketAddress(ip, port), 1200); return true; }
        catch (Exception e) { return false; }
        finally { try { s.close(); } catch (Exception ignored) { } }
    }

    private static JSONObject json(String url) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(url).openConnection();
            c.setConnectTimeout(1500);
            c.setReadTimeout(2500);
            c.setInstanceFollowRedirects(false);
            if (c.getResponseCode() != 200) return null;
            InputStream in = c.getInputStream();
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            byte[] buf = new byte[2048];
            int n;
            long end = System.currentTimeMillis() + 4000;   // something that never stops sending (another camera)
            while (b.size() < 16384 && System.currentTimeMillis() < end && (n = in.read(buf)) > 0) b.write(buf, 0, n);
            return new JSONObject(b.toString("UTF-8"));
        } catch (Exception e) {
            return null;
        } finally { if (c != null) c.disconnect(); }
    }
}
