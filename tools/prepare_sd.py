#!/usr/bin/env python3
"""Prepare private SD staging folders; no network, raw disk access or deletes."""
import argparse
import os
import re
import secrets
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = 'HT_IPC202KS3_GMI_TUYA_AK3918EV330'
VERSION = '6.2023.126.1351'
ANYKA_SHA256 = '86a515a89a702005bc4b29f7506e0554b7484b2014cbe0ad37dd928c32b608a9'
FIXED = {
    'interface': 'wlan0', 'ctrl_interface': '/tmp/hostapd',
    'ignore_broadcast_ssid': '0', 'wmm_enabled': '1',
    'ht_capab': '[SHORT-GI-20]', 'macaddr_acl': '0', 'auth_algs': '1',
    'wpa_pairwise': 'TKIP CCMP', 'rsn_pairwise': 'CCMP',
    'channel': '1', 'hw_mode': 'g', 'ieee80211n': '1', 'wpa': '2', 'wpa_key_mgmt': 'WPA-PSK',
}
REQUIRED_REPORT = {
    'HOOK_ENTERED': '1', 'ROOT_CONFIRMED': '1', 'BUNDLE': BUNDLE,
    'VERSION': VERSION, 'ANYKA_SHA256': ANYKA_SHA256,
    'BUILD_MATCH': '1', 'ANYKA_MATCH': '1', 'AP_MARKER_VALID': '1',
    'AP_CONFIG_MATCHES_MARKER': '1', 'EXPECTED_MOUNTS': '1',
    'WLAN0_PRESENT': '1', 'RESULT': 'COMPATIBLE', 'POWER_OFF_REMOVE_SD': '1',
}


def inside(path, base):
    return path == base or base in path.parents


def validate_marker(data):
    if len(data) > 1024 or b'\r' in data or b'\x00' in data:
        raise ValueError('AP marker invalid size or line endings (LF required)')
    try:
        lines = data.decode('ascii').split('\n')
    except UnicodeError:
        raise ValueError('AP marker must be ASCII') from None
    if lines[-1] == '':
        lines.pop()
    parsed = {}
    for line in lines:
        k, sep, v = line.partition('=')
        if not sep or k in parsed:
            raise ValueError('AP marker has invalid or duplicate directive')
        parsed[k] = v
    if set(parsed) != set(FIXED) | {'ssid', 'wpa_passphrase'}:
        raise ValueError('AP marker keys do not match supported stock structure')
    if any(parsed[k] != v for k, v in FIXED.items()):
        raise ValueError('AP marker fixed directives do not match supported stock structure')
    if not re.fullmatch(r'[A-Za-z0-9_.@+-]{1,32}', parsed['ssid']):
        raise ValueError('AP marker SSID uses unsupported characters or length')
    if not re.fullmatch(r'[A-Za-z0-9_.@+-]{8,63}', parsed['wpa_passphrase']):
        raise ValueError('AP marker passphrase uses unsupported characters or length')
    return data


def generate_marker():
    # A unique, privately generated fallback AP name and 192-bit password.
    # These are NOT the Wi-Fi network credentials and are never printed.
    data = {}
    for key, value in FIXED.items():
        data[key] = value
        if key == 'rsn_pairwise':
            data['ssid'] = 'LSC-local-' + secrets.token_hex(4)
            data['wpa_passphrase'] = secrets.token_hex(24)
    return validate_marker(('\n'.join(f'{k}={v}' for k, v in data.items()) + '\n').encode('ascii'))


def check_report(path):
    if not path.is_file() or path.stat().st_size > 32768:
        raise ValueError('Copy a valid FIRMWARE_CHECK.TXT from this camera to the private directory first')
    values = {}
    for line in path.read_text(encoding='ascii').splitlines():
        k, sep, v = line.partition('=')
        if sep and k in REQUIRED_REPORT:
            if k in values:
                raise ValueError('Duplicate compatibility report field')
            values[k] = v
    if values != REQUIRED_REPORT:
        raise ValueError('Compatibility report is incomplete or does not match the supported build')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', choices=['identify', 'trial', 'enroll', 'control'])
    p.add_argument('--private-dir', required=True, type=Path, help='Private working folder OUTSIDE the repository; not the SD card')
    p.add_argument('--ack-ap-rewrite', action='store_true', help='Acknowledge the stock boot hook overwrites the AP config before our verification')
    p.add_argument('--original-ap-config', type=Path, help="Optional private original AP config from THIS camera only (first identify preparation)")
    p.add_argument('--confirm-persistent-write', action='store_true', help='Required to stage the one-shot persistent Wi-Fi enrollment')
    p.add_argument('--confirm-reset-format-repair', action='store_true', help='Enrollment only: acknowledge persistent repair of exact duplicate reset aliases; original backed up')
    args = p.parse_args()
    private = args.private_dir.expanduser().resolve()
    try:
        if inside(private, ROOT) or inside(ROOT, private):
            raise ValueError('Choose a separate private folder outside the repo (not a parent of the repo)')
        if not args.ack_ap_rewrite:
            raise ValueError('Read the AP side-effect warning and pass --ack-ap-rewrite to acknowledge it')
        if args.stage == 'enroll' and not args.confirm_persistent_write:
            raise ValueError('Read enrollment risks and pass --confirm-persistent-write to stage the one-shot commit')
        if args.confirm_persistent_write and args.stage != 'enroll':
            raise ValueError('--confirm-persistent-write is only allowed with enroll')
        if args.confirm_reset_format_repair and (args.stage != 'enroll' or not args.confirm_persistent_write):
            raise ValueError('--confirm-reset-format-repair requires enroll and --confirm-persistent-write')
        marker = private / 'ap-marker.private.conf'
        stage = private / (args.stage + '-SD')
        if stage.exists() or stage.is_symlink():
            raise ValueError('Staging folder already exists. Keep it private; move it aside manually before rebuilding.')
        if args.stage != 'identify':
            check_report(private / 'FIRMWARE_CHECK.TXT')
            if not marker.is_file():
                raise ValueError('Prepare identification and retain its private AP marker first')
        if args.original_ap_config and (args.stage != 'identify' or marker.exists()):
            raise ValueError('--original-ap-config is only for first identify preparation')
        if marker.exists():
            data = validate_marker(marker.read_bytes())
        elif args.stage == 'identify':
            data = validate_marker(args.original_ap_config.read_bytes()) if args.original_ap_config else generate_marker()
            private.mkdir(parents=True, exist_ok=True, mode=0o700)
            with marker.open('xb') as f:
                f.write(data)
            try:
                marker.chmod(0o600)
            except OSError:
                pass
        else:
            raise ValueError('Missing private AP marker')
        source = ROOT / 'sd' / ('control' if args.stage == 'trial' else args.stage)
        stage.mkdir(mode=0o700)
        for f in source.iterdir():
            if not f.is_file() or f.is_symlink():
                raise ValueError('Unexpected source tree content')
            target = stage / ('camera.conf' if f.name == 'camera.conf.example' else f.name)
            shutil.copyfile(f, target)
        (stage / '_ht_ap_mode.conf').write_bytes(data)
        if args.stage == 'trial':
            c = stage / 'camera.conf'
            s = c.read_text(encoding='utf-8').replace('mode=stored', 'mode=sd', 1).replace('#ssid=YOUR_WIFI', 'ssid=YOUR_WIFI', 1).replace('#password=YOUR_PASSWORD', 'password=YOUR_PASSWORD', 1)
            c.write_bytes(s.encode('utf-8'))
        if args.stage == 'enroll':
            (stage / 'ENROLL_CONFIRM.TXT').write_bytes(b'I_UNDERSTAND_PERSISTENT_WIFI_WRITE\n')
            if args.confirm_reset_format_repair:
                (stage / 'RESET_FORMAT_CONFIRM.TXT').write_bytes(b'I_UNDERSTAND_PERSISTENT_SW_FORMAT_REPAIR\n')
        # FAT32 itself has no useful per-file Unix permissions; protect the card physically.
        for f in stage.iterdir():
            try:
                f.chmod(0o700 if f.name in ('hostapd', 'onvif-start.sh') else 0o600)
            except OSError:
                pass
        print(f'Prepared {stage}')
        print('Copy the contents to a clean FAT32 card; do not copy this folder itself.')
        if args.stage in ('trial', 'enroll'):
            print('Set your actual SSID and password in this private camera.conf before boot.')
        if args.stage == 'trial':
            print('Keep the trial SD inserted for local media; persistent enrollment is optional.')
        if args.stage == 'enroll':
            if args.confirm_reset_format_repair:
                print('Persistent format repair explicitly acknowledged; exact original will be backed up first.')
            else:
                print('If the RAM trial repaired reset aliases, re-stage with --confirm-reset-format-repair before booting.')
        if args.stage == 'control':
            print('Default: use stored Wi-Fi, NTP off, UTC, ONVIF disabled. Edit privately as needed.')
        print('Do not publish the staging directory, private marker, credentials, backups or logs.')
    except (OSError, UnicodeError, ValueError) as e:
        p.exit(2, f'STOP: {e}\n')


if __name__ == '__main__':
    main()
