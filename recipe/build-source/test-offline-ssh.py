#!/usr/bin/env python3
import json, os, pathlib, stat, subprocess, time
r=pathlib.Path('/work/Linux_for_Tegra/rootfs')
o=pathlib.Path('/output')
key=pathlib.Path('/work/jetmax-offline-testkey')
auth=r/'home/jetmax/.ssh/authorized_keys'
original=auth.read_bytes()
proc=None
def run(*args,**kw):return subprocess.run(args,check=True,**kw)
(r/'run/sshd').mkdir(parents=True,exist_ok=True)
for name,minor in [('null',3),('zero',5),('random',8),('urandom',9)]:
    p=r/'dev'/name
    if not p.exists():os.mknod(p,stat.S_IFCHR|0o666,os.makedev(1,minor))
if not key.exists():run('ssh-keygen','-t','ed25519','-N','','-f',str(key),stdout=subprocess.DEVNULL)
try:
    auth.write_bytes(original.rstrip()+b'\n'+key.with_suffix('.pub').read_bytes())
    run('chroot',str(r),'ssh-keygen','-A',stdout=subprocess.DEVNULL)
    run('chroot',str(r),'/usr/sbin/sshd','-t')
    with (o/'evidence/offline-sshd.log').open('w') as log:
        proc=subprocess.Popen(['chroot',str(r),'/usr/sbin/sshd','-D','-e','-p','2222','-o','ListenAddress=127.0.0.1','-o','PidFile=/run/sshd-offline.pid'],stdout=log,stderr=log)
        time.sleep(2)
        test=subprocess.run(['ssh','-T','-i',str(key),'-p','2222','-o','StrictHostKeyChecking=no','-o','UserKnownHostsFile=/work/jetmax-test-known-hosts','-o','BatchMode=yes','-o','ConnectTimeout=15','jetmax@127.0.0.1',"id -un && sudo -n true && python3 --version && . /opt/ros/humble/setup.sh && python3 -c 'import rclpy; print(\"RCLPY_IMPORT_OK\")'"],capture_output=True,text=True,timeout=90)
        (o/'evidence/offline-ssh-login.txt').write_text(test.stdout+test.stderr)
        assert test.returncode==0,(test.returncode,test.stdout,test.stderr)
        assert 'jetmax' in test.stdout and 'Python 3.10' in test.stdout and 'RCLPY_IMPORT_OK' in test.stdout
finally:
    auth.write_bytes(original);auth.chmod(0o600)
    if proc is not None:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
    for p in (r/'etc/ssh').glob('ssh_host_*'):p.unlink()
    for p in [r/'run/sshd-offline.pid',r/'root/.bash_history',r/'home/jetmax/.bash_history']:
        if p.exists():p.unlink()
print('OFFLINE_SSH_KEY_LOGIN_SUDO_PYTHON_RCLPY_PASS')