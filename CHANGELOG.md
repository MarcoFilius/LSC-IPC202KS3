# Changelog

## v0.9.1-public-rc

- Physically verified the public generated AP marker and identification stage on the supported exact camera after factory reset.
- Fix stock sectionless INI reset aliases (21 canonical settings, 42 identical leading-colon aliases observed). Strict duplicate/conflict/format guards and byte-for-byte reconstruction before RAM-only normalization; no native media or AES patch changes.
- Optional persistent enrollment restores canonical `[config]` representation only after explicit `--confirm-reset-format-repair`, preserves the exact raw backup, checks all non-Wi-Fi settings, and verifies the commit. The reset-fix enrollment and two SD-less cold boots succeeded on the tested camera.
- Quick start now ends at RAM-only local RTSP; persistent Wi-Fi and stored-mode control are optional. Clarify Windows Python launcher and exact sibling generated staging paths, never copy `sd/` source folders.
- Host tests cover reset aliases, malformed/mixed/conflicting configuration, acknowledgment, unchanged guards, and commit failure simulations. The integrated candidate's stored-mode/ONVIF/NTP follow-up still needs retesting after reset.

## v0.9.0-public-rc (initial public candidate)

- Native v0.9.0 ONVIF, optional Media1 H.264 discovery with authentication and both native RTSP profiles, physically tested in the earlier private package.
- Public credential-free SD preparation: identify, RAM trial, persistent Wi-Fi enrollment, ongoing control.
- Exact firmware bundle, version and original Anyka executable hash checks; private offline verifier and patch reproducibility tools. Document tested article SI L25501 / 3203092.4, native 2304×1296 resolution and verified 2025-08-25 build date. Clarify fallback AP marker vs station Wi-Fi credentials.
- One-shot backup-first persistent enrollment with explicit user acknowledgment and SD-less verification instructions. Native commit implementation retained from physically tested v0.4.
- Public marker structure validation; per-device random/private AP fallback credentials (at this release, awaiting physical validation). No shipped original AP credential or private digest.
- Generic configuration, optional ONVIF, NTP off until owner provides a trusted server, UTC by default; no owner IPs, Wi-Fi credentials, device IDs or firmware images.
- GitHub issue template, host test workflow and installation/recovery/security guides.

## Prior private development

- v0.9.0: native ONVIF discovery, correct/wrong password behavior, both streams on a compatible camera.
- v0.8.1: optional native anti-flicker and image/audio controls; some remain experimental.
- v0.7.2: SD-local native dual streams, local NTP and OSD timezone; 10 FPS substream observed.
- v0.4: native persistent local Wi-Fi enrollment with private backups and SD-less reboot verification.
- v0.3: RAM-only native Wi-Fi trial.
