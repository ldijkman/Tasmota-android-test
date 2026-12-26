package android.content;
import java.util.*;
public class SharedPreferences { Map<String,String> m = new HashMap<>();
  public String getString(String k, String d){ return m.getOrDefault(k, d); }
  public Editor edit(){ return new Editor(); }
  public class Editor { public Editor putString(String k, String v){ m.put(k,v); return this; } public Editor remove(String k){ m.remove(k); return this; } public Editor clear(){ m.clear(); return this; } public void apply(){} public boolean commit(){ return true; } } }
