import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import prepare_sd as prep

CONTROL = ROOT/'sd/control'
ENROLL = ROOT/'sd/enroll'
IDENTIFY = ROOT/'sd/identify'


def awk(path, data, *files):
    return subprocess.run(['awk','-f',str(path),*map(str,files)],input=data,capture_output=True)


class PublicTests(unittest.TestCase):
    def test_marker_validator(self):
        marker = prep.generate_marker()
        self.assertEqual(prep.validate_marker(marker),marker)
        self.assertNotEqual(marker,prep.generate_marker())
        self.assertEqual(awk(ROOT/'tools/ap-marker.awk',marker).returncode,0)
        for bad in (marker+b'ssid=duplicate\n',marker+b'unknown=1\n',marker.replace(b'wpa=2',b'wpa=0'),marker.replace(b'interface=wlan0',b'interface=wlan1'),marker.replace(b'rsn_pairwise=CCMP',b'rsn_pairwise=TKIP'),marker.replace(b'\n',b'\r\n'),b'',marker.replace(b'wpa_passphrase=',b'unsupported=')):
            with self.subTest(case=bad[:12]):
                with self.assertRaises(ValueError):prep.validate_marker(bad)
                self.assertNotEqual(awk(ROOT/'tools/ap-marker.awk',bad).returncode,0)
        for folder in (CONTROL,ENROLL,IDENTIFY):
            v=folder/'ap-marker.awk'
            self.assertEqual(v.read_bytes(),(ROOT/'tools/ap-marker.awk').read_bytes())
            self.assertIn(hashlib.sha256(v.read_bytes()).hexdigest(),(folder/'hostapd').read_text())

    def test_staging_workflow(self):
        # Sibling private temporary folder, never a repo source path.
        with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
            private=Path(td)/'private'
            def run(stage,*args):
                return subprocess.run([sys.executable,str(ROOT/'tools/prepare_sd.py'),stage,'--private-dir',str(private),*args],capture_output=True,text=True)
            self.assertNotEqual(run('identify').returncode,0)
            self.assertNotEqual(run('control','--ack-ap-rewrite').returncode,0)
            self.assertEqual(run('identify','--ack-ap-rewrite').returncode,0)
            marker=(private/'ap-marker.private.conf').read_bytes()
            self.assertEqual(marker,(private/'identify-SD/_ht_ap_mode.conf').read_bytes())
            self.assertNotEqual(run('identify','--ack-ap-rewrite').returncode,0)
            self.assertFalse((private/'identify-SD/camera.conf').exists())
            report=private/'FIRMWARE_CHECK.TXT'
            report.write_text('RESULT=COMPATIBLE\n')
            self.assertNotEqual(run('trial','--ack-ap-rewrite').returncode,0)
            report.write_text('\n'.join(f'{k}={v}' for k,v in prep.REQUIRED_REPORT.items())+'\n')
            self.assertEqual(run('trial','--ack-ap-rewrite').returncode,0)
            self.assertNotEqual(run('enroll','--ack-ap-rewrite').returncode,0)
            self.assertNotEqual(run('enroll','--ack-ap-rewrite','--confirm-reset-format-repair').returncode,0)
            self.assertNotEqual(run('control','--ack-ap-rewrite','--confirm-reset-format-repair').returncode,0)
            self.assertEqual(run('enroll','--ack-ap-rewrite','--confirm-persistent-write').returncode,0)
            self.assertEqual(run('control','--ack-ap-rewrite').returncode,0)
            for stage in ['trial','enroll','control']:
                self.assertEqual((private/(stage+'-SD')/'_ht_ap_mode.conf').read_bytes(),marker)
            self.assertIn('mode=sd',(private/'trial-SD/camera.conf').read_text())
            self.assertIn('ssid=YOUR_WIFI',(private/'trial-SD/camera.conf').read_text())
            self.assertEqual((private/'enroll-SD/ENROLL_CONFIRM.TXT').read_text().strip(),'I_UNDERSTAND_PERSISTENT_WIFI_WRITE')
            self.assertFalse((private/'enroll-SD/RESET_FORMAT_CONFIRM.TXT').exists())
            (private/'enroll-SD').rename(private/'enroll-original-SD')
            self.assertEqual(run('enroll','--ack-ap-rewrite','--confirm-persistent-write','--confirm-reset-format-repair').returncode,0)
            self.assertEqual((private/'enroll-SD/RESET_FORMAT_CONFIRM.TXT').read_bytes(),b'I_UNDERSTAND_PERSISTENT_SW_FORMAT_REPAIR\n')
            self.assertEqual((private/'enroll-SD/_ht_ap_mode.conf').read_bytes(),marker)
            self.assertIn('mode=stored',(private/'control-SD/camera.conf').read_text())
            self.assertNotIn('ENROLL_CONFIRM.TXT',[p.name for p in (private/'control-SD').iterdir()])
            self.assertNotEqual(run('control','--ack-ap-rewrite').returncode,0)

    def test_original_marker_reuse(self):
        with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
            private=Path(td)/'private'; original=Path(td)/'original.conf'
            original.write_bytes(prep.generate_marker())
            args=[sys.executable,str(ROOT/'tools/prepare_sd.py'),'identify','--private-dir',str(private),'--ack-ap-rewrite','--original-ap-config',str(original)]
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
            self.assertEqual((private/'identify-SD/_ht_ap_mode.conf').read_bytes(),original.read_bytes())

    def test_control_defaults_and_invalid_options(self):
        cfg=(CONTROL/'camera.conf.example').read_bytes()
        def parse(s):return awk(CONTROL/'config.awk',s)
        r=parse(cfg);self.assertEqual(r.returncode,0,r.stdout)
        a=dict(l.split('=',1) for l in r.stdout.decode().splitlines())
        for k,v in [('wifi.mode','stored'),('time.ntp_server','off'),('time.posix_tz','UTC0'),('sub.fps','10'),('onvif.state','disabled')]:self.assertEqual(a[k],v)
        self.assertNotIn('wifi.password',a);self.assertNotIn('onvif.password',a)
        s=cfg.replace(b'codec=h265',b'codec=h264').replace(b'enabled=0\n#username=YOUR_ONVIF_USER\n#password=YOUR_ONVIF_PASSWORD',b'enabled=1\nusername=testuser\npassword=Synthetic-1234567')
        for changed, expected in [(s,b'onvif.state=ready'),(s.replace(b'Synthetic-1234567',b'short'),b'onvif.state=invalid_password'),(s.replace(b'codec=h264',b'codec=h265',1),b'onvif.state=requires_h264')]:
            r=parse(changed);self.assertEqual(r.returncode,0,r.stdout);self.assertIn(expected,r.stdout)
        for changed in [cfg+b'\n[image]\nbrightness=0\n',cfg.replace(b'fps=10',b'fps=99'),cfg.replace(b'ntp_server=off',b'ntp_server=8.8.8.8')]:
            self.assertNotEqual(parse(changed).returncode,0)

    def test_native_mapping_on_synthetic_ini(self):
        # Public synthetic fixture, not a copied proprietary board INI.
        keys=['sensor_inv','night_mode_def']+[c+'_'+k for c in ('main','sub') for k in ('width','height','fps','goplen','target_kbps','max_kbps','br_mode','enc_out_type')]
        cfg=awk(CONTROL/'config.awk',(CONTROL/'camera.conf.example').read_bytes()).stdout
        with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
            f=Path(td)/'settings';hw=Path(td)/'hardware.ini';f.write_bytes(cfg);hw.write_text('[config]\n'+''.join(k+' = 0\n' for k in keys))
            r=awk(CONTROL/'hardware.awk',None,f,hw);self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn(b'main_width = 2304',r.stdout);self.assertIn(b'sub_fps = 10',r.stdout);self.assertIn(b'main_enc_out_type = 2',r.stdout)
            self.assertNotIn(b'lsc_',r.stdout)

    def test_shell_syntax_hashes_and_privacy(self):
        for folder in [IDENTIFY,ENROLL,CONTROL]:
            script=(folder/'hostapd').read_text()
            subprocess.run(['sh','-n',str(folder/'hostapd')],check=True)
            for required in ('HT_IPC202KS3_GMI_TUYA_AK3918EV330','6.2023.126.1351',prep.ANYKA_SHA256):self.assertIn(required,script)
            for file in folder.iterdir():
                if file.suffix in ('.patch','.awk') or file.name=='onvif-start.sh': self.assertIn(hashlib.sha256(file.read_bytes()).hexdigest(),script,file.name)
            for tag in ('TIME_EOF','OBS_EOF'):
                if f"<<'{tag}'\n" in script:
                    child=script.split(f"<<'{tag}'\n",1)[1].split('\n'+tag+'\n',1)[0]
                    subprocess.run(['sh','-n'],input=child,text=True,check=True)
            self.assertFalse((folder/'_ht_ap_mode.conf').exists());self.assertFalse((folder/'camera.conf').exists())
        subprocess.run(['sh','-n',str(CONTROL/'onvif-start.sh')],check=True)
        self.assertIn('persistent_write_not_confirmed',(ENROLL/'hostapd').read_text())
        for f in ROOT.rglob('*'):
            if not f.is_file() or '__pycache__' in f.parts or '.git' in f.parts:continue
            self.assertFalse(f.name in ('_ht_ap_mode.conf','camera.conf','anyka_ipc','_ht_encrypt.bin','ap-marker.private.conf','FIRMWARE_CHECK.TXT'),f)
            self.assertFalse(f.suffix in ('.bin','.img','.zip','.7z','.pcap'),f)
        self.assertEqual((CONTROL/'enroll-main.patch').read_bytes(),(ENROLL/'enroll-main.patch').read_bytes())
        self.assertEqual((CONTROL/'enroll-path.patch').read_bytes(),(ENROLL/'enroll-path.patch').read_bytes())

if __name__=='__main__':unittest.main()
