package nl.dijkman.plafondled;
import org.json.*;
import android.content.*;
import java.util.*;
/** Runs Ewe.java on a PC against fake_sonoff.py and sonoff-key.py. args: my ip, code of the key program */
public class EweT {
  static int ok, bad;
  static void t(String n, boolean c) { if (c) ok++; else bad++; System.out.println((c ? "OK   " : "BAD  ") + n); }
  static String err(java.util.concurrent.Callable<Object> j) { try { j.call(); return "no error"; } catch (Exception e) { return String.valueOf(e.getMessage()); } }
  static JSONObject one(Context c, String id, String ip) throws Exception { JSONArray a = Ewe.read(c, new JSONArray().put(new JSONObject().put("id", id).put("ip", ip))).getJSONArray("devs"); return a.length() == 0 ? null : a.getJSONObject(0); }
  public static void main(String[] a) throws Exception {
    Context c = new Context(); String ip = a[0], pre = ip.substring(0, ip.lastIndexOf('.') + 1), R4 = "1000000001", OLD = "1000000002", CH4 = "1000000003", DIY = "1000000004";
    if (a.length > 1) {
      t("wrong number refused", err(() -> Ewe.fromPc(c, a[1].equals("111111") ? "222222" : "111111", pre, "")).contains("not the number"));
      t("5 digits: said so", err(() -> Ewe.fromPc(c, "12345", pre, "")).contains("6 digits"));
      t("keys from the PC", Ewe.fromPc(c, a[1], pre, "").getInt("n") == 2);
      System.out.println("     " + Ewe.names(c)); t("names without keys", Ewe.names(c).length() == 2 && !Ewe.names(c).toString().contains("89ab"));
      t("nobody shows a number", err(() -> { Ewe.PC = 8809; try { return Ewe.fromPc(c, "123456", pre, ""); } finally { Ewe.PC = 8802; } }).contains("no PC found")); }
    else t("keys as text", Ewe.text(c, "1000000001 01234567-89ab-cdef-0123-456789abcdef My R4\nblah\n1000000002: aaaaaaaa-89ab-cdef-0123-456789abcdef") == 2);
    long t0 = System.nanoTime(); JSONArray l = Ewe.find(c, pre, "").getJSONArray("devs"); System.out.printf("     search %d ms%n", (System.nanoTime() - t0) / 1000000);
    Map<String, JSONObject> m = new HashMap<>(); for (int i = 0; i < l.length(); i++) { m.put(l.getJSONObject(i).getString("id"), l.getJSONObject(i)); System.out.println("     " + l.getJSONObject(i)); }
    t("finds all 4", m.size() == 4); t("R4 readable, port right", m.get(R4).has("S") && m.get(R4).getInt("port") == 8081); t("no key: said so", m.get(CH4).optString("err").equals("key"));
    t("DIY needs no key", m.get(DIY).has("S") && !m.get(DIY).getBoolean("enc")); t("no Wi-Fi name to the page", !l.toString().contains("HomeNet") && !l.toString().contains("aa:bb"));
    t("by address", Ewe.find(c, "", ip).getJSONArray("devs").length() == 4);
    JSONArray o0 = new JSONArray("[0]");
    t0 = System.nanoTime(); Ewe.power(c, R4, ip, 8081, true, o0, true); System.out.printf("     on %d ms%n", (System.nanoTime() - t0) / 1000000);
    t0 = System.nanoTime(); JSONObject r = one(c, R4, ip); System.out.printf("     read %d ms%n", (System.nanoTime() - t0) / 1000000); t("R4 on", Ewe.isOn(r.getJSONObject("S"), o0));
    Ewe.power(c, R4, ip, 8081, true, o0, null); t("R4 toggle = off", !Ewe.isOn(one(c, R4, ip).getJSONObject("S"), o0));
    new java.net.URL("http://" + ip + ":8081/hang/4").openStream().close(); Ewe.power(c, R4, ip, 8081, true, o0, true); t("R4 hangs up 4 times: tried again", Ewe.isOn(one(c, R4, ip).getJSONObject("S"), o0));
    Ewe.power(c, OLD, ip, 8082, true, null, true); t("old BASIC on", Ewe.isOn(one(c, OLD, ip).getJSONObject("S"), null));
    Ewe.power(c, DIY, ip, 8084, false, null, true); t("DIY on", Ewe.isOn(one(c, DIY, ip).getJSONObject("S"), null));
    JSONArray p = one(c, R4, ip).getJSONObject("S").getJSONArray("pulses"); p.getJSONObject(0).put("pulse", "on").put("width", 2000); Ewe.power(c, R4, ip, 8081, true, o0, false); Ewe.send(c, R4, ip, 8081, true, "pulses", new JSONObject().put("pulses", p)); Ewe.power(c, R4, ip, 8081, true, o0, true); Thread.sleep(2600);
    t("auto-off in the Sonoff", !Ewe.isOn(one(c, R4, ip).getJSONObject("S"), o0));
    t("no key: clear", err(() -> { Ewe.power(c, CH4, ip, 8083, true, new JSONArray("[1]"), true); return 0; }).contains("no key"));
    Ewe.text(c, "{\"1000000003\":{\"key\":\"bbbbbbbb-89ab-cdef-0123-456789abcdef\",\"name\":\"Four\",\"model\":\"4CHR3\"},\"1000000001\":{\"key\":\"ffffffff-89ab-cdef-0123-456789abcdef\"}}");
    Ewe.power(c, CH4, ip, 8083, true, new JSONArray("[1,3]"), true); r = one(c, CH4, ip).getJSONObject("S"); t("4 outlets: only 2 and 4", Ewe.isOn(r, new JSONArray("[1]")) && Ewe.isOn(r, new JSONArray("[3]")) && !Ewe.isOn(r, new JSONArray("[0,2]")));
    t("wrong key: reading", one(c, R4, ip).optString("err").equals("badkey")); String e = err(() -> { Ewe.power(c, R4, ip, 8081, true, o0, true); return 0; }); System.out.println("     " + e); t("wrong key: switching", e.contains("get the key again"));
    t("unknown command", err(() -> { Ewe.send(c, OLD, ip, 8082, true, "switches", new JSONObject().put("switches", new JSONArray())); return 0; }).contains("does not know"));
    t("not allowed", err(() -> { Ewe.send(c, OLD, ip, 8082, true, "ota", new JSONObject()); return 0; }).contains("not allowed"));
    t0 = System.nanoTime(); t("nobody there: empty", one(c, "1000000009", ip) == null); System.out.printf("     after %d ms%n", (System.nanoTime() - t0) / 1000000);
    t("nobody there: switching", err(() -> { Ewe.power(c, DIY, ip, 8099, false, null, true); return 0; }).contains("no answer"));
    int sl = 0; for (int i = 0; i < 300; i++) { String x = Ewe.text(R4, "01234567-89ab-cdef-0123-456789abcdef", new JSONObject("{\"switches\":[{\"outlet\":0,\"switch\":\"on\"}]}")); if (x.contains("\\/")) sl += 1000; else if (x.contains("/")) sl++; new JSONObject(x); }
    System.out.println("     messages with a / in them: " + sl + " of 300"); t("never an escaped slash", sl > 100 && sl < 1000);
    byte[] junk = new byte[60]; new Random(1).nextBytes(junk); junk[2] |= (byte) 0x80; for (int i = 0; i < 3000; i++) { new Random(i).nextBytes(junk); junk[2] |= (byte) 0x80; Ewe.heard(junk, 60, "10.0.0.1", new HashMap<>()); } t("junk on the network: no crash", true);
    System.out.println(ok + " OK, " + bad + " BAD"); System.exit(bad); } }
