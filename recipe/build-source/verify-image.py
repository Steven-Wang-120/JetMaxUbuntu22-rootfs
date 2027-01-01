#!/usr/bin/env python3
import binascii, configparser, hashlib, json, pathlib, struct, subprocess, sys
path=pathlib.Path(sys.argv[1])
assert path.is_file() and str(path.resolve()).startswith('/output/') and path.suffix=='.img'
size=path.stat().st_size
assert size%512==0 and size>1024**3
def header(f,lba):
    f.seek(lba*512); b=f.read(512)
    assert b[:8]==b'EFI PART'
    length,crc=struct.unpack_from('<II',b,12)
    h=bytearray(b[:length]);h[16:20]=b'\0'*4
    assert binascii.crc32(h)&0xffffffff==crc
    current,backup,first,last=struct.unpack_from('<QQQQ',b,24)
    part_lba,count,width,partcrc=struct.unpack_from('<QIII',b,72)
    f.seek(part_lba*512); table=f.read(count*width)
    assert binascii.crc32(table)&0xffffffff==partcrc
    assert current==lba
    return {'lba':current,'backup_lba':backup,'first_usable_lba':first,'last_usable_lba':last},table,width
with path.open('rb') as f:
    mbr=f.read(512);assert mbr[510:512]==b'\x55\xaa' and mbr[450]==0xee
    primary,table,width=header(f,1)
    backup,back_table,back_width=header(f,size//512-1)
    assert primary['backup_lba']==backup['lba'] and backup['backup_lba']==1
    assert table==back_table and width==back_width
parts=[]
for i in range(len(table)//width):
    p=table[i*width:(i+1)*width]
    if p[:16]==b'\0'*16:continue
    start,end,attrs=struct.unpack_from('<QQQ',p,32)
    name=p[56:128].decode('utf-16-le').rstrip('\0')
    assert primary['first_usable_lba']<=start<=end<=primary['last_usable_lba']
    parts.append({'number':i+1,'name':name,'start_lba':start,'end_lba':end,'offset':start*512,'size':(end-start+1)*512})
ordered=sorted(parts,key=lambda p:p['start_lba'])
assert all(a['end_lba']<b['start_lba'] for a,b in zip(ordered,ordered[1:]))
app=next(p for p in parts if p['name']=='APP')
assert app['number']==1 and ordered[-1]['name']=='APP'
required={'APP','LNX','EBT','RP1','DTB','RP4'}
assert required.issubset({p['name'] for p in parts})
expected={}
manifest=subprocess.check_output(['/work/Linux_for_Tegra/tools/nvptparser.py','/output/evidence/signed-flash.xml','sdcard'],text=True)
with path.open('rb') as image_file:
    for line in manifest.splitlines():
        values=dict(item.split('=',1) for item in line.split(';'))
        number=int(values['part_num']); expected[number]=values
        actual=next(p for p in parts if p['number']==number)
        assert actual['name']==values['part_name'] and actual['size']==int(values['part_size'])
        if number==1:continue
        file_name=values['part_file']
        if not file_name:continue
        source=pathlib.Path('/work/Linux_for_Tegra/bootloader/signed')/file_name
        if not source.exists():source=pathlib.Path('/work/Linux_for_Tegra/bootloader')/file_name
        payload=source.read_bytes()
        assert len(payload)<=actual['size']
        image_file.seek(actual['offset']); assert image_file.read(len(payload))==payload
assert len(expected)==len(parts)==14
loop=subprocess.check_output(['losetup','--find','--show','--read-only','--offset',str(app['offset']),'--sizelimit',str(app['size']),str(path)],text=True).strip()
checks={}
def read(name):
    p=subprocess.run(['debugfs','-R','cat '+name,loop],capture_output=True,check=True)
    assert b'File not found' not in p.stderr
    return p.stdout
def stat(name):
    p=subprocess.run(['debugfs','-R','stat '+name,loop],capture_output=True,check=True)
    assert b'File not found' not in p.stderr
    return p.stdout.decode()
try:
    fs=subprocess.run(['e2fsck','-fn',loop],capture_output=True,text=True)
    pathlib.Path('/output/evidence/final-e2fsck.txt').write_text(fs.stdout+fs.stderr)
    assert fs.returncode==0,fs.stdout+fs.stderr
    checks['ext4_full_readonly_fsck']='PASS'
    checks['os_release']=read('/usr/lib/os-release').decode()
    assert 'VERSION_ID="22.04"' in checks['os_release']
    assert 'jetmax:x:' in read('/etc/passwd').decode()
    assert '/bin/bash' in read('/etc/passwd').decode().split('jetmax:x:',1)[1].splitlines()[0]
    key=read('/home/jetmax/.ssh/authorized_keys')
    assert key.strip()==pathlib.Path('/output/build-source/authorized_keys').read_bytes().strip()
    checks['ssh_public_key_sha256']=hashlib.sha256(key).hexdigest()
    for p in ['/etc/NetworkManager/system-connections/jetmax-wifi.nmconnection','/home/jetmax/.ssh/authorized_keys']:
        info=stat(p);assert '0600' in info or '  0600' in info
    info=stat('/etc/NetworkManager/system-connections/jetmax-wifi.nmconnection')
    assert 'User:     0' in info and 'Group:     0' in info
    cfg=configparser.ConfigParser();cfg.read_string(read('/etc/NetworkManager/system-connections/jetmax-wifi.nmconnection').decode())
    assert cfg['connection']['autoconnect']=='true' and cfg['connection']['autoconnect-retries']=='0'
    assert cfg['wifi']['ssid']=='REDACTED_SSID' and 'interface-name' not in cfg['connection']
    expected=hashlib.pbkdf2_hmac('sha1',cfg['wifi']['ssid'].encode(),cfg['wifi']['ssid'].encode(),4096,32).hex()
    assert cfg['wifi-security']['psk']==expected
    checks['wifi']={'ssid':cfg['wifi']['ssid'],'key_management':cfg['wifi-security']['key-mgmt'],'autoconnect':True,'credentials_validated':True,'interface_name_binding':False}
    assert read('/etc/machine-id')==b''
    for name in ['ssh.service','NetworkManager.service','jetmax-firstboot.service','jetmax-resize-rootfs.service']:
        assert 'symlink' in stat('/etc/systemd/system/multi-user.target.wants/'+name)
    assert 'multi-user.target' in stat('/etc/systemd/system/default.target')
    assert '/dev/null' in stat('/etc/systemd/system/nv-oem-config.service')
    assert '/dev/null' in stat('/etc/systemd/system/nvgetty.service')
    assert 'PasswordAuthentication no' in read('/etc/ssh/sshd_config.d/10-jetmax.conf').decode()
    ssh_ls=subprocess.check_output(['debugfs','-R','ls -l /etc/ssh',loop],stderr=subprocess.DEVNULL,text=True)
    assert 'ssh_host_ed25519_key' not in ssh_ls and 'ssh_host_rsa_key' not in ssh_ls
    checks['unique_ssh_keys_at_first_boot']='PASS'
    fw=read('/usr/lib/firmware/iwlwifi-8265-22.ucode')
    assert hashlib.sha256(fw).hexdigest()=='3bb830694ae4334559f601eaa1ca37096c655c7dbbdef7c68cfb47af8c9364a7'
    checks['intel_8265_legacy_firmware']='PASS'
    elf=read('/usr/bin/python3.10');assert elf[:4]==b'\x7fELF' and struct.unpack_from('<H',elf,18)[0]==183
    checks['python_elf_arch']='AArch64'
    release=json.loads(read('/etc/jetmax-image-release'))
    checks['image_release']=release
    status=read('/var/lib/dpkg/status').decode()
    packages={}
    for stanza in status.split('\n\n'):
        d={}
        for line in stanza.splitlines():
            if ': ' in line and not line.startswith(' '): k,v=line.split(': ',1);d[k]=v
        if d.get('Package') in ['ros-humble-ros-base','openssh-server','network-manager','nvidia-l4t-kernel','linux-firmware']:
            assert d.get('Status') in {'install ok installed','hold ok installed'}
            packages[d['Package']]=d.get('Version')
    assert len(packages)==5
    checks['installed_packages']=packages
    boot=read('/boot/extlinux/extlinux.conf').decode()
    assert '/boot/Image' in boot and 'mmcblk0p1' in boot
    checks['boot_config']=boot
finally:
    subprocess.run(['losetup','-d',loop],check=True)
result={'status':'PASS','scope':'OFFLINE_IMAGE_ONLY','image':str(path),'image_size':size,'minimum_card_bytes':size,'gpt_primary_and_backup_crc':'PASS','partitions':parts,'checks':checks,'hardware_boot':'NOT_RUN','physical_disk_writes':False,'arm_motion':'NOT_RUN'}
pathlib.Path('/output/offline-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'PASS','image_size':size,'partition_count':len(parts),'packages':packages,'hardware_boot':'NOT_RUN'},indent=2))