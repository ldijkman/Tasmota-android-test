"""Two tests in QEMU. 1: the image on a Raspberry Pi 3 with its own kernel (the emulator has no working network there): does everything start.
2: the same card in a plain arm64 computer with a network, used like a person: welcome page, PIN, app page, ssh login, commands.
sudo python3 pi/boot.py IMAGE OUTDIR"""
import http.client, json, os, re, shutil, socket, subprocess, sys, time
IMG, OUT = sys.argv[1], sys.argv[2]; B32 = '32bit' in IMG; os.makedirs(OUT, exist_ok=True)
SD, MNT, MON = '/mnt/sd.img', '/mnt/m', '/tmp/mon'; bad = 0
sh = lambda c, **k: subprocess.run(c, shell=True, capture_output=True, text=True, **k)


def ok(name, yes, more=''):
    global bad; bad += not yes; print(('OK    ' if yes else 'WRONG ') + name, '' if yes and not more else '· ' + str(more)[:1500], flush=True)


def mount(part, f):
    L = sh('losetup -fP --show ' + SD).stdout.strip(); os.makedirs(MNT, exist_ok=True)
    for i in range(20):     # the partitions of a fresh loop device can show up a moment later
        if not sh('mount %sp%d %s' % (L, part, MNT)).returncode: break
        time.sleep(.5)
    else: raise SystemExit('cannot mount partition %d' % part)
    try: return f(MNT)
    finally: sh('umount ' + MNT); sh('losetup -d ' + L)


def boot(n, pi=False, way=0):
    if os.path.exists(MON): os.remove(MON)
    k = '/tmp/k/'; kern = [k + 'kernel7.img', k + 'initramfs7', k + 'bcm2709-rpi-2-b.dtb'] if B32 else [k + 'kernel8.img', k + 'initramfs8', k + 'bcm2710-rpi-3-b.dtb']
    if pi: a = ['-M', 'raspi2b' if B32 else 'raspi3b', '-cpu', 'cortex-a7' if B32 else 'cortex-a53', '-smp', '4', '-m', '1G', '-kernel', kern[0], '-initrd', kern[1], '-dtb', kern[2],
         '-append', CMD + (' maxcpus=1' if way else '') + ' console=tty1 console=ttyAMA%d,115200 systemd.default_device_timeout_sec=900 dwc_otg.lpm_enable=0 dwc_otg.fiq_fsm_enable=0 dwc_otg.fiq_enable=0 initcall_blacklist=bcm2835_wdt_driver_init bcm2708_fb.fbwidth=1280 bcm2708_fb.fbheight=720' % (not B32),
         '-drive', 'file=%s,format=raw,if=sd' % SD, '-usb', '-device', 'usb-kbd']
    else: a = ['-M', 'virt', '-cpu', 'cortex-a72', '-smp', '4', '-m', '2G', '-kernel', '/tmp/k/vmlinuz', '-append', 'rw root=/dev/vda2 rootfstype=ext4 rootwait net.ifnames=0 console=tty1 console=ttyAMA0',
         '-drive', 'file=%s,format=raw,if=virtio' % SD, '-device', 'virtio-gpu-pci,xres=1280,yres=720', '-device', 'virtio-keyboard-pci',
         '-device', 'virtio-net-pci,netdev=n', '-netdev', 'user,id=n,hostfwd=tcp:127.0.0.1:8800-:8800,hostfwd=tcp:127.0.0.1:2222-:22']
    if pi and way == 2: sh('cp %s /tmp/k/pio.dtb; fdtput -t x /tmp/k/pio.dtb /soc/mmc@7e202000 brcm,force-pio' % kern[2]); a[a.index('-dtb') + 1] = '/tmp/k/pio.dtb'
    a = ['qemu-system-aarch64'] + a + ['-display', 'none', '-serial', 'file:%s/serial%s.log' % (OUT, n), '-monitor', 'unix:%s,server,nowait' % MON]
    for i in range(6):      # the USB part of the Pi emulator sometimes stops the kernel in its first seconds: try again
        p = subprocess.Popen(a, stdout=open('%s/qemu%s.log' % (OUT, n), 'w'), stderr=subprocess.STDOUT); time.sleep(20)
        if 'Kernel panic' not in open('%s/serial%s.log' % (OUT, n), errors='replace').read(): break
        print('emulator: kernel stopped, again'); p.kill(); p.wait()
    return p


def logs():
    for f in sorted(os.listdir(OUT)):
        if f.endswith('.log'): print('-----', f); print(open(OUT + '/' + f, errors='replace').read()[-3500:])


def mon(*cmds):
    s = socket.socket(socket.AF_UNIX); s.connect(MON); time.sleep(.3)
    for c in cmds: s.sendall((c + '\n').encode()); time.sleep(.25)
    time.sleep(1); s.close()


def shot(name):
    try:
        mon('screendump /tmp/s.ppm'); time.sleep(1)
        from PIL import Image; Image.open('/tmp/s.ppm').save('%s/%s.png' % (OUT, name))
    except Exception as e: print('no picture:', e)


def keys(text):
    m = {' ': 'spc', '\n': 'ret', '-': 'minus'}; mon(*['sendkey ' + m.get(c, c) for c in text])


def web(method, path, body=None, head=None):
    c = http.client.HTTPConnection('127.0.0.1', 8800, timeout=30)
    c.request(method, path, body, dict(head or {})); r = c.getresponse(); return r.status, r.read().decode('utf-8', 'replace'), r.getheaders()


def until(f, sec, what):
    t = time.time()
    while time.time() - t < sec:
        try:
            r = f()
            if r: ok('%s (%d s)' % (what, time.time() - t), True); return r
        except Exception: pass
        time.sleep(3)
    ok(what, False, 'not within %d s' % sec)


def house():
    s, b, _ = web('GET', '/manifest.json'); return json.loads(b)['house'] if s == 200 else None


shutil.copyfile(IMG, SD); sh('qemu-img resize -f raw %s 4G' % SD); os.makedirs('/tmp/k', exist_ok=True)
mount(1, lambda m: [shutil.copy(m + '/' + f, '/tmp/k/') for f in (('kernel7.img', 'initramfs7', 'bcm2709-rpi-2-b.dtb') if B32 else ('kernel8.img', 'initramfs8', 'bcm2710-rpi-3-b.dtb'))])
def spy(m):
    """only in the test copy: writes down what runs"""
    open(m + '/usr/local/bin/spy', 'w').write("""#!/bin/bash
for i in $(seq 60); do sleep 5; curl -s -m 5 http://127.0.0.1:8800/manifest.json | grep -q setup && break; done; sleep 15
( echo "page: $(curl -s -m 9 http://127.0.0.1:8800/ | grep -c 'Choose a PIN')"; for s in scan-control scan-control-setup scan-control-screen getty@tty1 ssh scan-control-update.timer scan-control-timezone.path avahi-daemon; do echo "$s: $(systemctl is-active $s)"; done
echo "disk: $(df -BM --output=size / | tail -1)"; systemctl --failed --no-legend --plain; echo; echo "note: $(cat /run/scan-control-notes)"; journalctl -b -o cat -u 'scan-control*' --no-pager | tail -30 ) > /boot/firmware/spy.txt 2>&1
systemctl disable spy; sync; echo SPY-READY > /dev/console
""")
    os.chmod(m + '/usr/local/bin/spy', 0o755)
    open(m + '/etc/systemd/system/spy.service', 'w').write('[Service]\nExecStart=/usr/local/bin/spy\n[Install]\nWantedBy=multi-user.target\n')
    os.symlink('/etc/systemd/system/spy.service', m + '/etc/systemd/system/multi-user.target.wants/spy.service')


def short(m):
    """a login password that is too short: the Pi must say so"""
    t = open(m + '/scan-control.txt', newline='').read(); assert 'LOGIN_PASSWORD=\r\n' in t
    open(m + '/scan-control.txt', 'w', newline='').write(t.replace('LOGIN_PASSWORD=\r\n', 'LOGIN_PASSWORD=lampen7\r\n'))


CMD = mount(1, lambda m: re.sub(r'console=\S+\s*', '', open(m + '/cmdline.txt').read()).strip()); print('the image itself starts with:', CMD)
mount(2, lambda m: print(open(m + '/usr/share/initramfs-tools/scripts/local-premount/resize_early').read()))
fresh = lambda: (shutil.copyfile(IMG, SD), sh('qemu-img resize -f raw %s 4G' % SD))
mount(2, spy); mount(1, short)
# the emulator has no hardware watchdog: the base system waits for it for ever, so that one step is left out of the test copy
sh('mkdir -p /tmp/i/scripts/init-top; printf "#!/bin/sh\nexit 0\n" > /tmp/i/scripts/init-top/rpi_wd; chmod +x /tmp/i/scripts/init-top/rpi_wd; cd /tmp/i; truncate -s %4 /tmp/k/initramfs?; find . | cpio -o -H newc | gzip >> $(ls /tmp/k/initramfs?)')
print('=== on a Raspberry Pi %s, its own kernel' % ('2 (32-bit)' if B32 else '3')); 
log = lambda: open(OUT + '/serial-pi.log', errors='replace').read()
for n in range(3 if B32 else 12):      # the SD card of the emulator often gives wrong data or hangs: then a new copy, and again (with one processor, and without DMA)
    q = boot('-pi', True, n % 3); broken = ''; size, same = 0, 0
    try:
        for i in range(320):
            time.sleep(3); broken = re.search(r'EXT4-fs error|Freezing execution|Kernel panic|I/O error', log())
            z = len(log()); same = same + 1 if z == size else 0; size = z
            if same > 100: broken = re.match('.*', 'hangs, nothing new for 5 minutes')
            if broken or 'SPY-READY' in log(): break
        shot('0-raspberry-pi')
    finally: q.kill(); q.wait()
    if not broken: break
    print('emulator:', broken.group(0), '· SD card of the emulator hung: %s - again' % bool(re.search(r'sdhost\S* \S+ timeout waiting', log()))); fresh(); mount(2, spy); mount(1, short)
board = 'SPY-READY' in log() or not B32
# 32-bit: the SD card of the emulated Pi 2 hangs nearly always, so that one does not stop the image (Lubèrth, 2 Jan 2027: publish it, he tests it on a real Pi 3B+).
# Everything below, in the other machine, must still pass.
if board: ok('everything started', 'SPY-READY' in log())
else: print('NOTE  the emulated Pi 2 did not get through its start: not tested on a board')
def look(m):
    try: s = open(m + '/spy.txt', errors='replace').read()
    except OSError: return ok('what runs', False, 'nothing written')
    print(s); ok('welcome page', 'page: 1' in s); ok('says that the login password is too short', 'note: LOGIN_PASSWORD needs 8 characters or more, yours has 7' in s)
    for x in ('scan-control', 'scan-control-setup', 'scan-control-screen', 'getty@tty1', 'ssh', 'scan-control-update.timer', 'scan-control-timezone.path', 'avahi-daemon'): ok(x, '\n%s: active\n' % x in s)
    ok('the system uses the whole card', int(re.search(r'disk:\s*(\d+)M', s).group(1)) > 3000)
if board: mount(1, look)
if bad or not board: logs()

# the same image again, in a computer with a network (Ubuntu's kernel, because that one knows the emulator's network card)
fresh(); sh('echo ", +" | sfdisk -N 2 --no-reread ' + SD); L = sh('losetup -fP --show ' + SD).stdout.strip(); sh('e2fsck -fy %sp2; resize2fs %sp2; losetup -d %s' % (L, L, L))
v = os.listdir('/tmp/kern/lib/modules')[0]; sh('zcat /tmp/kern/boot/vmlinuz-%s > /tmp/k/vmlinuz || cp /tmp/kern/boot/vmlinuz-%s /tmp/k/vmlinuz' % (v, v)); mount(2, lambda m: print(sh('cp -r /tmp/kern/lib/modules/%s %s/usr/lib/modules/ && depmod -b %s %s' % (v, m, m, v)).stderr))
print('=== first start: nothing filled in'); q = boot(1)
try:
    h = until(house, 290, 'the Pi answers on port 8800'); print(h)
    if not h:
        shot('1-no-start'); q.kill(); logs(); sys.exit(1)
    ok('it says that a PIN is still needed', h and h.get('setup') is True)
    s, b, _ = web('GET', '/'); ok('welcome page', s == 200 and 'Choose a PIN' in b)
    s, b, _ = web('GET', '/', head={'Host': 'evil.example.com:8800'}); ok('other names are refused', s == 403, s)
    s, b, _ = web('POST', '/setup', '{"pin":"12"}', {'X-Setup': '1'}); ok('a short PIN is refused', s == 400, s)
    time.sleep(25); shot('1-first-start')
    s, b, hd = web('POST', '/setup', json.dumps({'pin': '2468', 'tz': 'Europe/Amsterdam'}), {'X-Setup': '1'}); ok('PIN chosen', s == 200, s)
    ck = [v.split(';')[0] for k, v in hd if k.lower() == 'set-cookie']
    until(lambda: not house().get('setup'), 300, 'the real house server took over'); time.sleep(20); until(lambda: house() and True, 120, 'still there')
    s, b, _ = web('GET', '/', head={'Cookie': ck[0]}); ok('the app opens, no second PIN question', 'window.Tasmota' in b and 'window.__PC=' in b, b[:200])
    m = re.search(r'window\.__PC=(\{.*?\})</script>', b); tok = json.loads(m.group(1))['token'] if m else ''
    s, b, _ = web('GET', '/'); ok('another device gets the PIN page', 'Enter the PIN' in b and 'window.Tasmota' not in b)
    s, b, _ = web('POST', '/api/netscan', '{"range":"10.0.2.1-5"}', {'Cookie': ck[0], 'X-PC-Token': tok, 'Content-Type': 'application/json'}); ok('Network scan works', s == 200 and '"ok": true' in b.replace('"ok":true', '"ok": true') and '10.0.2.2' in b, b[:500])
    time.sleep(15); shot('2-running'); time.sleep(20)
finally: q.terminate(); q.wait()


def fill(m):
    f = m + '/scan-control.txt'; t = open(f, newline='').read(); ok('the text file is still as it was', 'WIFI_NAME=\r\n' in t)
    for k, v in (('WIFI_NAME', 'Café & home; #1'), ('WIFI_PASSWORD', 'geheim\\wifi 123'), ('PIN', '97531'), ('LOGIN_PASSWORD', 'lampen123')): t = t.replace(k + '=\r\n', k + '=' + v + '\r\n')
    open(f, 'w', newline='').write(t)


def root(m):
    p = open(m + '/var/lib/scan-control-root/login').read().split('\n')[0]; ok('the Pi made its own password', re.fullmatch(r'[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}', p))
    sd = open(m + '/etc/shadow').read(); ok('root stays locked', re.search(r'(?m)^root:[*!]', sd)); ok('its own ssh keys', len([x for x in os.listdir(m + '/etc/ssh') if x.startswith('ssh_host')]) > 2)


mount(2, root); mount(1, fill)
print('=== second start: everything filled in on the SD card'); q = boot(2)
S = "sshpass -p lampen123 ssh -p 2222 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=20 pi@127.0.0.1 "
PW = r'assword( for [^:\n]*)?: *$'      # the question of sudo itself, not our own line about it
def talk(cmd, *steps, t=150):
    """in a real terminal window (80 wide): wait for some text, then type the answer -> everything that it showed.
    A question that did not come (sudo without a password) is skipped when the next one is there"""
    q = subprocess.Popen(S + "-tt '" + cmd.replace("'", "'\\''") + "'", shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); os.set_blocking(q.stdout.fileno(), False); got, seen, end = b'', 0, time.time() + t; steps = list(steps)
    while time.time() < end:
        x = q.stdout.read()
        if x: got += x; continue
        new = got[seen:].decode('utf-8', 'replace'); hit = [i for i, st in enumerate(steps) if (st[0] or not i) and re.search(st[0], new)]
        if hit:
            time.sleep(1.5); got += q.stdout.read() or b''; seen = len(got); a = steps[hit[0]][1]; steps = steps[hit[0] + 1:]
            try: q.stdin.write(a.encode()); q.stdin.flush()
            except OSError: print('NOTE  the window closed before this was typed:', repr(a)); break
        elif x == b'' or q.poll() is not None: break
        time.sleep(.2)
    q.kill()
    try: q.stdin.close()
    except OSError: pass
    got += q.stdout.read() or b''; q.wait(); return got.decode('utf-8', 'replace')
ssh = lambda c, t=120: sh(S + "'" + c.replace("'", "'\\''") + "'", timeout=t)
try:
    until(lambda: ssh('true').returncode == 0, 900, 'log in with ssh and the chosen password'); until(house, 200, 'the house server runs')
    c = http.client.HTTPConnection('127.0.0.1', 8800, timeout=30); c.request('POST', '/login', 'pin=97531', {'Content-Type': 'application/x-www-form-urlencoded'}); r = c.getresponse(); ok('the PIN of the text file works', r.getheader('Set-Cookie'), r.status)
    t = ssh('cat /boot/firmware/scan-control.txt').stdout; ok('passwords and PIN are out of the text file', 'geheim' not in t and '97531' not in t and 'lampen' not in t and 'WIFI_NAME=Café' in t, t[-700:])
    L = sh('losetup -fP -r --show ' + SD).stdout.strip(); ok('and not left behind on the card', sh('dd if=%sp1 bs=1M | grep -c -a geheim' % L).stdout.strip() == '0'); sh('losetup -d ' + L)
    n = sh(S + "-t 'sudo -S -p \"\" cat /etc/NetworkManager/system-connections/scan-control-wifi.nmconnection' <<< lampen123 2>&1", executable='/bin/bash').stdout; ok('Wi-Fi is set', 'psk=geheim\\\\wifi 123' in n, n)
    print(ssh('nmcli -f NAME,TYPE,DEVICE con show; nmcli -f connection.id,802-11-wireless.ssid con show scan-control-wifi; nmcli radio').stdout)
    print(ssh('scan-control').stdout); r = ssh('scan-control restart; echo $?'); ok('scan-control restart, no password asked', r.stdout.strip().endswith('0'), r.stdout + r.stderr)
    r = ssh("bash -ic '. /etc/profile; eval \"?\"' 2>/dev/null"); ok('? = scan-control', 'scan-control poweroff' in r.stdout, r.stdout + r.stderr)
    r = talk('TERM=xterm-256color scan-control', ('-bit', 'm'), ('everything OK', 'q'), ('', 'q')); ok('the menu opens, More tools too, and it closes', 'Is everything OK?' in r and '[?1003l' in r, r[-900:])
    r = ssh('scan-control check'); print(r.stdout, r.stderr); ok('check: runs, house server OK', re.search(r'OK +House server +running', r.stdout) and 'Services' in r.stdout, r.stdout + r.stderr)
    r = ssh('scan-control scenes; echo "[$?]"'); ok('scenes: none yet, no password asked', r.stdout.strip() == '[0]', r.stdout + r.stderr)
    r = ssh('scan-control scene nothing; echo "[$?]"'); ok('a scene that is not there', 'No s' in r.stdout + r.stderr and '[1]' in r.stdout, r.stdout + r.stderr)
    r = ssh('TERM=xterm mc --version | head -1; micro -version | head -1'); print(r.stdout); ok('mc and micro are on the card', 'Commander' in r.stdout and 'Version' in r.stdout, r.stdout + r.stderr)
    # the settings file, with a stand-in for the editor: another PIN
    ssh("mkdir -p ~/t; printf '%s\\n' '#!/bin/sh' '[ -d \"$2\" ] || exit 3' 'for f; do :; done' 'sed -i s/^PIN=.*/PIN=8642/ \"$f\"' > ~/t/micro; chmod +x ~/t/micro")
    r = talk('PATH=$HOME/t:$PATH scan-control settings', (PW, 'lampen123\n'), ('Restart the Pi now', 'n\n')); t = ssh('cat /boot/firmware/scan-control.txt').stdout; ok('settings: saved with the login password', 'Saved.' in r and 'PIN=8642' in t and 'WIFI_NAME=Café' in t, r + t[-400:])
    r = ssh('for o in "$(ls -d /dev/shm/scan-control-* 2>/dev/null)"; do echo "[$o]"; done'); ok('no copy of it left', r.stdout.strip() == '[]', r.stdout)
    r = talk('stty cols 120; TERM=xterm-256color bash -lic exit'); r = re.sub(r'\x1b\[[0-9;]*m', '', r); ok('large letters after the login', '███████╗' in r and 'House server is' in r, r[-900:])
    # Tailscale: really install it, and stop at the question to sign in (nobody signs in here)
    r = talk('timeout -s INT 420 scan-control tailscale', ('Install it now', 'y\n'), (PW, 'lampen123\n'), ('login.tailscale.com/a/', '\x03'), t=440); print(r[-2500:]); ts = 'login.tailscale.com/a/' in r
    print('OK    Tailscale installs and shows its sign-in' if ts else 'NOTE  Tailscale did not get to its sign-in page in this test')
    r = ssh('sudo -k; sudo -n cat /etc/shadow'); ok('other root things do ask the password', r.returncode != 0)
    r = ssh('systemctl --failed --no-legend --plain | grep -v rpi-eeprom'); ok('nothing failed', not r.stdout.strip(), r.stdout)
    r = ssh('timedatectl show -p Timezone --value'); ok('time zone from the browser', r.stdout.strip() == 'Europe/Amsterdam', r.stdout)
    r = ssh('hostname; df -h / | tail -1; free -m | sed -n 2p; ss -tlnH; systemctl is-enabled scan-control-update.timer ssh userconfig; cat /etc/scan-control-image; systemd-analyze'); print(r.stdout, r.stderr)
    until(house, 120, 'back after the restart'); r = ssh('scan-control update', 300); print(r.stdout, r.stderr); ok('update: looks on GitHub', 'newest version' in r.stdout or 'Done' in r.stdout)
    print(sh(S + "-t 'sudo -S -p \"\" journalctl -b -o cat -u scan-control-setup -u scan-control -u scan-control-screen -u scan-control-timezone --no-pager' <<< lampen123 2>&1 | tail -60", executable='/bin/bash').stdout)
    shot('3-text-file'); keys('pi\n'); time.sleep(4); keys('lampen123\n'); time.sleep(25); shot('4-after-login'); keys('scan-control\n'); time.sleep(12); shot('5-command')
except Exception as e: ok('test', False, repr(e))
finally: q.terminate(); q.wait()
print('\n%s' % ('ALL OK' if not bad else '%d WRONG' % bad)); sys.exit(bool(bad))
