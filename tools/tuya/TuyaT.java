package nl.dijkman.plafondled;
/** Runs Tuya.java on a PC against fake_tuya.py (stubs from ../tapo/stubs) */
public class TuyaT { public static void main(String[] a) throws Exception {
  android.content.Context c = new android.content.Context(); Tuya.LOGIN = "http://127.0.0.1:8099";
  System.out.println("ready " + Tuya.ready(c));
  try { Tuya.start("wrong1"); } catch (Exception e) { System.out.println("wrong code: " + e.getMessage()); }
  try { Tuya.start("a b&c"); } catch (Exception e) { System.out.println("bad code: " + e.getMessage()); }
  System.out.println(Tuya.start("AbC123")); while (!Tuya.check(c)) { System.out.println("waiting"); Thread.sleep(50); }
  System.out.println("ready " + Tuya.ready(c)); System.out.println(Tuya.devices(c));
  String u = Tuya.stream(c, "bf1234567890abcdefgh", "hls"); System.out.println(u); System.out.println(Tuya.test(c, "bf1234567890abcdefgh")); System.out.println(Tuya.test(c, "bfnohls0000000000002"));
  try { Tuya.stream(c, "../x", "hls"); } catch (Exception e) { System.out.println(e.getMessage()); }
  Tuya.logout(c); System.out.println("ready " + Tuya.ready(c)); } }
