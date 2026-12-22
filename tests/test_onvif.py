"""Test safe config mapping with a synthetic INI; no stock binary distributed."""
from pathlib import Path
import subprocess, tempfile, unittest
ROOT=Path(__file__).resolve().parents[1]; D=ROOT/'sd/control'
class OnvifTests(unittest.TestCase):
 def test_profiles_and_native_auth_options(self):
  cfg=(D/'camera.conf.example').read_text().replace('codec=h265','codec=h264').replace('enabled=0\n#username=YOUR_ONVIF_USER\n#password=YOUR_ONVIF_PASSWORD','enabled=1\nusername=sample\npassword=Synthetic-1234567')
  fixture='''model=Generic
firmware_ver=0
#user=admin
#password=admin
adv_enable_media2=1
adv_fault_if_set=0
adv_fault_if_unknown=0
scope=onvif://www.onvif.org/Profile/T
name=Profile_0
width=100
height=100
url=rtsp://%s:88/videoMain
type=H264
audio_encoder=G711
audio_decoder=G711
name=Profile_1
width=100
height=100
url=rtsp://%s:89/videoSub
type=H264
audio_encoder=G711
audio_decoder=G711
ptz=1
'''
  for audio in (0,1):
   with self.subTest(audio=audio),tempfile.TemporaryDirectory(dir=ROOT.parent) as tmp:
    p=Path(tmp);settings=p/'settings';stock=p/'stock.ini';stock.write_text(fixture)
    a=subprocess.run(['awk','-f',str(D/'config.awk')],input=cfg.replace('rtsp_enabled=1','rtsp_enabled='+str(audio)),capture_output=True,text=True,check=True);settings.write_text(a.stdout)
    r=subprocess.run(['awk','-f',str(D/'onvif.awk'),str(settings),str(stock)],capture_output=True,text=True,check=True)
    for v in ['user=sample','password=Synthetic-1234567','width=2304\nheight=1296','width=640\nheight=360','ptz=0','adv_enable_media2=0','adv_fault_if_set=1','adv_fault_if_unknown=1','rtsp://%s:88/videoMain','rtsp://%s:89/videoSub']:self.assertIn(v,r.stdout)
    self.assertNotIn('Profile/T',r.stdout);self.assertEqual(r.stdout.count('audio_decoder=NONE'),2);self.assertEqual(r.stdout.count('audio_encoder='+('G711' if audio else 'NONE')),2)
