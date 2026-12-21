package nl.dijkman.plafondled;
import android.content.Context;
public class T { public static void main(String[] a) throws Exception {
  Context c = new Context();
  System.out.println("no acct: " + Tapo.probe(c, "127.0.0.1"));
  System.out.println(Tapo.setCreds(c, "luberth@example.com", "secret pw"));
  System.out.println("probe: " + Tapo.probe(c, "127.0.0.1"));
  System.out.println("on: " + Tapo.request(c, "127.0.0.1", "klap", "{\"method\":\"set_device_info\",\"params\":{\"device_on\":true}}"));
  System.out.println("energy: " + Tapo.request(c, "127.0.0.1", "klap", "{\"method\":\"get_energy_usage\"}"));
  for (int i = 0; i < 3; i++) Tapo.request(c, "127.0.0.1", "klap", "{\"method\":\"get_device_info\"}");
  System.out.println("after many: ok");
  System.out.println(Tapo.setCreds(c, "luberth@example.com", "wrong"));
  try { Tapo.probe(c, "127.0.0.1"); System.out.println("wrong pw probe: " + Tapo.probe(c, "127.0.0.1")); } catch (Exception e) { System.out.println("E " + e); }
} }
