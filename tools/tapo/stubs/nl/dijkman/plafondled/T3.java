package nl.dijkman.plafondled;
import android.content.Context;
/** UDP search: fake_tapo_udp.py answers for .1 (KLAP), .2 (AES), .4 (TPAP, blocked), .7 (TPAP, no web server at all), .8 (camera), .9 (router: must be left out) */
public class T3 { public static void main(String[] a) throws Exception {
  Context c = new Context(); long t = System.currentTimeMillis();
  org.json.JSONArray L = Tapo.find(c, "127.0.0."); System.out.println("no account, " + (System.currentTimeMillis() - t) + " ms");
  for (int i = 0; i < L.length(); i++) { L.getJSONObject(i).remove("info"); System.out.println("  " + L.get(i)); }
  Tapo.setCreds(c, "luberth@example.com", "secret pw"); L = Tapo.find(c, "127.0.0."); System.out.println("with account");
  for (int i = 0; i < L.length(); i++) { L.getJSONObject(i).remove("info"); System.out.println("  " + L.get(i)); }
  for (int i : new int[]{2, 7, 6, 99}) System.out.println("one ." + i + ": " + Tapo.one(c, "127.0.0." + i));
  System.exit(0);
} }
