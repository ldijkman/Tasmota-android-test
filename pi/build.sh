#!/bin/bash
# Makes the Raspberry Pi image: Raspberry Pi OS Lite (unchanged) + the Scan & Control house server.
# sudo bash pi/build.sh arm64|armhf OUTDIR      (Linux, run from the repository)
set -euo pipefail
ARCH=$1; OUT=$(realpath "$2"); HERE=$(realpath "$(dirname "$0")"); REPO=$(dirname "$HERE"); W=$(mktemp -d); mkdir -p "$OUT"
URL=$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://downloads.raspberrypi.com/raspios_lite_${ARCH}_latest"); F=$(basename "$URL")
case $URL in https://downloads.raspberrypi.com/*.img.xz) ;; *) echo "not the address we expect: $URL"; exit 1;; esac
cd "$W"; curl -fsSL -o "$F" "$URL"; curl -fsSL "$URL.sha256" | sha256sum -c -
VER=$(sed -n "s/^VERSION = '\([0-9.]*\)'.*/\1/p" "$REPO/pc/scan-control.py" | head -1)
IMG="$OUT/scan-control-pi-$([ "$ARCH" = arm64 ] && echo 64bit || echo 32bit).img"; xz -dc "$F" > "$IMG"; rm "$F"
L=$(losetup -fP --show "$IMG"); R="$W/r"; mkdir "$R"
trap 'umount -R "$R" 2>/dev/null || true; losetup -d "$L" 2>/dev/null || true; rm -rf "$W"' EXIT
mount "${L}p2" "$R"; mount "${L}p1" "$R/boot/firmware"
# our files
( cd "$HERE/files"; find . -type f ! -path './boot/*' ! -name '*.pyc' -printf '%P\n' ) | while read -r f; do
  m=644; [ -x "$HERE/files/$f" ] && m=755; case $f in etc/sudoers.d/*) m=440;; esac; install -D -o 0 -g 0 -m $m "$HERE/files/$f" "$R/$f"; done
sed 's/$/\r/' "$HERE/files/boot/scan-control.txt" > "$R/boot/firmware/scan-control.txt"
install -D -m 644 "$REPO/pc/scan-control.py" "$R/opt/scan-control/scan-control.py"; install -m 644 "$REPO/LICENSE" "$R/opt/scan-control/LICENSE" 2>/dev/null || true
# mc and micro: files and text with the mouse, for "More tools" in the menu. Lists and downloads stay in memory, the card does not grow from them
if [ "$ARCH" = armhf ]; then      # the computer that builds this does not run 32-bit programs itself
  apt-get install -y -qq qemu-user-static >/dev/null; [ -e /proc/sys/fs/binfmt_misc/register ] || mount -t binfmt_misc none /proc/sys/fs/binfmt_misc
  [ -e /proc/sys/fs/binfmt_misc/qemu-arm-sc ] || printf '%s' ':qemu-arm-sc:M::\x7fELF\x01\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x02\x00\x28\x00:\xff\xff\xff\xff\xff\xff\xff\x00\xff\xff\xff\xff\xff\xff\xff\xff\xfe\xff\xff\xff:'"$(command -v qemu-arm-static)"':F' > /proc/sys/fs/binfmt_misc/register
fi
for m in proc sys dev; do mount --rbind /$m "$R/$m"; mount --make-rslave "$R/$m"; done; for m in var/lib/apt/lists var/cache/apt tmp; do mount -t tmpfs none "$R/$m"; done
mkdir -p "$R/var/lib/apt/lists/partial" "$R/var/cache/apt/archives/partial"; chmod 1777 "$R/tmp"
RC=; if [ -e "$R/etc/resolv.conf" ] || [ -L "$R/etc/resolv.conf" ]; then mv "$R/etc/resolv.conf" "$R/etc/resolv.conf.sc"; RC=1; fi; cat /etc/resolv.conf > "$R/etc/resolv.conf"
printf '#!/bin/sh\nexit 101\n' > "$R/usr/sbin/policy-rc.d"; chmod 755 "$R/usr/sbin/policy-rc.d"      # start nothing here
in_it() { chroot "$R" env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8 "$@"; }
in_it apt-get update -qq; in_it apt-get install -y -qq --no-install-recommends mc micro; in_it dpkg-query -W -f '${Package} ${Version} ${Installed-Size} kB\n' mc mc-data micro; in_it micro -version
rm "$R/usr/sbin/policy-rc.d" "$R/etc/resolv.conf"; [ -z "$RC" ] || mv "$R/etc/resolv.conf.sc" "$R/etc/resolv.conf"
for m in tmp var/cache/apt var/lib/apt/lists dev sys proc; do umount -R "$R/$m" || umount -Rl "$R/$m"; done
# its own user, and the app screens of today: the first start works without internet
systemd-sysusers --root="$R" scan-control.conf
U=$(awk -F: '$1=="scan-control"{print $3}' "$R/etc/passwd"); G=$(awk -F: '$1=="scan-control"{print $4}' "$R/etc/passwd"); [ -n "$U" ]
C="$R/var/lib/scan-control/.scan-control"; mkdir -p "$C"
A="$REPO/plafond-led-app/app/src/main/assets"; cp "$A/index.html" "$A/thermostat-script.js" "$C/"
chown -R "$U:$G" "$R/var/lib/scan-control"; chmod 700 "$R/var/lib/scan-control" "$C"
# name on the network
echo scan-control > "$R/etc/hostname"; sed -i 's/^127\.0\.1\.1.*/127.0.1.1\tscan-control/' "$R/etc/hosts"; grep -q '^127.0.1.1' "$R/etc/hosts" || printf '127.0.1.1\tscan-control\n' >> "$R/etc/hosts"
# "SSH may not work until a valid user has been set up": not true here, every Pi makes its login
grep -rl 'userconf-pi' "$R/etc/ssh" | tee /dev/stderr | xargs -r rm -f; ! grep -rq 'userconf-pi' "$R/etc/ssh"
# larger letters on the screen: readable on a TV
python3 "$HERE/font.py" "$R/usr/share/consolefonts/Lat15-TerminusBold24x12.psf.gz" "$R/usr/share/consolefonts/scan-control.psf.gz"
echo 'FONT="scan-control.psf.gz"' >> "$R/etc/default/console-setup"
# our own first start instead of the questions of Raspberry Pi OS
touch "$R/etc/cloud/cloud-init.disabled"; rm -f "$R/boot/firmware/"{user-data,meta-data,network-config}
ln -sf /dev/null "$R/etc/systemd/system/userconfig.service"; rm -f "$R/etc/systemd/system/multi-user.target.wants/userconfig.service"
mkdir -p "$R/etc/systemd/system/getty.target.wants"; ln -sf /usr/lib/systemd/system/getty@.service "$R/etc/systemd/system/getty.target.wants/getty@tty1.service"
for s in scan-control scan-control-setup scan-control-screen; do ln -sf "/etc/systemd/system/$s.service" "$R/etc/systemd/system/multi-user.target.wants/"; done
ln -sf /etc/systemd/system/scan-control-timezone.path "$R/etc/systemd/system/multi-user.target.wants/"; ln -sf /etc/systemd/system/scan-control-update.timer "$R/etc/systemd/system/timers.target.wants/"
rm -f "$R/etc/issue.d/IP.issue" "$R/etc/update-motd.d/10-uname"; echo > "$R/etc/issue"; : > "$R/etc/motd"
printf 'Scan & Control house server PC %s\nBased on Raspberry Pi OS Lite: %s\nhttps://ldijkman.github.io/Tasmota-android-test/\n' "$VER" "$F" | tee "$R/etc/scan-control-image"
grep '^pi:' "$R/etc/passwd"; grep -E '^(sudo|pi|scan-control):' "$R/etc/group"; cat "$R/boot/firmware/cmdline.txt"; df -h "$R" "$R/boot/firmware"
# the login must still be locked: every Pi makes its own at the first start
[ "$(awk -F: '$1=="pi"{print $2}' "$R/etc/shadow")" = '!' ]; ! ls "$R"/etc/ssh/ssh_host_* 2>/dev/null
sync; umount -R "$R"; losetup -d "$L"; e2fsck -fy "$(L=$(losetup -fP --show "$IMG"); echo ${L}p2)" || [ $? -le 1 ]; losetup -j "$IMG" -O NAME -n | xargs -r losetup -d
echo "$IMG"
