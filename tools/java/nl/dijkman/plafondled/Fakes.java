package nl.dijkman.plafondled;
import android.content.Context;
import org.json.*;
import java.util.*;
/** The other parts of the app that Scenes.java and Rules.java use, for the tests on a PC. SceneT.ask goes to the pretend devices in Python. */
final class Auth { static String[] request(String u, String b, int c, int r, String pw) { return null; } static String pwFor(Context c, String h) { return ""; } static String hostOf(String u) { return ""; } }
final class Ikea { static String[] request(Context c, String ip, String m, String p, String b) { return null; } static boolean paired(Context c, String ip) { return true; } interface Go { boolean go(); } interface Msg { void msg(String t); } static void ws(Context c, String ip, Go g, Msg m) { } }
final class Wiz { static void load(Context c) { } static String request(String ip, String j) { return null; } static JSONArray find(int ms) { return new JSONArray(); } }
final class Tapo { static String request(Context c, String ip, String p, String j) { return null; } }
final class TuyaLan { static JSONObject talk(String ip, String i, String k, String v, JSONObject s, JSONArray f, String w) { return null; } static String key(Context c, String i) { return ""; } static JSONObject locate(String i, String k, String p) { return null; } }
final class HouseServer { static String STORE = "{}"; static String storeGet(Context c) { return STORE; } static boolean running() { return true; } static boolean allowed(String u) { return u.replaceFirst("^(put|del):", "").matches("https?://10\\..*"); } }
final class Hist { static JSONObject CFG = new JSONObject(); static JSONObject cfg(Context c) { return CFG; }
  static List<Object[]> readDev(Context c, JSONObject d) throws Exception { List<Object[]> o = new ArrayList<>(); JSONArray a = new JSONArray(SceneT.ask("dev", d.toString())); for (int i = 0; i < a.length(); i++) { JSONArray r = a.optJSONArray(i); o.add(new Object[]{r.optString(0), r.optString(1), r.optString(2), ((Number) r.opt(3)).doubleValue()}); } return o; }
  static List<Object[]> readIkea(Context c, String ip) { return new ArrayList<>(); } }
