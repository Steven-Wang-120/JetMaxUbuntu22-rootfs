#!/bin/bash
set -euo pipefail
rootpart=$(findmnt -n -o SOURCE /)
case "$rootpart" in /dev/mmcblk0p1) ;; *) echo 'Root is not expected SD APP partition; skip resize'; exit 0;; esac
[ "$(lsblk -ndo PKNAME "$rootpart")" = mmcblk0 ]
sgdisk -e /dev/mmcblk0
printf ', +\n' | sfdisk --no-reread --force -N 1 /dev/mmcblk0
partprobe /dev/mmcblk0 || true
resize2fs "$rootpart"
touch /var/lib/jetmax-image/rootfs-resized