package nl.dijkman.plafondled;

import android.app.Activity;
import android.os.Bundle;
import android.util.Base64;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

/**
 * Toont de bedieningspagina (assets/index.html) en doet de HTTP-verzoeken naar
 * Tasmota zelf, buiten de browser om. Daardoor speelt CORS geen rol.
 */
public class MainActivity extends Activity {

    private WebView web;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        instance = this;
        Home.init(this);
        web = new WebView(this);
        web.setBackgroundColor(android.graphics.Color.TRANSPARENT);   // the start screen (lamp) shows until the page paints
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);   // thermostaat-waarschuwing mag piepen zonder eerst te tikken
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        // standaard laat de WebView geen tekst kleiner dan 8px toe; de IP op de kaarten is bewust heel klein
        s.setMinimumFontSize(1);
        s.setMinimumLogicalFontSize(1);

        // Only the app's own page may load in this WebView (it has the window.Tasmota bridge).
        // Links to the web open in the browser; anything else is blocked.
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, android.webkit.WebResourceRequest req) {
                String u = req.getUrl().toString();
                if (u.equals("file:///android_asset/index.html") || u.startsWith("file:///android_asset/index.html#")) return false;
                if (req.isForMainFrame() && (u.startsWith("https://") || u.startsWith("http://"))) {
                    try { startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW, req.getUrl())
                            .addCategory(android.content.Intent.CATEGORY_BROWSABLE)); }
                    catch (Exception ignored) { }
                }
                return true;
            }
        });
        bridge = new Bridge();
        web.addJavascriptInterface(bridge, "Tasmota");
        houseApi();
        web.loadUrl("file:///android_asset/index.html");
        handleSetupIntent(getIntent());

        Auth.pwFor(this, "");   // stored device passwords (Shelly login) ready for the first request
        // widgets redraw: their taps carry the secret (Sec), also for widgets from older versions
        try { DeviceWidget.updateAll(this); GroupWidget.updateAll(this); SceneWidget.updateAll(this); TailscaleWidget.updateAll(this); }
        catch (Exception ignored) { }
        // widgets laten meeluisteren met wifi-wijzigingen (ook na een app-update)
        android.appwidget.AppWidgetManager awm = android.appwidget.AppWidgetManager.getInstance(this);
        if (awm.getAppWidgetIds(new android.content.ComponentName(this, WifiWidget.class)).length > 0)
            WifiWidget.listenForNetworkChanges(this);
        if (awm.getAppWidgetIds(new android.content.ComponentName(this, DeviceWidget.class)).length > 0)
            DeviceWidget.listenForNetworkChanges(this);

        // Eenmalig: locatietoestemming, zodat de wifi-widget de netwerknaam kan tonen
        if (android.os.Build.VERSION.SDK_INT >= 23
                && checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION)
                   != android.content.pm.PackageManager.PERMISSION_GRANTED
                && !getPreferences(MODE_PRIVATE).getBoolean("askedLoc", false)) {
            getPreferences(MODE_PRIVATE).edit().putBoolean("askedLoc", true).apply();
            requestPermissions(new String[]{android.Manifest.permission.ACCESS_FINE_LOCATION,
                    android.Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
        }
    }

    // ---- Setup delen / importeren (groepen, namen, scènes, pictogrammen) ----
    private static final int PICK_SETUP = 42, SAVE_SETUP = 43;
    private volatile String pendingSetup = null, setupToSave = null, pendingLink = null;

    @Override
    protected void onNewIntent(android.content.Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleSetupIntent(intent);
    }

    /** App geopend met een setup-bestand (Bestanden, WhatsApp, Quick Share, delen naar de app) */
    private void handleSetupIntent(android.content.Intent i) {
        if (i == null) return;
        android.net.Uri u = null;
        if (android.content.Intent.ACTION_VIEW.equals(i.getAction())) u = i.getData();
        // link vanaf de website: tasmotascan://open, ://scenes, ://tiles, ://thermostat, ://update, ://history
        if (u != null && "tasmotascan".equals(u.getScheme())) {
            String h = String.valueOf(u.getHost()).toLowerCase(java.util.Locale.ROOT);
            if (!h.matches("[a-z]{1,20}")) h = "open";
            if (h.equals("cam")) try {   // 29.62: icon on the home screen; the page only opens a camera that is in its own list
                String cu = u.getQueryParameter("u"), cn = u.getQueryParameter("n");
                h = "cam:" + new JSONObject().put("u", cu == null ? "" : cu).put("n", cn == null ? "" : cn);
            } catch (Exception e) { h = "open"; }
            pendingLink = h;
            final String js = "window.__openLink && window.__openLink()";
            if (web != null) web.post(() -> web.evaluateJavascript(js, null));
            return;
        }
        else if (android.content.Intent.ACTION_SEND.equals(i.getAction())) u = i.getParcelableExtra(android.content.Intent.EXTRA_STREAM);
        if (u != null) readSetup(u);
    }

    private void readSetup(final android.net.Uri u) {
        new Thread(() -> {
            try (InputStream in = getContentResolver().openInputStream(u)) {
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                byte[] buf = new byte[8192]; int n; long total = 0;
                while ((n = in.read(buf)) > 0) { out.write(buf, 0, n); total += n; if (total > 8_000_000) throw new Exception("too big"); }
                pendingSetup = out.toString("UTF-8");
                // als de pagina al geladen is direct doorgeven, anders vraagt de pagina het zelf op bij het starten
                if (web != null) web.post(() -> web.evaluateJavascript("window.__setupFile && window.__setupFile()", null));
            } catch (Exception e) {
                if (web != null) web.post(() -> web.evaluateJavascript("window.showToast && showToast('Could not read the file')", null));
            }
        }).start();
    }

    @Override
    protected void onActivityResult(int req, int res, android.content.Intent data) {
        super.onActivityResult(req, res, data);
        if (req == PICK_SETUP && res == RESULT_OK && data != null && data.getData() != null) readSetup(data.getData());
        if (req == SAVE_SETUP) {
            final String json = setupToSave; setupToSave = null;
            if (res != RESULT_OK || data == null || data.getData() == null || json == null) return;
            final android.net.Uri u = data.getData();
            new Thread(() -> {
                String msg;
                try (java.io.OutputStream o = getContentResolver().openOutputStream(u, "wt")) {
                    o.write(json.getBytes(StandardCharsets.UTF_8)); msg = "✓ Saved";
                } catch (Exception e) { msg = "Could not save the file"; }
                final String js = "window.showToast && showToast('" + msg + "')";
                if (web != null) web.post(() -> web.evaluateJavascript(js, null));
            }).start();
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        if (code == 7) {   // Bluetooth voor "Add new Shelly"
            final String id = blePending; blePending = null;
            if (id == null) return;
            boolean ok = res.length > 0;
            for (int r : res) ok &= r == android.content.pm.PackageManager.PERMISSION_GRANTED;
            if (ok) Ble.scan(this, 6000, (k, b) -> callback(id, k, b)); else callback(id, false, "noperm");
            return;
        }
        WifiWidget.updateAll(this);
        notifyWifi();
    }

    // ---- Bluetooth (nieuwe Shelly Gen2+ zonder eigen wifi-netwerk) ----
    private volatile String blePending = null;
    private String[] blePerms() {
        if (android.os.Build.VERSION.SDK_INT >= 31)
            return new String[]{android.Manifest.permission.BLUETOOTH_SCAN, android.Manifest.permission.BLUETOOTH_CONNECT};
        return new String[]{android.Manifest.permission.ACCESS_FINE_LOCATION};
    }
    private boolean bleAllowed() {
        for (String p : blePerms())
            if (checkSelfPermission(p) != android.content.pm.PackageManager.PERMISSION_GRANTED) return false;
        if (android.os.Build.VERSION.SDK_INT < 31 && android.os.Build.VERSION.SDK_INT >= 28) {
            android.location.LocationManager lm = getSystemService(android.location.LocationManager.class);
            if (lm != null && !lm.isLocationEnabled()) return false;
        }
        return true;
    }

    /** Laat de pagina de wifi-kaart verversen (na terugkomen uit het wifi-paneel) */
    private void notifyWifi() {
        if (web != null) web.post(() -> web.evaluateJavascript("window.__wifiChanged && window.__wifiChanged()", null));
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (tuyaDlg != null) tuyaDlg.dismiss();   // 29.27: no video in the background
        ikeaFront = false;   // 28.55: the IKEA event stream sleeps while the app is in the background
    }

    @Override
    protected void onResume() {
        super.onResume();
        ikeaFront = true;
        WifiWidget.updateAll(this);
        DeviceWidget.updateAll(this);
        TailscaleWidget.updateAll(this);
        notifyWifi();
        // pagina laten weten dat de app weer in beeld is (bijv. na het Android-installatiescherm)
        if (web != null) web.evaluateJavascript("window.__appResume && window.__appResume()", null);
    }

    /** Laatst geopende app-scherm, zodat de installatie-status terug kan naar de pagina */
    static volatile MainActivity instance;
    /** Laatste bevestigingsscherm van Android (voor "Open the install screen again") */
    volatile android.content.Intent pendingConfirm;

    /**
     * Installeren via de PackageInstaller-sessie van Android (betrouwbaarder dan het APK "openen").
     * Android stuurt de status naar UpdateReceiver; die opent zo nodig het bevestigingsscherm.
     * Lukt de sessie niet, dan valt het terug op het oude "APK openen".
     */
    /** Only our own releases: the APK must be this app (same package name). Android itself
     *  refuses an update of the same package that is signed with another key. */
    static final String UPDATE_PREFIX = "https://github.com/ldijkman/Tasmota-android-test/releases/download/";
    static final java.util.Set<String> UPDATE_HOSTS = new java.util.HashSet<>(java.util.Arrays.asList(
            "github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com",
            "github-releases.githubusercontent.com"));

    /** Same package name, and signed with a key of this app (current key or one in its rotation history). */
    @SuppressWarnings("deprecation")
    private boolean isOwnApk(java.io.File f) {
        try {
            android.content.pm.PackageManager pm = getPackageManager();
            if (android.os.Build.VERSION.SDK_INT >= 28) {
                int fl = android.content.pm.PackageManager.GET_SIGNING_CERTIFICATES;
                android.content.pm.PackageInfo a = pm.getPackageArchiveInfo(f.getPath(), fl);
                if (a == null || !getPackageName().equals(a.packageName)) return false;
                android.content.pm.PackageInfo me = pm.getPackageInfo(getPackageName(), fl);
                java.util.Set<String> mine = certs(me.signingInfo);
                java.util.Set<String> theirs = certs(a.signingInfo);
                if (theirs.isEmpty()) return true;   // Android gave no certificates: Android itself still checks the key
                theirs.retainAll(mine);
                return !theirs.isEmpty();
            }
            int fl = android.content.pm.PackageManager.GET_SIGNATURES;
            android.content.pm.PackageInfo a = pm.getPackageArchiveInfo(f.getPath(), fl);
            if (a == null || !getPackageName().equals(a.packageName)) return false;
            if (a.signatures == null || a.signatures.length == 0) return true;
            android.content.pm.PackageInfo me = pm.getPackageInfo(getPackageName(), fl);
            java.util.Set<String> mine = new java.util.HashSet<>();
            for (android.content.pm.Signature s : me.signatures) mine.add(s.toCharsString());
            for (android.content.pm.Signature s : a.signatures) if (mine.contains(s.toCharsString())) return true;
            return false;
        } catch (Exception e) { return false; }
    }

    private static java.util.Set<String> certs(android.content.pm.SigningInfo si) {
        java.util.Set<String> r = new java.util.HashSet<>();
        if (si == null) return r;
        android.content.pm.Signature[] a = si.getApkContentsSigners(), h = si.hasMultipleSigners() ? null : si.getSigningCertificateHistory();
        if (a != null) for (android.content.pm.Signature s : a) r.add(s.toCharsString());
        if (h != null) for (android.content.pm.Signature s : h) r.add(s.toCharsString());
        return r;
    }

    private void installApk(java.io.File f, String id) {
        if (!isOwnApk(f)) { try { f.delete(); } catch (Exception ignored) { } callback(id, false, "not this app"); return; }
        try {
            android.content.pm.PackageInstaller pi = getPackageManager().getPackageInstaller();
            android.content.pm.PackageInstaller.SessionParams params =
                    new android.content.pm.PackageInstaller.SessionParams(android.content.pm.PackageInstaller.SessionParams.MODE_FULL_INSTALL);
            params.setAppPackageName(getPackageName());
            // Android 12+: is deze app zelf de installateur (na de eerste update via de app), dan zonder extra vragen
            if (android.os.Build.VERSION.SDK_INT >= 31)
                params.setRequireUserAction(android.content.pm.PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
            int sid = pi.createSession(params);
            try (android.content.pm.PackageInstaller.Session session = pi.openSession(sid)) {
                try (java.io.OutputStream out = session.openWrite("update.apk", 0, f.length());
                     java.io.InputStream in = new java.io.FileInputStream(f)) {
                    byte[] buf = new byte[65536]; int n;
                    while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
                    session.fsync(out);
                }
                android.content.Intent cb = new android.content.Intent(this, UpdateReceiver.class).setAction(UpdateReceiver.ACTION);
                int flags = android.app.PendingIntent.FLAG_UPDATE_CURRENT
                        | (android.os.Build.VERSION.SDK_INT >= 31 ? android.app.PendingIntent.FLAG_MUTABLE : 0);
                android.app.PendingIntent p = android.app.PendingIntent.getBroadcast(this, sid, cb, flags);
                getSharedPreferences("update", MODE_PRIVATE).edit().putBoolean("pending", true).apply();
                session.commit(p.getIntentSender());
            }
            callback(id, true, "\"ok\"");
        } catch (Exception e) {
            // terugvaloptie: APK laten openen door het installatiescherm
            runOnUiThread(() -> {
                try {
                    android.content.Intent i = new android.content.Intent(android.content.Intent.ACTION_VIEW)
                            .setDataAndType(ApkProvider.uri(), ApkProvider.MIME)
                            .addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION
                                    | android.content.Intent.FLAG_ACTIVITY_NEW_TASK);
                    startActivity(i);
                    callback(id, true, "\"ok\"");
                } catch (Exception e2) { callback(id, false, e2.toString()); }
            });
        }
    }

    /** Status van de installatie naar de pagina: window.__updStatus(code, tekst) */
    void updateStatus(int status, String msg) {
        if (web == null) return;
        String m = msg == null ? "" : msg.replace("\\", " ").replace("'", " ").replace("\n", " ");
        web.post(() -> web.evaluateJavascript("window.__updStatus && window.__updStatus(" + status + ",'" + m + "')", null));
    }

    /** Stuurt een resultaat terug naar JavaScript: window.__tasCb(id, ok, base64) */
    // ---- 28.55 IKEA hub event stream (button presses) while the app is in front ----
    private volatile String ikeaStreamIp = null;
    private volatile int ikeaStreamGen = 0;
    private volatile boolean ikeaFront = true;
    void ikeaStreamSet(String ip) {
        final int gen = ++ikeaStreamGen;
        ikeaStreamIp = ip;
        if (ip == null) return;
        new Thread(() -> {
            int wait = 2000;
            while (gen == ikeaStreamGen) {
                if (!ikeaFront) { try { Thread.sleep(1000); } catch (InterruptedException e) { return; } continue; }
                long t0 = System.currentTimeMillis();
                try {
                    Ikea.ws(MainActivity.this, ip, () -> gen == ikeaStreamGen && ikeaFront, t -> {
                        if (!t.contains("\"remotePressEvent\"") && !(t.contains("\"deviceStateChanged\"") && t.contains("\"light\"") && (t.contains("\"lightLevel\"") || t.contains("\"isOn\"")))) return;   // 29.71: lamps too
                        final String b64 = Base64.encodeToString(t.getBytes(StandardCharsets.UTF_8), Base64.NO_WRAP);
                        if (web != null) web.post(() -> web.evaluateJavascript("window.__ikeaEv && window.__ikeaEv('" + b64 + "')", null));
                    });
                } catch (Exception ignored) { }
                if (System.currentTimeMillis() - t0 > 30000) wait = 2000; else wait = Math.min(60000, wait * 2);
                if (gen != ikeaStreamGen) return;
                try { Thread.sleep(ikeaFront ? wait : 1000); } catch (InterruptedException e) { return; }
            }
        }).start();
    }

    private android.app.Dialog tuyaDlg;
    /** 29.27: a video address in Android's own player, black full screen, Back or a tap closes it */
    private void tuyaDialog(final String url, final String id) {
        if (isFinishing()) return;
        if (tuyaDlg != null) tuyaDlg.dismiss();
        final boolean[] said = {false};
        final android.app.Dialog d = tuyaDlg = new android.app.Dialog(this, android.R.style.Theme_Black_NoTitleBar_Fullscreen);
        final android.widget.VideoView v = new android.widget.VideoView(this);
        final android.widget.FrameLayout f = new android.widget.FrameLayout(this);
        f.addView(v, new android.widget.FrameLayout.LayoutParams(-1, -2, android.view.Gravity.CENTER));
        f.setOnClickListener(x -> d.dismiss());
        d.setContentView(f);
        d.getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        final Runnable late = () -> { if (!said[0]) d.dismiss(); };
        final Runnable seen = () -> { if (!said[0]) { said[0] = true; f.removeCallbacks(late); callback(id, true, "{}"); } };
        v.setOnInfoListener((m, a, b) -> { if (a == android.media.MediaPlayer.MEDIA_INFO_VIDEO_RENDERING_START) seen.run(); return false; });
        v.setOnPreparedListener(m -> {
            if (m.getVideoWidth() > 0) seen.run();
            else f.postDelayed(() -> { if (!said[0]) { said[0] = true; callback(id, false, "only sound, no picture"); d.dismiss(); } }, 10000);
            v.start();
        });
        v.setOnErrorListener((m, a, b) -> { if (!said[0]) { said[0] = true; callback(id, false, "this phone's video player gives error " + a + "/" + b); } d.dismiss(); return true; });
        d.setOnDismissListener(x -> {
            f.removeCallbacks(late);
            try { v.stopPlayback(); } catch (Exception ignored) { }
            if (!said[0]) { said[0] = true; callback(id, false, "no picture within 30 seconds, or closed"); }
            if (tuyaDlg == d) tuyaDlg = null;
        });
        v.setVideoURI(android.net.Uri.parse(url));
        d.show();
        f.postDelayed(late, 30000);
    }

    private void callback(String id, boolean ok, String body) {
        final String b64 = Base64.encodeToString(body.getBytes(StandardCharsets.UTF_8), Base64.NO_WRAP);
        final String js = "window.__tasCb && window.__tasCb('" + id.replace("'", "") + "'," + ok + ",'" + b64 + "')";
        web.post(() -> web.evaluateJavascript(js, null));
    }

    private static final String TS_PKG = "com.tailscale.ipn";
    /** 29.79: the apps of the brands themselves; the same list is in <queries> in the manifest */
    private static final String[] BRAND_APPS = {
        "com.ikea.inter.homesmart.system2",
        "com.philips.lighting.hue2",
        "com.wizconnected.wiz2",
        "com.tplink.iot",
        "com.tplink.kasa_android",
        "com.govee.home",
        "com.lscsmartconnection.smart",
        "com.tuya.smartlife",
        "com.tuya.smart",
        "com.coolkit",
        "cloud.shelly.smartcontrol"};

    // ---- Nieuw Tasmota-apparaat instellen: verbinden met zijn eigen wifi (tasmota-XXXX) en thuis-wifi doorgeven ----
    private android.net.ConnectivityManager.NetworkCallback apCb;
    private void apRelease() {
        try {
            if (apCb != null) getSystemService(android.net.ConnectivityManager.class).unregisterNetworkCallback(apCb);
        } catch (Exception ignored) { }
        apCb = null;
    }
    /** GET over het netwerk van het apparaat (niet over de thuis-wifi); true bij 2xx/3xx */
    private static boolean apGet(android.net.Network net, String url) {
        java.net.HttpURLConnection c = null;
        try {
            c = (java.net.HttpURLConnection) net.openConnection(new java.net.URL(url));
            c.setConnectTimeout(6000); c.setReadTimeout(6000);
            int code = c.getResponseCode();
            try (java.io.InputStream in = code < 400 ? c.getInputStream() : c.getErrorStream()) {
                if (in != null) { byte[] b = new byte[2048]; while (in.read(b) > 0) { } }
            } catch (Exception ignored) { }
            return code >= 200 && code < 400;
        } catch (Exception e) {
            return false;
        } finally { if (c != null) c.disconnect(); }
    }
    /** zelfde als apGet, maar geeft de tekst terug (of null) */
    private static String apGetText(android.net.Network net, String url) {
        java.net.HttpURLConnection c = null;
        try {
            c = (java.net.HttpURLConnection) net.openConnection(new java.net.URL(url));
            c.setConnectTimeout(6000); c.setReadTimeout(6000);
            if (c.getResponseCode() != 200) return null;
            try (java.io.InputStream in = c.getInputStream()) {
                java.io.ByteArrayOutputStream o = new java.io.ByteArrayOutputStream(); byte[] b = new byte[2048]; int n;
                while ((n = in.read(b)) > 0 && o.size() < 65536) o.write(b, 0, n);
                return o.toString("UTF-8");
            }
        } catch (Exception e) {
            return null;
        } finally { if (c != null) c.disconnect(); }
    }
    private static String enc(String s) {
        try { return java.net.URLEncoder.encode(s == null ? "" : s, "UTF-8"); } catch (Exception e) { return ""; }
    }

    static String tsJson(android.content.Context c) {
        JSONObject o = new JSONObject();
        try {
            boolean inst;
            try { c.getPackageManager().getPackageInfo(TS_PKG, 0); inst = true; } catch (Exception e) { inst = false; }
            o.put("installed", inst);
            String ip = "";
            java.util.Enumeration<java.net.NetworkInterface> en = java.net.NetworkInterface.getNetworkInterfaces();
            while (en != null && en.hasMoreElements() && ip.isEmpty()) {
                java.net.NetworkInterface ni = en.nextElement();
                String n = ni.getName();
                if (n == null || !(n.startsWith("tun") || n.startsWith("tailscale")) || !ni.isUp()) continue;
                java.util.Enumeration<java.net.InetAddress> ad = ni.getInetAddresses();
                while (ad.hasMoreElements()) {
                    java.net.InetAddress a = ad.nextElement();
                    byte[] b = a.getAddress();
                    // 100.64.0.0/10: het adresbereik van Tailscale
                    if (b.length == 4 && (b[0] & 0xff) == 100 && (b[1] & 0xc0) == 64) { ip = a.getHostAddress(); break; }
                }
            }
            o.put("on", !ip.isEmpty());
            o.put("ip", ip);
        } catch (Exception ignored) { }
        return o.toString();
    }

    static String wifiJson(android.content.Context ctx) {
        try {
            String[] c = WifiWidget.current(ctx);
            JSONObject o = new JSONObject();
            o.put("ssid", c[0] == null ? "" : c[0]);
            o.put("ip", c[1]);
            o.put("status", c[2]);
            o.put("perm", ctx.checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION)
                    == android.content.pm.PackageManager.PERMISSION_GRANTED);
            boolean loc = true;
            if (android.os.Build.VERSION.SDK_INT >= 28) {
                android.location.LocationManager lm = ctx.getSystemService(android.location.LocationManager.class);
                loc = lm != null && lm.isLocationEnabled();
            }
            o.put("loc", loc);
            return o.toString();
        } catch (Exception e) { return "{}"; }
    }

    // ---- House server on this phone (HouseServer + HouseService) ----
    private Bridge bridge;
    private void houseApi() {
        HouseApi.install(this);   // 29.67: works without this screen too (after a restart of the phone)
        if (HouseServer.wanted(this) && HouseServer.hasPin(this) && !HouseServer.running()) {
            try { HouseService.start(this); } catch (Exception ignored) { }
        }
    }
    private String houseInfoJson() {
        try {
            org.json.JSONObject o = new org.json.JSONObject();
            o.put("on", HouseServer.wanted(this)); o.put("running", HouseServer.running()); o.put("pin", HouseServer.hasPin(this));
            o.put("urls", new org.json.JSONArray(HouseServer.urls())); o.put("port", HouseServer.PORT);
            o.put("auto", HouseServer.auto(this));   // 29.67: start by itself after a restart of the phone
            android.os.PowerManager pm = (android.os.PowerManager) getSystemService(POWER_SERVICE);
            o.put("bat", pm != null && pm.isIgnoringBatteryOptimizations(getPackageName()));   // true = Android does not stop it to save battery
            return o.toString();
        } catch (Exception e) { return "{}"; }
    }

    private class Bridge {
        /** Tasmota.houseInfo(): {"on","running","pin","urls":[…],"port"} */
        @JavascriptInterface
        public String houseInfo() { return houseInfoJson(); }

        /** Tasmota.houseSet(on, pin): house server on/off; pin (4–8 digits) or "" to keep the old one. Returns houseInfo. */
        @JavascriptInterface
        public String houseSet(boolean on, String pin) {
            if (pin != null && !pin.isEmpty() && !HouseServer.setPin(MainActivity.this, pin)) return "{\"err\":\"pin\"}";
            if (on && !HouseServer.hasPin(MainActivity.this)) return "{\"err\":\"nopin\"}";
            HouseServer.setWanted(MainActivity.this, on);
            if (on) {
                if (android.os.Build.VERSION.SDK_INT >= 33 && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED)
                    runOnUiThread(() -> requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS}, 8));
                try { HouseService.start(MainActivity.this); } catch (Exception e) { return "{\"err\":\"start\"}"; }
                for (int i = 0; i < 20 && !HouseServer.running(); i++) { try { Thread.sleep(100); } catch (InterruptedException ignored) { } }
            } else {
                HouseService.stop(MainActivity.this);
                HouseServer.stop();
            }
            return houseInfoJson();
        }

        /** 29.67: Tasmota.houseAuto(on): the house server starts by itself after a restart of the phone. Returns houseInfo. */
        @JavascriptInterface
        public String houseAuto(boolean on) { HouseServer.setAuto(MainActivity.this, on); return houseInfoJson(); }
        /** Tasmota.houseBattery(): Android's page of this app (Battery › Unrestricted) */
        @JavascriptInterface
        public void houseBattery() {
            web.post(() -> { try { startActivity(new android.content.Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, android.net.Uri.parse("package:" + getPackageName()))); } catch (Exception ignored) { } });
        }

        /** 28.44: Tasmota.backupSet(json) / backupGet(): a copy of the app's setup in Android's own storage (survives a broken WebView storage) */
        @JavascriptInterface
        public void backupSet(String json) {
            if (json == null || json.length() > 4_000_000) return;
            getSharedPreferences("backup", MODE_PRIVATE).edit().putString("setup", json).apply();
        }
        @JavascriptInterface
        public String backupGet() { return getSharedPreferences("backup", MODE_PRIVATE).getString("setup", "{}"); }

        /** Tasmota.houseStoreGet(): the shared setup of the house server (switches, groups, scenes …) */
        @JavascriptInterface
        public String houseStoreGet() { return HouseServer.storeGet(MainActivity.this); }
        // 28.11: "Copy from a phone on this Wi-Fi": share the setup for a short time on port 8801, with a 4-digit code
        @JavascriptInterface
        public String shareStart(String json, String code, String name, int secs) { return ShareServer.start(json, code, name, secs); }
        @JavascriptInterface
        public void shareStop() { ShareServer.stop(); }
        @JavascriptInterface
        public int shareLeft() { return ShareServer.left(); }

        /** Tasmota.houseStoreSet(json, all): change the shared setup ({"key": value or null}) */
        @JavascriptInterface
        public void houseStoreSet(String json, boolean all) { HouseServer.storeSet(MainActivity.this, json, all); }

        /** Tasmota.bleScan(id): Shellys in de buurt via Bluetooth -> {"devs":[{"name","addr","rssi"}]}; fout: noperm, btoff, nosupport */
        @JavascriptInterface
        public void bleScan(final String id) {
            runOnUiThread(() -> {
                if (bleAllowed()) { Ble.scan(MainActivity.this, 6000, (k, b) -> callback(id, k, b)); return; }
                if (android.os.Build.VERSION.SDK_INT < 31) {
                    android.location.LocationManager lm = getSystemService(android.location.LocationManager.class);
                    if (lm != null && android.os.Build.VERSION.SDK_INT >= 28 && !lm.isLocationEnabled()) { callback(id, false, "locoff"); return; }
                }
                blePending = id;
                requestPermissions(blePerms(), 7);
            });
        }

        /** Tasmota.bleSetupShelly(addr, ssid, pass, id): wifi doorgeven via Bluetooth -> {"mac","gen","app","id"} */
        @JavascriptInterface
        public void bleSetupShelly(final String addr, final String ssid, final String pass, final String id) {
            if (!bleAllowed()) { callback(id, false, "noperm"); return; }
            Ble.setupShelly(MainActivity.this, addr, ssid, pass, (k, b) -> callback(id, k, b));
        }

        /**
         * Tasmota.sendWifiDirect(ssid, pass, id): de gebruiker is zelf met tasmota-XXXX verbonden;
         * stuur de thuis-wifi via elk wifi-netwerk van de telefoon (niet via mobiele data). "sent" of fout "nosend".
         */
        @JavascriptInterface
        public void sendWifiDirect(final String ssid, final String pass, final String id) {
            new Thread(() -> {
                boolean ok = false;
                try {
                    android.net.ConnectivityManager cm = getSystemService(android.net.ConnectivityManager.class);
                    for (android.net.Network n : cm.getAllNetworks()) {
                        android.net.NetworkCapabilities c = cm.getNetworkCapabilities(n);
                        if (c == null || !c.hasTransport(android.net.NetworkCapabilities.TRANSPORT_WIFI)) continue;
                        ok = apGet(n, "http://192.168.4.1/wi?s1=" + enc(ssid) + "&p1=" + enc(pass) + "&save=");
                        if (!ok) ok = apGet(n, "http://192.168.4.1/cm?cmnd=" + enc("Backlog SSID1 " + ssid + "; Password1 " + pass));
                        if (ok) break;
                    }
                } catch (Exception ignored) { }
                callback(id, ok, ok ? "sent" : "nosend");
            }).start();
        }

        /** Tasmota.wifiScan(id): wifi-netwerken in de buurt -> {"nets":[{"ssid","level","freq"}]}; fout: noperm, off, wifioff */
        @JavascriptInterface
        public void wifiScan(final String id) {
            new Thread(() -> {
                try {
                    if (checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION)
                            != android.content.pm.PackageManager.PERMISSION_GRANTED) { callback(id, false, "noperm"); return; }
                    if (android.os.Build.VERSION.SDK_INT >= 28) {
                        android.location.LocationManager lm = getSystemService(android.location.LocationManager.class);
                        if (lm != null && !lm.isLocationEnabled()) { callback(id, false, "off"); return; }
                    }
                    android.net.wifi.WifiManager wm = (android.net.wifi.WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE);
                    if (wm == null || !wm.isWifiEnabled()) { callback(id, false, "wifioff"); return; }
                    try { wm.startScan(); } catch (Exception ignored) { }   // Android beperkt dit; anders de laatst bekende lijst
                    Thread.sleep(3500);
                    org.json.JSONArray all = new org.json.JSONArray();
                    java.util.Map<String, JSONObject> seen = new java.util.HashMap<>();
                    for (android.net.wifi.ScanResult r : wm.getScanResults()) {
                        String ss = r.SSID;
                        if (ss == null || ss.isEmpty()) continue;
                        JSONObject o = seen.get(ss);
                        if (o == null) { o = new JSONObject(); o.put("ssid", ss); o.put("level", r.level); o.put("freq", r.frequency); o.put("g24", false); seen.put(ss, o); all.put(o); }
                        else if (r.level > o.getInt("level")) o.put("level", r.level);
                        if (r.frequency < 3000) o.put("g24", true);   // er is (ook) een 2,4 GHz-zender
                    }
                    callback(id, true, new JSONObject().put("nets", all).toString());
                } catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        /**
         * Tasmota.setupDevice(apSsid, ssid, pass, id): verbindt even met de wifi van een nieuw Tasmota-apparaat
         * (Android vraagt de gebruiker om te bevestigen), stuurt de thuis-wifi en laat die verbinding weer los.
         * Antwoord: "sent" (bevestigd) of fout "nosend" (verbonden, maar niet bevestigd), "notfound", "old" (Android 9 of ouder).
         */
        @JavascriptInterface
        public void setupDevice(final String ap, final String ssid, final String pass, final String id) {
            if (android.os.Build.VERSION.SDK_INT < 29) { callback(id, false, "old"); return; }
            runOnUiThread(() -> {
                try {
                    apRelease();
                    final android.net.ConnectivityManager cm = getSystemService(android.net.ConnectivityManager.class);
                    android.net.wifi.WifiNetworkSpecifier spec = new android.net.wifi.WifiNetworkSpecifier.Builder().setSsid(ap).build();
                    android.net.NetworkRequest req = new android.net.NetworkRequest.Builder()
                            .addTransportType(android.net.NetworkCapabilities.TRANSPORT_WIFI)
                            .removeCapability(android.net.NetworkCapabilities.NET_CAPABILITY_INTERNET)
                            .setNetworkSpecifier(spec).build();
                    final boolean[] done = {false};
                    apCb = new android.net.ConnectivityManager.NetworkCallback() {
                        @Override public void onAvailable(final android.net.Network net) {
                            synchronized (done) { if (done[0]) return; done[0] = true; }
                            new Thread(() -> {
                                boolean ok = false;
                                try {
                                    Thread.sleep(1500);
                                    // de wifi-pagina van Tasmota (werkt in de instelmodus); anders het console-commando
                                    ok = apGet(net, "http://192.168.4.1/wi?s1=" + enc(ssid) + "&p1=" + enc(pass) + "&save=");
                                    if (!ok) ok = apGet(net, "http://192.168.4.1/cm?cmnd=" + enc("Backlog SSID1 " + ssid + "; Password1 " + pass));
                                    Thread.sleep(1500);
                                } catch (Exception ignored) { }
                                runOnUiThread(MainActivity.this::apRelease);
                                callback(id, ok, ok ? "sent" : "nosend");
                            }).start();
                        }
                        @Override public void onUnavailable() {
                            synchronized (done) { if (done[0]) return; done[0] = true; }
                            runOnUiThread(MainActivity.this::apRelease);
                            callback(id, false, "notfound");
                        }
                    };
                    cm.requestNetwork(req, apCb, 60000);
                } catch (Exception e) { apRelease(); callback(id, false, "err: " + e); }
            });
        }
        /** Tasmota.setupShelly(ap, ssid, pass, id): met de eigen wifi van een nieuwe Shelly verbinden (192.168.33.1)
         *  en de thuis-wifi instellen. Gen1: /settings/sta, Gen2/3/4: WiFi.SetConfig. Antwoord: "sent:<gen>" */
        @JavascriptInterface
        public void setupShelly(final String ap, final String ssid, final String pass, final String id) {
            if (android.os.Build.VERSION.SDK_INT < 29) { callback(id, false, "old"); return; }
            runOnUiThread(() -> {
                try {
                    apRelease();
                    final android.net.ConnectivityManager cm = getSystemService(android.net.ConnectivityManager.class);
                    android.net.wifi.WifiNetworkSpecifier spec = new android.net.wifi.WifiNetworkSpecifier.Builder().setSsid(ap).build();
                    android.net.NetworkRequest req = new android.net.NetworkRequest.Builder()
                            .addTransportType(android.net.NetworkCapabilities.TRANSPORT_WIFI)
                            .removeCapability(android.net.NetworkCapabilities.NET_CAPABILITY_INTERNET)
                            .setNetworkSpecifier(spec).build();
                    final boolean[] done = {false};
                    apCb = new android.net.ConnectivityManager.NetworkCallback() {
                        @Override public void onAvailable(final android.net.Network net) {
                            synchronized (done) { if (done[0]) return; done[0] = true; }
                            new Thread(() -> {
                                boolean ok = false; int gen = 0;
                                try {
                                    Thread.sleep(1500);
                                    String info = apGetText(net, "http://192.168.33.1/shelly");
                                    if (info != null) { try { JSONObject j = new JSONObject(info); gen = j.has("gen") ? j.optInt("gen", 2) : 1; } catch (Exception ignored) { } }
                                    if (gen >= 2) {
                                        JSONObject sta = new JSONObject().put("ssid", ssid).put("pass", pass).put("enable", true);
                                        ok = apGet(net, "http://192.168.33.1/rpc/WiFi.SetConfig?config=" + enc(new JSONObject().put("sta", sta).toString()));
                                    } else {
                                        ok = apGet(net, "http://192.168.33.1/settings/sta?enabled=1&ssid=" + enc(ssid) + "&key=" + enc(pass));
                                        if (ok && gen == 0) gen = 1;
                                    }
                                    Thread.sleep(1500);
                                } catch (Exception ignored) { }
                                runOnUiThread(MainActivity.this::apRelease);
                                callback(id, ok, ok ? "sent:" + gen : (gen == 0 ? "noshelly" : "nosend"));
                            }).start();
                        }
                        @Override public void onUnavailable() {
                            synchronized (done) { if (done[0]) return; done[0] = true; }
                            runOnUiThread(MainActivity.this::apRelease);
                            callback(id, false, "notfound");
                        }
                    };
                    cm.requestNetwork(req, apCb, 60000);
                } catch (Exception e) { apRelease(); callback(id, false, "err: " + e); }
            });
        }
        /** Tasmota.isHomeApp(): is deze app de standaard Home-app van Android? */
        @JavascriptInterface
        public boolean isHomeApp() {
            try {
                android.content.Intent h = new android.content.Intent(android.content.Intent.ACTION_MAIN).addCategory(android.content.Intent.CATEGORY_HOME);
                android.content.pm.ResolveInfo r = getPackageManager().resolveActivity(h, android.content.pm.PackageManager.MATCH_DEFAULT_ONLY);
                return r != null && r.activityInfo != null && getPackageName().equals(r.activityInfo.packageName);
            } catch (Exception e) { return false; }
        }
        /** Tasmota.setHomeApp(true/false): app aan/af melden als Home-app en Android's keuzescherm openen */
        @JavascriptInterface
        public void setHomeApp(final boolean on) {
            runOnUiThread(() -> {
                try {
                    getPackageManager().setComponentEnabledSetting(
                            new android.content.ComponentName(MainActivity.this, getPackageName() + ".HomeAlias"),
                            on ? android.content.pm.PackageManager.COMPONENT_ENABLED_STATE_ENABLED
                               : android.content.pm.PackageManager.COMPONENT_ENABLED_STATE_DISABLED,
                            android.content.pm.PackageManager.DONT_KILL_APP);
                    startActivity(new android.content.Intent(android.provider.Settings.ACTION_HOME_SETTINGS));
                } catch (Exception e) {
                    try { startActivity(new android.content.Intent(android.provider.Settings.ACTION_SETTINGS)); } catch (Exception ignored) { }
                }
            });
        }
        /** Tasmota.fullscreen(true/false): status- en navigatiebalk verbergen; vegen vanaf de rand toont ze even */
        @JavascriptInterface
        public void fullscreen(final boolean on) {
            runOnUiThread(() -> {
                try {
                    android.view.Window w = getWindow();
                    if (android.os.Build.VERSION.SDK_INT >= 30) {
                        android.view.WindowInsetsController ic = w.getInsetsController();
                        if (ic == null) return;
                        int bars = android.view.WindowInsets.Type.statusBars() | android.view.WindowInsets.Type.navigationBars();
                        if (on) {
                            ic.setSystemBarsBehavior(android.view.WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                            ic.hide(bars);
                        } else ic.show(bars);
                    } else {
                        android.view.View d = w.getDecorView();
                        int m = android.view.View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | android.view.View.SYSTEM_UI_FLAG_FULLSCREEN
                              | android.view.View.SYSTEM_UI_FLAG_HIDE_NAVIGATION;
                        int f = d.getSystemUiVisibility();
                        d.setSystemUiVisibility(on ? (f | m) : (f & ~m));
                    }
                } catch (Exception ignored) { }
            });
        }
        /** Tasmota.camBig(on, wide): a camera picture fills the screen: turn sideways for a wide picture, screen stays on, picture beside the camera hole */
        @JavascriptInterface
        public void camBig(final boolean on, final boolean wide) {
            runOnUiThread(() -> {
                try {
                    setRequestedOrientation(on && wide ? android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE : android.content.pm.ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
                    web.setKeepScreenOn(on);
                    if (android.os.Build.VERSION.SDK_INT >= 28) {
                        android.view.WindowManager.LayoutParams lp = getWindow().getAttributes();
                        lp.layoutInDisplayCutoutMode = on ? android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES : android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_DEFAULT;
                        getWindow().setAttributes(lp);
                    }
                } catch (Exception ignored) { }
            });
        }
        /** Tasmota.setBars("#rrggbb", light): statusbalk en navigatiebalk (3 knoppen) in de kleur van het thema */
        @JavascriptInterface
        public void setBars(final String color, final boolean light) {
            runOnUiThread(() -> {
                try {
                    int c = android.graphics.Color.parseColor(color);
                    android.view.Window w = getWindow();
                    w.clearFlags(android.view.WindowManager.LayoutParams.FLAG_TRANSLUCENT_STATUS | android.view.WindowManager.LayoutParams.FLAG_TRANSLUCENT_NAVIGATION);
                    w.addFlags(android.view.WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
                    w.setStatusBarColor(c);
                    // donkere knoppen op een lichte balk kan pas vanaf Android 8; daarvoor de balk zwart laten
                    w.setNavigationBarColor(light && android.os.Build.VERSION.SDK_INT < 26 ? android.graphics.Color.BLACK : c);
                    if (android.os.Build.VERSION.SDK_INT >= 30) {
                        android.view.WindowInsetsController ic = w.getInsetsController();
                        int m = android.view.WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | android.view.WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                        if (ic != null) ic.setSystemBarsAppearance(light ? m : 0, m);
                    } else {
                        android.view.View d = w.getDecorView();
                        int m = android.view.View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
                              | (android.os.Build.VERSION.SDK_INT >= 26 ? android.view.View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR : 0);
                        int f = d.getSystemUiVisibility();
                        d.setSystemUiVisibility(light ? (f | m) : (f & ~m));
                    }
                } catch (Exception ignored) { }
            });
        }
        /** Tasmota.keepScreenOn(true/false): scherm niet uit laten gaan zolang de app open is */
        @JavascriptInterface
        public void keepScreenOn(final boolean on) {
            runOnUiThread(() -> {
                if (on) getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }
        /** Tasmota.screenBrightness(0..1): helderheid van dit venster; -1 = instelling van de telefoon */
        @JavascriptInterface
        public void screenBrightness(final float v) {
            runOnUiThread(() -> {
                android.view.WindowManager.LayoutParams lp = getWindow().getAttributes();
                lp.screenBrightness = v < 0 ? android.view.WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE : Math.max(0.01f, Math.min(1f, v));
                getWindow().setAttributes(lp);
            });
        }
        /** Tasmota.shareSetup(json, naam): bestand maken en het Android-deelscherm openen */
        @JavascriptInterface
        public void shareSetup(final String json, final String name) {
            try {
                java.io.File f = ApkProvider.shareFile(MainActivity.this, name);
                try (java.io.FileOutputStream o = new java.io.FileOutputStream(f)) { o.write(json.getBytes(StandardCharsets.UTF_8)); }
                final android.content.Intent send = new android.content.Intent(android.content.Intent.ACTION_SEND)
                        .setType("application/json")
                        .putExtra(android.content.Intent.EXTRA_STREAM, ApkProvider.shareUri(f.getName()))
                        .putExtra(android.content.Intent.EXTRA_SUBJECT, "Scan & Control setup")
                        .addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION);
                runOnUiThread(() -> startActivity(android.content.Intent.createChooser(send, "Share setup")));
            } catch (Exception e) {
                web.post(() -> web.evaluateJavascript("showToast('Could not share: " + String.valueOf(e.getMessage()).replace("'", "") + "')", null));
            }
        }

        /** 28.65: Tasmota.hist(path, id): the house log kept by this phone's house server (Hist.java), the same answers as /api/hist… */
        @JavascriptInterface
        public void hist(final String path, final String id) {
            new Thread(() -> {
                try { callback(id, true, Hist.api(MainActivity.this, path)); } catch (Exception e) { callback(id, false, String.valueOf(e.getMessage())); }
            }).start();
        }
        /** 29.57 Tasmota.rules(read, id): rules (When / Then) that the house server on this phone runs: {on, st, …, vals} (Rules.java) */
        @JavascriptInterface
        public void rules(final boolean read, final String id) {
            new Thread(() -> {
                try { callback(id, true, Rules.api(MainActivity.this, read).toString()); } catch (Exception e) { callback(id, false, String.valueOf(e.getMessage())); }
            }).start();
        }
        /** Tasmota.histCfg(json): the devices the house log reads (the app sends it when its list changes) */
        @JavascriptInterface
        public void histCfg(String json) { if (json != null && json.length() < 200_000) Hist.setCfg(MainActivity.this, json); }
        /** Tasmota.shareText(text, name, mime): a text file (the house log as CSV) to the Android share screen */
        @JavascriptInterface
        public void shareText(final String text, final String name, final String mime) {
            try {
                java.io.File f = ApkProvider.shareFile(MainActivity.this, name);
                try (java.io.FileOutputStream o = new java.io.FileOutputStream(f)) { o.write(text.getBytes(StandardCharsets.UTF_8)); }
                final android.content.Intent send = new android.content.Intent(android.content.Intent.ACTION_SEND)
                        .setType(mime == null || mime.isEmpty() ? "text/plain" : mime)
                        .putExtra(android.content.Intent.EXTRA_STREAM, ApkProvider.shareUri(f.getName()))
                        .putExtra(android.content.Intent.EXTRA_SUBJECT, f.getName())
                        .addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION);
                runOnUiThread(() -> startActivity(android.content.Intent.createChooser(send, "Share")));
            } catch (Exception e) {
                web.post(() -> web.evaluateJavascript("showToast('Could not share: " + String.valueOf(e.getMessage()).replace("'", "") + "')", null));
            }
        }

        /** Tasmota.saveSetup(json, naam): "Opslaan als" (Downloads, Drive, OneDrive…) */
        @JavascriptInterface
        public void saveSetup(final String json, final String name) {
            setupToSave = json;
            final android.content.Intent i = new android.content.Intent(android.content.Intent.ACTION_CREATE_DOCUMENT)
                    .addCategory(android.content.Intent.CATEGORY_OPENABLE).setType("application/json")
                    .putExtra(android.content.Intent.EXTRA_TITLE, name);
            runOnUiThread(() -> { try { startActivityForResult(i, SAVE_SETUP); } catch (Exception e) {
                setupToSave = null; web.evaluateJavascript("showToast('No file manager found')", null); } });
        }

        /** Tasmota.pickSetup(): bestandskiezer voor een setup-bestand */
        @JavascriptInterface
        public void pickSetup() {
            final android.content.Intent i = new android.content.Intent(android.content.Intent.ACTION_OPEN_DOCUMENT)
                    .addCategory(android.content.Intent.CATEGORY_OPENABLE).setType("*/*")
                    .putExtra(android.content.Intent.EXTRA_MIME_TYPES, new String[]{"application/json", "text/plain", "application/octet-stream"});
            runOnUiThread(() -> { try { startActivityForResult(i, PICK_SETUP); } catch (Exception e) {
                web.evaluateJavascript("showToast('No file picker found')", null); } });
        }

        /** Tasmota.pendingSetup(): inhoud van een geopend setup-bestand (één keer) */
        @JavascriptInterface
        public String pendingSetup() { String t = pendingSetup; pendingSetup = null; return t == null ? "" : t; }

        /** 29.62 Tasmota.pinCan(): can this phone put an icon on its home screen for us (Android 8+) */
        @JavascriptInterface
        public boolean pinCan() { return Pin.can(MainActivity.this); }
        /** Tasmota.pinHome("cam" | "house", name, address): Android shows its own question; false = not possible */
        @JavascriptInterface
        public boolean pinHome(String kind, String name, String url) { return Pin.add(MainActivity.this, kind, name, url); }
        /** Tasmota.pendingLink(): scherm uit een website-link (open, scenes, tiles), eenmalig */
        @JavascriptInterface
        public String pendingLink() { String t = pendingLink; pendingLink = null; return t == null ? "" : t; }

        /** Tasmota.renameDevices(json): {oudAdres: nieuwAdres}; widgets volgen een schakelaar naar zijn nieuwe adres */
        @JavascriptInterface
        public void renameDevices(String json) {
            try { DeviceWidget.renameIps(getApplicationContext(), new JSONObject(json)); } catch (Exception ignored) { }
        }

        /** Tasmota.syncWidgets(json): lijst met schakelaars voor de homescreen-widgets */
        @JavascriptInterface
        public void syncWidgets(String json) {
            DeviceWidget.saveDevices(getApplicationContext(), json);
        }

        /**
         * Tasmota.installUpdate(url, id): APK downloaden en het Android-installatiescherm openen.
         * Voortgang: window.__updProg(procent). Resultaat via de callback: "ok", of fout "noperm" / tekst.
         */
        @JavascriptInterface
        public void installUpdate(final String url, final String id) {
            if (url == null || !url.startsWith(UPDATE_PREFIX) || !url.endsWith(".apk")) { callback(id, false, "bad url"); return; }
            // Android 8+: deze app moet apps mogen installeren; zo niet, de instelling openen
            if (android.os.Build.VERSION.SDK_INT >= 26 && !getPackageManager().canRequestPackageInstalls()) {
                runOnUiThread(() -> {
                    try {
                        startActivity(new android.content.Intent(android.provider.Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                                android.net.Uri.parse("package:" + getPackageName())));
                    } catch (Exception ignored) { }
                });
                callback(id, false, "noperm");
                return;
            }
            new Thread(() -> {
                java.io.File f = ApkProvider.apkFile(MainActivity.this);
                try {
                    // follow GitHub's redirects by hand: every hop must be https and a GitHub download host
                    String u = url; HttpURLConnection c = null; int code = 0;
                    for (int hop = 0; hop < 6; hop++) {
                        URL uu = new URL(u);
                        if (!"https".equals(uu.getProtocol()) || !UPDATE_HOSTS.contains(uu.getHost().toLowerCase(java.util.Locale.ROOT)))
                            throw new Exception("download host not allowed: " + uu.getHost());
                        c = (HttpURLConnection) uu.openConnection();
                        c.setConnectTimeout(15000);
                        c.setReadTimeout(30000);
                        c.setInstanceFollowRedirects(false);
                        c.setRequestProperty("User-Agent", "TasmotaScanControl/" + BuildConfig.VERSION_NAME + " (Android)");
                        code = c.getResponseCode();
                        if (code >= 300 && code < 400 && c.getHeaderField("Location") != null) {
                            u = new URL(uu, c.getHeaderField("Location")).toString(); c.disconnect(); c = null; continue;
                        }
                        break;
                    }
                    if (c == null) throw new Exception("too many redirects");
                    if (code >= 400) throw new Exception("HTTP " + code);
                    long total = c.getContentLengthLong(), done = 0; int last = -1;
                    try (InputStream in = c.getInputStream(); java.io.FileOutputStream out = new java.io.FileOutputStream(f)) {
                        byte[] buf = new byte[16384]; int n;
                        while ((n = in.read(buf)) > 0) {
                            out.write(buf, 0, n); done += n;
                            int pct = total > 0 ? (int) (done * 100 / total) : -1;
                            if (pct != last && pct >= 0) { last = pct; final int p = pct;
                                web.post(() -> web.evaluateJavascript("window.__updProg && window.__updProg(" + p + ")", null)); }
                        }
                    } finally { c.disconnect(); }
                    if (f.length() < 10000) throw new Exception("download too small");
                    installApk(f, id);
                } catch (Exception e) {
                    callback(id, false, e.toString());
                }
            }).start();
        }

        /** Tasmota.widgetPulse(ip, seconden): resterende auto-off-tijd naar de schakelaar-widgets */
        @JavascriptInterface
        public void widgetPulse(String ip, double sec) {
            DeviceWidget.setPulse(getApplicationContext(), ip, sec);
        }

        /** Tasmota.installDownloaded(id): de al gedownloade update nog eens laten installeren */
        @JavascriptInterface
        public void installDownloaded(final String id) {
            java.io.File f = ApkProvider.apkFile(MainActivity.this);
            if (!f.exists() || f.length() < 10000) { callback(id, false, "no download"); return; }
            new Thread(() -> installApk(f, id)).start();
        }

        /** Tasmota.installOpen(id): het installatiescherm direct openen (zonder sessie), als het andere niet verschijnt */
        @JavascriptInterface
        public void installOpen(final String id) {
            runOnUiThread(() -> {
                try {
                    android.content.Intent c = pendingConfirm;
                    if (c != null) { pendingConfirm = null; startActivity(c); callback(id, true, "\"ok\""); return; }
                } catch (Exception ignored) { }
                try {
                    java.io.File f = ApkProvider.apkFile(MainActivity.this);
                    if (!f.exists() || f.length() < 10000) { callback(id, false, "no download"); return; }
                    if (!isOwnApk(f)) { callback(id, false, "not this app"); return; }
                    android.content.Intent i = new android.content.Intent(android.content.Intent.ACTION_VIEW)
                            .setDataAndType(ApkProvider.uri(), ApkProvider.MIME)
                            .addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION
                                    | android.content.Intent.FLAG_ACTIVITY_NEW_TASK);
                    startActivity(i);
                    callback(id, true, "\"ok\"");
                } catch (Exception e) { callback(id, false, e.toString()); }
            });
        }

        /** Tasmota.syncScenes(json): scènes voor de scène-widget */
        @JavascriptInterface
        public void syncScenes(String json) {
            SceneWidget.saveScenes(getApplicationContext(), json);
        }

        /** Tasmota.widgetState(ip, "on"|"off"): bekende toestand naar de widgets */
        @JavascriptInterface
        public void widgetState(String ip, String st) {
            DeviceWidget.setState(getApplicationContext(), ip, st);
        }

        /** Tasmota.tailscaleInfo(): {"installed":bool, "on":bool, "ip":"100.x.y.z"}.
         *  "on" = er is een VPN-tunnel met een Tailscale-adres (100.64.0.0/10) op dit toestel. */
        @JavascriptInterface
        public String tailscaleInfo() { return tsJson(MainActivity.this); }

        /** Tasmota.tailscale(on): Tailscale verbinden of verbreken (opdracht aan de Tailscale-app) */
        @JavascriptInterface
        public void tailscale(boolean on) {
            TailscaleWidget.send(MainActivity.this, on);
            final android.content.Context app = getApplicationContext();
            new Thread(() -> {   // widget op het startscherm laten volgen
                try { for (int i = 0; i < 5; i++) { Thread.sleep(2000); TailscaleWidget.updateAll(app); } }
                catch (InterruptedException ignored) { }
            }).start();
        }

        /** Tasmota.openTailscale(): de Tailscale-app openen */
        @JavascriptInterface
        public void openTailscale() {
            runOnUiThread(() -> {
                try {
                    android.content.Intent i = getPackageManager().getLaunchIntentForPackage(TS_PKG);
                    if (i != null) startActivity(i);
                } catch (Exception ignored) { }
            });
        }

        /** Tasmota.brandApps(): the apps of the brands that are on this phone, ["com.ikea…", …] */
        @JavascriptInterface
        public String brandApps() {
            org.json.JSONArray a = new org.json.JSONArray();
            for (String p : BRAND_APPS) {
                try { if (getPackageManager().getLaunchIntentForPackage(p) != null) a.put(p); } catch (Exception ignored) { }
            }
            return a.toString();
        }

        /** Tasmota.openApp(pkg): open the app of a brand (only from BRAND_APPS); not on this phone = its page in the Play Store */
        @JavascriptInterface
        public void openApp(final String pkg) {
            if (!java.util.Arrays.asList(BRAND_APPS).contains(pkg)) return;
            runOnUiThread(() -> {
                try {
                    android.content.Intent i = getPackageManager().getLaunchIntentForPackage(pkg);
                    if (i != null) { startActivity(i); return; }
                } catch (Exception ignored) { }
                for (String u : new String[]{"market://details?id=", "https://play.google.com/store/apps/details?id="}) {
                    try { startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(u + pkg))); return; }
                    catch (Exception ignored) { }
                }
            });
        }

        /** Tasmota.wifiInfo(): {"ssid":..., "ip":..., "status":"ok|off|none|noname", "perm":bool, "loc":bool} */
        @JavascriptInterface
        public String wifiInfo() { return wifiJson(MainActivity.this); }

        /**
         * Tasmota.location(id): huidige locatie van de telefoon -> {"lat","lon","acc"}.
         * Fout: "noperm" (geen toestemming), "off" (locatie uit), "timeout".
         */
        @JavascriptInterface
        public void location(final String id) {
            web.post(() -> getLocation(id));
        }

        /** Tasmota.appInfo(): {"version","code","date","android","sdk","maker","model"} van deze build en telefoon */
        @JavascriptInterface
        public String appInfo() {
            try {
                JSONObject o = new JSONObject();
                o.put("version", BuildConfig.VERSION_NAME);
                o.put("code", BuildConfig.VERSION_CODE);
                o.put("date", BuildConfig.BUILD_DATE);
                // telefoon: Android-versie en model (handig bij het melden van problemen)
                o.put("android", android.os.Build.VERSION.RELEASE);
                o.put("sdk", android.os.Build.VERSION.SDK_INT);
                o.put("maker", android.os.Build.MANUFACTURER);
                o.put("model", android.os.Build.MODEL);
                return o.toString();
            } catch (Exception e) { return "{}"; }
        }

        /** Tasmota.openUrl(url): webpagina openen in de browser van de telefoon */
        @JavascriptInterface
        public void openUrl(final String url) {
            if (url == null || !(url.startsWith("https://") || url.startsWith("http://"))) return;
            web.post(() -> {
                try { startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(url))); }
                catch (Exception ignored) { }
            });
        }

        /** Tasmota.openBrowser(url): altijd in de browser (Chrome), niet in de app van Google Sheets/Drive.
         *  Een eigen venster: de gebruiker kan wisselen tussen de app (uitleg) en de browser. */
        @JavascriptInterface
        public void openBrowser(final String url) {
            if (url == null || !url.startsWith("https://")) return;
            web.post(() -> {
                android.content.Intent i = new android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(url));
                i.addCategory(android.content.Intent.CATEGORY_BROWSABLE);
                i.setFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK);
                try {   // alleen browsers: apps met een eigen link-filter (Sheets) passen niet op een kaal "https://"
                    android.content.Intent sel = new android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse("https://"));
                    sel.addCategory(android.content.Intent.CATEGORY_BROWSABLE);
                    i.setSelector(sel);
                    startActivity(i);
                } catch (Exception e) {
                    try { i.setSelector(null); startActivity(i); } catch (Exception ignored) { }
                }
            });
        }

        /** Tasmota.openWifi(): wifi-paneel van Android */
        @JavascriptInterface
        public void openWifi() {
            web.post(() -> {
                try { startActivity(WifiWidget.wifiPanelIntent()); }
                catch (Exception e) { startActivity(new android.content.Intent(android.provider.Settings.ACTION_WIFI_SETTINGS)); }
            });
        }

        /** Tasmota.fixName(): toestemming vragen, of locatie-instellingen openen */
        @JavascriptInterface
        public void fixName() {
            web.post(() -> {
                if (checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION)
                        != android.content.pm.PackageManager.PERMISSION_GRANTED) {
                    if (shouldShowRequestPermissionRationale(android.Manifest.permission.ACCESS_FINE_LOCATION)
                            || !getPreferences(MODE_PRIVATE).getBoolean("askedLoc", false)) {
                        getPreferences(MODE_PRIVATE).edit().putBoolean("askedLoc", true).apply();
                        requestPermissions(new String[]{android.Manifest.permission.ACCESS_FINE_LOCATION,
                                android.Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
                    } else {   // definitief geweigerd: app-instellingen openen
                        startActivity(new android.content.Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                                android.net.Uri.parse("package:" + getPackageName())));
                    }
                } else {
                    startActivity(new android.content.Intent(android.provider.Settings.ACTION_LOCATION_SOURCE_SETTINGS));
                }
            });
        }

        /** Tasmota.get(url, id): één HTTP GET */
        @JavascriptInterface
        public void get(final String url, final String id) {
            new Thread(() -> {
                try {
                    boolean web = url.startsWith("https://");   // internet (pictogrammen): meer geduld
                    String[] r = web ? httpGet(url, 10000, 30000) : httpGet(url, 4000, 6000);
                    int code = Integer.parseInt(r[0]);
                    if (code < 400) callback(id, true, r[1]);
                    else callback(id, false, "HTTP " + code + " " + r[1]);
                } catch (Exception e) {
                    callback(id, false, e.toString());
                }
            }).start();
        }

        /** Tasmota.setAuth(json): wachtwoorden per adres ({"10.0.0.5":"…","*":"standaard"}) voor schakelaars die om inloggen vragen */
        @JavascriptInterface
        public void setAuth(String json) { Auth.setAll(MainActivity.this, json); }

        // ---- Home Wi-Fi check (Home.java) ----
        /** Tasmota.homeInfo(): {on, armed, state, ssid, named, homes} */
        @JavascriptInterface
        public String homeInfo() { return Home.info(MainActivity.this); }

        /** Tasmota.homeAdd(): "This is home too" */
        @JavascriptInterface
        public String homeAdd() { return Home.addHere(MainActivity.this); }

        /** Tasmota.homeFirstScan(): a scan found switches; the first home when none is known yet */
        @JavascriptInterface
        public void homeFirstScan() { Home.firstScan(MainActivity.this); }

        /** Tasmota.homeSync(json): saved switches {host: {m: mac, k: kind}} */
        @JavascriptInterface
        public void homeSync(String json) { Home.sync(MainActivity.this, json); }

        /** Tasmota.homeSetOn(on): the check on or off */
        @JavascriptInterface
        public void homeSetOn(boolean on) { Home.setOn(MainActivity.this, on); }

        /** Tasmota.homeForget(i): forget a home Wi-Fi */
        @JavascriptInterface
        public void homeForget(int i) { Home.forget(MainActivity.this, i); }

        /** Tasmota.post(url, json, id): één HTTP POST met JSON (bijv. script-code naar een Shelly) */
        @JavascriptInterface
        public void post(final String url, final String body, final String id) {
            new Thread(() -> {
                try {
                    String[] r = httpPost(url, body, 4000, 15000);
                    int code = Integer.parseInt(r[0]);
                    if (code < 400) callback(id, true, r[1]);
                    else callback(id, false, "HTTP " + code + " " + r[1]);
                } catch (Exception e) {
                    callback(id, false, e.toString());
                }
            }).start();
        }

        /** Tasmota.scanHints("ip1,ip2"): opgeslagen apparaten, krijgen bij een scan meer geduld */
        @JavascriptInterface
        public void scanHints(String csv) {
            setScanHints(csv);
        }

        /** Tasmota.scan(id): zoekt Tasmota-apparaten in het eigen /24-netwerk */
        @JavascriptInterface
        public void scan(final String id) {
            scanRange("", id);
        }

        /**
         * Tasmota.scanRange(bereik, id): zoekt in een opgegeven bereik.
         * Leeg of "auto" = eigen wifi-netwerk. Verder bijv. "192.168.1", "192.168.1.x",
         * "192.168.1.0/24" of "192.168.1.50-120".
         */
        @JavascriptInterface
        public void scanRange(final String range, final String id) {
            new Thread(() -> {
                try { callback(id, true, scanJson(range)); }
                catch (IllegalArgumentException e) { callback(id, false, e.getMessage()); }
                catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        /**
         * Tasmota.routerCheck(id) (☰ › Experimental, 28.15): asks the router over UPnP which doors it opened from the internet.
         * {upnp:false} when no router answers; else {router, model, ext, maps:[{ext, proto, ip, port, desc, on}]}.
         * Only talks to a router on a home network address; sends nothing else.
         */
        // ---- IKEA DIRIGERA hub (Ikea.java, test 28.21): https :8443 with the certificate pinned at pairing; token stays in Java ----
        /** Tasmota.ikea(ip, method, path, body, id): one call to the hub; ok = answer text, else "HTTP code text" */
        @JavascriptInterface
        public void ikea(final String ip, final String method, final String path, final String body, final String id) {
            new Thread(() -> {
                try {
                    String[] r = Ikea.request(MainActivity.this, ip, method, path, body == null || body.isEmpty() ? null : body);
                    int code = Integer.parseInt(r[0]);
                    if (code < 400) callback(id, true, r[1].isEmpty() ? "{}" : r[1]);
                    else callback(id, false, "HTTP " + code + " " + r[1]);
                } catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        /** Tasmota.ikeaPairStart(ip, id): asks the hub for a pairing code (then press the button under the hub) */
        @JavascriptInterface
        public void ikeaPairStart(final String ip, final String id) {
            new Thread(() -> {
                try { Ikea.pairStart(MainActivity.this, ip); callback(id, true, "{\"ok\":true}"); }
                catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        /** Tasmota.ikeaPairFinish(ip, id): {paired:true|false}; repeat until the button was pressed */
        @JavascriptInterface
        public void ikeaPairFinish(final String ip, final String id) {
            new Thread(() -> {
                try {
                    String name = ("Scan & Control " + android.os.Build.MODEL).replaceAll("[^A-Za-z0-9 &._-]", "");
                    callback(id, true, "{\"paired\":" + Ikea.pairFinish(MainActivity.this, ip, name) + "}");
                } catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        /** Tasmota.ikeaListen(ip, seconds, id): {events:[text…]} from the hub's event stream (read only) */
        @JavascriptInterface
        public void ikeaListen(final String ip, final int seconds, final String id) {
            new Thread(() -> {
                try { callback(id, true, "{\"events\":" + Ikea.listen(MainActivity.this, ip, seconds) + "}"); }
                catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        /** 28.55 Tasmota.ikeaStream(ip, on): keep the hub's event stream open while on; button presses go to window.__ikeaEv(json).
         *  Reconnects by itself (2 s, then up to 60 s). Stopped by ikeaStream(ip, false) or when the app goes to the background. */
        @JavascriptInterface
        public void ikeaStream(final String ip, final boolean on) { ikeaStreamSet(on ? ip : null); }

        /** Tasmota.ikeaPaired(ip): this phone has a token for that hub */
        @JavascriptInterface
        public boolean ikeaPaired(String ip) { return Ikea.paired(MainActivity.this, ip); }

        /** Tasmota.ikeaForget(ip): forget token and certificate */
        @JavascriptInterface
        public void ikeaForget(String ip) { Ikea.forget(MainActivity.this, ip); }

        /** Tasmota.ikeaFind(prefix, id): {hubs:[{ip, cn}]} = addresses with port 8443 open (prefix like "192.168.1.") */
        @JavascriptInterface
        public void ikeaFind(final String prefix, final String id) {
            new Thread(() -> {
                try { callback(id, true, "{\"hubs\":" + Ikea.find(MainActivity.this, prefix) + "}"); }
                catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        /** 29.72 Tasmota.ikeaWhere(ip, id): {ip, paired} = the address of that hub now (the pairing follows its certificate) */
        @JavascriptInterface
        public void ikeaWhere(final String ip, final String id) {
            new Thread(() -> {
                try { callback(id, true, Ikea.where(MainActivity.this, ip).toString()); }
                catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        // ---- 28.82 WiZ lamps (Wiz.java): UDP port 38899 on the home network, no hub, no password ----
        /** Tasmota.wiz(ip, json, id): one message to one lamp ({"method":"getPilot"|"setPilot"|…}); ok = the lamp's answer */
        @JavascriptInterface
        public void wiz(final String ip, final String json, final String id) {
            Wiz.load(MainActivity.this);
            new Thread(() -> {
                try { callback(id, true, Wiz.request(ip, json)); }
                catch (Exception e) { callback(id, false, e.getMessage() == null ? e.toString() : e.getMessage()); }
            }).start();
        }

        /** 28.85 Tasmota.wizKey(text): save the WiZ home's signing key (32 hex, or the exported JSON); "" removes it. ok | removed | bad */
        @JavascriptInterface
        public String wizKey(String text) { return Wiz.setKey(MainActivity.this, text); }

        /** 28.86 Tasmota.wizKeyUrl(url, id): download the WiZ app's export link and keep its key; answer {r: ok|nokey|error text} */
        @JavascriptInterface
        public void wizKeyUrl(final String url, final String id) {
            new Thread(() -> {
                String r = Wiz.keyFromUrl(MainActivity.this, url);
                callback(id, true, "{\"r\":" + org.json.JSONObject.quote(r) + "}");
            }).start();
        }

        /** Tasmota.wizKeySet(): a signing key is saved (the key itself never goes to the page) */
        @JavascriptInterface
        public boolean wizKeySet() { Wiz.load(MainActivity.this); return Wiz.hasKey(); }

        /** 28.88 Tasmota.wizCfg(json): WiZ schedules for the house server on this phone (WizSched) */
        @JavascriptInterface
        public void wizCfg(String json) { if (json != null) WizSched.setCfg(MainActivity.this, json); }

        /** 28.88 Tasmota.wizAuto(mac, ip, endMs): the house server switches the lamp off at endMs ("0" = cancel) */
        @JavascriptInterface
        public void wizAuto(String mac, String ip, String end) {
            long e = 0; try { e = Long.parseLong(end); } catch (Exception ignored) { }
            WizSched.setAuto(MainActivity.this, mac, ip, e);
        }

        /** Tasmota.wizFind(id): {lamps:[{ip, mac, mod, fw, pilot}]} = the WiZ lamps that answer a broadcast (about 2.5 s) */
        @JavascriptInterface
        public void wizFind(final String id) {
            Wiz.load(MainActivity.this);
            new Thread(() -> {
                try { callback(id, true, "{\"lamps\":" + Wiz.find(2500) + "}"); }
                catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        // ---- 29.15 Govee lamps and LED strips (Govee.java): official LAN API, UDP 4001/4002/4003, no account ----
        /** Tasmota.govee(ip, json, id): one message ({"msg":{"cmd":"devStatus"|"turn"|"brightness"|"colorwc",…}}); ok = devStatus data or {ok:true} */
        @JavascriptInterface
        public void govee(final String ip, final String json, final String id) {
            new Thread(() -> {
                try { callback(id, true, Govee.request(ip, json)); }
                catch (Exception e) { callback(id, false, e.getMessage() == null ? e.toString() : e.getMessage()); }
            }).start();
        }

        /** Tasmota.goveeFind(id): {devs:[{ip, device, sku, fw, st}]} = the Govee devices with LAN Control on (about 3 s) */
        @JavascriptInterface
        public void goveeFind(final String id) {
            new Thread(() -> {
                try { callback(id, true, "{\"devs\":" + Govee.find(3000) + "}"); }
                catch (Exception e) { callback(id, false, e.getMessage() == null ? e.toString() : e.getMessage()); }
            }).start();
        }

        // ---- 29.08 TP-Link Tapo / Kasa (Tapo.java): local only, the account stays in this app's private storage ----
        /** Tasmota.tapo(ip, proto, json, id): one message (proto klap | xor); ok = the device's answer */
        @JavascriptInterface
        public void tapo(final String ip, final String proto, final String json, final String id) {
            new Thread(() -> {
                try { callback(id, true, Tapo.request(MainActivity.this, ip, proto, json)); }
                catch (Exception e) { callback(id, false, e.getMessage() == null ? e.toString() : e.getMessage()); }
            }).start();
        }

        /** Tasmota.tapoAcct(email, password): save the TP-Link account; "" email removes it. ok | removed | bad */
        @JavascriptInterface
        public String tapoAcct(String email, String pw) { return Tapo.setCreds(MainActivity.this, email, pw); }

        /** Tasmota.tapoAcctSet(): an account is saved (it never goes back to the page) */
        @JavascriptInterface
        public boolean tapoAcctSet() { return Tapo.hasCreds(MainActivity.this); }

        /** Tasmota.tapoFind(prefix, id): {devs:[{ip, p, auth, f, info}]} in prefix like "192.168.1." (up to ~40 s) */
        @JavascriptInterface
        public void tapoFind(final String prefix, final String id) {
            new Thread(() -> {
                try { callback(id, true, "{\"devs\":" + Tapo.find(MainActivity.this, prefix) + "}"); }
                catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        /** Tasmota.tapoProbe(ip, id): {dev: {ip, p, auth, f, info} | null} */
        @JavascriptInterface
        public void tapoProbe(final String ip, final String id) {
            new Thread(() -> {
                org.json.JSONObject o = Tapo.one(MainActivity.this, ip);
                callback(id, true, "{\"dev\":" + (o == null ? "null" : o.toString()) + "}");
            }).start();
        }

        // ---- 29.27 LSC / Tuya camera (Tuya.java, test): through Tuya's cloud; the login stays in this app's private storage ----
        private void tuya(final String id, final java.util.concurrent.Callable<String> job) {
            new Thread(() -> {
                try { callback(id, true, job.call()); }
                catch (Exception e) { callback(id, false, e instanceof java.io.IOException ? "No connection with Tuya. Is there internet? (" + Tuya.clean(e) + ")" : Tuya.clean(e)); }
            }).start();
        }
        /** Tasmota.tuyaReady(): logged in */
        @JavascriptInterface
        public boolean tuyaReady() { return Tuya.ready(MainActivity.this); }
        /** Tasmota.tuyaStart(userCode, id): {qr} = the text for the QR code */
        @JavascriptInterface
        public void tuyaStart(final String code, final String id) { tuya(id, () -> new org.json.JSONObject().put("qr", Tuya.start(code)).toString()); }
        /** Tasmota.tuyaCheck(id): {ok}: is the QR code scanned? */
        @JavascriptInterface
        public void tuyaCheck(final String id) { tuya(id, () -> "{\"ok\":" + Tuya.check(MainActivity.this) + "}"); }
        @JavascriptInterface
        public void tuyaOut(final String id) { tuya(id, () -> { Tuya.logout(MainActivity.this); return "{}"; }); }
        /** Tasmota.tuyaCams(id): {devs:[{id, n, on, cam, cat}]} */
        @JavascriptInterface
        public void tuyaCams(final String id) { tuya(id, () -> "{\"devs\":" + Tuya.devices(MainActivity.this) + "}"); }
        /** Tasmota.tuyaUrl(camera, id): {url} = a temporary HLS address */
        @JavascriptInterface
        public void tuyaUrl(final String cam, final String id) { tuya(id, () -> new org.json.JSONObject().put("url", Tuya.live(MainActivity.this, cam)).toString()); }
        /** Tasmota.tuyaTest(camera, id): {txt}: what this camera gives, without addresses */
        @JavascriptInterface
        public void tuyaTest(final String cam, final String id) { tuya(id, () -> new org.json.JSONObject().put("txt", Tuya.test(MainActivity.this, cam)).toString()); }
        // ---- 29.30 LSC / Tuya plugs, local (TuyaLan.java). The page never gets a key.
        private void lsc(final String id, final java.util.concurrent.Callable<String> job) {
            new Thread(() -> {
                android.net.wifi.WifiManager.MulticastLock l = null;
                try {   // some phones drop the devices' calls on the Wi-Fi without this
                    l = ((android.net.wifi.WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE)).createMulticastLock("lsc");
                    l.acquire();
                } catch (Exception e) { l = null; }
                try { callback(id, true, job.call()); }
                catch (Exception e) { callback(id, false, Tuya.clean(e)); }
                finally { try { if (l != null) l.release(); } catch (Exception e) { } }
            }).start();
        }
        /** Tasmota.lscAdd(device, "192.168.1.", id): key from Tuya (once), then find it here → {id, n, cat, mod, ip, v, codes, dps} */
        @JavascriptInterface
        public void lscAdd(final String dev, final String prefix, final String id) { lsc(id, () -> TuyaLan.add(MainActivity.this, dev, prefix).toString()); }
        /** Tasmota.lscFind(device, prefix or "", id): {id, ip, v}: a new address from the router */
        @JavascriptInterface
        public void lscFind(final String dev, final String prefix, final String id) { lsc(id, () -> TuyaLan.locate(dev, TuyaLan.key(MainActivity.this, dev), prefix).toString()); }
        /** Tasmota.lsc(device, ip, version, set as JSON or "", fresh [ids], "1,19", id): {dps, v} */
        @JavascriptInterface
        public void lsc(final String dev, final String ip, final String ver, final String set, final String fresh, final String want, final String id) {
            new Thread(() -> {
                try { callback(id, true, TuyaLan.talk(ip, dev, TuyaLan.key(MainActivity.this, dev), ver, set == null || set.isEmpty() ? null : new org.json.JSONObject(set),
                        fresh == null || fresh.isEmpty() ? null : new org.json.JSONArray(fresh), want).toString()); }
                catch (Exception e) { callback(id, false, Tuya.clean(e)); }
            }).start();
        }
        /** 29.31 Tasmota.lscCfg(json): the times that the house server on this phone switches (WizSched.lsc) */
        @JavascriptInterface
        public void lscCfg(String json) { if (json != null) WizSched.setLsc(MainActivity.this, json); }
        @JavascriptInterface
        public void lscForget(final String dev) { TuyaLan.forget(MainActivity.this, dev); }
        // ---- 29.42 Sonoff with eWeLink firmware, local (Ewe.java). The page never gets a key.
        /** Tasmota.eweNames(): [{id, n, mod, u}] = the Sonoffs we have a key for */
        @JavascriptInterface
        public String eweNames() { return Ewe.names(MainActivity.this).toString(); }
        /** Tasmota.eweKeys(6 digits, "192.168.1.", PC address or "", id): get the keys from sonoff-key.py on the user's PC → {n} */
        @JavascriptInterface
        public void eweKeys(final String code, final String prefix, final String addr, final String id) { lsc(id, () -> Ewe.fromPc(MainActivity.this, code, prefix, addr).toString()); }
        /** Tasmota.eweText(lines "id key name"): how many keys were in it */
        @JavascriptInterface
        public int eweText(String t) { try { return Ewe.text(MainActivity.this, t); } catch (Exception e) { return 0; } }
        /** Tasmota.eweForget(id): one key, "" = all */
        @JavascriptInterface
        public void eweForget(String dev) { Ewe.forget(MainActivity.this, dev); }
        /** Tasmota.eweFind("192.168.1.", address or "", id) → {devs: [{id, ip, port, ty, enc, S | err}], knock} */
        @JavascriptInterface
        public void eweFind(final String prefix, final String addr, final String id) { lsc(id, () -> Ewe.find(MainActivity.this, prefix, addr).toString()); }
        /** Tasmota.eweRead([{id, ip}], id) → {devs}: the state that the Sonoffs tell themselves */
        @JavascriptInterface
        public void eweRead(final String list, final String id) { lsc(id, () -> Ewe.read(MainActivity.this, new org.json.JSONArray(list)).toString()); }
        /** Tasmota.eweSend(device, ip, port, encrypted, "switches", {"switches": […]}, id) → {} */
        @JavascriptInterface
        public void eweSend(final String dev, final String ip, final int port, final boolean enc, final String cmd, final String json, final String id) {
            new Thread(() -> {
                try { Ewe.send(MainActivity.this, dev, ip, port, enc, cmd, new org.json.JSONObject(json)); callback(id, true, "{}"); }
                catch (Exception e) { callback(id, false, Tuya.clean(e)); }
            }).start();
        }
        /** Tasmota.eweCfg(json): the times that the house server on this phone switches (WizSched) */
        @JavascriptInterface
        public void eweCfg(String json) { if (json != null) WizSched.setEwe(MainActivity.this, json); }
        /** Tasmota.tuyaPlayer(camera, id): Android's own video player, full screen, when the page's player can't; answers when it plays or fails */
        @JavascriptInterface
        public void tuyaPlayer(final String cam, final String id) {
            new Thread(() -> {
                try { final String u = Tuya.live(MainActivity.this, cam); runOnUiThread(() -> tuyaDialog(u, id)); }
                catch (Exception e) { callback(id, false, Tuya.clean(e)); }
            }).start();
        }

        @JavascriptInterface
        public void routerCheck(final String id) {
            new Thread(() -> {
                try { callback(id, true, router().toString()); }
                catch (Exception e) { callback(id, false, e.toString()); }
            }).start();
        }

        /**
         * Tasmota.netScan(range, id): every device that answers in a range (☰ › Network scan), with what it is and its names.
         * {subnet, ms, devices:[{ip, web, kind: tasmota|shelly|hue|web|other, name, model, title, server, https, mac, protected,
         *  dns, mdns, upnp, maker, umodel, stream, cam, house}]}. Only home network ranges; never sends a password.
         */
        @JavascriptInterface
        public void netScan(final String range, final String id) {
            new Thread(() -> {
                ExecutorService pool = Executors.newFixedThreadPool(64), pool2 = Executors.newFixedThreadPool(48);
                try {
                    final int[] fr = {1, 254};
                    final String prefix = rangePrefix(range, fr);
                    if (prefix == null) { callback(id, false, "No Wi-Fi network: choose a range."); return; }
                    if (!homeRange(prefix)) { callback(id, false, "Only home network ranges: 10.x, 172.16–31.x or 192.168.x."); return; }
                    long t0 = System.currentTimeMillis();
                    final java.util.Map<String, String> loc = new java.util.concurrent.ConcurrentHashMap<>();
                    final java.util.Map<String, String[]> cam = new java.util.concurrent.ConcurrentHashMap<>();   // 29.05: Camera Stream answers with X-Stream-Location
                    Thread ss = new Thread(() -> ssdp(prefix, fr[0], fr[1], loc, cam));
                    ss.start();
                    List<Future<JSONObject>> jobs = new ArrayList<>();
                    for (int i = fr[0]; i <= fr[1]; i++) { final String ip = prefix + i; jobs.add(pool.submit(() -> look(ip))); }
                    final java.util.Map<String, Future<JSONObject>> doors = new java.util.LinkedHashMap<>();   // 29.62: Camera Stream (8080) and house server (8800), beside the normal sweep
                    for (int i = fr[0]; i <= fr[1]; i++) { final String ip = prefix + i; doors.put(ip, pool2.submit(() -> {
                        JSONObject o = Ports.look(ip);
                        String k = Ikea.door(MainActivity.this, ip);   // 29.72: the IKEA hub (8443)
                        return k.isEmpty() ? o : (o == null ? new JSONObject() : o).put("ikea", k);
                    })); }
                    final java.util.Map<String, JSONObject> byIp = new java.util.concurrent.ConcurrentHashMap<>();
                    for (Future<JSONObject> f : jobs) {
                        try { JSONObject o = f.get(40, TimeUnit.SECONDS); if (o != null) byIp.put(o.getString("ip"), o); } catch (Exception ignored) { }
                    }
                    ss.join(6000);
                    // UPnP names (TV, printer, router, Hue Bridge …); a device that only answers this search is there too
                    List<Future<Object>> up = new ArrayList<>();
                    for (final java.util.Map.Entry<String, String> e : loc.entrySet()) {
                        up.add(pool.submit(() -> {
                            JSONObject o = byIp.get(e.getKey());
                            if (o == null) {
                                o = new JSONObject().put("ip", e.getKey()).put("web", false).put("kind", "other");
                                names(e.getKey(), o);
                                byIp.put(e.getKey(), o);
                            }
                            upnp(e.getValue(), o);
                            return null;
                        }));
                    }
                    for (Future<Object> f : up) { try { f.get(10, TimeUnit.SECONDS); } catch (Exception ignored) { } }
                    for (java.util.Map.Entry<String, String[]> e : cam.entrySet()) {   // old phone with Camera Stream (port 8080, not found by the port 80 sweep)
                        JSONObject o = byIp.get(e.getKey());
                        if (o == null) {
                            o = new JSONObject().put("ip", e.getKey()).put("web", false).put("kind", "other");
                            try { names(e.getKey(), o); } catch (Exception ignored) { }
                            byIp.put(e.getKey(), o);
                        }
                        o.put("stream", e.getValue()[0]);
                        if (!o.has("server") && !e.getValue()[1].isEmpty()) o.put("server", e.getValue()[1]);
                    }
                    for (java.util.Map.Entry<String, Future<JSONObject>> e : doors.entrySet()) {
                        JSONObject d = null;
                        try { d = e.getValue().get(40, TimeUnit.SECONDS); } catch (Exception ignored) { }
                        if (d == null) continue;
                        JSONObject o = byIp.get(e.getKey());
                        if (o == null) {
                            o = new JSONObject().put("ip", e.getKey()).put("web", false).put("kind", "other");
                            try { names(e.getKey(), o); } catch (Exception ignored) { }
                            byIp.put(e.getKey(), o);
                        }
                        for (String k : new String[]{"stream", "cam", "server", "house", "hid", "hkind", "hnet", "hname", "ikea"}) if (d.has(k) && !o.has(k)) o.put(k, d.get(k));
                    }
                    List<JSONObject> list = new ArrayList<>(byIp.values());
                    Collections.sort(list, (a, b) -> lastPart(a.optString("ip")) - lastPart(b.optString("ip")));
                    JSONArray out = new JSONArray();
                    for (JSONObject o : list) out.put(o);
                    JSONObject res = new JSONObject();
                    res.put("subnet", fr[0] == 1 && fr[1] == 254 ? prefix + "0/24" : fr[0] == fr[1] ? prefix + fr[0] : prefix + fr[0] + "–" + fr[1]);
                    res.put("ms", System.currentTimeMillis() - t0);
                    res.put("devices", out);
                    callback(id, true, res.toString());
                } catch (IllegalArgumentException e) {
                    callback(id, false, "Invalid range: " + range);
                } catch (Exception e) {
                    callback(id, false, e.toString());
                } finally {
                    pool.shutdownNow();
                    pool2.shutdownNow();
                }
            }).start();
        }
    }

    private void sendLocation(String id, android.location.Location l) {
        try {
            JSONObject o = new JSONObject();
            o.put("lat", l.getLatitude());
            o.put("lon", l.getLongitude());
            o.put("acc", l.hasAccuracy() ? Math.round(l.getAccuracy()) : -1);
            callback(id, true, o.toString());
        } catch (Exception e) { callback(id, false, e.toString()); }
    }

    private void getLocation(final String id) {
        if (checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION) != android.content.pm.PackageManager.PERMISSION_GRANTED
         && checkSelfPermission(android.Manifest.permission.ACCESS_COARSE_LOCATION) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            callback(id, false, "noperm"); return;
        }
        final android.location.LocationManager lm = getSystemService(android.location.LocationManager.class);
        if (lm == null) { callback(id, false, "off"); return; }
        boolean net = lm.isProviderEnabled(android.location.LocationManager.NETWORK_PROVIDER);
        boolean gps = lm.isProviderEnabled(android.location.LocationManager.GPS_PROVIDER);
        if (!net && !gps) { callback(id, false, "off"); return; }

        // Recente bekende locatie (< 30 min) is goed genoeg voor zonsopkomst/-ondergang
        android.location.Location best = null;
        for (String p : lm.getProviders(true)) {
            try {
                android.location.Location l = lm.getLastKnownLocation(p);
                if (l != null && (best == null || l.getTime() > best.getTime())) best = l;
            } catch (SecurityException ignored) { }
        }
        if (best != null && System.currentTimeMillis() - best.getTime() < 30 * 60 * 1000L) {
            sendLocation(id, best); return;
        }

        // Anders één nieuwe meting afwachten (max. 20 s), daarna terugvallen op de oude
        final android.location.Location fallback = best;
        final boolean[] done = {false};
        final android.location.LocationListener ll = new android.location.LocationListener() {
            @Override public void onLocationChanged(android.location.Location l) {
                if (done[0]) return;
                done[0] = true; lm.removeUpdates(this); sendLocation(id, l);
            }
            @Override public void onStatusChanged(String p, int st, Bundle b) { }
            @Override public void onProviderEnabled(String p) { }
            @Override public void onProviderDisabled(String p) { }
        };
        try {
            lm.requestLocationUpdates(net ? android.location.LocationManager.NETWORK_PROVIDER
                    : android.location.LocationManager.GPS_PROVIDER, 0, 0f, ll, android.os.Looper.getMainLooper());
        } catch (SecurityException e) { callback(id, false, "noperm"); return; }
        web.postDelayed(() -> {
            if (done[0]) return;
            done[0] = true; lm.removeUpdates(ll);
            if (fallback != null) sendLocation(id, fallback); else callback(id, false, "timeout");
        }, 20000);
    }

    /** A scan of a range ("" / "auto" = own Wi-Fi): {"subnet", "devices": [...]}. Static: the house server (HouseApi) uses it without a screen. */
    static String scanJson(String range) throws Exception {
        String prefix; int from = 1, to = 254;
        String r = range == null ? "" : range.trim().toLowerCase();
        if (r.isEmpty() || r.equals("auto")) {
            prefix = localPrefix();
        } else {
            java.util.regex.Matcher m = java.util.regex.Pattern
                    .compile("^(\\d{1,3})\\.(\\d{1,3})\\.(\\d{1,3})(?:\\.(?:x|\\*|0/24|(\\d{1,3})(?:\\s*-\\s*(\\d{1,3}))?))?(?:/24)?$")
                    .matcher(r);
            if (!m.matches()) throw new IllegalArgumentException("Invalid range: " + range);
            for (int g = 1; g <= 3; g++)
                if (Integer.parseInt(m.group(g)) > 255) throw new IllegalArgumentException("Invalid range: " + range);
            prefix = m.group(1) + "." + m.group(2) + "." + m.group(3) + ".";
            if (m.group(4) != null) {
                from = Integer.parseInt(m.group(4));
                to = m.group(5) != null ? Integer.parseInt(m.group(5)) : from;
                if (from < 1 || to > 254 || from > to) throw new IllegalArgumentException("Invalid range: " + range);
            }
        }
        JSONObject res = new JSONObject();
        JSONArray found = new JSONArray();
        String label = prefix == null ? "" :
                (from == 1 && to == 254) ? prefix + "0/24" :
                from == to ? prefix + from : prefix + from + "–" + to;
        res.put("subnet", label);
        if (prefix != null) {
            // Ronde 1: alle adressen tegelijk (64 threads). Adressen die niet op tijd
            // antwoorden (Tasmota in wifi-slaapstand reageert soms traag) krijgen een
            // tweede, rustigere ronde met meer geduld.
            List<String> slow = new ArrayList<>();
            for (int pass = 1; pass <= 2; pass++) {
                List<String> ips = new ArrayList<>();
                if (pass == 1) for (int i = from; i <= to; i++) ips.add(prefix + i);
                else ips.addAll(slow);
                if (ips.isEmpty()) break;
                final int connectMs = pass == 1 ? 1500 : 3000, readMs = pass == 1 ? 3000 : 5000;
                ExecutorService pool = Executors.newFixedThreadPool(pass == 1 ? 64 : 24);
                List<Future<Object>> jobs = new ArrayList<>();
                for (final String ip : ips) jobs.add(pool.submit(() -> probe(ip, connectMs, readMs)));
                slow = new ArrayList<>();
                for (int k = 0; k < jobs.size(); k++) {
                    try {
                        Object o = jobs.get(k).get();
                        if (o instanceof JSONObject) found.put(o);
                        else if (o == SLOW) slow.add(ips.get(k));
                    } catch (Exception ignored) { }
                }
                pool.shutdown();
                pool.awaitTermination(5, TimeUnit.SECONDS);
            }
        }
        res.put("devices", found);
        return res.toString();
    }

    private static final Object SLOW = new Object();

    /** Vraagt "Status" op: JSONObject = Tasmota, SLOW = geen antwoord op tijd (nog eens proberen), null = niets/geen Tasmota */
    private static Object probe(String ip, int connectMs, int readMs) {
        try {
            String[] r = scanGet("http://" + ip + "/cm?cmnd=Status", connectMs, readMs);
            int code = Integer.parseInt(r[0]);
            JSONObject o = new JSONObject();
            o.put("ip", ip);
            o.put("kind", "tasmota");          // ook een Shelly die later Tasmota kreeg weer als Tasmota zien
            if (code == 401) {                 // Tasmota met webwachtwoord
                if (!r[1].contains("password")) return null;
                o.put("protected", true);
                return o;
            }
            JSONObject st = null;
            try { st = new JSONObject(r[1]).optJSONObject("Status"); } catch (Exception ignored) {}
            if (st == null) return shellyProbe(ip, connectMs, readMs);   // geen Tasmota: misschien een Shelly
            o.put("name", st.optString("DeviceName", ""));
            o.put("topic", st.optString("Topic", ""));
            JSONArray fn = st.optJSONArray("FriendlyName");
            // relais 1; namen van relais 2, 3 … haalt de app op als het meer relais herkent
            o.put("friendly", fn != null && fn.length() > 0 ? fn.optString(0) : "");
            o.put("power", st.opt("Power") == null ? "" : String.valueOf(st.opt("Power")));
            return o;
        } catch (java.net.SocketTimeoutException e) {
            // verbonden maar traag antwoord: zeker opnieuw; geen verbinding op tijd: alleen bij bekende apparaten
            String m = String.valueOf(e.getMessage()).toLowerCase();
            return m.contains("connect") ? (scanHints.contains(ip) ? SLOW : null) : SLOW;
        } catch (Exception e) {
            return null;
        }
    }

    /** Shelly herkennen via /shelly (Gen1: "type", Gen2/3/4: "gen") */
    private static Object shellyProbe(String ip, int connectMs, int readMs) {
        try {
            String[] r = scanGet("http://" + ip + "/shelly", connectMs, readMs);
            if (!"200".equals(r[0])) return null;
            JSONObject j = new JSONObject(r[1]);
            if (!j.has("mac") || !(j.has("type") || j.has("gen"))) return null;
            int gen = j.optInt("gen", 1);
            JSONObject o = new JSONObject();
            o.put("ip", ip);
            o.put("kind", "shelly");
            o.put("gen", gen);
            String model = gen >= 2 ? j.optString("app", j.optString("model", "Shelly")) : j.optString("type", "Shelly");
            o.put("model", model);
            o.put("name", gen >= 2 ? j.optString("id", model) : model);
            String nm = j.optString("name", "");
            o.put("friendly", "null".equals(nm) ? "" : nm);
            String mac = j.optString("mac", "").replaceAll("[^0-9A-Fa-f]", "").toUpperCase(java.util.Locale.ROOT);
            if (mac.length() == 12) o.put("mac", mac.replaceAll("(..)(?!$)", "$1:"));
            o.put("protected", j.optBoolean("auth", false) || j.optBoolean("auth_en", false));
            o.put("comp", shellyComp(ip, gen, model, connectMs, readMs));
            return o;
        } catch (Exception e) {
            return null;
        }
    }

    /**
     * Welk onderdeel een Shelly schakelt: "switch" (relais), "cct" (wit, warm-koel), "rgbcct" (kleur + wit),
     * "rgb"/"rgbw" (kleur), "light" (dimmer) of "g1light" (Gen1 Duo/Vintage lamp). Onbekend: "switch".
     */
    private static String shellyComp(String ip, int gen, String model, int connectMs, int readMs) {
        if (gen < 2) {
            String t = model.toUpperCase(java.util.Locale.ROOT);
            return t.startsWith("SHBDUO") || t.startsWith("SHVIN") ? "g1light" : "switch";
        }
        try {
            String[] r = scanGet("http://" + ip + "/rpc/Shelly.GetStatus", connectMs, Math.max(readMs, 1500));
            if (!"200".equals(r[0])) return "switch";
            JSONObject s = new JSONObject(r[1]);
            for (String c : new String[]{"switch", "rgbcct", "cct", "rgbw", "rgb", "light"})
                if (s.has(c + ":0")) return c;
        } catch (Exception ignored) { }
        return "switch";
    }

    // ---- Network scan (☰): every device in a range (9 Dec 2026) ----

    /** "a.b.c." for a range ("" / "auto" = the phone's own Wi-Fi network); fr = {from, to}. null = no Wi-Fi. */
    private static String rangePrefix(String range, int[] fr) throws Exception {
        String r = range == null ? "" : range.trim().toLowerCase(java.util.Locale.ROOT);
        if (r.isEmpty() || r.equals("auto")) return localPrefix();
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("^(\\d{1,3})\\.(\\d{1,3})\\.(\\d{1,3})(?:\\.(?:x|\\*|0/24|(\\d{1,3})(?:\\s*-\\s*(\\d{1,3}))?))?(?:/24)?$").matcher(r);
        if (!m.matches()) throw new IllegalArgumentException(range);
        for (int g = 1; g <= 3; g++) if (Integer.parseInt(m.group(g)) > 255) throw new IllegalArgumentException(range);
        if (m.group(4) != null) {
            fr[0] = Integer.parseInt(m.group(4));
            fr[1] = m.group(5) != null ? Integer.parseInt(m.group(5)) : fr[0];
            if (fr[0] < 1 || fr[1] > 254 || fr[0] > fr[1]) throw new IllegalArgumentException(range);
        }
        return m.group(1) + "." + m.group(2) + "." + m.group(3) + ".";
    }

    /** Only home networks: 10.x, 172.16–31.x, 192.168.x */
    private static boolean homeRange(String prefix) {
        String[] a = prefix.split("\\.");
        int x = Integer.parseInt(a[0]), y = Integer.parseInt(a[1]);
        return x == 10 || (x == 172 && y >= 16 && y <= 31) || (x == 192 && y == 168);
    }

    private static int lastPart(String ip) {
        try { return Integer.parseInt(ip.substring(ip.lastIndexOf('.') + 1)); } catch (Exception e) { return 0; }
    }

    /** Does anything answer at this address? Port 80 (a web page), else a ping. Then what it is and its names. */
    private static JSONObject look(String ip) {
        boolean web = false, alive = false;
        java.net.Socket s = new java.net.Socket();
        try {
            s.connect(new java.net.InetSocketAddress(ip, 80), 1200);
            web = alive = true;
        } catch (Exception e) {
            String m = String.valueOf(e.getMessage());
            alive = m.contains("ECONNREFUSED") || m.toLowerCase(java.util.Locale.ROOT).contains("refused");   // there, but no web page
        } finally { try { s.close(); } catch (Exception ignored) { } }
        if (!alive) try { alive = InetAddress.getByName(ip).isReachable(1000); } catch (Exception ignored) { }
        if (!alive) return null;
        try {
            JSONObject o = new JSONObject().put("ip", ip).put("web", web).put("kind", "other");
            if (web) what(ip, o);
            names(ip, o);
            return o;
        } catch (Exception e) { return null; }
    }

    /** What is it: Tasmota, Shelly, Philips Hue Bridge, or another web page (its title) */
    private static void what(String ip, JSONObject o) throws Exception {
        String b = "http://" + ip;
        String[] r = peek(b + "/cm?cmnd=Status");
        if (r != null && "401".equals(r[0]) && r[1].contains("password")) { o.put("kind", "tasmota").put("protected", true); return; }
        JSONObject st = null;
        if (r != null && "200".equals(r[0])) try { st = new JSONObject(r[1]).optJSONObject("Status"); } catch (Exception ignored) { }
        if (st != null) {
            JSONArray fn = st.optJSONArray("FriendlyName");
            String f = fn != null && fn.length() > 0 ? fn.optString(0) : "";
            o.put("kind", "tasmota").put("name", f.isEmpty() ? st.optString("DeviceName", "") : f);
            if (!st.optString("DeviceName", "").isEmpty() && !f.equals(st.optString("DeviceName"))) o.put("model", st.optString("DeviceName"));
            return;
        }
        r = peek(b + "/shelly");
        if (r != null && "200".equals(r[0])) try {
            JSONObject j = new JSONObject(r[1]);
            if (j.has("mac") && (j.has("type") || j.has("gen"))) {
                int gen = j.optInt("gen", 1);
                String model = gen >= 2 ? j.optString("app", j.optString("model", "Shelly")) : j.optString("type", "Shelly");
                String nm = j.optString("name", "");
                o.put("kind", "shelly").put("name", nm.isEmpty() || "null".equals(nm) ? model : nm).put("model", model + " · Gen" + gen);
                String mac = j.optString("mac", "").replaceAll("[^0-9A-Fa-f]", "").toUpperCase(java.util.Locale.ROOT);
                if (mac.length() == 12) o.put("mac", mac.replaceAll("(..)(?!$)", "$1:"));
                if (j.optBoolean("auth", false) || j.optBoolean("auth_en", false)) o.put("protected", true);
                return;
            }
        } catch (Exception ignored) { }
        r = peek(b + "/api/config");   // Philips Hue Bridge (a Tasmota with Hue emulation was caught above)
        if (r != null && "200".equals(r[0])) try {
            JSONObject j = new JSONObject(r[1]);
            if (j.has("bridgeid")) {
                o.put("kind", "hue").put("name", j.optString("name", "Hue Bridge")).put("model", j.optString("modelid", ""));
                String mac = j.optString("mac", "").toUpperCase(java.util.Locale.ROOT);
                if (!mac.isEmpty()) o.put("mac", mac);
                return;
            }
        } catch (Exception ignored) { }
        r = peek(b + "/");
        o.put("kind", "web");
        if (r == null) return;
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("(?is)<title[^>]*>(.*?)</title>").matcher(r[1]);
        if (m.find()) { String t = unent(m.group(1).replaceAll("\\s+", " ").trim()); if (!t.isEmpty()) o.put("title", t.length() > 80 ? t.substring(0, 80) : t); }
        if (r[2] != null && !r[2].isEmpty()) o.put("server", r[2].length() > 60 ? r[2].substring(0, 60) : r[2]);
        if (r[3] != null && r[3].startsWith("https:")) o.put("https", true);
    }

    /** One plain GET for the network scan: never a password, short timeouts, at most about 64 KB. {code, body, Server, Location} or null */
    private static String[] peek(String url) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(url).openConnection();
            c.setConnectTimeout(1500);
            c.setReadTimeout(2500);
            c.setInstanceFollowRedirects(true);
            c.setRequestProperty("User-Agent", "TasmotaScanControl/" + BuildConfig.VERSION_NAME + " (Android)");
            int code = c.getResponseCode();
            InputStream in = code < 400 ? c.getInputStream() : c.getErrorStream();
            String body = "";
            if (in != null) {
                ByteArrayOutputStream o = new ByteArrayOutputStream();
                byte[] buf = new byte[4096];
                int n;
                while (o.size() < 65536 && (n = in.read(buf)) > 0) o.write(buf, 0, n);
                in.close();
                body = o.toString("UTF-8");
            }
            return new String[]{String.valueOf(code), body, c.getHeaderField("Server"), c.getHeaderField("Location")};
        } catch (Exception e) {
            return null;
        } finally { if (c != null) c.disconnect(); }
    }

    private static String unent(String t) {
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("&#(x?)([0-9a-fA-F]{1,6});").matcher(t);
        StringBuffer sb = new StringBuffer();
        while (m.find()) {
            String ch;
            try { ch = new String(Character.toChars(Integer.parseInt(m.group(2), m.group(1).isEmpty() ? 10 : 16))); } catch (Exception e) { ch = ""; }
            m.appendReplacement(sb, java.util.regex.Matcher.quoteReplacement(ch));
        }
        m.appendTail(sb);
        return sb.toString().replace("&quot;", "\"").replace("&#39;", "'").replace("&apos;", "'").replace("&lt;", "<").replace("&gt;", ">")
                .replace("&nbsp;", " ").replace("&amp;", "&");
    }

    private static final ExecutorService NAMES = Executors.newCachedThreadPool();

    /** Names: from the router (reverse DNS) and from the device itself over mDNS */
    private static void names(final String ip, JSONObject o) {
        Future<String> f = NAMES.submit(() -> InetAddress.getByName(ip).getCanonicalHostName());
        try { String h = f.get(3, TimeUnit.SECONDS); if (h != null && !h.equals(ip)) o.put("dns", h); } catch (Exception e) { f.cancel(true); }
        try { String m = mdnsName(ip); if (m != null && !m.isEmpty()) o.put("mdns", m); } catch (Exception ignored) { }
    }

    /** The device's own name over mDNS (e.g. "raspberrypi.local"): a reverse question sent straight to the device, port 5353 */
    private static String mdnsName(String ip) {
        try (java.net.DatagramSocket s = new java.net.DatagramSocket()) {
            s.setSoTimeout(800);
            String[] p = ip.split("\\.");
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            int qid = (int) (Math.random() * 65535);
            b.write(qid >> 8); b.write(qid & 255);
            b.write(0); b.write(0);                                  // a standard question
            b.write(0); b.write(1); for (int i = 0; i < 6; i++) b.write(0);   // 1 question
            for (String l : new String[]{p[3], p[2], p[1], p[0], "in-addr", "arpa"}) { b.write(l.length()); b.write(l.getBytes(StandardCharsets.US_ASCII)); }
            b.write(0);
            b.write(0); b.write(12);                                 // PTR
            b.write(0x80); b.write(1);                               // class IN, answer straight back to me
            byte[] q = b.toByteArray();
            s.send(new java.net.DatagramPacket(q, q.length, InetAddress.getByName(ip), 5353));
            byte[] buf = new byte[1500];
            java.net.DatagramPacket r = new java.net.DatagramPacket(buf, buf.length);
            s.receive(r);
            if (!ip.equals(r.getAddress().getHostAddress())) return null;
            return ptrAnswer(buf, r.getLength());
        } catch (Exception e) { return null; }
    }

    /** The first PTR answer in a DNS reply */
    private static String ptrAnswer(byte[] b, int len) {
        if (len < 12) return null;
        int qd = ((b[4] & 255) << 8) | (b[5] & 255), an = ((b[6] & 255) << 8) | (b[7] & 255);
        int[] pos = {12};
        for (int i = 0; i < qd; i++) { if (dnsName(b, len, pos) == null) return null; pos[0] += 4; }
        for (int i = 0; i < an && pos[0] < len; i++) {
            if (dnsName(b, len, pos) == null || pos[0] + 10 > len) return null;
            int type = ((b[pos[0]] & 255) << 8) | (b[pos[0] + 1] & 255), rdl = ((b[pos[0] + 8] & 255) << 8) | (b[pos[0] + 9] & 255);
            pos[0] += 10;
            if (type == 12) { String n = dnsName(b, len, new int[]{pos[0]}); return n == null || n.isEmpty() ? null : n.length() > 80 ? n.substring(0, 80) : n; }
            pos[0] += rdl;
        }
        return null;
    }

    /** A DNS name at pos[0] (with compression); pos[0] moves past it */
    private static String dnsName(byte[] b, int len, int[] pos) {
        StringBuilder sb = new StringBuilder();
        int p = pos[0], jumps = 0;
        boolean jumped = false;
        while (true) {
            if (p >= len) return null;
            int l = b[p] & 255;
            if (l == 0) { p++; break; }
            if ((l & 0xC0) == 0xC0) {
                if (p + 1 >= len || ++jumps > 10) return null;
                if (!jumped) pos[0] = p + 2;
                jumped = true;
                p = ((l & 0x3F) << 8) | (b[p + 1] & 255);
                continue;
            }
            if (l > 63 || p + 1 + l > len) return null;
            if (sb.length() > 0) sb.append('.');
            sb.append(new String(b, p + 1, l, StandardCharsets.UTF_8));
            p += 1 + l;
        }
        if (!jumped) pos[0] = p;
        return sb.toString();
    }

    /** UPnP devices (TV, printer, router, Hue Bridge …) answer an SSDP search with the address of their description */
    private static void ssdp(String prefix, int from, int to, java.util.Map<String, String> loc, java.util.Map<String, String[]> cam) {
        try (java.net.DatagramSocket s = new java.net.DatagramSocket()) {
            s.setSoTimeout(400);
            byte[] q = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\nST: ssdp:all\r\n\r\n")
                    .getBytes(StandardCharsets.US_ASCII);
            InetAddress g = InetAddress.getByName("239.255.255.250");
            s.send(new java.net.DatagramPacket(q, q.length, g, 1900));
            Thread.sleep(200);
            s.send(new java.net.DatagramPacket(q, q.length, g, 1900));
            long end = System.currentTimeMillis() + 3500;
            byte[] buf = new byte[2048];
            java.util.regex.Pattern lp = java.util.regex.Pattern.compile("(?im)^location:\\s*(http://\\S+)");
            java.util.regex.Pattern xp = java.util.regex.Pattern.compile("(?im)^x-stream-location:\\s*(http://\\S+)");
            java.util.regex.Pattern sp = java.util.regex.Pattern.compile("(?im)^server:\\s*([^\\r\\n]{1,80})");
            while (System.currentTimeMillis() < end) {
                java.net.DatagramPacket p = new java.net.DatagramPacket(buf, buf.length);
                try { s.receive(p); } catch (java.net.SocketTimeoutException e) { continue; }
                String ip = p.getAddress().getHostAddress();
                if (!ip.startsWith(prefix)) continue;
                int last = lastPart(ip);
                if (last < from || last > to) continue;
                String txt = new String(p.getData(), 0, p.getLength(), StandardCharsets.UTF_8);
                java.util.regex.Matcher xm = xp.matcher(txt);
                if (xm.find()) {
                    try { if (ip.equals(new URL(xm.group(1)).getHost())) { java.util.regex.Matcher sm = sp.matcher(txt); cam.put(ip, new String[]{xm.group(1), sm.find() ? sm.group(1).trim() : ""}); } } catch (Exception ignored) { }
                }
                java.util.regex.Matcher m = lp.matcher(txt);
                if (m.find()) {
                    try { if (ip.equals(new URL(m.group(1)).getHost()) && !loc.containsKey(ip)) loc.put(ip, m.group(1)); } catch (Exception ignored) { }   // only its own address
                }
            }
        } catch (Exception ignored) { }
    }

    /** UPnP router (Internet Gateway Device): find it, then list its port mappings */
    private static JSONObject router() throws Exception {
        JSONObject res = new JSONObject().put("upnp", false);
        String loc = null;
        try (java.net.DatagramSocket s = new java.net.DatagramSocket()) {
            s.setSoTimeout(500);
            InetAddress g = InetAddress.getByName("239.255.255.250");
            for (String st : new String[]{"urn:schemas-upnp-org:device:InternetGatewayDevice:1", "urn:schemas-upnp-org:device:InternetGatewayDevice:2",
                    "urn:schemas-upnp-org:service:WANIPConnection:1", "urn:schemas-upnp-org:service:WANPPPConnection:1"}) {
                byte[] q = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\nST: " + st + "\r\n\r\n").getBytes(StandardCharsets.US_ASCII);
                s.send(new java.net.DatagramPacket(q, q.length, g, 1900));
            }
            long end = System.currentTimeMillis() + 3000;
            byte[] buf = new byte[2048];
            java.util.regex.Pattern lp = java.util.regex.Pattern.compile("(?im)^location:\\s*(http://\\S+)");
            while (loc == null && System.currentTimeMillis() < end) {
                java.net.DatagramPacket p = new java.net.DatagramPacket(buf, buf.length);
                try { s.receive(p); } catch (java.net.SocketTimeoutException e) { continue; }
                String ip = p.getAddress().getHostAddress();
                if (!homeRange(ip.substring(0, ip.lastIndexOf('.') + 1))) continue;
                java.util.regex.Matcher m = lp.matcher(new String(p.getData(), 0, p.getLength(), StandardCharsets.UTF_8));
                if (m.find()) { try { if (ip.equals(new URL(m.group(1)).getHost())) loc = m.group(1); } catch (Exception ignored) { } }
            }
        }
        if (loc == null) return res;
        URL base = new URL(loc);
        res.put("upnp", true).put("router", base.getHost());
        String[] d = peek(loc);
        if (d == null || !"200".equals(d[0])) return res.put("err", "no description");
        String x = d[1];
        String fn = xmlTag(x, "friendlyName"), md = xmlTag(x, "modelName"), mk = xmlTag(x, "manufacturer");
        if (fn != null) res.put("name", fn);
        res.put("model", ((mk != null ? mk + " " : "") + (md != null ? md : "")).trim());
        // the WANIPConnection or WANPPPConnection service and its control address
        String type = null, ctl = null;
        java.util.regex.Matcher sm = java.util.regex.Pattern.compile("(?is)<service>(.*?)</service>").matcher(x);
        while (sm.find()) {
            String b = sm.group(1), t = xmlTag(b, "serviceType");
            if (t != null && (t.contains("WANIPConnection") || t.contains("WANPPPConnection"))) {
                type = t; ctl = xmlTag(b, "controlURL");
                if (t.contains("WANIPConnection")) break;
            }
        }
        if (ctl == null) return res.put("err", "no WAN service");
        URL cu = new URL(base, ctl);
        if (!cu.getHost().equals(base.getHost())) return res.put("err", "other host");
        String ext = soapTag(soap(cu, type, "GetExternalIPAddress", ""), "NewExternalIPAddress");
        if (ext != null) res.put("ext", ext);
        JSONArray maps = new JSONArray();
        for (int i = 0; i < 100; i++) {
            String r = soap(cu, type, "GetGenericPortMappingEntry", "<NewPortMappingIndex>" + i + "</NewPortMappingIndex>");
            String ep = soapTag(r, "NewExternalPort");
            if (r == null || ep == null) break;
            maps.put(new JSONObject().put("ext", ep).put("proto", soapTag(r, "NewProtocol"))
                    .put("ip", soapTag(r, "NewInternalClient")).put("port", soapTag(r, "NewInternalPort"))
                    .put("desc", soapTag(r, "NewPortMappingDescription")).put("on", !"0".equals(soapTag(r, "NewEnabled"))));
        }
        return res.put("maps", maps).put("service", type);
    }

    private static String soapTag(String x, String tag) {
        if (x == null) return null;
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("<(?:\\w+:)?" + tag + "[^>]*>\\s*([^<]{0,200}?)\\s*</", java.util.regex.Pattern.CASE_INSENSITIVE).matcher(x);
        return m.find() ? unent(m.group(1)) : null;
    }

    /** One UPnP SOAP call; null on an error answer (for example "no more entries") */
    private static String soap(URL u, String type, String action, String args) {
        HttpURLConnection c = null;
        try {
            byte[] body = ("<?xml version=\"1.0\"?><s:Envelope xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\" s:encodingStyle=\"http://schemas.xmlsoap.org/soap/encoding/\">"
                    + "<s:Body><u:" + action + " xmlns:u=\"" + type + "\">" + args + "</u:" + action + "></s:Body></s:Envelope>").getBytes(StandardCharsets.UTF_8);
            c = (HttpURLConnection) u.openConnection();
            c.setConnectTimeout(2000); c.setReadTimeout(3000);
            c.setRequestMethod("POST"); c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "text/xml; charset=\"utf-8\"");
            c.setRequestProperty("SOAPAction", "\"" + type + "#" + action + "\"");
            c.getOutputStream().write(body);
            if (c.getResponseCode() != 200) return null;
            InputStream in = c.getInputStream();
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] buf = new byte[4096]; int n;
            while (o.size() < 65536 && (n = in.read(buf)) > 0) o.write(buf, 0, n);
            in.close();
            return o.toString("UTF-8");
        } catch (Exception e) { return null; }
        finally { if (c != null) c.disconnect(); }
    }

    /** friendlyName, manufacturer and model from a UPnP description (only from the device's own address) */
    private static void upnp(String url, JSONObject o) {
        try {
            if (!o.getString("ip").equals(new URL(url).getHost())) return;
            String[] r = peek(url);
            if (r == null || !"200".equals(r[0])) return;
            String fn = xmlTag(r[1], "friendlyName"), mk = xmlTag(r[1], "manufacturer"), md = xmlTag(r[1], "modelName");
            if (fn != null) o.put("upnp", fn);
            if (mk != null) o.put("maker", mk);
            if (md != null) o.put("umodel", md);
        } catch (Exception ignored) { }
    }

    private static String xmlTag(String x, String tag) {
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("<" + tag + ">\\s*([^<]{1,100}?)\\s*</" + tag + ">", java.util.regex.Pattern.CASE_INSENSITIVE).matcher(x);
        return m.find() ? unent(m.group(1)) : null;
    }

    /** IP's van opgeslagen apparaten: die krijgen bij scannen een tweede kans */
    private static volatile java.util.Set<String> scanHints = new java.util.HashSet<>();
    static void setScanHints(String csv) {
        java.util.Set<String> h = new java.util.HashSet<>();
        if (csv != null) for (String ip : csv.split(",")) if (!ip.trim().isEmpty()) h.add(ip.trim());
        scanHints = h;
    }

    /** Eerste drie delen van het wifi-IP van de telefoon, bv. "10.10.100." */
    private static String localPrefix() throws Exception {
        String fallback = null;
        for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
            if (!ni.isUp() || ni.isLoopback()) continue;
            for (InetAddress a : Collections.list(ni.getInetAddresses())) {
                if (!(a instanceof Inet4Address) || !a.isSiteLocalAddress()) continue;
                String ip = a.getHostAddress();
                String p = ip.substring(0, ip.lastIndexOf('.') + 1);
                if (ni.getName().startsWith("wlan")) return p;
                if (fallback == null) fallback = p;
            }
        }
        return fallback;
    }

    /** Geeft {statuscode, body} terug; vraagt een schakelaar om in te loggen (Shelly met wachtwoord), dan met het wachtwoord */
    static String[] httpGet(String url, int connectMs, int readMs) throws Exception {
        return Auth.request(url, null, connectMs, readMs, Auth.pwFor(null, Auth.hostOf(url)));
    }

    /** Scan probe: also on a strange Wi-Fi (to find switches), but a password only goes along on the home Wi-Fi */
    private static String[] scanGet(String url, int connectMs, int readMs) throws Exception {
        String h = Auth.hostOf(url);
        return Auth.requestRaw(url, null, connectMs, readMs, Home.allow(h) ? Auth.pwFor(null, h) : null);
    }

    static String[] httpPost(String url, String body, int connectMs, int readMs) throws Exception {
        return Auth.request(url, body, connectMs, readMs, Auth.pwFor(null, Auth.hostOf(url)));
    }

    private static String readAll(InputStream in) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buf = new byte[4096];
        int n;
        while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
        in.close();
        return out.toString("UTF-8");
    }

    @Override
    public void onBackPressed() {
        // eerst de pagina een open popup of menu laten sluiten
        web.evaluateJavascript("(window.__back && window.__back()) ? 'y' : 'n'", v -> {
            if (v != null && v.contains("y")) return;
            if (web.canGoBack()) web.goBack();
            else finish();
        });
    }
}
