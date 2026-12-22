# LSC IPC202KS3 (SI L25501 / 3203092.4) — local camera (SD-only)

Cloud-free local Wi-Fi, native dual RTSP and optional native ONVIF for the **LSC Smart Connect 3 MP camera** with the exact Anyka firmware listed below. Intended for Frigate, other NVRs and VLC; no Home Assistant dependency, cloud account, firmware flashing or replacement media server required.

> **v0.9.1 public release candidate.** The generated private AP marker, firmware identification, RAM-only streaming after factory reset, backup-first persistent Wi-Fi enrollment and two subsequent SD-less cold boots were tested on the physical camera. The earlier private workflow also verified local NTP, OSD timezone and native authenticated ONVIF. The integrated candidate still needs a follow-up stored-mode/NTP/ONVIF retest. See [release status](docs/release-status.md).

## TL;DR — Get local RTSP in two steps

**Supported article:** `SI L25501 / 3203092.4` — 2304 × 1296 (3 MP), firmware built 25 August 2025. Verify the exact firmware even if the retail number matches.

Requirements: a FAT32 microSD card, Python 3, WPA2-Personal Wi-Fi with DHCP, and a camera isolated from the internet. Use your own, unbound camera.

> [!IMPORTANT]
> The stock boot service rewrites the camera's persistent **fallback AP configuration before firmware verification**, even for the RAM-only installation. The public tool generates unique private AP credentials (hardware-tested on this board); if you have the exact original from your own device, you may reuse it instead. This is separate from your LAN Wi-Fi credentials. Read the [AP rewrite and recovery warning](docs/installation.md) before proceeding. Never try the hook on an unknown model.

Run commands from the **repository root**. On Windows PowerShell, use `py -3` as shown; on Linux/macOS, substitute `python3`. Install Python first if the launcher is unavailable.

### 1. Identify and verify firmware

```powershell
py -3 tools/prepare_sd.py identify --private-dir ../lsc-private --ack-ap-rewrite
```

The tool creates a directory **alongside**, not inside, the repository:

```text
Parent directory/
├── repository/              # source (do not copy sd/)
│   ├── tools/
│   └── sd/
└── lsc-private/             # private generated stages (never publish)
    └── identify-SD/
        ├── _ht_ap_mode.conf
        ├── ap-marker.awk
        └── hostapd
```

- Copy all three files from **`../lsc-private/identify-SD/`** to the root of a clean FAT32 card. Do not copy the repository's `sd/identify/` directory; it lacks the generated AP marker.
- Power off, insert the card, boot, wait at least one minute and power off. No ping is expected during identification.
- Copy the resulting `FIRMWARE_CHECK.TXT` to **`../lsc-private/`** (not into `identify-SD`). Continue only if `RESULT=COMPATIBLE` and all [required identity checks](docs/installation.md#1-identify-the-exact-firmware) pass. The preparation tool independently checks the full report.

### 2. Configure and stream (RAM-only Wi-Fi)

```powershell
py -3 tools/prepare_sd.py trial --private-dir ../lsc-private --ack-ap-rewrite
```

Edit the existing `[wifi]` section in **`../lsc-private/trial-SD/camera.conf`**:

```ini
[wifi]
mode=sd
ssid=YOUR_WIFI
password=YOUR_PASSWORD
```

Replace both placeholders with your own Wi-Fi details. Leave all other settings at the provided defaults for the initial test. Copy the **contents of `../lsc-private/trial-SD/`** to a clean FAT32 card, power off, insert it, and boot. Wait a few minutes; find the camera's IP in your DHCP lease list.

| Stream | URL |
|---|---|
| Main (2304 × 1296, H.265 default) | `rtsp://CAMERA_IP:88/videoMain` |
| Sub (640 × 360, H.264 default) | `rtsp://CAMERA_IP:89/videoSub` |

**That's it.** Keep the trial SD installed for ongoing local streaming. Despite its name, the trial is a full local-control operating mode; it does not need persistent Wi-Fi enrollment. With `mode=sd`, native Wi-Fi records and the configured flag are prepared in RAM on each SD boot. The SD contains plaintext Wi-Fi details, so keep it private. The stock AP rewrite is the separate persistent exception.

If you do not get stable ping and both RTSP streams, stop and inspect `LOCAL_BOOT.TXT`; do not move on to persistent enrollment. The factory-reset fix handles the exact observed duplicate settings aliases in RAM; unknown or conflicting configurations are refused.

## Optional settings: correct time and ONVIF

The default NTP setting is `off`, so the timestamp may initially be in the year 2000. Edit the existing `[time]` section of your generated `camera.conf` to set your own LAN NTP server and timezone; e.g., replace the sample IP below with your actual NTP host:

```ini
[time]
ntp_server=192.168.1.1
timezone=UTC
```

`Europe/Madrid` (CET/CEST) or a supported POSIX TZ string may be used instead of UTC. No public NTP or internet fallback is needed. Ensure the network permits LAN NTP (UDP 123).

For native ONVIF, set `codec=h264` in both existing `[main]` and `[sub]` sections, enable `[onvif]`, and set a private username and password as described in the [configuration reference](docs/configuration.md#onvif). A valid local clock is required. Reboot with the SD in place.

ONVIF endpoint: `http://CAMERA_IP:8080/onvif/device_service` (optional; disabled by default). ONVIF credentials protect the native CGI, **not direct RTSP**. Native RTSP does not implement authentication. Do not expose ports 88, 89 or 8080 to untrusted clients or the internet.

See [Frigate, VLC and ONVIF examples](docs/clients.md) and the [complete configuration reference](docs/configuration.md) for codec, resolution, FPS, bitrate, OSD, image and audio options. Settings are applied at boot; some advanced combinations remain experimental.

## Optional: persistent Wi-Fi enrollment and stored-mode control

Skip this section if the two-step RAM-only streaming setup meets your needs. Use it if you want the camera to join Wi-Fi without the SD card, or do not want LAN Wi-Fi credentials in its daily-use SD configuration.

Only after a successful RAM trial, and only on an unconfigured, unbound camera, prepare the one-shot enrollment package:

```powershell
py -3 tools/prepare_sd.py enroll --private-dir ../lsc-private --ack-ap-rewrite --confirm-persistent-write
```

If your successful trial log contains `SW_FORMAT=flat_config_prefix_repaired`, the stock factory-reset configuration needs an additional persistent formatting repair. Use this command **instead** (after reviewing the [recovery and repair details](docs/installation.md#factory-reset-configuration-repair)):

```powershell
py -3 tools/prepare_sd.py enroll --private-dir ../lsc-private --ack-ap-rewrite --confirm-persistent-write --confirm-reset-format-repair
```

This explicit acknowledgment allows exact duplicate aliases to be collapsed into standard `[config]` form while preserving all canonical settings. Enrollment writes only the two native Wi-Fi records and the configured flag, plus the explicitly authorized reset format repair. The exact original files are backed up. A power cut during the two-file commit can leave a partial state; **read the [full enrollment and recovery procedure](docs/installation.md#3-optional-persistent-native-wi-fi-enrollment-one-time) first.**

- Enter only `ssid` and `password` under `[wifi]` in **`../lsc-private/enroll-SD/camera.conf`** (no `mode` key). Copy the generated `enroll-SD/` contents to a clean card, including the acknowledgment file(s).
- Boot with stable power and wait at least three minutes. No ping or video is expected during the commit boot. Power off, inspect `ENROLL_COMMIT.TXT`, and require all success markers in the guide. Never repeat an uncertain commit; preserve the actual private backups and report. Verify **two SD-less cold boots** both connect to Wi-Fi.
- For ongoing local RTSP with stored Wi-Fi, prepare the control SD (this is not another enrollment):

```powershell
py -3 tools/prepare_sd.py control --private-dir ../lsc-private --ack-ap-rewrite
```

- Copy **`../lsc-private/control-SD/`** contents to a clean card, keep `mode=stored` and configure time/ONVIF as desired. Keep this SD inserted to provide local media. SD-less stock RTSP is not guaranteed by persistent Wi-Fi enrollment alone.

Preparation refuses to overwrite an existing stage. If you need to regenerate a package after updating the repository, move the older generated directory aside privately; do not delete recovery backups, mix stages or copy old scripts over new ones.

## Firmware compatibility (exact build required)

LSC sells multiple models and board revisions. A similar-looking camera, retail article, resolution, or matching version string alone is not sufficient. The tested board identifies itself as:

| Item | Tested camera / firmware |
|---|---|
| Retail article number (owner-confirmed) | `SI L25501 / 3203092.4` |
| Stock main resolution | 2304 × 1296 (2,985,984 pixels, approximately 3 MP) |
| Stock substream resolution | 640 × 360 |
| Firmware build date | 25 August 2025 |
| Firmware bundle (`/usr/share/BUNDLE`) | `HT_IPC202KS3_GMI_TUYA_AK3918EV330` |
| Firmware version (`/usr/share/VERSION`) | `6.2023.126.1351` |
| Original `/usr/bin/anyka_ipc` SHA-256 | `86a515a89a702005bc4b29f7506e0554b7484b2014cbe0ad37dd928c32b608a9` |
| Storage / interface | JFFS2 `/etc/config`, tmpfs `/tmp`, `wlan0`, FAT32 SD |

The firmware date is confirmed by the original app build banner (`Aug 25 2025`, `23:39:13`, timezone not encoded) and original rootfs/app SquashFS creation dates (2025-08-25 UTC). The legacy version string is not a build date. All three live identity checks (bundle, version and original executable hash) must match; there is no override. An offline verifier is available if you have the original firmware extracted from your own device.

## Verification status and limitations

| Feature | Evidence / limitation |
|---|---|
| Public generated AP marker and identification | Tested on exact board after factory reset; stock AP rewrite caveat persists |
| Local RAM-only Wi-Fi and dual RTSP | Tested after factory reset with v0.9.1 reset fix; both VLC streams and stable Wi-Fi |
| Persistent Wi-Fi after reset | Exact duplicate INI repair, backup/readback and two SD-less cold boots verified |
| Local NTP / OSD timezone | Earlier private hardware workflow verified; integrated reset follow-up pending |
| Native ONVIF / WS-Discovery | Earlier hardware test: Media1 H.264 profiles, correct login, wrong-password rejection; integrated reset follow-up pending |
| RTSP authentication | Not implemented by native RTSP server; isolate your LAN |
| Image / audio tuning | Experimental; defaults stock; extreme brightness caused exposure pulsing |

The integrated release candidate has passed host tests but is not a universal firmware or security-audited product. The stock SDK remains present: block internet access and isolate clients; never port-forward RTSP or ONVIF. A same-subnet device may bypass router firewall rules. Factory reset is not a restoration image, and recovery from interrupted commit has not been hardware-tested. Do not factory-reset a working camera merely to test.

## Further documentation and development

- [Full installation, persistent Wi-Fi and recovery](docs/installation.md)
- [Complete camera.conf reference](docs/configuration.md)
- [Frigate, VLC, ONVIF and troubleshooting](docs/clients.md)
- [Native patch evidence](docs/native-patch-notes.txt)
- [Release and test status](docs/release-status.md)
- [Changelog](CHANGELOG.md)
- [Security and reporting](SECURITY.md)

Run host tests on Linux with Python 3, POSIX sh and awk:

```sh
python3 -m unittest discover -s tests -v
```

Optional: `python3 tools/verify_patches.py /path/to/anyka_ipc` verifies all 16 exact media variants and the native helper against your privately extracted original. This project ships minimal architecture/build-specific patch data and scripts, not the vendor executables or firmware images. Do not publish private staging folders, generated marker, `camera.conf`, caches, logs, native identity records, backups or firmware dumps.

Independent community project, not affiliated with LSC, Anyka, Tuya or the firmware vendor. No guarantee for other hardware or safe recovery after interrupted writes. A project license for original scripts/docs has not yet been selected; the maintainer should choose one before distribution. No rights to proprietary firmware are asserted.
