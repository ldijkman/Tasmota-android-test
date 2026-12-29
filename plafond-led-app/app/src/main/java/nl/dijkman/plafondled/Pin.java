package nl.dijkman.plafondled;

import android.content.Context;
import android.content.Intent;
import android.content.pm.ShortcutInfo;
import android.content.pm.ShortcutManager;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.drawable.Icon;
import android.net.Uri;
import android.os.Build;

import java.net.URI;

/**
 * 29.62: a camera or a house server as an icon on the Android home screen (Android 8+; Android asks the user first).
 * Camera = opens this app on that saved camera. House server = opens its address in the browser.
 */
final class Pin {
    private Pin() { }

    static boolean can(Context c) {
        if (Build.VERSION.SDK_INT < 26) return false;
        try { ShortcutManager m = c.getSystemService(ShortcutManager.class); return m != null && m.isRequestPinShortcutSupported(); }
        catch (Exception e) { return false; }
    }

    /** kind cam: url = the camera's stream address in the saved list; kind house: http://192.168.1.23:8800/. false = Android did not take it */
    static boolean add(Context c, String kind, String name, String url) {
        if (!can(c) || url == null || url.length() > 500) return false;
        try {
            String n = name == null ? "" : name.trim();
            boolean cam = "cam".equals(kind);
            if (n.isEmpty()) n = cam ? "Camera" : "House server";
            if (n.length() > 40) n = n.substring(0, 40);
            Intent i;
            if (cam) {
                Uri u = new Uri.Builder().scheme("tasmotascan").authority("cam").appendQueryParameter("u", url).appendQueryParameter("n", n).build();
                i = new Intent(Intent.ACTION_VIEW, u, c, MainActivity.class);
            } else {
                URI u = new URI(url);
                if (!"http".equals(u.getScheme()) || u.getHost() == null || !u.getHost().matches("[0-9.]{7,15}")) return false;
                i = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
            }
            ShortcutInfo s = new ShortcutInfo.Builder(c, (cam ? "cam " : "house ") + url)
                    .setShortLabel(n).setLongLabel(n).setIcon(Icon.createWithAdaptiveBitmap(icon(cam))).setIntent(i).build();
            return c.getSystemService(ShortcutManager.class).requestPinShortcut(s, null);
        } catch (Exception e) { return false; }
    }

    /** Our own drawing on 108 x 108; Android cuts the edge off (round, square …), so the picture stays in the middle 66 */
    static Bitmap icon(boolean cam) {
        Bitmap b = Bitmap.createBitmap(432, 432, Bitmap.Config.ARGB_8888);
        Canvas g = new Canvas(b);
        g.scale(4, 4);
        g.drawColor(0xFF0E1525);
        Paint a = new Paint(Paint.ANTI_ALIAS_FLAG), d = new Paint(Paint.ANTI_ALIAS_FLAG);
        a.setColor(0xFFF0A630); d.setColor(0xFF0E1525);
        if (cam) {
            g.drawRoundRect(new RectF(43, 34, 65, 48), 4, 4, a);
            g.drawRoundRect(new RectF(28, 40, 80, 74), 7, 7, a);
            g.drawCircle(54, 57, 13, d);
            g.drawCircle(54, 57, 8.5f, a);
            g.drawCircle(73, 47, 2.4f, d);
        } else {
            Path p = new Path();
            p.moveTo(54, 28); p.lineTo(82, 53); p.lineTo(75, 53); p.lineTo(75, 78); p.lineTo(33, 78); p.lineTo(33, 53); p.lineTo(26, 53); p.close();
            g.drawPath(p, a);
            d.setStyle(Paint.Style.STROKE); d.setStrokeWidth(4); d.setStrokeCap(Paint.Cap.ROUND);   // Wi-Fi arcs in the house
            g.drawArc(new RectF(40, 50, 68, 78), 225, 90, false, d);
            g.drawArc(new RectF(47, 57, 61, 71), 225, 90, false, d);
            d.setStyle(Paint.Style.FILL);
            g.drawCircle(54, 68, 3, d);
        }
        return b;
    }
}
