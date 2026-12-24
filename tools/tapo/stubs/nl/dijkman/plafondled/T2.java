package nl.dijkman.plafondled;
import android.content.Context;
/** Older "AES" login + blocked firmware: fake_tapo_aes.py on 127.0.0.2 (v2), .3 (v1), .4 (blocked), .5 (short sessions), fake_tapo.py on .1, a normal web server on .6 */
public class T2 { public static void main(String[] a) throws Exception {
  Context c = new Context();
  System.out.println("no account .2: " + Tapo.probe(c, "127.0.0.2"));
  Tapo.setCreds(c, "luberth@example.com", "secret pw");
  for (int i = 1; i <= 6; i++) System.out.println("probe ." + i + ": " + Tapo.probe(c, "127.0.0." + i));
  for (String ip : new String[]{"127.0.0.2", "127.0.0.3"}) {
    System.out.println(ip + " on: " + Tapo.request(c, ip, "klap", "{\"method\":\"set_device_info\",\"params\":{\"device_on\":true}}"));
    System.out.println(ip + " info: " + Tapo.request(c, ip, "klap", "{\"method\":\"get_device_info\"}"));
    System.out.println(ip + " energy: " + Tapo.request(c, ip, "klap", "{\"method\":\"get_energy_usage\"}")); }
  int ok = 0; for (int i = 0; i < 20; i++) if (Tapo.request(c, "127.0.0.5", "klap", "{\"method\":\"get_device_info\"}").contains("P110")) ok++;
  System.out.println("20 requests with sessions of 3: ok " + ok);
  try { System.out.println(Tapo.request(c, "127.0.0.4", "klap", "{\"method\":\"get_device_info\"}")); } catch (Exception e) { System.out.println("blocked: " + e.getMessage()); }
  System.out.println("find: " + Tapo.find(c, "127.0.0."));
  Tapo.setCreds(c, "luberth@example.com", "wrong");
  System.out.println("wrong pw .2: " + Tapo.probe(c, "127.0.0.2"));
  try { Tapo.request(c, "127.0.0.2", "klap", "{\"method\":\"get_device_info\"}"); } catch (Exception e) { System.out.println("wrong pw: " + e.getMessage()); }
  System.exit(0);
} }
