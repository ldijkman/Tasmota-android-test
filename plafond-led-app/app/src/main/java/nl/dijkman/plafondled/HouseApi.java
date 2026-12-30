package nl.dijkman.plafondled;

import android.content.Context;

/**
 * What the house server needs to reach the switches, without the app's screen (29.67).
 * Before, MainActivity did this: after a restart of the phone the server would run, but every tap
 * on another phone answered "Open the app on the phone that runs the house server".
 */
final class HouseApi implements HouseServer.Api {
    private final Context c;
    private HouseApi(Context c) { this.c = c; }

    static void install(Context any) {
        Context a = any.getApplicationContext();
        Home.init(a);
        Auth.pwFor(a, "");   // load the saved device passwords
        HouseServer.api = new HouseApi(a);
    }

    @Override public void call(String what, String[] a, Ble.Done d) {
        new Thread(() -> {
            try {
                if (what.equals("scan")) { MainActivity.setScanHints(a.length > 1 ? a[1] : ""); d.done(true, MainActivity.scanJson(a[0])); return; }
                String[] r = what.equals("post") ? MainActivity.httpPost(a[0], a[1], 4000, 15000)
                        : a[0].startsWith("https://") ? MainActivity.httpGet(a[0], 10000, 30000) : MainActivity.httpGet(a[0], 4000, 6000);
                int code = Integer.parseInt(r[0]);
                if (code < 400) d.done(true, r[1]); else d.done(false, "HTTP " + code + " " + r[1]);
            } catch (IllegalArgumentException e) { d.done(false, String.valueOf(e.getMessage())); }
            catch (Exception e) { d.done(false, e.toString()); }
        }).start();
    }
    @Override public String wifi() { return MainActivity.wifiJson(c); }
    @Override public String ts() { return MainActivity.tsJson(c); }
    @Override public void setAuth(String json) { Auth.setAll(c, json); }
}
