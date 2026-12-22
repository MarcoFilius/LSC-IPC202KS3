#!/usr/bin/env python3
"""Verify shipped patch bytes against an owner-supplied original app; no file output."""
import argparse
import hashlib
import itertools
import re
from pathlib import Path
from prepare_sd import ANYKA_SHA256, ROOT

sha = lambda b: hashlib.sha256(b).hexdigest()
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('anyka_ipc', type=Path, help='Private original /usr/bin/anyka_ipc; never a patched cache')
a = p.parse_args()
orig = a.anyka_ipc.read_bytes()
if sha(orig) != ANYKA_SHA256:
    p.exit(2, 'STOP: original executable SHA-256 mismatch\n')
sd = ROOT/'sd/control'
patch = lambda name: (sd/name).read_bytes()
script = (sd/'hostapd').read_text()
for file in sd.glob('*.patch'):
    if sha(file.read_bytes()) not in script:
        p.exit(2, f'STOP: patch checksum missing from loader: {file.name}\n')
for file in ['enroll-main.patch', 'enroll-path.patch']:
    if patch(file) != (ROOT/'sd/enroll'/file).read_bytes():
        p.exit(2, f'STOP: enrollment package patch mismatch: {file}\n')

def write(buf, offset, data):
    if offset < 0 or offset + len(data) > len(buf):
        raise ValueError('Patch out of bounds')
    buf[offset:offset+len(data)] = data

helper = bytearray(orig)
write(helper,779932,patch('enroll-main.patch'))
write(helper,3752392,patch('enroll-path.patch'))
if sha(helper) != '08293ddb175c79f0e4688a22310edde7c8007f2040aefa05cb5fc1defad12b16':
    p.exit(2,'STOP: enrollment helper mismatch\n')
print('Enrollment helper SHA-256 verified')
for tz,osd,audio,tune in itertools.product((0,1), repeat=4):
    data = bytearray(orig)
    rtsp = patch('rtsp-local.patch')
    assert len(rtsp) == 36
    for i,offset in enumerate([773536,773732,774136,774160,774164,778456,781488,781492,781544]):
        write(data,offset,rtsp[4*i:4*i+4])
    if tz: write(data,740992,patch('osd-localtime.patch'))
    if not osd: write(data,745536,patch('osd-disable.patch'))
    if not audio:
        write(data,3683820,patch('rtsp-video-only.patch'))
        write(data,774156,patch('rtsp-video-only.patch'))
    if tune:
        write(data,776240,patch('native-tuning.patch'))
        write(data,781488,patch('native-tuning-call.patch'))
    key=f'{tz}:{osd}:{audio}:{tune}'
    match=re.search(r'^  '+key+r'\) PATCHED=([0-9a-f]{64});;',script,re.M)
    if not match or sha(data)!=match.group(1):
        p.exit(2, f'STOP: media variant {key} mismatch\n')
    print(f'{key} verified')
print('All 16 media variants verified. No executable image saved or modified.')
