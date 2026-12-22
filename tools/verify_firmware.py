#!/usr/bin/env python3
"""Read-only offline identity check of a privately extracted original anyka_ipc."""
import argparse
import hashlib
from pathlib import Path
from prepare_sd import ANYKA_SHA256, BUNDLE, VERSION

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('anyka_ipc', type=Path)
p.add_argument('--bundle-file', type=Path, required=True, help='Private extracted /usr/share/BUNDLE')
p.add_argument('--version-file', type=Path, required=True, help='Private extracted /usr/share/VERSION')
a = p.parse_args()
try:
    with a.anyka_ipc.open('rb') as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    match = (h.hexdigest() == ANYKA_SHA256 and a.bundle_file.read_text().rstrip('\n') == BUNDLE and a.version_file.read_text().rstrip('\n') == VERSION)
    print('ANYKA_SHA256='+h.hexdigest())
    print('OFFLINE_IDENTITY_MATCH='+str(int(match)))
    print('Run the live identification stage as well before enrolling or patching.')
except (OSError, UnicodeError) as e:
    p.exit(2, f'Unable to verify: {e}\n')
raise SystemExit(0 if match else 1)
