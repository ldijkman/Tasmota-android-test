package nl.dijkman.plafondled;

import android.annotation.SuppressLint;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothGatt;
import android.bluetooth.BluetoothGattCallback;
import android.bluetooth.BluetoothGattCharacteristic;
import android.bluetooth.BluetoothGattDescriptor;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothProfile;
import android.bluetooth.le.BluetoothLeScanner;
import android.bluetooth.le.ScanCallback;
import android.bluetooth.le.ScanFilter;
import android.bluetooth.le.ScanResult;
import android.bluetooth.le.ScanSettings;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.ParcelUuid;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Collections;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

import chip.devicecontroller.ChipClusters;
import chip.devicecontroller.ChipDeviceController;
import chip.devicecontroller.ControllerParams;
import chip.devicecontroller.GetConnectedDeviceCallbackJni;
import chip.devicecontroller.NetworkCredentials;
import chip.platform.AndroidBleManager;
import chip.platform.AndroidChipPlatform;
import chip.platform.ChipMdnsCallbackImpl;
import chip.platform.DiagnosticDataProviderImpl;
import chip.platform.NsdManagerServiceBrowser;
import chip.platform.NsdManagerServiceResolver;
import chip.platform.PreferencesConfigurationManager;
import chip.platform.PreferencesKeyValueStoreManager;

/**
 * Matter test (KAJPLATS, 12 Dec 2026): this app as its own Matter controller, with Google's Matter demo SDK
 * (com.google.matter:matter-android-demo-sdk, the connectedhomeip CHIP controller). Test fabric only.
 * Adding a bulb: find it over Bluetooth (service FFF6 + discriminator), PASE with the setup PIN, give it the
 * DIRIGERA hub's Thread dataset (Ikea.DATASET, never in the page), certificates from the SDK's test issuer.
 * Afterwards the bulb is reached over IPv6 through the hub (Thread border router).
 */
final class Matter {
    private Matter() { }

    interface Done { void done(boolean ok, String text); }

    private static final ParcelUuid MATTER_UUID = ParcelUuid.fromString("0000FFF6-0000-1000-8000-00805F9B34FB");
    private static ChipDeviceController ctl;
    private static AndroidChipPlatform platform;
    private static volatile boolean busy = false;

    private static SharedPreferences prefs(Context c) { return c.getApplicationContext().getSharedPreferences("matter", Context.MODE_PRIVATE); }

    static synchronized ChipDeviceController controller(Context c) {
        if (ctl != null) return ctl;
        if (android.os.Build.VERSION.SDK_INT < 27) throw new UnsatisfiedLinkError("needs Android 8.1 or newer");
        Context a = c.getApplicationContext();
        ChipDeviceController.loadJni();   // UnsatisfiedLinkError on phones without arm64
        platform = new AndroidChipPlatform(new AndroidBleManager(), new PreferencesKeyValueStoreManager(a), new PreferencesConfigurationManager(a),
                new NsdManagerServiceResolver(a), new NsdManagerServiceBrowser(a), new ChipMdnsCallbackImpl(), new DiagnosticDataProviderImpl(a));
        ctl = new ChipDeviceController(ControllerParams.newBuilder().setUdpListenPort(0).setControllerVendorId(0xFFF4).build());
        return ctl;
    }

    /** {ok, nodes:[{id, name}]} */
    static JSONObject info(Context c) {
        JSONObject o = new JSONObject();
        try {
            o.put("arch", android.os.Build.SUPPORTED_ABIS.length > 0 ? android.os.Build.SUPPORTED_ABIS[0] : "");
            o.put("nodes", new JSONArray(prefs(c).getString("nodes", "[]")));
            o.put("busy", busy);
        } catch (Exception ignored) { }
        return o;
    }

    /** Add a bulb: disc = full discriminator (QR) or -1, shortDisc = 4 bits (number code), pin = setup PIN. Status lines go to step. */
    @SuppressLint("MissingPermission")
    static void add(Context c, int disc, int shortDisc, long pin, String name, Done step, Done done) {
        if (busy) { done.done(false, "already adding a bulb"); return; }
        busy = true;
        new Thread(() -> {
            try {
                byte[] ds;
                synchronized (Ikea.class) { ds = Ikea.DATASET; }
                if (ds == null || ds.length < 20) throw new Exception("read the hub's Thread network first (step 1)");
                step.done(true, "Starting the Matter controller…");
                ChipDeviceController dc = controller(c);
                step.done(true, "Looking for the bulb over Bluetooth (switch it on, keep the phone close)…");
                BluetoothDevice dev = find(c, disc, shortDisc, 30000);
                if (dev == null) throw new Exception("bulb not found over Bluetooth. Switch it off and on (a new bulb is ready for 15 minutes) and try again.");
                step.done(true, "Found it. Connecting…");
                BluetoothGatt gatt = connect(c, dev);
                AndroidBleManager ble = (AndroidBleManager) platform.getBLEManager();
                int connId = ble.addConnection(gatt);
                long node = prefs(c).getLong("next", 0);
                if (node == 0) node = 0x1000 + (long) (Math.random() * 0xF000);
                final long nodeId = node;
                CountDownLatch end = new CountDownLatch(1);
                AtomicReference<String> err = new AtomicReference<>();
                dc.setCompletionListener(new ChipDeviceController.CompletionListener() {
                    public void onConnectDeviceComplete() { step.done(true, "Secure session with the bulb…"); }
                    public void onStatusUpdate(int s) { }
                    public void onPairingDeleted(int code) { }
                    public void onPairingComplete(int code) { if (code != 0) { err.set("pairing failed (code " + code + "): wrong setup code?"); end.countDown(); } else step.done(true, "Paired. Giving it the Thread network of the hub…"); }
                    public void onCommissioningComplete(long id, int code) { if (code != 0) err.set("commissioning failed (code " + code + ")"); end.countDown(); }
                    public void onError(Throwable e) { err.set(String.valueOf(e)); end.countDown(); }
                    public void onReadCommissioningInfo(int vid, int pid, int wifiEp, int threadEp) { step.done(true, "Bulb says: vendor " + vid + ", product " + pid); }
                    public void onCommissioningStatusUpdate(long id, String stage, int code) { if (stage != null) step.done(true, "Step: " + stage + (code != 0 ? " (error " + code + ")" : "")); }
                    public void onNotifyChipConnectionClosed() { }
                    public void onCloseBleComplete() { }
                    public void onOpCSRGenerationComplete(byte[] csr) { }
                });
                dc.setDeviceAttestationDelegate(600, (devicePtr, attestationInfo, errorCode) -> {
                    if (errorCode != 0) step.done(true, "Certificate check of the bulb: " + errorCode + " (test SDK does not know IKEA's root; continuing)");
                    dc.continueCommissioning(devicePtr, true);
                });
                dc.pairDevice(gatt, connId, nodeId, pin, NetworkCredentials.forThread(new NetworkCredentials.ThreadCredentials(ds)));
                if (!end.await(240, TimeUnit.SECONDS)) err.set("no answer within 4 minutes");
                try { gatt.close(); } catch (Exception ignored) { }
                if (err.get() != null) throw new Exception(err.get());
                JSONArray nodes = new JSONArray(prefs(c).getString("nodes", "[]"));
                JSONObject n = new JSONObject(); n.put("id", nodeId); n.put("name", name == null || name.isEmpty() ? "Matter lamp" : name);
                nodes.put(n);
                prefs(c).edit().putString("nodes", nodes.toString()).putLong("next", nodeId + 1).apply();
                done.done(true, n.toString());
            } catch (Throwable e) {
                done.done(false, e instanceof UnsatisfiedLinkError ? "the Matter library does not run on this phone (" + e.getMessage() + ")" : String.valueOf(e.getMessage() != null ? e.getMessage() : e));
            } finally { busy = false; }
        }).start();
    }

    /** cmd: on | off | toggle | level:<1-254> | ct:<mired> | hs:<hue 0-254>,<sat 0-254> */
    static void command(Context c, long nodeId, String cmd, Done done) {
        new Thread(() -> {
            try {
                ChipDeviceController dc = controller(c);
                dc.getConnectedDevicePointer(nodeId, new GetConnectedDeviceCallbackJni.GetConnectedDeviceCallback() {
                    public void onDeviceConnected(long ptr) {
                        ChipClusters.DefaultClusterCallback cb = new ChipClusters.DefaultClusterCallback() {
                            public void onSuccess() { done.done(true, "{\"ok\":true}"); }
                            public void onError(Exception e) { done.done(false, String.valueOf(e)); }
                        };
                        try {
                            if ("on".equals(cmd)) new ChipClusters.OnOffCluster(ptr, 1).on(cb);
                            else if ("off".equals(cmd)) new ChipClusters.OnOffCluster(ptr, 1).off(cb);
                            else if ("toggle".equals(cmd)) new ChipClusters.OnOffCluster(ptr, 1).toggle(cb);
                            else if (cmd.startsWith("level:")) new ChipClusters.LevelControlCluster(ptr, 1).moveToLevelWithOnOff(cb, clamp(cmd.substring(6), 1, 254), 2, 0, 0);
                            else if (cmd.startsWith("ct:")) new ChipClusters.ColorControlCluster(ptr, 1).moveToColorTemperature(cb, clamp(cmd.substring(3), 100, 600), 2, 0, 0);
                            else if (cmd.startsWith("hs:")) { String[] p = cmd.substring(3).split(",");
                                new ChipClusters.ColorControlCluster(ptr, 1).moveToHueAndSaturation(cb, clamp(p[0], 0, 254), clamp(p[1], 0, 254), 2, 0, 0); }
                            else done.done(false, "unknown command");
                        } catch (Throwable e) { done.done(false, String.valueOf(e)); }
                    }
                    public void onConnectionFailure(long id, Exception e) { done.done(false, "can't reach the bulb: " + e); }
                });
            } catch (Throwable e) { done.done(false, String.valueOf(e)); }
        }).start();
    }

    static void forget(Context c, long nodeId) {
        try {
            JSONArray a = new JSONArray(prefs(c).getString("nodes", "[]")), out = new JSONArray();
            for (int i = 0; i < a.length(); i++) if (a.getJSONObject(i).optLong("id") != nodeId) out.put(a.getJSONObject(i));
            prefs(c).edit().putString("nodes", out.toString()).apply();
        } catch (Exception ignored) { }
    }

    private static int clamp(String s, int lo, int hi) { int v = Integer.parseInt(s.trim()); return Math.max(lo, Math.min(hi, v)); }

    /** BLE scan for a Matter device waiting to be added, with this discriminator */
    @SuppressLint("MissingPermission")
    private static BluetoothDevice find(Context c, int disc, int shortDisc, long ms) throws Exception {
        BluetoothManager bm = (BluetoothManager) c.getSystemService(Context.BLUETOOTH_SERVICE);
        BluetoothAdapter ad = bm == null ? null : bm.getAdapter();
        if (ad == null || !ad.isEnabled()) throw new Exception("Bluetooth is off");
        BluetoothLeScanner sc = ad.getBluetoothLeScanner();
        AtomicReference<BluetoothDevice> hit = new AtomicReference<>();
        CountDownLatch l = new CountDownLatch(1);
        ScanCallback cb = new ScanCallback() {
            @Override public void onScanResult(int type, ScanResult r) {
                byte[] d = r.getScanRecord() == null ? null : r.getScanRecord().getServiceData(MATTER_UUID);
                if (d == null || d.length < 3) return;
                int dd = ((d[1] & 0xff) | ((d[2] & 0xff) << 8)) & 0x0FFF;
                boolean ok = disc >= 0 ? dd == disc : (dd >> 8) == shortDisc;
                if (ok && hit.compareAndSet(null, r.getDevice())) l.countDown();
            }
        };
        ScanFilter f = new ScanFilter.Builder().setServiceUuid(MATTER_UUID).build();
        sc.startScan(Collections.singletonList(f), new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build(), cb);
        try { l.await(ms, TimeUnit.MILLISECONDS); } finally { try { sc.stopScan(cb); } catch (Exception ignored) { } }
        return hit.get();
    }

    /** GATT connection that also feeds the CHIP stack's own callback (like CHIPTool's BluetoothManager) */
    @SuppressLint("MissingPermission")
    private static BluetoothGatt connect(Context c, BluetoothDevice dev) throws Exception {
        final BluetoothGattCallback w = ((AndroidBleManager) platform.getBLEManager()).getCallback();
        CountDownLatch ready = new CountDownLatch(1);
        AtomicReference<String> err = new AtomicReference<>();
        BluetoothGattCallback cb = new BluetoothGattCallback() {
            @Override public void onConnectionStateChange(BluetoothGatt g, int status, int state) {
                w.onConnectionStateChange(g, status, state);
                if (state == BluetoothProfile.STATE_CONNECTED && status == BluetoothGatt.GATT_SUCCESS) g.discoverServices();
                else if (state == BluetoothProfile.STATE_DISCONNECTED && ready.getCount() > 0) { err.set("Bluetooth connection lost (" + status + ")"); ready.countDown(); }
            }
            @Override public void onServicesDiscovered(BluetoothGatt g, int status) { w.onServicesDiscovered(g, status); g.requestMtu(247); }
            @Override public void onMtuChanged(BluetoothGatt g, int mtu, int status) { w.onMtuChanged(g, mtu, status); ready.countDown(); }
            @Override public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic ch) { w.onCharacteristicChanged(g, ch); }
            @Override public void onCharacteristicRead(BluetoothGatt g, BluetoothGattCharacteristic ch, int s) { w.onCharacteristicRead(g, ch, s); }
            @Override public void onCharacteristicWrite(BluetoothGatt g, BluetoothGattCharacteristic ch, int s) { w.onCharacteristicWrite(g, ch, s); }
            @Override public void onDescriptorRead(BluetoothGatt g, BluetoothGattDescriptor d, int s) { w.onDescriptorRead(g, d, s); }
            @Override public void onDescriptorWrite(BluetoothGatt g, BluetoothGattDescriptor d, int s) { w.onDescriptorWrite(g, d, s); }
            @Override public void onReadRemoteRssi(BluetoothGatt g, int rssi, int s) { w.onReadRemoteRssi(g, rssi, s); }
            @Override public void onReliableWriteCompleted(BluetoothGatt g, int s) { w.onReliableWriteCompleted(g, s); }
        };
        BluetoothGatt g = dev.connectGatt(c.getApplicationContext(), false, cb, BluetoothDevice.TRANSPORT_LE);
        if (!ready.await(20, TimeUnit.SECONDS)) { g.close(); throw new Exception("Bluetooth connection timed out"); }
        if (err.get() != null) { g.close(); throw new Exception(err.get()); }
        return g;
    }
}
