package nl.dijkman.plafondled;
import org.json.*;
/** Runs TuyaLan.java on a PC against fake_plug.py */
public class LanT { public static void main(String[] a) throws Exception {
  String K = "k3y#0123456789ab"; JSONArray F = new JSONArray("[18,19,20]");
  for (String v : new String[]{"3.1", "3.3", "3.4", "3.5", "22"}) { String ip = "127.0.0." + v.replace(".", "");
    String ver = v.equals("22") ? "3.3" : v; long t = System.nanoTime();
    System.out.println(v + " read  " + TuyaLan.talk(ip, "dev" + v, K, ver, null, F, "1,18,19,20"));
    System.out.println(v + " on    " + TuyaLan.talk(ip, "dev" + v, K, ver, new JSONObject("{\"1\":true}"), null, null));
    System.out.println(v + " read  " + TuyaLan.talk(ip, "dev" + v, K, ver, null, null, "1,19"));
    System.out.println(v + " off   " + TuyaLan.talk(ip, "dev" + v, K, ver, new JSONObject("{\"1\":false}"), null, null));
    System.out.printf("%s      4 talks in %d ms%n", v, (System.nanoTime() - t) / 1000000); t = System.nanoTime();
    try { System.out.println(v + " which version? " + TuyaLan.talk(ip, "dev" + v, K, "", null, null, null)); } catch (Exception e) { System.out.println(v + " which version? " + e); }
    System.out.printf("%s      found out in %d ms%n", v, (System.nanoTime() - t) / 1000000);
    try { System.out.println("BAD " + TuyaLan.talk(ip, "dev" + v, "wrongwrongwrong1", ver, null, null, null)); } catch (Exception e) { System.out.println(v + " wrong key: " + e.getMessage()); } }
  try { TuyaLan.talk("127.0.0.99", "x", K, "3.3", null, null, null); } catch (Exception e) { System.out.println("nobody: " + e.getMessage()); }
  for (String h : a) { byte[] x = new byte[h.length() / 2]; for (int i = 0; i < x.length; i++) x[i] = (byte) Integer.parseInt(h.substring(2 * i, 2 * i + 2), 16); System.out.println("heard " + TuyaLan.heard(x)); } } }
