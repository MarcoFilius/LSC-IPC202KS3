"""Probe control flow on synthetic files; never execute on a real device."""
from pathlib import Path
import subprocess, tempfile, os, sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import prepare_sd as prep

class IdentifyTests(unittest.TestCase):
 def test_exact_firmware_and_mismatch(self):
  for scenario,expected in [('ok','COMPATIBLE'),('bad_version','INCOMPATIBLE'),('bad_bundle','INCOMPATIBLE'),('bad_hash','INCOMPATIBLE'),('bad_copy','AP_COPY_MISMATCH'),('bad_marker','INVALID_MARKER'),('bad_mount','INCOMPATIBLE_MOUNTS'),('no_root','INCOMPATIBLE')]:
   with self.subTest(scenario=scenario), tempfile.TemporaryDirectory(dir=ROOT.parent) as tmp:
    p=Path(tmp);sd=p/'sd';sd.mkdir();wlan=p/'wlan0';wlan.mkdir()
    marker=prep.generate_marker()
    if scenario=='bad_marker': marker+=b'unknown=1\n'
    (sd/'_ht_ap_mode.conf').write_bytes(marker);(p/'hostapd.conf').write_bytes(b'different' if scenario=='bad_copy' else marker)
    (sd/'ap-marker.awk').write_bytes((ROOT/'tools/ap-marker.awk').read_bytes())
    (p/'bundle').write_text('OTHER' if scenario=='bad_bundle' else prep.BUNDLE)
    (p/'version').write_text('other' if scenario=='bad_version' else prep.VERSION)
    (p/'app').write_bytes(b'fake application')
    (p/'status').write_text('Uid:\t'+('1000' if scenario=='no_root' else '0')+'\t0\n')
    (p/'mounts').write_text('dev /mnt vfat rw 0 0\ndev /tmp '+('ext4' if scenario=='bad_mount' else 'tmpfs')+' rw 0 0\ndev /etc/config jffs2 rw 0 0\n')
    bb=p/'bb';bb.write_text('#!/bin/sh\nif [ "$1" = sha256sum ] && [ "$2" = "$FIXTURE/app" ]; then if [ "$SCENARIO" = bad_hash ]; then printf "%064d  %s\\n" 0 "$2"; else printf "%s  %s\\n" "'+prep.ANYKA_SHA256+'" "$2"; fi; exit 0; fi\n[ "$1" = sync ] && exit 0\nexec "$@"\n');bb.chmod(0o755)
    s=(ROOT/'sd/identify/hostapd').read_text()
    for key,val in {'BB=/bin/busybox':'BB='+str(bb),'SD=/mnt':'SD='+str(sd),'/proc/mounts':str(p/'mounts'),'/proc/self/status':str(p/'status'),'/usr/share/BUNDLE':str(p/'bundle'),'/usr/share/VERSION':str(p/'version'),'/usr/bin/anyka_ipc':str(p/'app'),'/etc/config/hostapd.conf':str(p/'hostapd.conf'),'/sys/class/net/wlan0':str(wlan),'while :; do "$BB" sleep 30; done':'exit 0'}.items(): s=s.replace(key,val)
    ret=subprocess.run(['sh','-c',s],env=dict(os.environ,FIXTURE=str(p),SCENARIO=scenario),capture_output=True,text=True)
    self.assertEqual(ret.returncode,0,ret.stderr)
    log=(sd/'FIRMWARE_CHECK.TXT').read_text()
    self.assertIn('RESULT='+expected+'\n',log)
    if scenario=='ok':prep.check_report(sd/'FIRMWARE_CHECK.TXT')
    else:
     with self.assertRaises(ValueError):prep.check_report(sd/'FIRMWARE_CHECK.TXT')
