package android.text;
public class TextUtils { public static String join(CharSequence d, Iterable<?> l) { StringBuilder o = new StringBuilder(); for (Object x : l) { if (o.length() > 0) o.append(d); o.append(x); } return o.toString(); } }
