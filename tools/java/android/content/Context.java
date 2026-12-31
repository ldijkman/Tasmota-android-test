package android.content;
import java.util.*;
public class Context { public static final int MODE_PRIVATE = 0; public static final Map<String, SharedPreferences> P = new HashMap<>(); public Context getApplicationContext() { return this; }
  public synchronized SharedPreferences getSharedPreferences(String n, int m) { return P.computeIfAbsent(n, k -> new SharedPreferences()); } }
