package android.content;
public class Context { public static final int MODE_PRIVATE = 0; public Context getApplicationContext(){ return this; }
  static SharedPreferences P = new SharedPreferences(); public SharedPreferences getSharedPreferences(String n, int m){ return P; } }
