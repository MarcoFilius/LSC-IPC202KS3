"""Exercise the actual embedded preflight and candidate code in a fake RAM store.
Synthetic settings only: this is not an ARM/flash or physical camera test.
"""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = b''.join(f'config:test_setting_{i:02d} = 0\n'.encode() for i in range(21))
NORMAL = b'[config]\n' + b''.join(line[7:] for line in CANONICAL.splitlines(keepends=True))

def prefix(data, p):
    return b''.join(p + line for line in data.splitlines(keepends=True))

RESET = prefix(CANONICAL, b'::') + prefix(CANONICAL, b':') + CANONICAL
CONFIRM = b'I_UNDERSTAND_PERSISTENT_SW_FORMAT_REPAIR\n'

class ResetFormatTests(unittest.TestCase):
    def run_preflight(self, stage, raw, *, confirm=False, mode='sd', success=True,
                      candidate=None, reason=None, repaired=False):
        s = (ROOT / 'sd' / stage / 'hostapd').read_text()
        start = s.index('sw_guard() {')
        end = s.index('\nflag=', start) if stage == 'control' else s.index('# Candidate edits occur ONLY', start)
        fragment = s[start:end].replace('/etc/config/_ht_sw_settings.ini', '$T/live.ini')
        start = s.index('# Build SW settings with only one change:') if stage == 'control' else s.index('# Build from the verified baseline;')
        end = s.index('ram_mounted || fail overlay_lost', start)
        candidate_code = s[start:end] if mode == 'sd' else ''
        script = ('BB=bb\nbb() { "$@"; }\nSW_REPAIRED=0\n'
                  'fail() { printf "FAIL=%s\\n" "$1"; exit 12; }\n' + fragment + candidate_code)
        with tempfile.TemporaryDirectory() as td:
            t = Path(td); sd = t / 'sd'; sd.mkdir()
            (t/'sw.original').write_bytes(raw); (t/'live.ini').write_bytes(raw)
            if confirm: (sd/'RESET_FORMAT_CONFIRM.TXT').write_bytes(CONFIRM)
            r = subprocess.run(['sh','-c',script], env=dict(os.environ,T=td,SD=str(sd),WIFI_MODE=mode), capture_output=True)
            self.assertEqual(r.returncode == 0, success, (stage, r.stdout, r.stderr))
            self.assertEqual((t/'live.ini').read_bytes(),raw)
            self.assertEqual((t/'sw.original').read_bytes(),raw)
            if reason: self.assertIn(reason.encode(),r.stdout)
            if candidate is not None: self.assertEqual((t/'sw.candidate').read_bytes(),candidate)
            if repaired:
                self.assertIn(b'SW_FORMAT_ROUNDTRIP=1',r.stdout)
                self.assertIn(b'SW_COLON_ALIAS_ASSIGNMENTS=42',r.stdout)
                self.assertIn(b'SW_ALIAS_VALUE_MISMATCHES=0',r.stdout)
                if stage == 'enroll': self.assertIn(b'PERSISTENT_SW_FORMAT_REPAIR_CONFIRMED=1',r.stdout)
            self.assertNotIn(b'test_setting_',r.stdout)  # diagnostics never print any key/value rows

    def test_exact_reset_and_original_formats(self):
        for stage in ('control','enroll'):
            with self.subTest(stage=stage):
                self.run_preflight(stage, RESET, confirm=True, candidate=NORMAL+b'\nbool_has_config_wifi = 1\n', repaired=True)
                self.run_preflight(stage, NORMAL, candidate=NORMAL+b'\nbool_has_config_wifi = 1\n')
                self.run_preflight(stage, CANONICAL, confirm=True,candidate=NORMAL+b'\nbool_has_config_wifi = 1\n')
                self.run_preflight(stage,CANONICAL+b'config:bool_has_config_wifi = 0\n',confirm=True,candidate=NORMAL+b'bool_has_config_wifi = 1\n')
        self.run_preflight('control',NORMAL+b'bool_has_config_wifi = 1\n',mode='stored')

    def test_refuses_unconfirmed_persistent_repair(self):
        self.run_preflight('enroll',RESET,success=False,reason='reset_format_repair_not_confirmed')
        self.run_preflight('control',RESET,mode='stored',success=False,reason='unexpected_sw_config_use_sd_trial')

    def test_rejects_malformed_or_ambiguous_formats(self):
        invalid = [b'', b'not an ini\n', RESET+b':config:unknown = 1\n',
                   RESET.replace(b'::config:test_setting_00 = 0',b'::config:test_setting_00 = 1'),
                   RESET+b':config:test_setting_00 = 0\n',
                   RESET+b'config:bool_has_bind_service = 1\n',
                   RESET+b':config:bool_has_bind_service = 1\n',
                   RESET+b'config:bool_has_bind_service = true\n',
                   RESET+b'config:bool_has_config_wifi = true\n',
                   RESET+b'config:Bool_has_bind_service = 1\n',
                   RESET+b'config:bad = x\\\n', RESET+b'config:bad = x\x00\n',
                   RESET+b'config:bad = x\r\n', RESET+b'config:bad = x',
                   b'[config]\nbool_has_bind_service = 1\n',
                   b'[config]\nconfig:bool_has_bind_service = 1\n',
                   b'[config]\nBool_has_bind_service = 1\n',
                   b'[config]\nother=0\nother=1\n',
                   b'other=1\n[config]\n',
                   b'[config]\nother=x\\\nbool_has_bind_service = 1\n']
        for stage in ('control','enroll'):
            for i,raw in enumerate(invalid):
                with self.subTest(stage=stage,case=i): self.run_preflight(stage,raw,confirm=True,success=False)
        for raw in (RESET+b'config:bool_has_config_wifi = 1\n', NORMAL+b'bool_has_config_wifi = 1\n'):
            self.run_preflight('enroll',raw,confirm=True,success=False)

if __name__ == '__main__': unittest.main()
