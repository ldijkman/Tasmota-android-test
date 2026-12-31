package org.json;
import java.util.*;
/** Small stand-in for Android's org.json, only for the tests on a PC (tools/java) */
public class JSONObject {
  public static final Object NULL = new Object() { public String toString() { return "null"; } public boolean equals(Object o) { return o == null || o == this; } public int hashCode() { return 0; } };
  final LinkedHashMap<String, Object> m = new LinkedHashMap<>();
  public JSONObject() { }
  public JSONObject(Map<?, ?> x) { for (Map.Entry<?, ?> e : x.entrySet()) m.put(String.valueOf(e.getKey()), e.getValue()); }
  public JSONObject(String s) throws JSONException { Object o = new P(s).all(); if (!(o instanceof JSONObject)) throw new JSONException("not an object: " + s); m.putAll(((JSONObject) o).m); }
  public JSONObject put(String k, Object v) throws JSONException { if (k == null) throw new JSONException("null key"); if (v == null) m.remove(k); else { if (v instanceof Double && ((Double) v).isNaN()) throw new JSONException("NaN"); m.put(k, v); } return this; }
  public Object opt(String k) { return m.get(k); } public boolean has(String k) { return m.containsKey(k); } public boolean isNull(String k) { Object v = m.get(k); return v == null || v == NULL; }
  public Object remove(String k) { return m.remove(k); } public int length() { return m.size(); } public Iterator<String> keys() { return m.keySet().iterator(); }
  public Object get(String k) throws JSONException { Object v = m.get(k); if (v == null) throw new JSONException("No value for " + k); return v; }
  public JSONObject optJSONObject(String k) { Object v = m.get(k); return v instanceof JSONObject ? (JSONObject) v : null; } public JSONArray optJSONArray(String k) { Object v = m.get(k); return v instanceof JSONArray ? (JSONArray) v : null; }
  public JSONObject getJSONObject(String k) throws JSONException { JSONObject v = optJSONObject(k); if (v == null) throw new JSONException("No object " + k); return v; } public JSONArray getJSONArray(String k) throws JSONException { JSONArray v = optJSONArray(k); if (v == null) throw new JSONException("No array " + k); return v; }
  public String optString(String k) { return optString(k, ""); } public String optString(String k, String d) { Object v = m.get(k); return v == null ? d : String.valueOf(v); } public String getString(String k) throws JSONException { return String.valueOf(get(k)); }
  static Double d(Object v) { if (v instanceof Number) return ((Number) v).doubleValue(); if (v instanceof String) try { return Double.parseDouble((String) v); } catch (Exception e) { } return null; }
  static Boolean b(Object v) { if (v instanceof Boolean) return (Boolean) v; if (v instanceof String) { if (((String) v).equalsIgnoreCase("true")) return true; if (((String) v).equalsIgnoreCase("false")) return false; } return null; }
  public int optInt(String k) { return optInt(k, 0); } public int optInt(String k, int f) { Double x = d(m.get(k)); return x == null ? f : x.intValue(); } public int getInt(String k) throws JSONException { Double x = d(get(k)); if (x == null) throw new JSONException("not a number"); return x.intValue(); }
  public long optLong(String k) { return optLong(k, 0); } public long optLong(String k, long f) { Double x = d(m.get(k)); return x == null ? f : x.longValue(); } public double optDouble(String k, double f) { Double x = d(m.get(k)); return x == null ? f : x; }
  public boolean optBoolean(String k) { return optBoolean(k, false); } public boolean optBoolean(String k, boolean f) { Boolean x = b(m.get(k)); return x == null ? f : x; }
  public static String quote(String s) { StringBuilder o = new StringBuilder("\""); for (char c : (s == null ? "" : s).toCharArray()) { if (c == '"' || c == '\\' || c == '/') o.append('\\').append(c); else if (c < 32) o.append(String.format("\\u%04x", (int) c)); else o.append(c); } return o.append('"').toString(); }
  static String s(Object v) { if (v == null || v == NULL) return "null"; if (v instanceof Double || v instanceof Float) { double d = ((Number) v).doubleValue(); return d == Math.rint(d) && Math.abs(d) < 1e15 ? String.valueOf((long) d) : String.valueOf(d); } if (v instanceof Number || v instanceof Boolean || v instanceof JSONObject || v instanceof JSONArray) return v.toString(); return quote(String.valueOf(v)); }
  public String toString() { StringBuilder o = new StringBuilder("{"); for (Map.Entry<String, Object> e : m.entrySet()) o.append(o.length() > 1 ? "," : "").append(quote(e.getKey())).append(":").append(s(e.getValue())); return o.append("}").toString(); }
  static final class P { final String s; int i; P(String s) { this.s = s == null ? "" : s; }
    JSONException e() { return new JSONException("bad JSON at " + i + " of " + (s.length() > 60 ? s.substring(0, 60) : s)); } void ws() { while (i < s.length() && s.charAt(i) <= ' ') i++; }
    Object all() throws JSONException { ws(); return v(); }
    Object v() throws JSONException { ws(); if (i >= s.length()) throw e(); char c = s.charAt(i);
      if (c == '{') { i++; JSONObject o = new JSONObject(); ws(); if (i < s.length() && s.charAt(i) == '}') { i++; return o; } while (true) { ws(); if (i >= s.length() || s.charAt(i) != '"') throw e(); String k = str(); ws(); if (i >= s.length() || s.charAt(i++) != ':') throw e(); o.m.put(k, v()); ws(); if (i >= s.length()) throw e(); char x = s.charAt(i++); if (x == '}') return o; if (x != ',') throw e(); } }
      if (c == '[') { i++; JSONArray a = new JSONArray(); ws(); if (i < s.length() && s.charAt(i) == ']') { i++; return a; } while (true) { a.l.add(v()); ws(); if (i >= s.length()) throw e(); char x = s.charAt(i++); if (x == ']') return a; if (x != ',') throw e(); } }
      if (c == '"') return str(); int b = i; while (i < s.length() && ",]} \n\r\t".indexOf(s.charAt(i)) < 0) i++; String t = s.substring(b, i);
      if (t.equals("true")) return true; if (t.equals("false")) return false; if (t.equals("null")) return NULL; try { if (t.matches("-?\\d+")) { long n = Long.parseLong(t); if (n == (int) n) return (int) n; return n; } return Double.valueOf(t); } catch (Exception x) { throw e(); } }
    String str() throws JSONException { StringBuilder o = new StringBuilder(); i++; while (true) { if (i >= s.length()) throw e(); char c = s.charAt(i++); if (c == '"') return o.toString(); if (c != '\\') { o.append(c); continue; } c = s.charAt(i++); if (c == 'u') { o.append((char) Integer.parseInt(s.substring(i, i + 4), 16)); i += 4; } else o.append(c == 'n' ? '\n' : c == 't' ? '\t' : c == 'r' ? '\r' : c == 'b' ? '\b' : c == 'f' ? '\f' : c); } } }
}
