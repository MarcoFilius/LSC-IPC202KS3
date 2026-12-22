# Setup: identify → RAM-only streaming (optional: persistent enrollment and stored control)

Follow this on your own camera, with WAN access blocked. **Do not use the method on a cloud-bound device or an unverified variant.** See the AP-rewrite and recovery warnings below. An SD-only boot hook is still a stock configuration rewrite; it is not a completely read-only device operation.

## 0. Prepare a private staging folder

Obtain the repository source archive, extract it, install Python 3 if necessary, and open a terminal in the repo root. Use your own folder **outside** the repo, not the physical SD card. The following Windows PowerShell examples work with the Python launcher:

```powershell
$private = '../lsc-private'
py -3 .\tools\prepare_sd.py identify --private-dir "$private" --ack-ap-rewrite
```

On Linux/macOS, substitute `python3 tools/prepare_sd.py` and `--private-dir ../lsc-private` for each example. On Windows, install Python 3 if `py -3 --version` fails. Run each command from the repo root. `../lsc-private` is a sibling directory, not `sd/` in the repository; the tool prints the absolute generated path. Keep it outside the repository and off GitHub.

**Stock AP side effect:** the vendor's `service.sh` copies the SD `_ht_ap_mode.conf` into `/etc/config/hostapd.conf` before executing our SD hook. This precedes all firmware guards. If you already have the original AP config from *this device*, back it up privately and prefer an exact copy; supply it on the first preparation:

```powershell
py -3 .\tools\prepare_sd.py identify --private-dir "$private" --ack-ap-rewrite --original-ap-config "C:\path\to\your-private-hostapd.conf"
```

This is optional, not an instruction to borrow a donor camera's configuration. With no original AP file, the tool generates a unique private fallback AP SSID and strong random WPA2 password. It reuses that marker for later stages. The generated marker was physically validated on the tested board after factory reset at identification, RAM trial and persistent enrollment; its persisted AP side effect still must be accepted by proceeding. An AP configuration backup created after the hook would not contain the pre-hook original. Keep any existing original separately. If this risk is unacceptable, stop and do not insert an SD card. Do not publish either AP marker. The private AP password is not your LAN Wi-Fi password.

### Why the AP marker does not control LAN Wi-Fi

The SD marker is needed because the stock firmware's AP-mode boot path copies the file and invokes the SD `hostapd` script. Its `ssid` and `wpa_passphrase` values are the camera's own WPA2 access-point settings (a network the camera could host), not the router/AP to which the camera joins. Stock writes those values to `/etc/config/hostapd.conf` before our hook. They can change the name/password of a future stock fallback/setup AP and overwrite the old AP file; they do not configure station Wi-Fi or enroll the camera.

The project validates that the AP marker has the supported stock structure and that its bytes match the file copied by stock. This guard replaces the earlier private fixed-file SHA-256 check; the particular generated SSID/passphrase do not enter any patch calculation or native Wi-Fi encryption. The actual LAN Wi-Fi SSID/password come from `[wifi]` of the private `camera.conf`. RAM trial and one-shot persistent enrollment independently use the native encrypted-store records in `/etc/config/_ht_encrypt.bin` and the `bool_has_config_wifi` flag in `/etc/config/_ht_sw_settings.ini`. Media hardware settings and ONVIF credentials are also separate. In control `mode=stored`, there is no Wi-Fi credential write; the AP marker copy is still the separate stock boot side effect.

The generated AP credential workflow therefore does not change the media/enrollment algorithms, and the generated marker worked on the tested camera; this does not remove the stock rewrite caveat. Reusing an exact privately backed-up AP file from the same camera avoids intentionally changing its contents. Do not rerun enrollment on a camera already enrolled just to test the AP marker.

The tool refuses to overwrite an existing stage directory. To regenerate, manually move the previous directory aside inside the private workspace; do not delete recovery backups. Do not mix an old generated package with changed source files.

| Stage | Generated directory (relative to repo root) |
|---|---|
| Identify | `../lsc-private/identify-SD/` |
| RAM-only streaming | `../lsc-private/trial-SD/` |
| Optional one-shot enrollment | `../lsc-private/enroll-SD/` |
| Optional stored Wi-Fi control | `../lsc-private/control-SD/` |

**Never copy the raw repository `sd/` folders.** `_ht_ap_mode.conf` is generated privately, not checked into Git. If it is missing, the stock boot hook will not run.

### SD handling for all stages

- Use a reliable FAT32 microSD card supported by your camera. Back up the card and use a clean root; do not mix stages or copy the outer wrapper folder. Do not format a drive you haven't identified as the SD card. Do not include stock firmware update files, `.bin` images, factory/tuning flags, other hooks, or the Git repository itself.
- Copy the **contents** of the prepared `*-SD` directory to the card root. `_ht_ap_mode.conf` and `hostapd` must be at the root beside the required files. Windows can hide filename extensions; ensure no accidental `.txt` suffix. Edit generated `camera.conf` in plain text, UTF-8 without BOM (LF or CRLF; enrollment parser expects exact key names).
- Always power the camera off before inserting/removing a card. Do not interrupt a persistent commit. Keep the network WAN-blocked throughout.

## 1. Identify the exact firmware

If you have previously extracted the stock app partition from **your own** device, you can first run the read-only verifier without booting an SD hook:

```powershell
py -3 .\tools\verify_firmware.py "C:\private\anyka_ipc" --bundle-file "C:\private\BUNDLE" --version-file "C:\private\VERSION"
```

Or inspect SHA-256 using `Get-FileHash` (PowerShell) or `sha256sum` (Linux). Compare the bundle, version and executable hash in the README. A match does not replace the live stage.

Copy `../lsc-private/identify-SD/` contents (`_ht_ap_mode.conf`, `ap-marker.awk`, `hostapd`) onto the card, boot, wait at least one minute, power off, and inspect `FIRMWARE_CHECK.TXT`. This stage deliberately holds normal startup; no ping is expected. It does not patch the app or enroll Wi-Fi. The report must include all of the following (exact values):

```text
HOOK_ENTERED=1
ROOT_CONFIRMED=1
BUNDLE=HT_IPC202KS3_GMI_TUYA_AK3918EV330
VERSION=6.2023.126.1351
ANYKA_SHA256=86a515a89a702005bc4b29f7506e0554b7484b2014cbe0ad37dd928c32b608a9
BUILD_MATCH=1
ANYKA_MATCH=1
AP_MARKER_VALID=1
AP_CONFIG_MATCHES_MARKER=1
EXPECTED_MOUNTS=1
WLAN0_PRESENT=1
RESULT=COMPATIBLE
POWER_OFF_REMOVE_SD=1
```

If the hook does not run, no result appears, or the build differs, **stop**. No forced compatibility override. Copy the report to the private directory's root (`$private\FIRMWARE_CHECK.TXT`, not inside `identify-SD`). The preparation utility will check these fields before staging any other stage. The live runtime checks are still authoritative; a copied report cannot make incompatible hardware supported. The exact version/hash combination is the identifier, even if you have no retail packaging.

## 2. RAM-only local Wi-Fi and RTSP (quick start complete)

Use this on an isolated WPA2-Personal LAN with DHCP enabled. This is a complete streaming installation and may be left in the camera for regular operation. No persistent enrollment is required. If the device is already locally configured with the wanted credentials, you can skip this RAM trial and enrollment and proceed to stored-mode control after identification (as long as cloud-bind status is clear).

```powershell
py -3 .\tools\prepare_sd.py trial --private-dir "$private" --ack-ap-rewrite
```

Edit the private `trial-SD/camera.conf`, using your own credentials:

```ini
[wifi]
mode=sd
ssid=YOUR_WIFI
password=YOUR_PASSWORD
```

Replace both placeholders. SSID 1–32 printable ASCII bytes; WPA2 password 8–63 printable ASCII characters excluding double quote and backslash. No quotation marks around values. For this trial leave ONVIF disabled and image settings stock. NTP is off by default; optionally set it to your trusted LAN NTP host (see configuration reference).

Copy just the `../lsc-private/trial-SD/` contents to the clean FAT32 card. Boot, wait a few minutes, find the actual camera MAC/IP from your AP association list and DHCP leases, and confirm stable ping and both RTSP streams. Reserve your own address if desired. Inspect `LOCAL_BOOT.TXT` for `NATIVE_CREDENTIAL_ROUNDTRIP=1`, `RAM_WIFI_SETTINGS_READY=1`, and both listeners. The media application is an SD-backed patched copy; Wi-Fi settings themselves are in a RAM overlay and won't persist across SD-less boots. The stock AP marker write is the separate exception explained earlier.

**Stop here for quick local RTSP:** keep the trial SD installed and use `rtsp://CAMERA_IP:88/videoMain` and `rtsp://CAMERA_IP:89/videoSub`. The trial uses the same media/control script as the stored-mode stage. Edit its time/ONVIF settings when desired, using the [configuration reference](configuration.md); NTP is off by default, so the embedded timestamp may remain at the firmware's year-2000 initial clock until you configure a local NTP source.

Do **not** proceed to persistent enrollment if this trial fails. Correct the private config and test again. Do not share the private card or log unredacted IPs and secrets.

### Factory-reset configuration repair

On the tested build, the stock factory-reset script deletes `_ht_sw_settings.ini`. The native sectionless serializer and empty-section reload can produce equivalent `config:key`, `:config:key`, and `::config:key` lines. We observed 21 canonical settings and 42 exactly matching aliases after a reset. The trial recognizes this narrow form, rejects duplicates, orphans, conflicts, malformed or bound status, and verifies it can reconstruct the exact original serialization before making a normal `[config]` RAM copy. `SW_FORMAT=flat_config_prefix_repaired`, `SW_FORMAT_ROUNDTRIP=1` and `SW_NORMALIZATION_TARGET=RAM_ONLY` record the repair. Physical Wi-Fi and both RTSP streams worked with this fix. The persistent file remains unchanged by the RAM trial. Do not try to repair an unrecognized format by bypassing the guard.

## 3. Optional: persistent native Wi-Fi enrollment (one time)

Only for a camera that is currently unconfigured and unbound (including the tested reset state), after the above RAM test succeeds. **This intentionally modifies persistent settings**. Keep WAN blocked, stable power, ample free SD space and a reliable card throughout. Read the recovery section before committing.

```powershell
py -3 .\tools\prepare_sd.py enroll --private-dir "$private" --ack-ap-rewrite --confirm-persistent-write
```

If the successful trial reported `SW_FORMAT=flat_config_prefix_repaired`, explicitly authorize the additional persistent format repair when preparing enrollment instead:

```powershell
py -3 .\tools\prepare_sd.py enroll --private-dir "$private" --ack-ap-rewrite --confirm-persistent-write --confirm-reset-format-repair
```

This adds `RESET_FORMAT_CONFIRM.TXT`; it is required only when the exact, verified reset format needs repair. All 21 canonical setting lines are retained, and only identical aliases are collapsed. The byte-for-byte original is backed up before commit. Unknown/mixed or conflicting data and configured/bound status are refused; do not create an override marker or retry a failed commit.

Edit the private `enroll-SD/camera.conf`, only the two tested values (no `mode` key in this stage):

```ini
[wifi]
ssid=CHANGE_ME
password=CHANGE_ME
```

The staging tool creates the separate `ENROLL_CONFIRM.TXT` acknowledgment (and `RESET_FORMAT_CONFIRM.TXT` only when explicitly requested). The runtime verifies it before any credential writes. This stage uses the native encrypted-store operations on a RAM copy, independently decrypts/readbacks both records and preserves all other records and identity flags. It backs up **the actual pre-commit** `_ht_encrypt.bin` and `_ht_sw_settings.ini` privately to SD, verifies them, then stages and renames both candidate files on JFFS2 (Wi-Fi records first, configured flag last). It never writes raw flash, changes cloud binding, or installs firmware. The original Anyka executable stays unchanged.

Copy only the `../lsc-private/enroll-SD/` contents to a clean FAT32 root; leave the generated acknowledgment file(s). Boot and keep the power on for **at least three minutes**. There is deliberately **no Wi-Fi or RTSP startup** on this boot. The hook remains paused even if it completes. Power off before removing the card. Do not initiate the same commit again: the one-shot intent, backup and log prevent repetition on the same card. Never clear those markers to retry an uncertain operation.

Confirm these success indicators in `ENROLL_COMMIT.TXT`:

```text
ROOT_CONFIRMED=1
BUILD_MATCH=1
ANYKA_MATCH=1
AP_MARKER_VALID=1
PERSISTENT_WRITE_CONFIRMED=1
NATIVE_CREDENTIAL_ROUNDTRIP=1
OTHER_30_SLOTS_UNCHANGED=1
PRIVATE_BACKUP_VERIFIED=1
LIVE_ORIGINAL_REVERIFIED=1
COMMIT_INTENT_SYNCED=1
STAGED_CANDIDATES_VERIFIED=1
CREDENTIAL_COMMIT_VERIFIED=1
WIFI_FLAG_COMMIT_VERIFIED=1
PERSISTENT_READBACK_VERIFIED=1
RESULT=SUCCESS
PROBE_COMPLETE=1
POWER_OFF_REMOVE_SD=1
```

For reset-format repair, also require `SW_FORMAT_ROUNDTRIP=1`, `PERSISTENT_SW_FORMAT_REPAIR_CONFIRMED=1`, `SW_FORMAT_REPAIR_COMMITTED=1`, and `OTHER_SW_SETTINGS_UNCHANGED=1`. Keep the actual original raw file backup; the canonical form is committed together with the Wi-Fi configured flag, not as a separate flash operation.

### Verify SD-less enrollment

Preserve `PRIVATE_BACKUP_v04/`, `ENROLL_COMMIT.TXT` and the intent marker **privately** (not in the repo). Only after all success lines are present, cold boot without the SD card, with WAN blocked. The stock native Wi-Fi service should associate and obtain a DHCP lease; a ping should persist. Repeat one more full power-off, SD-less cold boot. Stock RTSP is not guaranteed without the local-control SD. The camera may make a stock pairing sound or blink its LED; a working local connection is what matters.

If either cold boot fails, do not repeat the persistent write. Check AP association vs DHCP separately; preserve evidence and backups. For already-enrolled devices use the control package's `mode=stored`, or `mode=sd` for temporary credentials, rather than trying to overwrite persistent settings with this one-shot tool.

## 4. Optional: ongoing local control using stored Wi-Fi

```powershell
py -3 .\tools\prepare_sd.py control --private-dir "$private" --ack-ap-rewrite
```

Copy `../lsc-private/control-SD/` contents, using a clean FAT32 root after backing up the enrollment card. `camera.conf` defaults to stored Wi-Fi, no NTP, UTC, H.265 main/H.264 sub, 15/10 fps, stock image tuning and ONVIF off. Set your LAN NTP address and desired timezone. Use the complete [config reference](configuration.md); never duplicate INI sections. Boot and verify both streams, local time and stable reboot. Keep the SD card inserted whenever using the local media features. Then, if wanted, set both codecs to H.264 and enable native ONVIF with your private username and password ([client guide](clients.md)).

The control script constructs and verifies one of 16 exact executable variants from the device's live original app, caches it on SD and bind-mounts it over the original in RAM/SD. It does not install firmware. The native media processes use RAM config overlays. Existing `LSC_LOCAL_WORK/` is a private cache, not a firmware update file. No cache cleanup is necessary for routine reboot; for version changes power off, privately back up the old contents, and use only files from the new stage.

## Recovery / failure handling

- A malformed INI, compatibility mismatch, integrity or preflight failure intentionally pauses stock startup and logs `RESULT=FAIL`. Power off before removing the card. On control-stage trouble restore the last known-working SD package or cold boot without the SD for stock behavior (persistent Wi-Fi may still work). Removing SD cannot undo the vendor AP marker copy or the deliberate enrollment commit.
- If persistent commit failed or was interrupted, preserve **all** private recovery files. The two regular configuration files are separately renamed, not one transaction. No automatic replay, rollback, forced override, raw flash writes or donor-image restore is supplied. Recovery must be device-specific and based on the actual commit phase and private originals; seek assistance and do not post the backup. If the hook never ran, ensure the SD is FAT32 and files are at its root, but do not assume an incompatible camera is safe to probe.
- If optional ONVIF fails, its reason is in `LOCAL_BOOT.TXT`; use `enabled=0` and reboot to keep RTSP only. Never expose an unauthenticated management service to untrusted clients.
- Factory reset was tested on this exact build and may generate the sectionless alias format described above. It is not a full restoration of the manufacturing image and does not guarantee recovery of the original AP configuration. Do not factory-reset a working camera merely to test this procedure.
