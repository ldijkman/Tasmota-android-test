package nl.dijkman.plafondled;

import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

/**
 * Widget taps carry a secret that only this app knows (random per install).
 * Widget receivers must be exported (the launcher sends APPWIDGET_UPDATE),
 * so other apps could send them an intent: without the secret it is ignored.
 */
final class Sec {
    private Sec() { }
    static final String EXTRA = "nl.dijkman.plafondled.K";

    static synchronized String token(Context c) {
        SharedPreferences p = c.getApplicationContext().getSharedPreferences("sec", Context.MODE_PRIVATE);
        String t = p.getString("k", null);
        if (t == null) {
            byte[] b = new byte[24];
            new java.security.SecureRandom().nextBytes(b);
            StringBuilder sb = new StringBuilder();
            for (byte x : b) sb.append(String.format("%02x", x));
            t = sb.toString();
            p.edit().putString("k", t).commit();
        }
        return t;
    }

    static Intent sign(Context c, Intent i) { return i.putExtra(EXTRA, token(c)); }

    static boolean ok(Context c, Intent i) {
        String k = null;
        try { k = i.getStringExtra(EXTRA); } catch (Exception ignored) { }
        return k != null && java.security.MessageDigest.isEqual(k.getBytes(), token(c).getBytes());
    }
}
