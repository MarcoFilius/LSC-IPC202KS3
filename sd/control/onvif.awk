# First input: validated private settings. Second: SHA-verified stock ONVIF INI.
# Retain native profile names/URLs and native event definitions. No shell/eval.
FNR==NR {
    p=index($0,"="); if(p>0) a[substr($0,1,p-1)]=substr($0,p+1)
    next
}
/^#user=admin$/ {
    print "user=" a["onvif.username"]; users++; next
}
/^#password=admin$/ {
    print "password=" a["onvif.password"]; passwords++; next
}
/^model=/ {print "model=IPC202KS3"; next}
/^firmware_ver=/ {print "firmware_ver=6.2023.126.1351"; next}
/^adv_enable_media2=/ {print "adv_enable_media2=0"; next}
/^adv_fault_if_set=/ {print "adv_fault_if_set=1"; next}
/^adv_fault_if_unknown=/ {print "adv_fault_if_unknown=1"; next}
/^ptz=/ {print "ptz=0"; next}
/^scope=onvif:\/\/www.onvif.org\/Profile\/T$/ {next}
/^name=Profile_0$/ {pfx="main"; profiles++; print; next}
/^name=Profile_1$/ {pfx="sub"; profiles++; print; next}
/^width=/ {split(a[pfx ".resolution"],r,"x"); print "width=" r[1]; widths++; next}
/^height=/ {split(a[pfx ".resolution"],r,"x"); print "height=" r[2]; heights++; next}
/^type=H264$/ {print "type=H264"; types++; next}
/^audio_encoder=/ {print "audio_encoder=" (a["audio.rtsp_enabled"]=="1"?"G711":"NONE"); next}
/^audio_decoder=/ {print "audio_decoder=NONE"; next}
{print}
END {
    if(a["onvif.state"]!="ready" || length(a["onvif.username"])<1 || length(a["onvif.password"])<12 || a["main.codec"]!="h264" || a["sub.codec"]!="h264" || users!=1 || passwords!=1 || profiles!=2 || widths!=2 || heights!=2 || types!=2) exit 1
}
