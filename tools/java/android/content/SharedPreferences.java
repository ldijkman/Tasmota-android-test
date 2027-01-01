package android.content;
import java.util.*;
public class SharedPreferences { final Map<String, String> m = Collections.synchronizedMap(new HashMap<>());
  public String getString(String k, String d) { return m.getOrDefault(k, d); } public Map<String, ?> getAll() { return new HashMap<>(m); } public Editor edit() { return new Editor(); }
  public class Editor { public Editor putString(String k, String v) { m.put(k, v); return this; } public Editor remove(String k) { m.remove(k); return this; } public void apply() { } } }
