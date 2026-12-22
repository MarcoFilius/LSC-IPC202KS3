from pathlib import Path
import subprocess, tempfile, os
import unittest

class EnrollmentCommitTest(unittest.TestCase):
 def test_backup_commit_and_failure_paths(self):
  for reset in (False, True):
   with self.subTest(reset=reset): self.check_backup_commit(reset)

 def check_backup_commit(self, reset):
  root=Path(__file__).resolve().parents[1]; script=(root/'sd/enroll/hostapd').read_text(); body=script.split('# Owner explicitly approved persistent settings commit after v0.3 succeeded.',1)[1]; body=body.replace('/etc/config','${LIVE}').replace("'${LIVE}'","'${LIVE}'")
  # Preserve awk matching by using a target variable: the fake proc and df expose
  # the device's real mountpoint text, while filesystem operations go to a sandbox.
  body=body.replace('$2=="${LIVE}"','$2=="/etc/config"').replace('$NF=="${LIVE}"','$NF=="/etc/config"').replace('/proc/mounts','"$BASE/mounts"')
  for scenario in ('success','drift','rename_failure','after_credential_failure'):
   with tempfile.TemporaryDirectory() as td:
    base=Path(td);live=base/'live';t=base/'ram';sd=base/'sd';[p.mkdir() for p in (live,t,sd)]
    original=bytes(range(256))*8; candidate=original[:192]+b'c'*128+original[320:]; sw=b'::config:other=7\n:config:other=7\nconfig:other=7\n' if reset else b'[config]\nother=7\n'; swc=b'[config]\nother=7\n\nbool_has_config_wifi = 1\n'
    (live/'_ht_encrypt.bin').write_bytes(original);(live/'_ht_sw_settings.ini').write_bytes(sw)
    for n,b in [('enc.original',original),('enc.candidate',candidate),('sw.original',sw),('sw.candidate',swc)]: (t/n).write_bytes(b)
    (base/'mounts').write_text('tmpfs /etc/config tmpfs rw 0 0\n')
    mock=base/'bb';mock.write_text('''#!/bin/sh
  cmd="$1"; shift
  case "$cmd" in
  pidof) exit 1;;
  sync) exit 0;;
  umount) printf 'jffs2 /etc/config jffs2 rw 0 0\\n' > "$BASE/mounts"; if [ "$SCENARIO" = drift ]; then printf x >> "$LIVE/_ht_sw_settings.ini"; fi; exit 0;;
  df) printf 'Filesystem 1K-blocks Used Available Use%% Mounted on\\n/dev/mock 256 32 224 12%% /etc/config\\n';exit 0;;
  mv) if [ "$SCENARIO" = rename_failure ] && [ "$3" = "$LIVE/_ht_encrypt.bin" ]; then exit 1;fi; if [ "$SCENARIO" = after_credential_failure ] && [ "$3" = "$LIVE/_ht_sw_settings.ini" ]; then exit 1;fi;;
  esac
  exec "$cmd" "$@"
  ''');mock.chmod(0o755)
    env=dict(os.environ,BASE=str(base),LIVE=str(live),T=str(t),SD=str(sd),BB=str(mock),SCENARIO=scenario,SW_REPAIRED=str(int(reset)))
    pre='''#!/bin/sh
  INTENT="$SD/ENROLL_COMMIT_STARTED.TXT";BACKUP="$SD/PRIVATE_BACKUP_v04"; RAM=1
  RAM_OVERLAY=1
  ram_mounted(){ return 0; }
  sha(){ sha256sum "$1" | awk '{print $1}'; }
  fail(){ printf 'RESULT=FAIL REASON=%s PHASE=%s\\n' "$1" "$PHASE"; exit 12; }
  poweroff_wait(){ exit 0; }
  '''
    # First comment tail started with plain text; drop the remainder of that line.
    body2=body.split('\n',1)[1]
    ret=subprocess.run(['sh','-s'],input=pre+body2,text=True,capture_output=True,env=env)
    if scenario=='success':
     assert ret.returncode==0 and 'RESULT=SUCCESS' in ret.stdout,(scenario,ret.returncode,ret.stdout,ret.stderr)
     assert (live/'_ht_encrypt.bin').read_bytes()==candidate and (live/'_ht_sw_settings.ini').read_bytes()==swc
     assert ('SW_FORMAT_REPAIR_COMMITTED=1' in ret.stdout) == reset
    elif scenario=='drift':
     assert ret.returncode==12 and 'live_config_changed_during_trial' in ret.stdout, (scenario,ret.stdout,ret.stderr)
     assert (live/'_ht_encrypt.bin').read_bytes()==original and not (sd/'ENROLL_COMMIT_STARTED.TXT').exists()
    elif scenario=='rename_failure':
     assert ret.returncode==12 and 'credential_rename' in ret.stdout,(scenario,ret.stdout,ret.stderr)
     assert (live/'_ht_encrypt.bin').read_bytes()==original and (live/'_ht_sw_settings.ini').read_bytes()==sw
    else:
     assert ret.returncode==12 and 'flag_rename' in ret.stdout,(scenario,ret.stdout,ret.stderr)
     assert (live/'_ht_encrypt.bin').read_bytes()==candidate and (live/'_ht_sw_settings.ini').read_bytes()==sw
    assert (sd/'PRIVATE_BACKUP_v04'/'ht_encrypt.original').read_bytes()==original and (sd/'PRIVATE_BACKUP_v04'/'ht_sw_settings.original').read_bytes()==sw
    print(scenario,'PASS')
