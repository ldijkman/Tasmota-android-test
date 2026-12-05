package nl.dijkman.plafondled;

import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothGatt;
import android.bluetooth.BluetoothGattCallback;
import android.bluetooth.BluetoothGattCharacteristic;
import android.bluetooth.BluetoothGattService;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothProfile;
import android.bluetooth.le.BluetoothLeScanner;
import android.bluetooth.le.ScanCallback;
import android.bluetooth.le.ScanResult;
import android.bluetooth.le.ScanSettings;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Bluetooth voor een nieuwe Shelly (Gen2/Gen3/Gen4): zoeken, en de thuis-wifi doorgeven via RPC over BLE.
 * Protocol (Shelly / Mongoose OS "rpc-gatts"): schrijf de lengte (4 bytes big-endian) naar tx_ctl,
 * dan de JSON-aanvraag naar data (in stukjes van MTU-3); lees de lengte van het antwoord uit rx_ctl
 * (0 = nog niet klaar) en lees data tot alles binnen is.
 * Zonder koppelen kan dit alleen in de instel-periode van de Shelly (nieuw of na een reset).
 */
@SuppressWarnings({"deprecation", "MissingPermission"})
final class Ble {
    static final UUID SVC = UUID.fromString("5f6d4f53-5f52-5043-5f53-56435f49445f");
    static final UUID DATA = UUID.fromString("5f6d4f53-5f52-5043-5f64-6174615f5f5f");
    static final UUID TX = UUID.fromString("5f6d4f53-5f52-5043-5f74-785f63746c5f");
    static final UUID RX = UUID.fromString("5f6d4f53-5f52-5043-5f72-785f63746c5f");

    interface Done { void done(boolean ok, String body); }

    private static BluetoothAdapter adapter(Context c) {
        BluetoothManager bm = (BluetoothManager) c.getSystemService(Context.BLUETOOTH_SERVICE);
        return bm == null ? null : bm.getAdapter();
    }

    /** Zoekt ms milliseconden naar Bluetooth-apparaten waarvan de naam met "Shelly" begint. */
    static void scan(Context c, int ms, Done d) {
        BluetoothAdapter a = adapter(c);
        if (a == null) { d.done(false, "nosupport"); return; }
        if (!a.isEnabled()) { d.done(false, "btoff"); return; }
        final BluetoothLeScanner sc = a.getBluetoothLeScanner();
        if (sc == null) { d.done(false, "btoff"); return; }
        final Map<String, JSONObject> found = new LinkedHashMap<>();
        final ScanCallback cb = new ScanCallback() {
            @Override public void onScanResult(int type, ScanResult r) {
                try {
                    String n = r.getScanRecord() != null ? r.getScanRecord().getDeviceName() : null;
                    if (n == null) n = r.getDevice().getName();
                    if (n == null || !n.toLowerCase().startsWith("shelly")) return;
                    String addr = r.getDevice().getAddress();
                    JSONObject o = found.get(addr);
                    if (o == null) { o = new JSONObject(); o.put("name", n); o.put("addr", addr); found.put(addr, o); }
                    o.put("rssi", r.getRssi());
                } catch (Exception ignored) { }
            }
            @Override public void onScanFailed(int err) { }
        };
        try {
            sc.startScan(null, new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build(), cb);
        } catch (SecurityException e) { d.done(false, "noperm"); return; }
        catch (Exception e) { d.done(false, String.valueOf(e)); return; }
        new Handler(Looper.getMainLooper()).postDelayed(() -> {
            try { sc.stopScan(cb); } catch (Exception ignored) { }
            try {
                List<JSONObject> l = new ArrayList<>(found.values());
                l.sort((x, y) -> y.optInt("rssi") - x.optInt("rssi"));
                JSONArray arr = new JSONArray();
                for (JSONObject o : l) arr.put(o);
                d.done(true, new JSONObject().put("devs", arr).toString());
            } catch (Exception e) { d.done(false, String.valueOf(e)); }
        }, ms);
    }

    /** Verbindt met de Shelly op adres addr, geeft de wifi door en meldt {"mac","gen","app"} terug. Draait in een eigen thread. */
    static void setupShelly(Context c, String addr, String ssid, String pass, Done d) {
        new Thread(() -> {
            Session s = new Session();
            try {
                BluetoothAdapter a = adapter(c);
                if (a == null) { d.done(false, "nosupport"); return; }
                if (!a.isEnabled()) { d.done(false, "btoff"); return; }
                s.open(c, a.getRemoteDevice(addr));
                JSONObject info = new JSONObject();
                try {
                    JSONObject r = s.call("Shelly.GetDeviceInfo", null);
                    JSONObject res = r.optJSONObject("result");
                    if (res != null) { info.put("mac", res.optString("mac")); info.put("gen", res.optInt("gen")); info.put("app", res.optString("app")); info.put("id", res.optString("id")); }
                } catch (Exception ignored) { }   // niet nodig om verder te gaan
                JSONObject sta = new JSONObject().put("ssid", ssid).put("pass", pass).put("enable", true);
                JSONObject r = s.call("WiFi.SetConfig", new JSONObject().put("config", new JSONObject().put("sta", sta)));
                if (r.has("error")) {
                    JSONObject e = r.optJSONObject("error");
                    d.done(false, "rpc:" + (e != null ? e.optString("message") : "error"));
                    return;
                }
                d.done(true, info.toString());
            } catch (SecurityException e) {
                d.done(false, "noperm");
            } catch (Exception e) {
                String m = e.getMessage();
                d.done(false, m != null && m.startsWith("ble:") ? m.substring(4) : String.valueOf(e));
            } finally {
                s.close();
            }
        }).start();
    }

    /** Eén verbinding; alle stappen wachten op hun antwoord (geen twee GATT-acties tegelijk). */
    private static final class Session extends BluetoothGattCallback {
        private BluetoothGatt gatt;
        private BluetoothGattCharacteristic data, tx, rx;
        private int mtu = 23, nextId = 1;
        private volatile CountDownLatch latch;
        private volatile int status;
        private volatile byte[] value;
        private volatile boolean connected;

        private void await(String what, long ms) throws Exception {
            if (!latch.await(ms, TimeUnit.MILLISECONDS)) throw new Exception("ble:" + what);
        }

        void open(Context c, BluetoothDevice dev) throws Exception {
            latch = new CountDownLatch(1);
            gatt = android.os.Build.VERSION.SDK_INT >= 23
                    ? dev.connectGatt(c, false, this, BluetoothDevice.TRANSPORT_LE)
                    : dev.connectGatt(c, false, this);
            if (gatt == null) throw new Exception("ble:noconnect");
            await("noconnect", 15000);
            if (!connected) throw new Exception("ble:noconnect");
            latch = new CountDownLatch(1);
            if (gatt.requestMtu(247)) { try { await("mtu", 5000); } catch (Exception ignored) { } }
            latch = new CountDownLatch(1);
            if (!gatt.discoverServices()) throw new Exception("ble:noservices");
            await("noservices", 10000);
            BluetoothGattService svc = gatt.getService(SVC);
            if (svc == null) throw new Exception("ble:norpc");
            data = svc.getCharacteristic(DATA); tx = svc.getCharacteristic(TX); rx = svc.getCharacteristic(RX);
            if (data == null || tx == null || rx == null) throw new Exception("ble:norpc");
        }

        private void write(BluetoothGattCharacteristic ch, byte[] b) throws Exception {
            latch = new CountDownLatch(1);
            ch.setWriteType(BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT);
            ch.setValue(b);
            if (!gatt.writeCharacteristic(ch)) throw new Exception("ble:write");
            await("write", 5000);
            if (status != BluetoothGatt.GATT_SUCCESS) throw new Exception("ble:write" + status);
        }

        private byte[] read(BluetoothGattCharacteristic ch) throws Exception {
            latch = new CountDownLatch(1); value = null;
            if (!gatt.readCharacteristic(ch)) throw new Exception("ble:read");
            await("read", 5000);
            if (status != BluetoothGatt.GATT_SUCCESS) throw new Exception("ble:read" + status);
            return value == null ? new byte[0] : value;
        }

        JSONObject call(String method, JSONObject params) throws Exception {
            JSONObject req = new JSONObject().put("id", nextId++).put("src", "scancontrol").put("method", method);
            if (params != null) req.put("params", params);
            byte[] b = req.toString().getBytes(StandardCharsets.UTF_8);
            write(tx, new byte[]{(byte) (b.length >>> 24), (byte) (b.length >>> 16), (byte) (b.length >>> 8), (byte) b.length});
            int chunk = Math.max(20, mtu - 3);
            for (int i = 0; i < b.length; i += chunk) {
                byte[] part = new byte[Math.min(chunk, b.length - i)];
                System.arraycopy(b, i, part, 0, part.length);
                write(data, part);
            }
            int len = 0;
            for (int t = 0; t < 60 && len == 0; t++) {
                byte[] l = read(rx);
                if (l.length >= 4) len = ((l[0] & 0xff) << 24) | ((l[1] & 0xff) << 16) | ((l[2] & 0xff) << 8) | (l[3] & 0xff);
                if (len == 0) Thread.sleep(100);
            }
            if (len <= 0) throw new Exception("ble:noanswer");
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            for (int t = 0; t < 400 && out.size() < len; t++) {
                byte[] p = read(data);
                if (p.length == 0) break;
                out.write(p, 0, p.length);
            }
            return new JSONObject(new String(out.toByteArray(), StandardCharsets.UTF_8));
        }

        void close() {
            try { if (gatt != null) { gatt.disconnect(); gatt.close(); } } catch (Exception ignored) { }
            gatt = null;
        }

        @Override public void onConnectionStateChange(BluetoothGatt g, int st, int newState) {
            connected = newState == BluetoothProfile.STATE_CONNECTED && st == BluetoothGatt.GATT_SUCCESS;
            if (!connected) status = 257;   // verbinding weg: een wachtende stap faalt meteen
            CountDownLatch l = latch; if (l != null) l.countDown();
        }
        @Override public void onMtuChanged(BluetoothGatt g, int m, int st) {
            if (st == BluetoothGatt.GATT_SUCCESS) mtu = m;
            CountDownLatch l = latch; if (l != null) l.countDown();
        }
        @Override public void onServicesDiscovered(BluetoothGatt g, int st) {
            CountDownLatch l = latch; if (l != null) l.countDown();
        }
        @Override public void onCharacteristicWrite(BluetoothGatt g, BluetoothGattCharacteristic ch, int st) {
            status = st; CountDownLatch l = latch; if (l != null) l.countDown();
        }
        @Override public void onCharacteristicRead(BluetoothGatt g, BluetoothGattCharacteristic ch, int st) {
            status = st; if (value == null) value = ch.getValue();
            CountDownLatch l = latch; if (l != null) l.countDown();
        }
        @Override public void onCharacteristicRead(BluetoothGatt g, BluetoothGattCharacteristic ch, byte[] v, int st) {
            status = st; value = v;
            CountDownLatch l = latch; if (l != null) l.countDown();
        }
    }
}
