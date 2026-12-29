package nl.dijkman.plafondled;

import android.content.Context;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Collections;
import java.util.HashMap;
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

/**
 * 29.57 Scenes run by the house server on this phone, without the app page (for Rules.java). The same as scene_run in pc/scan-control.py
 * and runScene / sceneLight in the page (tools/test_scenes.py compares all three). Everything comes out of the shared setup (HouseServer.storeGet).
 * A scene: {id, name, acts: {key: 'on'|'off'}, lv: {key: {b: 1-100 %, c: '#rrggbb', w: warmth 0-100}}, others, timers: ''|'pause'|'resume'}
 */
final class Scenes {
    /** the ways to the devices; tools/java/SceneT.java puts pretend devices here */
    static class Net {
        String[] http(Context c, String url, String body) throws Exception { return Auth.request(url, body, 4000, 6000, Auth.pwFor(c, Auth.hostOf(url))); }
        String[] ikea(Context c, String ip, String method, String path, String body) throws Exception { return Ikea.request(c, ip, method, path, body); }
        String wiz(Context c, String mac, String ip, String json) throws Exception {
            Wiz.load(c);
            try { return Wiz.request(ip, json); } catch (Exception e) {   // a new address from the router?
                JSONArray f = Wiz.find(2500);
                for (int i = 0; i < f.length(); i++) if (mac.equalsIgnoreCase(f.getJSONObject(i).optString("mac").replaceAll("[^0-9a-fA-F]", ""))) return Wiz.request(f.getJSONObject(i).optString("ip"), json);
                throw e;
            }
        }
        String tapo(Context c, String ip, String proto, String json) throws Exception { return Tapo.request(c, ip, proto, json); }
        JSONObject lsc(Context c, String ip, String id, String ver, JSONObject set, JSONArray fresh, String want) throws Exception { return TuyaLan.talk(ip, id, TuyaLan.key(c, id), ver, set, fresh, want); }
        JSONObject lscFind(Context c, String id, String prefix) throws Exception { return TuyaLan.locate(id, TuyaLan.key(c, id), prefix); }
    }
    static Net NET = new Net();

    static final class Result {
        String name = ""; int n, failed;
        final List<String> bad = new ArrayList<>(), skipped = new ArrayList<>();
        final Map<String, String> why = new HashMap<>();
        int done() { return n - failed; }
        synchronized void fail(String nm, int one, String w) { failed += one; if (!bad.contains(nm)) bad.add(nm); if (!why.containsKey(nm)) why.put(nm, w == null || w.isEmpty() ? "error" : w); }
        JSONObject json() throws JSONException { return new JSONObject().put("name", name).put("n", n).put("done", done()).put("bad", new JSONArray(bad)).put("why", new JSONObject(why)).put("skipped", new JSONArray(skipped)); }
    }
    private interface Job { void go() throws Exception; }
    private interface Act { void go(boolean on, Look L) throws Exception; }
    private static final Set<String> BUSY = new HashSet<>();

    // ---------- the shared setup ----------
    static JSONObject store(Context c) { try { return new JSONObject(HouseServer.storeGet(c)); } catch (Exception e) { return new JSONObject(); } }
    static JSONArray arr(JSONObject st, String k) { try { return new JSONArray(st.optString(k, "[]")); } catch (Exception e) { return new JSONArray(); } }
    static JSONObject obj(JSONObject st, String k) { try { return new JSONObject(st.optString(k, "{}")); } catch (Exception e) { return new JSONObject(); } }
    private static JSONObject sub(JSONObject o, String k) { JSONObject x = o.optJSONObject(k); return x == null ? new JSONObject() : x; }
    static String str(JSONObject o, String... ks) { for (String k : ks) { String s = o.isNull(k) ? "" : o.optString(k, ""); if (!s.isEmpty()) return s; } return ""; }
    static Double num(Object v) {
        if (v == null || v == JSONObject.NULL) return null;
        if (v instanceof Boolean) return (Boolean) v ? 1.0 : 0.0;
        try { double d = v instanceof Number ? ((Number) v).doubleValue() : Double.parseDouble(String.valueOf(v)); return Double.isNaN(d) || Double.isInfinite(d) ? null : d; } catch (Exception e) { return null; }
    }
    private static int round(double v) { return (int) Math.floor(v + .5); }
    private static int clamp(int v, int a, int b) { return Math.max(a, Math.min(b, v)); }
    private static String enc(String s) { try { return URLEncoder.encode(s, "UTF-8").replace("+", "%20"); } catch (Exception e) { return s; } }

    /** Brightness / colour / white of one lamp. K = kelvin, 6500 (cool) .. 2200 (warm) */
    private static final class Look {
        Integer b, K; int[] rgb; int h, s; double w;
        Look(JSONObject lv) {
            if (lv == null) return;
            Double x = num(lv.opt("b")), y = num(lv.opt("w")); String c = lv.isNull("c") ? "" : lv.optString("c");
            if (x != null) b = clamp(round(x), 1, 100);
            if (c.matches("#[0-9a-fA-F]{6}")) {
                rgb = new int[]{Integer.parseInt(c.substring(1, 3), 16), Integer.parseInt(c.substring(3, 5), 16), Integer.parseInt(c.substring(5, 7), 16)};
                double r = rgb[0] / 255.0, g = rgb[1] / 255.0, bl = rgb[2] / 255.0, mx = Math.max(r, Math.max(g, bl)), mn = Math.min(r, Math.min(g, bl)), l = (mx + mn) / 2, hh = 0, ss = 0;
                if (mx != mn) { double d = mx - mn; ss = l > .5 ? d / (2 - mx - mn) : d / (mx + mn); hh = 60 * (mx == r ? (g - bl) / d + (g < bl ? 6 : 0) : mx == g ? (bl - r) / d + 2 : (r - g) / d + 4); }
                h = round(hh); s = round(ss * 100);
            } else if (y != null) { w = Math.max(0, Math.min(100, y)); K = round(6500 - w / 100 * 4300); }
        }
        boolean none() { return b == null && rgb == null && K == null; }
    }
    private static int[] hsvRgb(double h, double s, double v) {
        s /= 100; v /= 100; int[] o = new int[3]; int[] q = {5, 3, 1};
        for (int i = 0; i < 3; i++) { double k = (q[i] + h / 60) % 6; o[i] = round((v - v * s * Math.max(0, Math.min(k, Math.min(4 - k, 1)))) * 255); }
        return o;
    }

    // ---------- Tasmota, OpenBeken, Shelly ----------
    private static String text(Context c, String url, String body) throws Exception {
        if (!HouseServer.allowed(url) || url.replaceFirst("^put:", "").startsWith("https:")) throw new Exception("Blocked: only addresses in your own network");
        String[] r = NET.http(c, url, body);
        if (Integer.parseInt(r[0]) >= 400) throw new Exception("HTTP " + r[0]);
        return r[1] == null ? "" : r[1].trim();
    }
    static JSONObject getj(Context c, String url) throws Exception { String t = text(c, url, null); try { return new JSONObject(t); } catch (Exception e) { return new JSONObject(); } }
    private static JSONObject rpc(Context c, String h, String m, Object... kv) throws Exception {
        StringBuilder q = new StringBuilder();
        for (int i = 0; i < kv.length; i += 2) q.append(i == 0 ? "?" : "&").append(kv[i]).append("=").append(enc(kv[i + 1] instanceof String ? JSONObject.quote((String) kv[i + 1]) : String.valueOf(kv[i + 1])));
        return getj(c, "http://" + h + "/rpc/" + m + q);
    }
    private static void tas(Context c, JSONObject st, JSONObject d, String cmd) throws Exception {
        String pw = str(d, "pw"); if (pw.isEmpty()) pw = str(st, "tas_pw");
        JSONObject r = getj(c, "http://" + d.optString("ip").split("#")[0] + "/cm?" + (pw.isEmpty() ? "" : "user=admin&password=" + enc(pw) + "&") + "cmnd=" + enc(cmd));
        if (r.has("WARNING") || r.optString("Command").matches("Unknown|Error")) throw new Exception(r.optString("WARNING", "does not know " + cmd.split(" ")[0]));
    }
    private static String ns(String comp) {
        switch (comp) { case "cct": return "CCT"; case "rgbcct": return "RGBCCT"; case "rgb": return "RGB"; case "rgbw": return "RGBW"; case "light": return "Light"; default: return "Switch"; }
    }
    private static void sw(Context c, JSONObject st, JSONObject d, boolean on, Look L) throws Exception {
        String key = d.optString("ip"), h = key.split("#")[0], rel = key.contains("#") ? key.substring(key.indexOf('#') + 1) : "";
        Integer mired = L.K == null ? null : clamp(round(1e6 / L.K), 153, 500);
        if ("shelly".equals(d.optString("kind"))) {
            String cp = str(d, "comp"); if (cp.isEmpty()) cp = "switch";
            Integer k = mired == null ? null : clamp(round(1e6 / mired), 2700, 6500);
            if (d.optInt("gen", 1) < 2) {
                if (!cp.equals("g1light")) { getj(c, "http://" + h + "/relay/0?turn=" + (on ? "on" : "off")); return; }
                String q = "turn=" + (on ? "on" : "off");
                if (on && L.b != null) q += "&brightness=" + L.b; else if (on && L.rgb != null) q += "&brightness=100";
                if (on && k != null) q += "&temp=" + k;
                getj(c, "http://" + h + "/light/0?" + q); return;
            }
            List<Object> p = new ArrayList<>(Arrays.<Object>asList("id", 0, "on", on));
            if (on && !ns(cp).equals("Switch")) {
                if (L.rgb != null) {
                    p.addAll(Arrays.<Object>asList("brightness", L.b == null ? 100 : L.b));
                    if (cp.startsWith("rgb")) { int[] x = hsvRgb(L.h, L.s, 100); p.addAll(Arrays.<Object>asList("rgb", "[" + x[0] + "," + x[1] + "," + x[2] + "]")); }
                    if (cp.equals("rgbcct")) p.addAll(Arrays.<Object>asList("mode", "rgb"));
                } else {
                    if (L.b != null) p.addAll(Arrays.<Object>asList("brightness", L.b));
                    if (k != null && cp.endsWith("cct")) p.addAll(Arrays.<Object>asList("ct", k));
                    if (k != null && cp.equals("rgbcct")) p.addAll(Arrays.<Object>asList("mode", "cct"));
                }
            }
            for (int i = 0; i < p.size(); i += 2) if (p.get(i).equals("rgb")) p.set(i + 1, new JSONArray((String) p.get(i + 1)));
            rpc(c, h, ns(cp) + ".Set", p.toArray()); return;
        }
        if (!on || L.none()) { tas(c, st, d, "Power" + (rel.isEmpty() || rel.equals("1") ? "" : rel) + (on ? " ON" : " OFF")); return; }
        if (L.rgb != null) { tas(c, st, d, "HSBColor " + L.h + "," + L.s + "," + (L.b == null ? 100 : L.b)); return; }
        if (L.b != null) tas(c, st, d, "Dimmer " + L.b);
        if (mired != null) tas(c, st, d, "CT " + mired);
    }
    /** Pause / resume the schedules inside a Tasmota or a Shelly Gen2+ (the schedules themselves stay there) */
    private static void timers(Context c, JSONObject st, JSONObject d, boolean on) throws Exception {
        if (!"shelly".equals(d.optString("kind"))) { tas(c, st, d, "Timers " + (on ? 1 : 0)); return; }
        String h = d.optString("ip").split("#")[0];
        rpc(c, h, "KVS.Set", "key", "tsc_on", "value", on ? "1" : "0");
        Object it = rpc(c, h, "KVS.GetMany", "match", "tsc_t*").opt("items"); List<String> vs = new ArrayList<>();
        if (it instanceof JSONArray) for (int i = 0; i < ((JSONArray) it).length(); i++) { JSONObject x = ((JSONArray) it).optJSONObject(i); if (x != null) vs.add(x.optString("value")); }
        if (it instanceof JSONObject) for (Iterator<String> i = ((JSONObject) it).keys(); i.hasNext(); ) { JSONObject x = ((JSONObject) it).optJSONObject(i.next()); if (x != null) vs.add(x.optString("value")); }
        for (String v : vs) try {   // "E|M|T|D|A|job[|B]", older ones are JSON
            String[] f = v.split("\\|", -1); String e, dd, j;
            if (v.startsWith("{") || v.startsWith("\\")) { JSONObject o = new JSONObject(v.replaceAll("\\\\+\"", "\"")); e = String.valueOf(o.optInt("E")); dd = o.optString("D"); j = o.isNull("j") ? "" : o.optString("j"); }
            else { if (f.length < 6) continue; e = f[0]; dd = f[3]; j = f[5]; }
            if (!j.isEmpty()) rpc(c, h, "Schedule.Update", "id", Integer.parseInt(j), "enable", on && e.equals("1") && dd.contains("1"));
        } catch (JSONException | NumberFormatException ignored) { }
    }

    // ---------- Philips Hue, IKEA, WiZ, TP-Link, LSC / Tuya ----------
    static String hueUrl(JSONObject H, String path) { return "http://" + H.optString("ip") + "/api/" + H.optString("key") + path; }
    static JSONObject hueLights(Context c, JSONObject H) throws Exception {
        try { return new JSONObject(text(c, hueUrl(H, "/lights"), null)); } catch (JSONException e) { throw new Exception("the Bridge does not know this app any more"); }
    }
    private static void hue(Context c, JSONObject H, String i, JSONObject lamp, boolean on, Look L) throws Exception {
        if (!sub(lamp, "state").optBoolean("reachable", true)) throw new Exception("not reachable");
        JSONObject p = new JSONObject().put("on", on);
        if (on) {
            if (L.b != null) p.put("bri", Math.max(1, round(L.b / 100.0 * 254)));
            if (L.rgb != null) p.put("hue", Math.min(65535, round(L.h / 360.0 * 65535))).put("sat", round(L.s / 100.0 * 254));
            else if (L.K != null) { JSONObject r = sub(sub(sub(lamp, "capabilities"), "control"), "ct"); p.put("ct", clamp(round(1e6 / L.K), r.optInt("min", 153), r.optInt("max", 500))); }
        }
        String t = text(c, "put:" + hueUrl(H, "/lights/" + i + "/state"), p.toString());
        try { JSONArray a = new JSONArray(t); for (int k = 0; k < a.length(); k++) { JSONObject e = a.getJSONObject(k).optJSONObject("error"); if (e != null) throw new Exception(e.optString("description", "the Bridge refused it")); } } catch (JSONException ignored) { }
    }
    static JSONArray ikeaDevs(Context c, String hub) throws Exception {
        String[] r = NET.ikea(c, hub, "GET", "/v1/devices", null);
        if (Integer.parseInt(r[0]) >= 400) throw new Exception("HTTP " + r[0] + " " + r[1]);
        return new JSONArray(r[1]);
    }
    private static void ikea(Context c, String hub, String id, boolean on, Look L) throws Exception {
        List<JSONObject> parts = new ArrayList<>(); parts.add(new JSONObject().put("isOn", on));
        if (on) {
            if (L.b != null) parts.add(new JSONObject().put("lightLevel", L.b));
            if (L.rgb != null) parts.add(new JSONObject().put("colorHue", L.h).put("colorSaturation", L.s >= 100 ? 1 : L.s / 100.0));
            else if (L.K != null) parts.add(new JSONObject().put("colorTemperature", L.K));
        }
        for (JSONObject a : parts) {   // one request per kind: the hub refuses them together
            String[] r = NET.ikea(c, hub, "PATCH", "/v1/devices/" + enc(id), new JSONArray().put(new JSONObject().put("attributes", a)).toString());
            if (Integer.parseInt(r[0]) >= 400) throw new Exception("HTTP " + r[0]);
        }
    }
    private static void wiz(Context c, JSONObject x, boolean on, Look L) throws Exception {
        JSONObject p = new JSONObject().put("state", on);
        if (on) {
            if (L.b != null) p.put("dimming", Math.max(10, L.b));
            if (L.rgb != null) p.put("r", L.rgb[0]).put("g", L.rgb[1]).put("b", L.rgb[2]); else if (L.K != null) p.put("temp", L.K);
        }
        JSONObject r = new JSONObject(NET.wiz(c, x.optString("m").toLowerCase(Locale.ROOT), x.optString("ip"), new JSONObject().put("method", "setPilot").put("params", p).toString()));
        if (r.has("error") || !sub(r, "result").optBoolean("success", true)) throw new Exception(sub(r, "error").optString("message", "refused"));
    }
    private static int tapoErr(JSONObject v) {   // Tapo: error_code on top, Kasa: err_code inside each part of the answer
        int e = v.optInt("error_code", 0); if (e == 0) e = v.optInt("err_code", 0);
        for (Iterator<String> i = v.keys(); e == 0 && i.hasNext(); ) { JSONObject s = v.optJSONObject(i.next()); if (s != null) e = tapoErr(s); }
        return e;
    }
    private static void tapo(Context c, JSONObject x, boolean on, Look L) throws Exception {
        JSONObject a = new JSONObject(), o = new JSONObject();
        if (on) {
            if (L.b != null) a.put("brightness", L.b);
            if (L.rgb != null) a.put("hue", L.h).put("saturation", L.s).put("color_temp", 0); else if (L.K != null) a.put("color_temp", L.K);
        }
        if ("kasa".equals(x.optString("f"))) {
            JSONObject relay = new JSONObject().put("set_relay_state", new JSONObject().put("state", on ? 1 : 0));
            if ("plug".equals(x.optString("k"))) o.put("system", relay);
            else if (x.optString("mod").toUpperCase(Locale.ROOT).matches("(HS220|KS220|KS230|ES20M|KP405).*")) {
                o.put("system", relay); if (a.has("brightness")) o.put("smartlife.iot.dimmer", new JSONObject().put("set_brightness", new JSONObject().put("brightness", a.get("brightness"))));
            } else o.put("smartlife.iot.smartbulb.lightingservice", new JSONObject().put("transition_light_state", a.put("on_off", on ? 1 : 0).put("transition_period", 0)));
        } else o.put("method", "set_device_info").put("params", a.put("device_on", on));
        String p = str(x, "p"), t = NET.tapo(c, x.optString("ip"), p.isEmpty() ? "klap" : p, o.toString());
        int e = t == null || t.isEmpty() ? 0 : tapoErr(new JSONObject(t)); if (e != 0) throw new Exception("TP-Link error " + e);
    }

    private static String dp(JSONObject C, String rx) { for (Iterator<String> i = C.keys(); i.hasNext(); ) { String k = i.next(); if (sub(C, k).optString("c").matches(rx)) return k; } return null; }
    private static int ki(String k) { try { return k == null ? 0 : Integer.parseInt(k); } catch (Exception e) { return 0; } }
    private static String hx(double v, int n) { return String.format(Locale.ROOT, "%0" + n + "x", Math.max(0, round(v))); }
    private static String lscCol(boolean neu, double h, double s, double v) {
        if (neu) return hx(h, 4) + hx(s * 10, 4) + hx(v * 10, 4);
        int[] q = hsvRgb(h, s, v); return hx(q[0], 2) + hx(q[1], 2) + hx(q[2], 2) + hx(h, 4) + hx(s * 2.55, 2) + hx(v * 2.55, 2);
    }
    private static void lsc(Context c, JSONObject st, JSONObject x, boolean on, Look L) throws Exception {
        String id = x.optString("m"), ip = x.optString("ip"), ver = str(x, "v"); JSONObject C = sub(x, "c"), out = new JSONObject();
        String B = dp(C, "bright_value(_v2|_1)?"), T = dp(C, "temp_value(_v2)?"), CO = dp(C, "colou?r_data(_v2)?"), W = dp(C, "work_mode"), CD = dp(C, "countdown(_1)?");
        boolean neu = ki(dp(C, "switch_led")) >= 20 || ki(dp(C, "bright_value.*")) >= 20, lamp = B != null || CO != null; int mx = neu ? 1000 : 255, mn = neu ? 10 : 25;
        JSONArray sw = x.optJSONArray("sw"); for (int i = 0; sw != null && i < sw.length(); i++) out.put(sw.optString(i), on);
        if (out.length() == 0) throw new Exception("no switch known: add it again");
        JSONObject times = x.optJSONObject("t"); boolean hasT = times != null && times.length() > 0; JSONObject now = new JSONObject();
        if (on && lamp && (hasT || !L.none() && !(L.b != null && (L.rgb != null || L.K != null)))) {   // what does it show now?
            StringBuilder want = new StringBuilder(); for (String k : new String[]{B, CO, W}) if (k != null) want.append(want.length() > 0 ? "," : "").append(k);
            now = NET.lsc(c, ip, id, ver, null, null, want.toString()).getJSONObject("dps");
        }
        int[] hsv = {0, 100, 100};
        if (CO != null) try {
            String v = now.optString(CO); if (v.length() == 14) v = v.substring(6);
            if (v.length() == 12) hsv = new int[]{Integer.parseInt(v.substring(0, 4), 16) % 360, round(Integer.parseInt(v.substring(4, 8), 16) / 10.0), round(Integer.parseInt(v.substring(8), 16) / 10.0)};
            else if (v.length() == 8) hsv = new int[]{Integer.parseInt(v.substring(0, 4), 16) % 360, round(Integer.parseInt(v.substring(4, 6), 16) / 2.55), round(Integer.parseInt(v.substring(6), 16) / 2.55)};
        } catch (NumberFormatException ignored) { }
        boolean col = CO != null && W != null && "colour".equals(now.optString(W)); Double nb = B == null ? null : num(now.opt(B));
        int bri = clamp(col ? hsv[2] : round((nb == null || nb == 0 ? mx : nb) / mx * 100), 1, 100);
        if (on && lamp) {
            JSONObject lk = sub(x, "lk"); Double lb = num(lk.opt("b")); boolean lc = lk.optBoolean("c") || lk.optInt("c") > 0;
            if (CO != null && L.rgb != null) { out.put(CO, lscCol(neu, L.h, L.s, L.b == null ? bri : L.b)); if (W != null) out.put(W, "colour"); }
            else if (L.K != null) white(out, W, B, T, mn, mx, L.b == null ? bri : L.b, 100.0 - round(L.w));
            else if (L.b != null && col) out.put(CO, lscCol(neu, hsv[0], hsv[1], L.b));
            else if (L.b != null) white(out, W, B, T, mn, mx, L.b, null);
            else if (hasT && bri <= 1 && lb != null && lb > 1) {   // after its own Off time it sleeps at 1 %: back to how it looked
                if (CO != null && lc) { Double a = num(lk.opt("h")), s = num(lk.opt("s")); out.put(CO, lscCol(neu, a == null ? 0 : a, s == null ? 0 : s, lb)); if (W != null) out.put(W, "colour"); }
                else white(out, W, B, T, mn, mx, lb, num(lk.opt("t")));
            }
            if (CD != null) { int a = x.optInt("ao") * 60, t = lscOffIn(st, x, Calendar.getInstance()), s = a > 0 && t > 0 ? Math.min(a, t) : a > 0 ? a : t; if (s > 0) out.put(CD, s); }   // auto-off or its next Off time goes along
        } else if (!on && lamp && CD != null && (x.optInt("ao") > 0 || hasT || x.has("cd"))) out.put(CD, 0);   // our countdown stops with it
        try { NET.lsc(c, ip, id, ver, out, null, null); }
        catch (Exception e) {
            JSONObject f = NET.lscFind(c, id, ip.substring(0, ip.lastIndexOf('.') + 1));   // a new address from the router?
            if (ip.equals(f.optString("ip"))) throw e;
            NET.lsc(c, f.getString("ip"), id, str(f, "v").isEmpty() ? ver : f.optString("v"), out, null, null);
        }
    }
    private static void white(JSONObject out, String W, String B, String T, int mn, int mx, double b, Double t) throws JSONException {
        if (W != null && B != null) out.put(W, "white");
        if (B != null) out.put(B, Math.max(mn, round(b / 100 * mx)));
        if (T != null && t != null) out.put(T, round(t / 100 * mx));
    }
    /** Seconds until the next Off time of an LSC / Tuya lamp (0 = none in the next 24 hours) */
    static int lscOffIn(JSONObject st, JSONObject x, Calendar k) {
        JSONObject ts = x.optJSONObject("t"); if (ts == null || !x.optBoolean("ton", true)) return 0;
        int sec = k.get(Calendar.HOUR_OF_DAY) * 3600 + k.get(Calendar.MINUTE) * 60 + k.get(Calendar.SECOND), dow = k.get(Calendar.DAY_OF_WEEK) - 1, best = 0;
        for (Iterator<String> i = ts.keys(); i.hasNext(); ) {
            JSONObject v = ts.optJSONObject(i.next()); if (v == null || v.optInt("A", 1) != 0 || v.optInt("E", 1) == 0) continue;
            int q = WizSched.minute(v, v.optInt("M") == 0 ? null : Rules.sun(st, k)); if (q < 0) continue;
            int s = q * 60 - sec, day = dow; if (s <= 0) { s += 86400; day = (day + 1) % 7; } s += 8;
            String D = v.optString("D"); if (D.length() > day && D.charAt(day) == '1' && s <= 86400 && (best == 0 || s < best)) best = s;
        }
        return best;
    }

    // ---------- one scene ----------
    static JSONObject find(JSONObject st, String ident) {
        JSONArray S = arr(st, "tas_scenes"); JSONObject byName = null;
        for (int i = 0; i < S.length(); i++) { JSONObject s = S.optJSONObject(i); if (s == null || str(s, "id").isEmpty()) continue; if (s.optString("id").equals(ident)) return s; if (byName == null && s.optString("name").trim().equalsIgnoreCase(ident.trim())) byName = s; }
        return byName;
    }
    static Result run(Context c, String ident) throws Exception {
        JSONObject st = store(c), sc = find(st, ident); if (sc == null) throw new Exception("no such scene");
        String id = sc.optString("id");
        synchronized (BUSY) { if (!BUSY.add(id)) throw new Exception("this scene is already running"); }
        try { return run(c, st, sc); } finally { synchronized (BUSY) { BUSY.remove(id); } }
    }
    static Result run(final Context c, final JSONObject st, final JSONObject sc) throws Exception {
        final Result R = new Result(); R.name = str(sc, "name");
        final JSONObject acts = sub(sc, "acts"), lvs = sub(sc, "lv"); final boolean others = sc.optBoolean("others") || sc.optInt("others") > 0;
        final Integer tm = "pause".equals(sc.optString("timers")) ? Integer.valueOf(0) : "resume".equals(sc.optString("timers")) ? Integer.valueOf(1) : null;
        final Map<String, List<Object[]>> jobs = new LinkedHashMap<>();   // one list per box that has to answer (never two questions at once to one switch)
        class Add {
            Boolean want(String key) { String a = str(acts, key); if (a.isEmpty() && others) a = "off"; return a.equals("on") ? Boolean.TRUE : a.equals("off") ? Boolean.FALSE : null; }
            boolean any(String p) { if (others) return true; for (Iterator<String> i = acts.keys(); i.hasNext(); ) { String k = i.next(); if (k.startsWith(p) && acts.optString(k).matches("on|off")) return true; } return false; }
            void job(String box, String name, int one, Job j) { List<Object[]> l = jobs.get(box); if (l == null) jobs.put(box, l = new ArrayList<>()); l.add(new Object[]{name, one, j}); }
            void add(String box, String name, String key, final Act f) {
                final Boolean on = want(key); if (on == null) return;
                final Look L = new Look(on ? lvs.optJSONObject(key) : null); R.n++; job(box, name, 1, () -> f.go(on, L));
            }
        }
        final Add A = new Add(); Set<String> paused = new HashSet<>();
        JSONArray devs = arr(st, "tas_devs");
        for (int i = 0; i < devs.length(); i++) {
            final JSONObject d = devs.optJSONObject(i); if (d == null || !d.optString("ip").matches("[\\w.:-]+(#\\d+)?")) continue;
            String key = d.optString("ip"), box = key.split("#")[0], name = str(d, "friendly", "name", "ip");
            A.add(box, name, key, (on, L) -> sw(c, st, d, on, L));
            if (tm != null && A.want(key) != null) {
                if (d.optInt("obk") > 0 || "shelly".equals(d.optString("kind")) && d.optInt("gen", 1) < 2) R.skipped.add("schedules of " + name);
                else if (paused.add(box)) A.job(box, name, 0, () -> timers(c, st, d, tm == 1));
            }
        }
        final JSONObject H = obj(st, "tas_hue");
        if (!str(H, "ip").isEmpty() && !str(H, "key").isEmpty() && A.any("hue:")) try {
            JSONObject G = hueLights(c, H); boolean mine = false;
            for (Iterator<String> i = G.keys(); i.hasNext(); ) { final String k = i.next(); final JSONObject l = G.optJSONObject(k); if (l == null) continue; mine |= A.want("hue:" + k) != null; A.add("hue", l.optString("name", "Lamp " + k), "hue:" + k, (on, L) -> hue(c, H, k, l, on, L)); }
            if (tm != null && mine) R.skipped.add("schedules of Philips Hue");
        } catch (Exception e) { R.n++; R.fail("Philips Hue Bridge", 1, msg(e)); }
        final String hub = str(obj(st, "tas_ikea"), "ip");
        if (!hub.isEmpty() && A.any("ikea:")) try {
            JSONArray G = ikeaDevs(c, hub); boolean mine = false;
            for (int i = 0; i < G.length(); i++) {
                JSONObject d = G.optJSONObject(i); if (d == null || d.optBoolean("isHidden") || !(d.optString("type").equals("light") || d.optString("deviceType").matches("light|outlet"))) continue;
                final String id = d.optString("id"); JSONObject a = sub(d, "attributes"); String nm = str(a, "customName", "model"); mine |= A.want("ikea:" + id) != null;
                A.add("ikea", nm.isEmpty() ? "IKEA" : nm, "ikea:" + id, (on, L) -> ikea(c, hub, id, on, L));
            }
            if (tm != null && mine) R.skipped.add("schedules of IKEA");
        } catch (Exception e) { R.n++; R.fail("IKEA hub", 1, msg(e)); }
        for (String[] b : new String[][]{{"tas_wiz", "wiz:", "WiZ lamp"}, {"tas_tapo", "tapo:", "TP-Link"}, {"tas_lsc", "lsc:", "LSC / Tuya"}}) {
            JSONArray l = arr(st, b[0]); final String p = b[1];
            for (int i = 0; i < l.length(); i++) {
                final JSONObject x = l.optJSONObject(i); if (x == null || str(x, "m").isEmpty() || str(x, "ip").isEmpty()) continue;
                String nm = str(x, "n", "mod");
                A.add(p + x.optString("m"), nm.isEmpty() ? b[2] : nm, p + x.optString("m"), (on, L) -> {
                    if (p.equals("tapo:")) tapo(c, x, on, L); else if (p.equals("lsc:")) lsc(c, st, x, on, L);
                    else { wiz(c, x, on, L); int ao = x.optInt("ao"); WizSched.setAuto(c, x.optString("m").toLowerCase(Locale.ROOT), x.optString("ip"), on && ao > 0 ? System.currentTimeMillis() + ao * 60000L : 0); }
                });
            }
        }
        for (String[] b : new String[][]{{"govee:", "Govee"}, {"snf:", "Sonoff (eWeLink)"}}) {
            int k = 0; for (Iterator<String> i = acts.keys(); i.hasNext(); ) { String a = i.next(); if (a.startsWith(b[0]) && acts.optString(a).matches("on|off")) k++; }
            if (k > 0) R.skipped.add(k + " " + b[1] + " (only from the app itself)");
        }
        if (jobs.isEmpty()) return R;
        ExecutorService ex = Executors.newFixedThreadPool(Math.min(24, jobs.size()));
        for (final List<Object[]> l : jobs.values()) ex.execute(() -> { for (Object[] j : l) try { ((Job) j[2]).go(); } catch (Throwable e) { R.fail((String) j[0], (Integer) j[1], msg(e)); } });
        ex.shutdown(); ex.awaitTermination(90, TimeUnit.SECONDS);
        return R;
    }
    static String msg(Throwable e) { return e.getMessage() == null ? e.toString() : e.getMessage(); }

    /** Network errors in plain words, never a password or key */
    static String why(String s) {
        s = String.valueOf(s).replaceAll("(password=)[^&\\s]*", "$1…").replaceAll("(/api/)[\\w-]{20,}", "$1…");
        return java.util.regex.Pattern.compile("no route|timed out|timeout|refused|unreachable|failed to connect|unable to resolve|no answer|not reachable|reset|host is down|EHOST", java.util.regex.Pattern.CASE_INSENSITIVE).matcher(s).find() ? "not reachable" : s.length() > 80 ? s.substring(0, 80) : s;
    }
    private Scenes() { }
}
