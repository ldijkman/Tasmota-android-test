package org.json;
import java.util.*;
public class JSONArray {
  final List<Object> l = new ArrayList<>();
  public JSONArray() { } public JSONArray(Collection<?> c) { l.addAll(c); }
  public JSONArray(String s) throws JSONException { Object o = new JSONObject.P(s).all(); if (!(o instanceof JSONArray)) throw new JSONException("not a list: " + s); l.addAll(((JSONArray) o).l); }
  public JSONArray put(Object v) { l.add(v); return this; } public int length() { return l.size(); } public Object opt(int i) { return i < 0 || i >= l.size() ? null : l.get(i); }
  public JSONObject optJSONObject(int i) { Object v = opt(i); return v instanceof JSONObject ? (JSONObject) v : null; } public JSONArray optJSONArray(int i) { Object v = opt(i); return v instanceof JSONArray ? (JSONArray) v : null; }
  public JSONObject getJSONObject(int i) throws JSONException { JSONObject v = optJSONObject(i); if (v == null) throw new JSONException("no object at " + i); return v; }
  public String optString(int i) { Object v = opt(i); return v == null ? "" : String.valueOf(v); }
  public String toString() { StringBuilder o = new StringBuilder("["); for (Object v : l) o.append(o.length() > 1 ? "," : "").append(JSONObject.s(v)); return o.append("]").toString(); }
}
