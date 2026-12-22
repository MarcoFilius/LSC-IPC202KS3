# Portable awk subset. All failures emit only a fixed code and optional line.
BEGIN {
    allowed["wifi"]=" mode ssid password "
    allowed["time"]=" ntp_server timezone "
    allowed["main"]=" resolution codec fps gop bitrate max_bitrate rate_control "
    allowed["sub"]=allowed["main"]
    allowed["image"]=" sensor_inverted night_mode status_led day_night brightness contrast sharpness anti_flicker "
    allowed["audio"]=" rtsp_enabled mic_volume speaker_volume "
    allowed["onvif"]=" enabled username password "
    a["onvif.enabled"]="0"
    allowed["osd"]=" enabled date_format time_format "
    a["wifi.mode"]="stored"
    a["time.ntp_server"]="off"
    a["time.timezone"]="UTC"
    a["main.resolution"]="2304x1296"
    a["main.codec"]="h265"
    a["main.fps"]="15"
    a["main.gop"]="30"
    a["main.bitrate"]="768"
    a["main.max_bitrate"]="768"
    a["main.rate_control"]="cbr"
    a["sub.resolution"]="640x360"
    a["sub.codec"]="h264"
    a["sub.fps"]="15"
    a["sub.gop"]="30"
    a["sub.bitrate"]="512"
    a["sub.max_bitrate"]="512"
    a["sub.rate_control"]="vbr"
    a["image.sensor_inverted"]="1"
    a["image.night_mode"]="ir"
    a["image.status_led"]="stock"
    a["image.day_night"]="auto"
    a["image.anti_flicker"]="stock"
    a["image.brightness"]="stock"
    a["image.contrast"]="stock"
    a["image.sharpness"]="stock"
    a["audio.rtsp_enabled"]="1"
    a["audio.mic_volume"]="stock"
    a["audio.speaker_volume"]="stock"
    a["osd.enabled"]="1"
    a["osd.date_format"]="ymd"
    a["osd.time_format"]="24h"
}
{
    sub(/\r$/,"")
    if(NR==1 && substr($0,1,3)==sprintf("%c%c%c",239,187,191)) $0=substr($0,4)
}
/^[ \t]*($|#|;)/ {next}
/^[ \t]*\[[a-z]+\][ \t]*$/ {
    sec=$0
    sub(/^[ \t]*\[/,"",sec)
    sub(/\][ \t]*$/,"",sec)
    if(allowed[sec]=="") {err="unknown_section";line=NR;exit 1}
    if(sections[sec]!=0) {err="duplicate_section";line=NR;exit 1}
    sections[sec]=1
    next
}
{
    eq=index($0,"=")
    if(eq<2 || allowed[sec]=="") {err="invalid_line";line=NR;exit 1}
    key=substr($0,1,eq-1)
    gsub(/^[ \t]+|[ \t]+$/,"",key)
    if(key!~/^[a-z_]+$/ || index(allowed[sec]," " key " ")==0) {err="unknown_key";line=NR;exit 1}
    full=sec "." key
    if(seen[full]!=0) {err="duplicate_key";line=NR;exit 1}
    seen[full]=1
    value=substr($0,eq+1)
    if(full!="wifi.ssid" && full!="wifi.password" && full!="onvif.password") gsub(/^[ \t]+|[ \t]+$/,"",value)
    a[full]=value
}
END {
    if(err!="") {
        print "CONFIG_ERROR=" err
        print "CONFIG_LINE=" line
        exit 1
    }
    mode=a["wifi.mode"]
    if(mode!="stored" && mode!="sd") {print "CONFIG_ERROR=wifi_mode";exit 1}
    if(mode=="sd") {
        ssid=a["wifi.ssid"]
        pass=a["wifi.password"]
        if(length(ssid)<1 || length(ssid)>32 || ssid!~/^[ -~]+$/ || ssid=="CHANGE_ME" || ssid=="YOUR_WIFI") {print "CONFIG_ERROR=wifi_ssid";exit 1}
        if(length(pass)<8 || length(pass)>63 || pass!~/^[ -~]+$/ || (index(pass,"\"") || index(pass,"\\")) || pass=="CHANGE_ME" || pass=="YOUR_PASSWORD") {print "CONFIG_ERROR=wifi_password";exit 1}
    } else {
        if(seen["wifi.ssid"] || seen["wifi.password"]) {print "CONFIG_ERROR=wifi_stored_with_credentials";exit 1}
    }
    v=a["time.ntp_server"]
    if(v!="off") {
        if(split(v,ip,".")!=4) {print "CONFIG_ERROR=ntp_address";exit 1}
        for(i=1;i<=4;i++) {
            if(ip[i]!~/^(0|[1-9][0-9]?[0-9]?)$/ || ip[i]+0>255) {print "CONFIG_ERROR=ntp_address";exit 1}
        }
        local_ip=0
        if(ip[1]==10) local_ip=1
        if(ip[1]==172 && ip[2]>=16 && ip[2]<=31) local_ip=1
        if(ip[1]==192 && ip[2]==168) local_ip=1
        if(!local_ip || ip[4]==0 || ip[4]==255) {print "CONFIG_ERROR=ntp_not_private_host";exit 1}
    }
    v=a["time.timezone"]
    if(v=="UTC") a["time.posix_tz"]="UTC0"
    else if(v=="Europe/Madrid") a["time.posix_tz"]="CET-1CEST,M3.5.0/2,M10.5.0/3"
    else if(length(v)<=80 && v~"^[A-Za-z][A-Za-z0-9+.,:/-]+$" && v~/[0-9]/ && v!~/\.\./) a["time.posix_tz"]=v
    else {print "CONFIG_ERROR=timezone";exit 1}
    for(i=1;i<=2;i++) {
        c="main"
        max=2048
        resolutions=" 2304x1296 1920x1080 1280x720 "
        if(i==2) { c="sub";max=1024;resolutions=" 640x360 320x240 " }
        if(!seen[c ".max_bitrate"]) a[c ".max_bitrate"]=a[c ".bitrate"]
        v=a[c ".resolution"]
        if(v=="" || index(resolutions," " v " ")==0 || v!~/^[0-9]+x[0-9]+$/) {print "CONFIG_ERROR=resolution";exit 1}
        v=a[c ".codec"]
        if(v!="h264" && v!="h265") {print "CONFIG_ERROR=codec";exit 1}
        v=a[c ".rate_control"]
        if(v!="cbr" && v!="vbr") {print "CONFIG_ERROR=rate_control";exit 1}
        v=a[c ".fps"]
        if(v!~/^[1-9][0-9]?$/ || v+0<5 || v+0>15) {print "CONFIG_ERROR=fps";exit 1}
        v=a[c ".gop"]
        if(v!~/^[1-9][0-9]?[0-9]?$/ || v+0<5 || v+0>120) {print "CONFIG_ERROR=gop";exit 1}
        v=a[c ".bitrate"]
        m=a[c ".max_bitrate"]
        if(v!~/^[1-9][0-9]?[0-9]?[0-9]?$/ || m!~/^[1-9][0-9]?[0-9]?[0-9]?$/) {print "CONFIG_ERROR=bitrate";exit 1}
        if(v+0<64 || v+0>max || m+0<v+0 || m+0>max) {print "CONFIG_ERROR=bitrate";exit 1}
        if(a[c ".rate_control"]=="cbr" && v+0!=m+0) {print "CONFIG_ERROR=cbr_bitrate";exit 1}
    }
    v=a["image.sensor_inverted"]
    if(v!="0" && v!="1") {print "CONFIG_ERROR=sensor_inverted";exit 1}
    v=a["image.night_mode"]
    if(v!="ir" && v!="auto") {print "CONFIG_ERROR=night_mode";exit 1}
    v=a["image.status_led"]
    if(v!="stock" && v!="off") {print "CONFIG_ERROR=status_led";exit 1}
    v=a["image.anti_flicker"]
    if(v!="stock" && v!="50" && v!="60") {print "CONFIG_ERROR=anti_flicker";exit 1}
    v=a["image.day_night"]
    if(v!="auto" && v!="day" && v!="night") {print "CONFIG_ERROR=day_night";exit 1}
    if(v!="auto" && a["image.night_mode"]!="ir") {print "CONFIG_ERROR=day_night_requires_ir";exit 1}
    for(i=1;i<=3;i++) {
        k="brightness"
        if(i==2) k="contrast"
        if(i==3) k="sharpness"
        v=a["image." k]
        if(v!="stock" && (v!~/^(0|[1-9][0-9]?|100)$/ || v+0>100)) {print "CONFIG_ERROR=image_level";exit 1}
    }
    v=a["audio.rtsp_enabled"]
    if(v!="0" && v!="1") {print "CONFIG_ERROR=rtsp_audio";exit 1}
    for(i=1;i<=2;i++) {
        k="mic_volume"
        if(i==2) k="speaker_volume"
        v=a["audio." k]
        if(v!="stock" && v!~/^(0|[1-9]|10)$/) {print "CONFIG_ERROR=audio_volume";exit 1}
    }
    v=a["osd.enabled"]
    if(v!="0" && v!="1") {print "CONFIG_ERROR=osd_enabled";exit 1}
    v=a["osd.date_format"]
    if(v!="ymd" && v!="dmy" && v!="mdy") {print "CONFIG_ERROR=date_format";exit 1}
    v=a["osd.time_format"]
    if(v!="24h" && v!="12h") {print "CONFIG_ERROR=time_format";exit 1}
    # Optional ONVIF errors must not disable the working RTSP/Wi-Fi boot.
    # Strict INI structure/duplicate/unknown-key checks above are unchanged.
    v=a["onvif.enabled"]
    a["onvif.state"]="disabled"
    if(v!="0" && v!="1") a["onvif.state"]="invalid_enabled"
    else if(v=="1") {
        a["onvif.state"]="ready"
        u=a["onvif.username"]; p=a["onvif.password"]
        if(length(u)<1 || length(u)>32 || u!~/^[A-Za-z0-9_.-]+$/) a["onvif.state"]="invalid_username"
        else if(length(p)<12 || length(p)>48 || p!~/^[A-Za-z0-9_.@+-]+$/ || p=="YOUR_ONVIF_PASSWORD" || p=="CHANGE_ME_PASSWORD" || p=="YOUR_OWN_UNIQUE_PASSWORD") a["onvif.state"]="invalid_password"
        else if(a["main.codec"]!="h264" || a["sub.codec"]!="h264") a["onvif.state"]="requires_h264"
    }
    if(a["onvif.state"]!="ready") {delete a["onvif.username"]; delete a["onvif.password"]}
    for(k in a) print k "=" a[k]
}
