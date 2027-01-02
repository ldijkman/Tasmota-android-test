set -x
cd /mnt
curl -fsSL -o b.xz https://downloads.raspberrypi.com/raspios_lite_arm64_latest -w '%{url_effective}\n'
xz -dk b.xz -c > b.img; ls -l; fdisk -l b.img
L=$(losetup -fP --show b.img); mkdir -p r; mount ${L}p2 r; mount ${L}p1 r/boot/firmware
ls -la r/boot/firmware; cat r/boot/firmware/{user-data,meta-data,network-config,cmdline.txt,config.txt}
cat r/etc/os-release r/etc/issue; ls r/etc/issue.d r/etc/update-motd.d r/etc/sudoers.d r/etc/cloud r/etc/cloud/cloud.cfg.d
cat r/etc/sudoers.d/* ; cat r/etc/cloud/cloud.cfg r/etc/cloud/cloud.cfg.d/*
grep -E '^(pi|root)' r/etc/passwd r/etc/shadow
ls r/etc/systemd/system r/etc/systemd/system/*.wants
ls r/usr/lib/systemd/system | grep -iE 'resize|grow|userconf|ssh|rpi|cloud|firstboot|regen'
cat r/usr/lib/systemd/system/*resize* r/usr/lib/systemd/system/*userconf* r/usr/lib/systemd/system/userconfig* r/usr/lib/systemd/system/regen*
cat r/etc/default/console-setup r/etc/fstab; ls r/usr/lib/python3*/ | head -3; ls r/usr/bin/python3* r/usr/bin/{nmtui,nmcli,rfkill,iw,avahi-daemon} r/usr/sbin/avahi-daemon r/usr/sbin/sshd
ls r/usr/share/initramfs-tools/scripts r/usr/share/initramfs-tools/scripts/*; df -h r; sed -n 1,40p r/etc/pam.d/login; which qemu-system-aarch64 systemd-nspawn; apt-cache policy qemu-system-arm
