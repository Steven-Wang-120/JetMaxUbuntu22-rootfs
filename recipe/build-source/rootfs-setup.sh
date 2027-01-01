#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends systemd systemd-sysv systemd-timesyncd udev dbus openssh-server sudo network-manager wpasupplicant wireless-regdb rfkill avahi-daemon libnss-mdns iproute2 iputils-ping ethtool iw kmod ca-certificates curl wget gnupg locales tzdata python3 python3-pip python3-venv python3-serial python3-smbus i2c-tools usbutils pciutils parted gdisk fdisk e2fsprogs dosfstools initramfs-tools busybox cpio xz-utils zstd file less nano bash-completion git rsync libgles2 libpangoft2-1.0-0 libxkbcommon0 libwayland-egl1 libwayland-cursor0 libunwind8 libasound2 libpixman-1-0 libjpeg-turbo8 libinput10 libcairo2 device-tree-compiler iso-codes libncursesw5 libdrm-common libdrm2 libegl-mesa0 libegl1 libegl1-mesa libgtk-3-0 libgstreamer1.0-0 libgstreamer-plugins-bad1.0-0 libnl-route-3-200 libseat1 efibootmgr nvme-cli bridge-utils libvulkan1
cat > /etc/apt/sources.list.d/tegra-legacy-abi.list <<'EOF'
deb http://ports.ubuntu.com/ubuntu-ports focal main universe
deb http://ports.ubuntu.com/ubuntu-ports focal-updates main universe
deb http://ports.ubuntu.com/ubuntu-ports focal-security main universe
EOF
cat > /etc/apt/preferences.d/tegra-legacy-abi <<'EOF'
Package: *
Pin: release n=focal
Pin-Priority: 1

Package: libffi7 libssl1.1
Pin: release n=focal
Pin-Priority: 500
EOF
apt-get update
apt-get install -y --no-install-recommends libffi7 libssl1.1
curl -fL --retry 4 --max-time 180 https://launchpadlibrarian.net/354032550/libffi6_3.2.1-8_arm64.deb -o /tmp/libffi6.deb
dpkg -i /tmp/libffi6.deb
rm /tmp/libffi6.deb
locale-gen en_US.UTF-8
printf 'LANG=en_US.UTF-8\n' > /etc/default/locale
ln -snf /usr/share/zoneinfo/Asia/Shanghai /etc/localtime
echo Asia/Shanghai > /etc/timezone
getent group i2c || groupadd --system i2c
useradd --create-home --shell /bin/bash --password '*' --groups sudo,video,audio,dialout,i2c jetmax
printf 'jetmax ALL=(ALL:ALL) NOPASSWD: ALL\n' > /etc/sudoers.d/90-jetmax
chmod 440 /etc/sudoers.d/90-jetmax
echo jetmax-nano > /etc/hostname
printf '127.0.0.1 localhost\n127.0.1.1 jetmax-nano\n::1 localhost ip6-localhost ip6-loopback\n' > /etc/hosts
mkdir -p /etc/ssh/sshd_config.d /etc/NetworkManager/conf.d
cat > /etc/ssh/sshd_config.d/10-jetmax.conf <<'EOF'
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
UsePAM yes
EOF
cat > /etc/NetworkManager/conf.d/10-jetmax.conf <<'EOF'
[main]
plugins=keyfile
[device]
wifi.scan-rand-mac-address=no
[connection]
wifi.powersave=2
EOF
systemctl enable ssh NetworkManager systemd-timesyncd avahi-daemon
systemctl set-default multi-user.target
systemctl mask nv-oem-config.service oem-config.service serial-getty@ttyTHS1.service nvgetty.service
apt-get clean
rm -rf /var/lib/apt/lists/*
echo ROOTFS_PACKAGES_READY