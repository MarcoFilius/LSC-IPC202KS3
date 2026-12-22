# v0.9.1 public release candidate

## Evidence on the tested physical camera

- Exact retail article SI L25501 / 3203092.4, firmware bundle/version/hash in README. Firmware build date 25 August 2025, confirmed by original app and SquashFS metadata.
- Public credential-free preparation tool, generated private AP marker, and SD identification all worked after factory reset. The AP rewrite happens in stock firmware before our compatibility check; the caveat remains.
- Factory reset caused the stock sectionless software INI to contain 21 canonical settings and 42 identical leading-colon aliases; there were no orphans, conflicting values, duplicate exact keys, or recognized configured/binding flags. The repaired RAM baseline reconstructed the complete original byte-for-byte. The reset-trial rc2 then achieved stable association, main and sub RTSP in VLC, and verified native credential roundtrip with all other encrypted slots unchanged.
- Reset-enroll rc1 verified the original private backup, normalized candidate, unchanged non-Wi-Fi settings, both persistent file readbacks, and `SW_FORMAT_REPAIR_COMMITTED=1`/`RESULT=SUCCESS`. The owner confirmed two SD-less full cold boots both connected and pinged. No cloud enrollment was performed.
- Earlier private v0.9.0 workflow: native dual RTSP (H.265 main/H.264 sub, and both H.264), 10 FPS on sub, local NTP and correct local OSD timezone, reboot with SD retained settings, native authenticated ONVIF discovery and both profiles in ODM, wrong-password rejection. Image/audio tuning is experimental; extreme brightness caused exposure pulsing.

## Remaining verification

The integrated v0.9.1 candidate consolidates the physically tested reset trial and enrollment scripts with the preparation-tool acknowledgment option and stricter standard INI validation. Its exact integrated package has passed host tests; it should be retested, especially stored-mode control after reset enrollment, NTP/timezone and optional ONVIF, before labeling it stable. Public generated marker behavior has been physically tested on this unit; other hardware/firmware and recovery from interrupted writes remain unverified. No full traffic audit or native authentication security audit has been performed. Do not factory-reset a working camera merely to test; use a compatible spare when possible.

## Host tests

`python3 -m unittest discover -s tests -v`: public marker validator, private staging and both explicit confirmations, compatibility check, original and reset INI guards, exact alias roundtrip, native config mapping, backup-first persistent commit and failure simulation for both formats, integrity and privacy checks. Optional `verify_patches.py` checks the native enrollment helper and all 16 exact media variants against an owner-supplied original executable. Host tests use synthetic files or an explicitly supplied private original; they are not ARM emulation, flash interruption tests, a security audit or actual camera driver tests.

## Maintainer release checklist

- [x] Generated private AP marker and identification tested on the compatible camera after factory reset.
- [x] Factory-reset RAM-only streaming, persistent enrollment and two SD-less cold boots demonstrated.
- [ ] Retest integrated public v0.9.1 package, stored-mode control after reset, and optional NTP/ONVIF.
- [ ] Choose a license for our original scripts/docs; confirm distribution expectations before publishing. No license selected in the source draft. Never include vendor firmware, keys or original images.
- [ ] Review source, run host tests; optionally verify native patch variants from own original app.
- [ ] Check `git status` before publishing. No generated private directories, credential files, logs, firmware, SD image, native cache, unique identifiers or backups.
- [ ] Publish/tag as a release candidate, not a universal or stable firmware release. Use exact compatibility gates and report limitations.
- [ ] Track other exact models/firmware hashes separately; do not add bypass flags.
