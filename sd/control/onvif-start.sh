#!/bin/sh
# One optional native-service startup after RTSP/Wi-Fi/NTP readiness.
# Do not call ht_onvif_service_stop: that would stop native RTSP too.
PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin
LD_LIBRARY_PATH=/lib:/usr/lib:/usr/local/lib
LC_ALL=C
export PATH LD_LIBRARY_PATH LC_ALL
BB=/bin/busybox
T=/tmp/lsc3
LOCAL=/usr/local
PROC=/proc
umask 077
ulimit -c 0
ip=$1
started=0
cfg_bound=0
http_bound=0
status() { printf 'ONVIF_SERVICE_STATE=%s\n' "$1" > "$T/onvif.status.next" && "$BB" mv -f "$T/onvif.status.next" "$T/onvif.status"; }
sha() { out=$("$BB" sha256sum "$1" 2>/dev/null) || return 1; printf '%s' "${out%% *}"; }
ram_mount() { "$BB" awk -v p="$1" '$2==p{fs=$3}END{exit(fs!="tmpfs")}' "$PROC/mounts"; }
listen() { "$BB" awk -v port="$1" '$4=="0A" && $2 ~ (":" port "$") {n++} END{print n+0}' "$PROC/net/tcp"; }
mem() { "$BB" awk '/^MemAvailable:/{print $2;exit}' "$PROC/meminfo"; }
ports_ready() { [ "$(listen 0058)" -ge 1 ] && [ "$(listen 0059)" -ge 1 ]; }
cleanup() {
    # Only processes that were absent before OUR launch. Never touch anyka_ipc,
    # daemon, Wi-Fi, NTP, other mounts, or call the stock service's stop action.
    if [ "$started" = 1 ]; then
        for p in lighttpd wsd_simple_server onvif_notify_server onvif_simple_server device_service media_service events_service; do "$BB" killall -TERM "$p" >/dev/null 2>&1 || :; done
        "$BB" sleep 1
        for p in lighttpd wsd_simple_server onvif_notify_server onvif_simple_server device_service media_service events_service; do "$BB" killall -KILL "$p" >/dev/null 2>&1 || :; done
    fi
    if [ "$http_bound" = 1 ]; then "$BB" umount "$LOCAL/etc/lighttpd.conf" >/dev/null 2>&1 || :; fi
    if [ "$cfg_bound" = 1 ]; then "$BB" umount "$LOCAL/etc/onvif_simple_server.conf" >/dev/null 2>&1 || :; fi
    "$BB" rm -f "$T/onvif.candidate" "$T/onvif.http" "$T/onvif.probe" "$T/onvif.probe.out"
}
abort() { cleanup; status "$1"; exit 0; }
status checking
[ -s "$T/onvif.candidate" ] || abort missing_candidate
# Only RFC1918 IPv4 on the connected WLAN; multicast discovery remains wlan0.
printf '%s\n' "$ip" | "$BB" awk -F. 'NF==4 {for(i=1;i<=4;i++) if($i!~/^(0|[1-9][0-9]?[0-9]?)$/ || $i>255) exit 1; ok=($1==10 || ($1==172 && $2>=16 && $2<=31) || ($1==192 && $2==168)) && $4>0 && $4<255} END{exit !ok}' || abort non_private_ip
[ "$("$BB" awk '/^MemAvailable:/{print $2;exit}' "$PROC/meminfo")" -ge 8000 ] 2>/dev/null || abort low_memory_before_start
ports_ready || abort rtsp_not_ready
[ "$(listen 1F90)" = 0 ] || abort http_port_in_use
for p in lighttpd wsd_simple_server onvif_notify_server onvif_simple_server device_service media_service events_service; do
    if "$BB" pidof "$p" >/dev/null 2>&1; then abort unexpected_native_service; fi
done
# All executables and config files are from the verified original firmware;
# SD contains no copied proprietary service or replacement daemon.
[ "$(sha "$LOCAL/bin/mini_onvif_service.sh")" = 9a0607208df6e3db28e5e3e7553cb7f1d53e01b5ad8768159c0fc237d69ba08d ] || abort launcher_mismatch
[ "$(sha "$LOCAL/bin/lighttpd")" = 75d2dcc7f97ea4d28ab98c23f70db050fa3e9c3ba81b8eb67e94978746c36205 ] || abort lighttpd_mismatch
[ "$(sha "$LOCAL/bin/wsd_simple_server")" = bc1f0fb172af1e2f7ca20791c89527afc6e11d7a304daf4c0d8fefaaf7769e27 ] || abort wsd_mismatch
[ "$(sha "$LOCAL/bin/onvif_notify_server")" = 43d3b7ca2fdd96f162fa0627271155ea4173ee07f8252e01e04a4606c13b6529 ] || abort notify_mismatch
[ "$(sha "$LOCAL/www/onvif/onvif_simple_server")" = 15424e98c82aaecba07ba37cf9342977700f84725e23e8d51ba22a286ddfad3c ] || abort cgi_mismatch
[ "$(sha "$LOCAL/lib/mod_cgi.so")" = 2e5d4b444fa6a4274f70a0c172c0c523ea07de20df246868b3ae43eeb14a460f ] || abort cgi_module_mismatch
[ "$(sha "$LOCAL/etc/onvif_simple_server.conf")" = b8a50f56fe1f30b712e45816b3ad1bc531f41db56b47adf588dca638a87f8be9 ] || abort config_mismatch
[ "$(sha "$LOCAL/etc/lighttpd.conf")" = 00e5ceba1b5e32b3db6894fcc109945a634319e0329ef17c71f86221cd25805a ] || abort http_config_mismatch
for endpoint in device_service media_service events_service; do
    [ "$(sha "$LOCAL/www/onvif/$endpoint")" = 15424e98c82aaecba07ba37cf9342977700f84725e23e8d51ba22a286ddfad3c ] || abort endpoint_mismatch
done
# Hold only 4 connections and 64 KiB requests on this small-RAM camera.
# Bind native HTTP to the camera's associated IPv4 address, not every interface.
{ "$BB" cat "$LOCAL/etc/lighttpd.conf" && printf '\nserver.bind = "%s"\nserver.max-connections = 4\nserver.max-request-size = 64\n' "$ip"; } > "$T/onvif.http" || abort http_config_build
"$BB" mount -o bind "$T/onvif.candidate" "$LOCAL/etc/onvif_simple_server.conf" >/dev/null 2>&1 || abort config_bind
cfg_bound=1
ram_mount "$LOCAL/etc/onvif_simple_server.conf" && "$BB" cmp -s "$T/onvif.candidate" "$LOCAL/etc/onvif_simple_server.conf" || abort config_readback
"$BB" mount -o bind "$T/onvif.http" "$LOCAL/etc/lighttpd.conf" >/dev/null 2>&1 || abort http_bind
http_bound=1
ram_mount "$LOCAL/etc/lighttpd.conf" && "$BB" cmp -s "$T/onvif.http" "$LOCAL/etc/lighttpd.conf" || abort http_readback
# Before opening HTTP to the LAN, exercise the ORIGINAL CGI with a read-only
# unauthenticated GetProfiles request. Its stock SOAP fault is NotAuthorized.
# If native verification is inconclusive, leave ONVIF OFF rather than expose it.
printf '%s' '<?xml version="1.0"?><s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope" xmlns:trt="http://www.onvif.org/ver10/media/wsdl"><s:Header/><s:Body><trt:GetProfiles/></s:Body></s:Envelope>' > "$T/onvif.probe" || abort auth_probe_build
length=$("$BB" wc -c < "$T/onvif.probe")
(
    cd "$LOCAL/www/onvif" || exit 1
    REQUEST_METHOD=POST CONTENT_LENGTH="$length" CONTENT_TYPE=application/soap+xml \
    REQUEST_URI=/onvif/media_service SCRIPT_NAME=/onvif/media_service SCRIPT_FILENAME="$LOCAL/www/onvif/media_service" \
    DOCUMENT_ROOT="$LOCAL/www" GATEWAY_INTERFACE=CGI/1.1 SERVER_PROTOCOL=HTTP/1.1 \
    SERVER_NAME="$ip" SERVER_PORT=8080 REMOTE_ADDR=127.0.0.1 QUERY_STRING= \
    "$BB" timeout 10 "$LOCAL/www/onvif/media_service" < "$T/onvif.probe" > "$T/onvif.probe.out" 2>/dev/null
) || :
"$BB" grep -q 'NotAuthorized' "$T/onvif.probe.out" && ! "$BB" grep -q 'GetProfilesResponse' "$T/onvif.probe.out" || abort native_auth_precheck_failed
"$BB" rm -f "$T/onvif.probe" "$T/onvif.probe.out"
status native_auth_precheck_passed
# Stock config syntax check. No credential strings are ever printed.
"$BB" timeout 10 "$LOCAL/bin/lighttpd" -t -f "$LOCAL/etc/lighttpd.conf" >/dev/null 2>&1 || abort http_config_test_failed
# The vendor launcher sets up /dev/shm then starts the three original services.
# It does not call native media start/stop; these listeners already exist.
started=1
status starting
/bin/sh "$LOCAL/bin/mini_onvif_service.sh" start </dev/null >/dev/null 2>&1 || abort stock_launcher_failed
n=0
while [ "$n" -lt 6 ]; do
    "$BB" sleep 2
    free=$(mem)
    [ "$free" -ge 5000 ] 2>/dev/null || abort low_memory_after_start
    ports_ready || abort rtsp_listener_lost
    if [ "$n" -ge 4 ] && [ "$(listen 1F90)" -lt 1 ]; then abort http_listener_missing; fi
    n=$((n+1))
done
[ "$(listen 1F90)" -ge 1 ] || abort http_listener_missing
status http_listener_ready_auth_unverified
# Continue lightweight checks for one minute; no retries or restarts.
for n in 1 2 3 4 5 6; do
    "$BB" sleep 10
    [ "$(mem)" -ge 5000 ] 2>/dev/null || abort low_memory_after_start
    ports_ready || abort rtsp_listener_lost
    [ "$(listen 1F90)" -ge 1 ] || abort http_listener_lost
done
status http_listener_stable_auth_unverified
exit 0
