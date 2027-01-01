import hashlib, json, os, pathlib, shutil, subprocess, uuid
out = pathlib.Path('/output')
bsp = pathlib.Path('/work/Linux_for_Tegra')
root = bsp/'rootfs'
assert root.is_dir() and (root/'etc/os-release').is_file()
def write(path, content, mode=0o644):
    dest=root/path.lstrip('/')
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.is_symlink(): dest.unlink()
    dest.write_text(content)
    dest.chmod(mode)
def chroot(*args):
    subprocess.run(['chroot',str(root),*args],check=True)
# Preserve unmodified NVIDIA scripts before applying reviewed compatibility changes.
for name in ['nv_tegra/nv-apply-debs.sh','tools/jetson-disk-image-creator.sh']:
    dest=out/'vendor-originals'/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(bsp/name,dest)
p=bsp/'nv_tegra/nv-apply-debs.sh'
s=p.read_text()
for kind,minor in [('random',8),('urandom',9)]:
    old=f'mknod -m 444 "$'+'{L4T_ROOTFS_DIR}/dev/'+f'{kind}" c 1 {minor}'
    assert old in s
    s=s.replace(old,'# device node prepared by image builder')
s=s.replace('dpkg -i --path-include=', 'dpkg -i --force-overwrite --path-include=')
p.write_text(s)
for package in (bsp/'tools').glob('python-jetson-gpio_*_arm64.deb'):
    package.rename(package.with_suffix('.deb.disabled-python2'))
# Basic char devices belong to this offline rootfs, never physical hardware.
dev=root/'dev'; dev.mkdir(exist_ok=True)
import stat
for name,major,minor,mode in [('null',1,3,0o666),('zero',1,5,0o666),('random',1,8,0o666),('urandom',1,9,0o666),('tty',5,0,0o666)]:
    dest=dev/name
    if not dest.exists(): os.mknod(dest,stat.S_IFCHR|mode,os.makedev(major,minor))
write('/usr/sbin/policy-rc.d','#!/bin/sh\nexit 101\n',0o755)
p=bsp/'tools/jetson-disk-image-creator.sh'
s=p.read_text()
old='loop_dev="$(losetup --show -f -P "$'+'{sd_blob_name}")"'
assert old in s
s=s.replace(old,'# Output partitions are written to the regular image file by byte offset.')
old='sudo dd if="$'+'{target_file}" of="$'+'{loop_dev}p$'+'{part_num}"'
assert old in s
s=s.replace(old,'''start_sector=$(sgdisk -i "$'+'{part_num}" "$'+'{sd_blob_name}" | awk '/First sector:/ {print $3}')
            test -n "$start_sector"
            test -f "$'+'{sd_blob_name}"
            sudo dd if="$'+'{target_file}" of="$'+'{sd_blob_name}" bs=4M iflag=fullblock oflag=seek_bytes seek=$((start_sector * 512)) conv=notrunc,sparse status=progress'''.replace("$'+'{","$"+"{"))
s=s.replace('losetup -d "$'+'{loop_dev}"\n\tloop_dev=""','true # no loop device used to write partitions\n\tloop_dev=""')
p.write_text(s)
# Retain ample free space for SSH-based development on a 16GB or larger card.
s=p.read_text().replace('rootfs_size=$((rootfs_size + (rootfs_size / 10)))','rootfs_size=$((rootfs_size + (rootfs_size / 5) + 2048))')
p.write_text(s)
for name in ['nv_tegra/nv-apply-debs.sh','tools/jetson-disk-image-creator.sh']:
    dest=out/'vendor-patched'/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(bsp/name,dest)
print('BSP_PREPARED')