## TL;DR — Quick start

**Supported camera:** LSC Smart Connect 3MP (2304 × 1296)  
**Article number:** SI L25501 / 3203092.4  
**Firmware date:** 25 August 2025

### Requirements

- FAT32-formatted microSD card
- Python 3
- WPA2 Wi-Fi with DHCP and internet access blocked

Run the following commands from the repository directory. On Windows, use `py -3` instead of `python3` if necessary.

### Important: Where to find the generated SD files

The preparation tool creates a separate `lsc-private` directory alongside
the repository, NOT inside it.

```text
Parent directory/
├── repository/
│   ├── tools/
│   └── sd/
└── lsc-private/
    ├── identify-SD/
    ├── trial-SD/
    ├── enroll-SD/
    └── control-SD/
```

Each stage directory is created when its preparation command is executed.

**Do not copy files directly from the repository's `sd/` directory.**
Always copy the contents of the corresponding generated directory:

| Stage | Generated directory |
|---|---|
| Identify | `../lsc-private/identify-SD/` |
| Trial | `../lsc-private/trial-SD/` |
| Enrollment | `../lsc-private/enroll-SD/` |
| Local control | `../lsc-private/control-SD/` |


The identification package must contain these three files:

- `_ht_ap_mode.conf`
- `ap-marker.awk`
- `hostapd`

If `_ht_ap_mode.conf` is missing, you are likely looking at the source
directory rather than the generated package.

Never upload the `lsc-private` directory to GitHub. It contains private
credentials and may contain device-specific configuration backups.

### 1. Verify firmware compatibility

```sh
python3 tools/prepare_sd.py identify --private-dir ../lsc-private --ack-ap-rewrite
```

- Copy the contents of `identify-SD` to the SD card.
- Boot the camera and wait at least one minute.
- Power off and copy the generated `FIRMWARE_CHECK.TXT` to `../lsc-private/`.
- Only continue if `RESULT=COMPATIBLE`.

### 2. Test Wi-Fi (RAM only)

```sh
python3 tools/prepare_sd.py trial --private-dir ../lsc-private --ack-ap-rewrite
```

- Enter your Wi-Fi credentials in `trial-SD/camera.conf`.
- Copy the stage contents to a clean SD card.
- Boot and verify Wi-Fi connectivity and both RTSP streams.

### 3. Permanently enroll Wi-Fi

```sh
python3 tools/prepare_sd.py enroll --private-dir ../lsc-private --ack-ap-rewrite --confirm-persistent-write
```

- Enter your Wi-Fi credentials in `enroll-SD/camera.conf`.
- Copy the stage contents to a clean SD card.
- Boot and wait at least three minutes.
- Power off and verify `RESULT=SUCCESS` in `ENROLL_COMMIT.TXT`.
- Preserve the private backups.
- Confirm Wi-Fi connectivity after two SD-less cold boots.

This step is only required once. Do not repeat enrollment on an already configured camera.

### 4. Enable local control

```sh
python3 tools/prepare_sd.py control --private-dir ../lsc-private --ack-ap-rewrite
```

- Edit `control-SD/camera.conf` to configure local NTP, timezone, video streams and optional ONVIF.
- Copy the stage contents to a clean SD card.
- Insert the card and boot the camera.
- Keep the SD card inserted during normal operation.

See the [configuration reference](docs/configuration.md) for all available settings.

### Stream URLs

| Service | URL |
|---|---|
| RTSP Main | `rtsp://CAMERA_IP:88/videoMain` |
| RTSP Sub | `rtsp://CAMERA_IP:89/videoSub` |
| ONVIF (optional) | `http://CAMERA_IP:8080/onvif/device_service` |

ONVIF requires both streams to use H.264. RTSP itself does not support authentication.

**No cloud enrollment. No firmware flashing. No additional media server. No Home Assistant dependency.**

> [!IMPORTANT]
> This is a release candidate. The generated private AP configuration has not yet been hardware-tested, and the stock boot service rewrites the AP configuration before firmware verification.
>
> Read the [installation and recovery guide](docs/installation.md) before proceeding. Never publish your private SD files, backups or credentials.


# LSC IPC202KS3 — local camera (SD-only)

Cloudless local Wi-Fi, native dual RTSP and optional native ONVIF for one **exact** Anyka-based firmware build. Intended for Frigate, NVRs, VLC or other LAN clients; no Home Assistant requirement. No replacement firmware or media server is installed.

> **v0.9.0 public release candidate.** The private v0.9.0 camera was physically tested with native ONVIF discovery, both H.264 profiles, correct credentials and rejection of an incorrect password. Persistent local Wi-Fi, SD-less cold boot, native dual RTSP and LAN NTP were also physically tested. The public, credential-free preparation workflow (especially a privately generated AP marker) is new and has **not** been hardware-verified. Test this public candidate before publishing as a stable release. Use only your own camera.

## Compatibility — do not rely on the retail box

LSC sells multiple models and board revisions. A similar-looking camera, the name “2K”, or the same Anyka SoC is insufficient. The one tested board/firmware identifies itself as:

| Item | Exact required value |
|---|---|
| Firmware bundle (`/usr/share/BUNDLE`) | `HT_IPC202KS3_GMI_TUYA_AK3918EV330` |
| Firmware version (`/usr/share/VERSION`) | `6.2023.126.1351` |
| Original `/usr/bin/anyka_ipc` SHA-256 | `86a515a89a702005bc4b29f7506e0554b7484b2014cbe0ad37dd928c32b608a9` |
| Storage / interface | JFFS2 `/etc/config`, tmpfs `/tmp`, `wlan0`, FAT32 SD |

**All three identity checks must match.** The SD identification stage reports them without modifying the executable or reading credentials. The enrollment and control scripts independently repeat the checks before doing anything with native Wi-Fi records or applying a patch. An offline verifier is provided if you already have private extracted firmware files. A matching version string alone is not sufficient. A previously patched SD cache is not the original executable.

## What works

| Feature | Evidence / limitation |
|---|---|
| Local Wi-Fi, no cloud enrollment | Stored native credentials and configured flag; cold boot without SD tested |
| Main and sub RTSP | Native listeners, ports 88 and 89; both streams tested |
| Local NTP and OSD timezone | LAN NTP and timezone tested; configure your own NTP host |
| Native video settings | SD boot-time configuration; substream 10 FPS tested; other ranges/combinations experimental |
| Native ONVIF / WS-Discovery | Opt-in; Media1, both codecs set H.264; discovery and both profiles tested in ONVIF Device Manager |
| ONVIF authentication | Correct login and wrong-password rejection tested; not a security audit |
| RTSP authentication | **Not implemented by native RTSP server.** Its Authorization header handler is a no-op |
| Image / audio tuning | Experimental; brightness request confirmed, extreme setting caused exposure pulsing; default stock |

## Before you start — read this

- Isolate the camera from the internet before powering on. Allow LAN DHCP, local NTP and trusted NVR/client traffic only. No need for Tuya cloud enrollment. The native SDK remains present: no claim of a complete network audit. Same-subnet traffic can bypass router firewall rules; use segmentation/client isolation where needed. Never port-forward 88, 89 or 8080.
- The stock **boot service** copies `_ht_ap_mode.conf` into persistent `/etc/config/hostapd.conf` **before** launching the SD script, so even the identification step may rewrite the fallback AP configuration **before** its firmware check. No code in this project can retroactively prevent that stock side effect. If you have your own original AP configuration from this exact camera, privately reuse it (preferred). Otherwise this tool creates a unique WPA2 AP marker privately; using a generated marker is a new, untested-on-camera part of the public workflow. Do not try this SD hook on an unknown model. Do not proceed if you cannot accept the AP configuration change. There is no automatic way here to recover the pre-hook AP file if you did not already back it up.
- Persistent enrollment is a deliberate write to **two regular configuration files**, not a firmware flash. A power cut during its two-file commit can leave partial state. Save the private backups and never retry a failed/uncertain commit blindly. Only use the one-shot enrollment on an unbound, not-yet-configured camera; the scripts refuse a cloud-bound device or an already configured Wi-Fi flag in enrollment.
- Protect SD and private working folder. They can contain plaintext Wi-Fi/ONVIF passwords, generated AP credentials, device identity records, and a cached vendor application. FAT32 provides no useful per-file confidentiality. Never commit or share the private working directory, firmware dump, original AP marker, backups or generated camera.conf. The source archive includes none of these.

## Installation: four separate SD stages

Follow the [complete installation, enrollment and recovery guide](docs/installation.md). Summary:

1. Identify exact firmware (on SD, or first verify an already extracted original executable offline).
2. Test Wi-Fi in RAM without credential writes (recommended, especially a new device).
3. Run **one-shot backup-first persistent Wi-Fi enrollment**. Power off, remove the enrollment SD, then confirm **two SD-less cold boots** join your LAN.
4. Install the ongoing native local-control SD package with `mode=stored`. Keep the SD in the camera for local RTSP/ONVIF. Configure the local NTP server and timezone; optionally enable ONVIF after H.264 streaming is proven.

The `tools/prepare_sd.py` utility stages these packages in an explicitly specified private folder outside the repo. It does not touch physical disks, download anything or delete existing files. It generates a unique fallback AP marker or accepts your own privately supplied original (validated). Each stage is kept separate, and the previous stage's SD contents must not be mixed with the next.

## Stream URLs

Replace `CAMERA_IP` with the DHCP reservation/lease for **your** camera:

```text
rtsp://CAMERA_IP:88/videoMain
rtsp://CAMERA_IP:89/videoSub
http://CAMERA_IP:8080/onvif/device_service
```

ONVIF is off by default. It requires a valid local clock, available RAM, both codec settings `h264`, an explicit private username and password, and a successful native unauthenticated CGI precheck. An optional service failure should not stop RTSP; it is not an absolute guarantee against native-service faults or OOM. Direct RTSP streams remain unauthenticated even with ONVIF enabled. See [Frigate and ONVIF](docs/clients.md).

## Configuration and development

- [SD setup, persistent Wi-Fi and recovery](docs/installation.md)
- [Complete camera.conf reference](docs/configuration.md)
- [Frigate, VLC, ONVIF and troubleshooting](docs/clients.md)
- [Native patch evidence](docs/native-patch-notes.txt)
- [Release and test status](docs/release-status.md)
- [Changelog](CHANGELOG.md)
- [Security and reporting](SECURITY.md)

Source layout: `sd/identify`, `sd/enroll`, `sd/control` (each is a separate SD payload source); `tools` (offline preparation and verification utilities); `tests` (host-side checks). Patch data is architecture/build-specific and intentionally tiny. Original vendor executables, full images, keys, device identity and owner logs are not included. Do not publish generated SD work or cache directories.

Run portable host tests on Linux using Python 3, POSIX sh and awk:

```sh
python3 -m unittest discover -s tests -v
```

Optional: verify all patched variant hashes from your privately extracted original `anyka_ipc` using `python3 tools/verify_patches.py /path/to/anyka_ipc`. This tool does not write an executable image. `tools/generate_tuning_patch.py` also recreates and checks the project-authored ARM tuning stub.

## Project status and license

Independent community project; not affiliated with LSC, Anyka, Tuya or the firmware vendor. No guarantee of operation on other firmware or safe recovery after interrupted writes. A project license has not yet been selected by the maintainer; choose one before public distribution. No rights to proprietary firmware are asserted. See `docs/release-status.md` for the public RC checklist.
