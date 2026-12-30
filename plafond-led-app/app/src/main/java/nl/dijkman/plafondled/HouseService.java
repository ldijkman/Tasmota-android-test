package nl.dijkman.plafondled;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

import java.util.List;

/**
 * Keeps the house server running while the app is in the background (Android stops apps that are not visible).
 * Shows a small notification "House server on · http://…:8800"; tapping it opens the app.
 */
public class HouseService extends Service {
    private static final String CH = "house";
    private PowerManager.WakeLock wake;
    private WifiManager.WifiLock wifi;

    static void start(Context c) {
        Intent i = new Intent(c, HouseService.class);
        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
    }
    /** 29.67: after a restart of the phone or an update of the app: on again when it was on */
    static void again(Context c) {
        try { if (HouseServer.wanted(c) && HouseServer.hasPin(c) && !HouseServer.running()) start(c); } catch (Exception ignored) { }
    }
    static void stop(Context c) { c.stopService(new Intent(c, HouseService.class)); }

    @Override public IBinder onBind(Intent i) { return null; }

    private final android.os.Handler main = new android.os.Handler(android.os.Looper.getMainLooper());
    private String shown = "";
    /** After a restart the Wi-Fi comes later than the server: put the address in the notification when it is there */
    private final Runnable look = new Runnable() { @Override public void run() {
        List<String> u = HouseServer.urls(); String t = u.isEmpty() ? "" : u.get(0);
        if (HouseServer.running() && !t.equals(shown)) try { ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).notify(7, note(true)); } catch (Exception ignored) { }
        main.postDelayed(this, t.isEmpty() ? 5000 : 60000);
    } };

    @SuppressWarnings("deprecation")
    private Notification note(boolean ok) {
        List<String> u = HouseServer.urls();
        shown = u.isEmpty() ? "" : u.get(0);
        String text = ok ? (u.isEmpty() ? "Waiting for Wi-Fi" : u.get(0)) : "Could not start (port 8800 in use?)";
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this);
        if (Build.VERSION.SDK_INT >= 31) b.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE);   // Android 12+ waits 10 seconds otherwise
        return b.setSmallIcon(R.drawable.ic_launcher)
                .setContentTitle("House server on")
                .setContentText(text)
                .setContentIntent(pi)
                .setOngoing(true)
                .build();
    }

    @SuppressWarnings("deprecation")
    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        Home.init(this);
        HouseApi.install(this);   // 29.67: the switches answer other phones, also when this app was not opened yet
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (Build.VERSION.SDK_INT >= 26 && nm != null && nm.getNotificationChannel(CH) == null)
            nm.createNotificationChannel(new NotificationChannel(CH, "House server", NotificationManager.IMPORTANCE_LOW));
        boolean ok = HouseServer.start(this);
        Notification n = note(ok);
        if (Build.VERSION.SDK_INT >= 34) startForeground(7, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        else startForeground(7, n);
        try {
            if (wake == null) {
                PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
                wake = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "scancontrol:house");
                wake.acquire();
            }
            if (wifi == null) {
                WifiManager wm = (WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE);
                wifi = wm.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "scancontrol:house");
                wifi.acquire();
            }
        } catch (Exception ignored) { }
        if (ok) Hist.start(this);   // 28.65: the house log, once a minute
        if (ok) WizSched.start(this);   // 28.88: WiZ schedules + auto-off
        if (ok) Rules.start(this);      // 29.57: rules (When / Then)
        main.removeCallbacks(look); if (ok) main.postDelayed(look, 5000);
        if (!ok) stopSelf();
        return START_STICKY;
    }

    @Override public void onDestroy() {
        main.removeCallbacks(look);
        Hist.stop();
        WizSched.stop();
        Rules.stop();
        HouseServer.stop();
        try { if (wake != null && wake.isHeld()) wake.release(); } catch (Exception ignored) { }
        try { if (wifi != null && wifi.isHeld()) wifi.release(); } catch (Exception ignored) { }
        super.onDestroy();
    }
}
