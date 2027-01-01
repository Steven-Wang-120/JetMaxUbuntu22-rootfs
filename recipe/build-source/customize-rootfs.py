import hashlib,json,os,pathlib,shutil,subprocess,uuid
out=pathlib.Path('/output'); root=pathlib.Path('/work/Linux_for_Tegra/rootfs')
def write(path,content,mode=0o644):
    d=root/path.lstrip('/'); d.parent.mkdir(parents=True,exist_ok=True)
    if d.is_symlink(): d.unlink()
    d.write_text(content); d.chmod(mode)
def run(*args): subprocess.run(['chroot',str(root),*args],check=True)
# SSID credential is converted to WPA2's derived PSK, never printed to logs.
ssid='REDACTED_SSID'
psk=hashlib.pbkdf2_hmac('sha1',ssid.encode(),ssid.encode(),4096,32).hex()
write('/etc/NetworkManager/system-connections/jetmax-wifi.nmconnection',
f'[connection]\nid=jetmax-wifi\nuuid={uuid.uuid4()}\ntype=wifi\nautoconnect=true\nautoconnect-priority=100\nautoconnect-retries=0\n\n[wifi]\nmode=infrastructure\nssid={ssid}\nhidden=true\ncloned-mac-address=permanent\n\n[wifi-security]\nkey-mgmt=wpa-psk\npsk={psk}\n\n[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\n',0o600)
write('/etc/NetworkManager/system-connections/jetmax-ethernet.nmconnection',
f'[connection]\nid=jetmax-ethernet\nuuid={uuid.uuid4()}\ntype=ethernet\nautoconnect=true\n\n[ethernet]\n\n[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\n',0o600)
ssh=root/'home/jetmax/.ssh';ssh.mkdir(mode=0o700,parents=True,exist_ok=True);ssh.chmod(0o700)
key=out/'build-source/authorized_keys'
shutil.copy2(key,ssh/'authorized_keys');(ssh/'authorized_keys').chmod(0o600)
run('chown','-R','jetmax:jetmax','/home/jetmax')
write('/etc/NetworkManager/conf.d/10-jetmax.conf','[main]\nplugins=keyfile\ndns=systemd-resolved\n[device]\nwifi.scan-rand-mac-address=no\n[connection]\nwifi.powersave=2\n')
for src,dest in [('firstboot.sh','usr/local/sbin/jetmax-firstboot'),('resize-rootfs.sh','usr/local/sbin/jetmax-resize-rootfs'),('jetmax-firstboot.service','etc/systemd/system/jetmax-firstboot.service'),('jetmax-resize-rootfs.service','etc/systemd/system/jetmax-resize-rootfs.service')]:
    d=root/dest;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(out/'build-source'/src,d);d.chmod(0o755 if src.endswith('.sh') else 0o644)
# No robot applications or hardware control services are installed or enabled.
run('systemctl','set-default','multi-user.target')
run('systemctl','enable','ssh','NetworkManager','systemd-resolved','systemd-timesyncd','avahi-daemon','jetmax-firstboot.service','jetmax-resize-rootfs.service')
run('systemctl','disable','NetworkManager-wait-online.service')
run('systemctl','mask','nv-oem-config.service','oem-config.service','nvgetty.service','serial-getty@ttyTHS1.service','nv-l4t-bootloader-config.service')
# Hold BSP versions so generic apt upgrades cannot replace board-specific boot pieces.
package_lines=subprocess.check_output(['chroot',str(root),'dpkg-query','-W','-f=${binary:Package}\t${db:Status-Status}\n','nvidia-l4t-*'],text=True).splitlines()
pkgs=[line.split('\t')[0] for line in package_lines if line.endswith('\tinstalled')]
if pkgs: run('apt-mark','hold',*pkgs)
for d in (root/'etc/ssh').glob('ssh_host_*'): d.unlink()
write('/etc/machine-id','')
d=root/'var/lib/dbus/machine-id'
if d.exists() or d.is_symlink():d.unlink()
d.symlink_to('/etc/machine-id')
d=root/'etc/resolv.conf'
if d.exists() or d.is_symlink():d.unlink()
d.symlink_to('/run/systemd/resolve/stub-resolv.conf')
for rel in ['.dockerenv','etc/mtab','usr/sbin/policy-rc.d','usr/bin/qemu-aarch64-static']:
    d=root/rel
    if d.exists() or d.is_symlink():d.unlink()
(root/'etc/mtab').symlink_to('/proc/mounts')
for p in ['var/lib/apt/lists','var/cache/apt/archives','tmp','var/tmp']:
    d=root/p
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True,exist_ok=True); d.chmod(0o1777 if p in ['tmp','var/tmp'] else 0o755)
write('/etc/jetmax-image-release',json.dumps({'ubuntu':'22.04','l4t':'32.7.6','target':'jetson-nano-qspi-sd','revision':'300','user':'jetmax','ssid':ssid,'source_commit':'d7c407e314f669432118d9b5a621ecd4ba649d61','robot_services_installed':False},indent=2)+'\n')
print('ROOTFS_CUSTOMIZED_NO_SECRETS_PRINTED')
