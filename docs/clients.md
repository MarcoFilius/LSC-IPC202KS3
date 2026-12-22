# Clients and troubleshooting

Use the camera's real DHCP address (replace `CAMERA_IP`). Main and sub RTSP URLs:

```text
rtsp://CAMERA_IP:88/videoMain
rtsp://CAMERA_IP:89/videoSub
```

In VLC, open each network stream and inspect codec/frame rate/resolution. Use whichever transport works for your network/client. RTP audio is optional. RTSP authentication is absent on this exact firmware; username/password in the URI would not protect these listeners. Never expose them to the WAN or an untrusted LAN. Local-only does not imply encryption or access control.

## Frigate / any NVR

The direct RTSP URLs work without ONVIF. Example minimal Frigate input mapping (replace `CAMERA_IP` and integrate with your existing configuration; not a complete Frigate installation):

```yaml
cameras:
  lsc_ipc202ks3:
    ffmpeg:
      inputs:
        - path: rtsp://CAMERA_IP:88/videoMain
          roles:
            - record
        - path: rtsp://CAMERA_IP:89/videoSub
          roles:
            - detect
    detect:
      width: 640
      height: 360
      fps: 5
```

Substream capture FPS is configured in camera.conf (10 by default), distinct from NVR detection FPS. Adjust the NVR resolution to the actual stream. The camera controls codecs; H.264 is a straightforward compatibility choice for the native ONVIF option. H.265 over RTSP is available with ONVIF disabled.

## Native ONVIF (optional)

In control-stage camera.conf, change `codec=h264` under both existing `[main]` and `[sub]` sections, then set the existing `[onvif]` section, replacing placeholders:

```ini
[onvif]
enabled=1
username=YOUR_ONVIF_USER
password=YOUR_ONVIF_PASSWORD
```

Choose a unique 12–48 character password containing only letters, digits and `. _ @ + -` (no spaces/quotes); choose 1–32 character username containing letters, digits, `. _ -`. Do not reuse Wi-Fi credentials. ONVIF starts only after both native RTSP listeners are stable, clock year is valid (set a local NTP server), and sufficient available RAM. Media1 H.264 profiles match both configured RTSP streams. Media2 templates aren't shipped in the stock firmware, so the public candidate conservatively requires both streams H.264 before enabling ONVIF. The stock WS-Discovery daemon uses UDP 3702 on WLAN.

Endpoint `http://CAMERA_IP:8080/onvif/device_service`. A browser GET displaying “HTTP method not supported” is expected; use an ONVIF client (SOAP POST). Discovery and both profiles worked in ONVIF Device Manager on the tested owner camera; correct credentials worked and an incorrect password was rejected. Verify this again on your own device. The PowerShell tool is optional, source-reviewed but not executed end-to-end in the Linux development environment; its correct operation is not required for native ONVIF.

```powershell
Test-NetConnection CAMERA_IP -Port 8080
.\tools\Test-ONVIF.ps1 -Camera CAMERA_IP
```

Enter your private ONVIF credentials when prompted. The script sends read-only Media1 requests, checks no/wrong/correct credentials and lists the two stream URIs. It uses standard WS-Security UsernameToken PasswordDigest over unencrypted HTTP. Do not bypass an organization-managed execution policy; use an existing ONVIF client instead if scripts are blocked. Rejecting wrong credentials is not a comprehensive security audit. Direct RTSP remains unprotected.

### ONVIF startup diagnostic states

- `disabled`: set enabled=1 explicitly when ready.
- `requires_h264`: both codecs must be h264; standard raw RTSP still works.
- `invalid_username` / `invalid_password`: check the format, not a shared password.
- `waiting_for_media`: wait for stable Wi-Fi, both RTSP listeners, local time and memory. Boot observer runs for ~5 minutes.
- `native_auth_precheck_failed`: native CGI did not clearly reject an unauthenticated profile request; intentionally no HTTP service. Do not bypass the guard.
- `http_listener_ready_auth_unverified`/`http_listener_stable_auth_unverified`: native HTTP listener appeared; verify authentication and discovery from the PC. `HTTP8080` and `WSD3702` counts are socket observations, not proof of working protocol/authentication.
- `readiness_timeout`, memory, stock hash, config syntax or listener errors: check local log; disable optional ONVIF and preserve the RTSP working setup. If wrong/no creds are accepted, disable ONVIF and reboot immediately.

ONVIF uses the native CGI server, discovery and event notifier. Stock snapshot handler is not found; snapshot, PTZ, talkback, events, runtime configuration writes and Profile conformance are not verified/supported by this RC. Stock discovery may still list a PTZ scope, while the config sets PTZ off. XML may report hardcoded bitrate/FPS; actual stream properties are authoritative. Reboot after DHCP address changes (HTTP binds to the camera's private IPv4).

## Local time and NTP

Set `[time] ntp_server` to a trusted LAN NTP host IP. NTP uses UDP port 123 (IP protocol 17). Permit request/reply traffic to this host, not arbitrary WAN access. The camera must actually receive responses. Check the router/server capture and ACLs if the video shows year 2000. `NTP_STATE=CLOCK_VALID` indicates a valid sync; correct timezone affects OSD only, system clock remains UTC. If the timestamp is still wrong, wait through retries, review `LOCAL_BOOT.TXT` and verify the NTP server is reachable from LAN. Keep credentials and local addresses private when reporting issues.
