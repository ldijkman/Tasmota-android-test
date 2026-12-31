package nl.dijkman.plafondled;
import android.content.Context;
import org.json.*;
import java.io.*;
import java.net.*;
import java.util.*;
/** Runs Scenes.java and Rules.java on a PC for tools/test_scenes.py and tools/test_rules.py: one JSON command per line on stdin, one answer per line. args: port of the pretend devices */
public class SceneT {
  static int PORT; static final Context C = new Context();
  static String ask(String fn, Object... a) throws Exception {
    HttpURLConnection h = (HttpURLConnection) new URL("http://127.0.0.1:" + PORT + "/" + fn).openConnection(Proxy.NO_PROXY); h.setDoOutput(true); JSONArray p = new JSONArray(); for (Object x : a) p.put(x == null ? JSONObject.NULL : x instanceof JSONObject || x instanceof JSONArray ? x : String.valueOf(x));
    h.getOutputStream().write(p.toString().getBytes("UTF-8")); int code = h.getResponseCode(); InputStream in = code < 400 ? h.getInputStream() : h.getErrorStream(); String t = new String(in.readAllBytes(), "UTF-8"); if (code >= 400) throw new IOException(t); return t; }
  public static void main(String[] a) throws Exception {
    PORT = Integer.parseInt(a[0]); Rules.SYNC = true;
    Scenes.NET = new Scenes.Net() {
      @Override String[] http(Context c, String u, String b) throws Exception { return new String[]{"200", ask("http", u, b)}; }
      @Override String[] ikea(Context c, String ip, String m, String p, String b) throws Exception { return new String[]{"200", ask("ikea", ip, m, p, b)}; }
      @Override String wiz(Context c, String mac, String ip, String j) throws Exception { return ask("wiz", ip, j); }
      @Override String tapo(Context c, String ip, String p, String j) throws Exception { return ask("tapo", ip, p, j); }
      @Override JSONObject lsc(Context c, String ip, String id, String v, JSONObject s, JSONArray f, String w) throws Exception { return new JSONObject(ask("lsc", ip, id, v, s, w)); }
      @Override JSONObject lscFind(Context c, String id, String p) throws Exception { throw new Exception("not found"); } };
    BufferedReader in = new BufferedReader(new InputStreamReader(System.in, "UTF-8")); PrintStream out = new PrintStream(System.out, true, "UTF-8"); String s;
    while ((s = in.readLine()) != null) { JSONObject q = new JSONObject(s), r = new JSONObject(); try {
      switch (q.getString("do")) {
        case "store": HouseServer.STORE = q.getJSONObject("v").toString(); break; case "cfg": Hist.CFG = q.getJSONObject("v"); break;
        case "scene": r = Scenes.run(C, q.getString("id")).json(); break; case "reset": Rules.reset(); Context.P.clear(); break; case "reload": Rules.reset(); break;
        case "tick": { Calendar k = Calendar.getInstance(); k.setTimeInMillis(q.optLong("t")); Rules.tick(C, k); r.put("off", new JSONObject(C.getSharedPreferences("rules", 0).getString("off", "{}"))); break; }
        case "look": Rules.look(C, q.optDouble("t", 0)); break; case "sense": Rules.sense(C, q.optDouble("t", 0), false); r.put("off", new JSONObject(C.getSharedPreferences("rules", 0).getString("off", "{}"))); { java.lang.reflect.Field f = Rules.class.getDeclaredField("off"); f.setAccessible(true); r.put("off", f.get(null)); } break; case "event": Rules.event(C, q.getString("v")); break; case "api": r = Rules.api(C, q.optBoolean("read")); break;
        case "offnow": { java.lang.reflect.Field f = Rules.class.getDeclaredField("off"); f.setAccessible(true); JSONObject o = (JSONObject) f.get(null); for (Iterator<String> i = o.keys(); i.hasNext(); ) o.put(i.next(), 1); break; }
        case "offin": r.put("s", Scenes.lscOffIn(new JSONObject(), q.getJSONObject("x"), at(q.optLong("t")))); break;
        case "why": r.put("s", Scenes.why(q.optString("s"))); break;
      } } catch (Throwable e) { r = new JSONObject().put("error", String.valueOf(e)); }
      out.println(r); } }
  static Calendar at(long t) { Calendar k = Calendar.getInstance(); k.setTimeInMillis(t); return k; }
}
