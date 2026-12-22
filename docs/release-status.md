# v0.9.0 public release candidate

## Tested on the original owner camera

- Exact bundle/version and original executable hash in README.
- Native SD hook using the original AP marker; local Wi-Fi configuration using native encrypted record operations.
- Backup-first one-shot persistent enrollment, successful file readback and subsequent SD-less cold boot; use stable power and private backups.
- Native RTSP main/sub, including H.265 main/H.264 sub and H.264 both; 10 FPS on sub observed in VLC.
- Local NTP response and correct local OSD timezone; reboot with SD retained settings.
- Native ONVIF v0.9.0 using correct local time, H.264 both, validated private ONVIF login; ONVIF Device Manager found the camera, selected both profiles, played streams and rejected an incorrect password.
- Native brightness setting was applied and visually changed exposure; at the extreme it pulsed. Additional image/audio tuning settings are experimental, left stock by default. Not all config combinations are hardware-tested.

## New public packaging — not hardware tested yet

The public source removes all owner configuration, firmware dump, device identity, backups, logs, original AP marker and private network defaults. The original verified media patches and enrollment helper are byte-identical. An AP structure validator replaces the prior device-private fixed marker digest. The new private per-device generated marker, compatibility-probe stage, public preparation tool and explicit persistence acknowledgment are new. Their host tests do **not** substitute for running the public workflow on actual hardware. The original private AP marker can be supplied from one's own device and is accepted by the validator; the generated alternative may still rewrite a device's AP configuration. See the important pre-hook rewrite caveat.

Before first public stable release, test the full identify → RAM trial → persistent enrollment → two cold boots → control → optional ONVIF sequence on a compatible unbound unit, preferably with a spare device and device-specific backup. Do not factory-reset the working development camera just to test enrollment. If no spare is available, mark the public packaging experimental and invite owner-tested compatibility reports; do not claim new marker behavior was physically validated. A no-WAN capture audit, malformed/auth-negative ONVIF checks, long-running resource checks, recovery after interrupted commits and additional hardware variants remain community testing areas.

## What host tests cover

`python3 -m unittest discover -s tests -v`: public marker validator, private staging and confirmation, INI validation, native config mapping using public synthetic fixtures, persistent commit simulation, integrity and privacy checks. Optional `verify_patches.py` checks the native enrollment helper and all 16 exact media variants against an owner-supplied original executable. The ARM image itself is not shipped. Host tests use synthetic files or an explicitly supplied private original; they are not ARM emulation, an authentication audit, flash interruption tests or actual camera driver tests.

## GitHub release checklist for the maintainer

- [ ] Review the new public credential-free marker/identification workflow on actual compatible hardware (using private original marker if available; generated marker remains experimental until tested).
- [ ] Choose a license for our original scripts/docs; confirm distribution expectations before publishing. Do not include vendor firmware, keys or original images. No license selected in this draft.
- [ ] Review source, run host tests; optionally verify patch variants with own original app.
- [ ] Check `git status` before publishing. No generated private directories, credential files, logs, firmware, SD image, native cache, device identifiers or backups.
- [ ] Publish source repository and tag an initial public release candidate, not a universal or stable firmware release. Use the README compatibility gate and report limitations.
- [ ] Keep track of other exact model/firmware hashes separately. Do not add a flag to bypass integrity checks.
