# Changelog

## v0.9.0-public-rc (unpublished source draft)

- Native v0.9.0 ONVIF, optional Media1 H.264 discovery with authentication and both native RTSP profiles, physically tested in the earlier private package.
- Public credential-free SD preparation: identify, RAM trial, persistent Wi-Fi enrollment, ongoing control.
- Exact firmware bundle, version and original Anyka executable hash checks; private offline verifier and patch reproducibility tools.
- One-shot backup-first persistent enrollment with explicit user acknowledgment and SD-less verification instructions. Native commit implementation retained from physically tested v0.4.
- Public marker structure validation; per-device random/private AP fallback credentials (new workflow awaiting physical validation). No shipped original AP credential or private digest.
- Generic configuration, optional ONVIF, NTP off until owner provides a trusted server, UTC by default; no owner IPs, Wi-Fi credentials, device IDs or firmware images.
- GitHub issue template, host test workflow and installation/recovery/security guides.

## Prior private development

- v0.9.0: native ONVIF discovery, correct/wrong password behavior, both streams on a compatible camera.
- v0.8.1: optional native anti-flicker and image/audio controls; some remain experimental.
- v0.7.2: SD-local native dual streams, local NTP and OSD timezone; 10 FPS substream observed.
- v0.4: native persistent local Wi-Fi enrollment with private backups and SD-less reboot verification.
- v0.3: RAM-only native Wi-Fi trial.
