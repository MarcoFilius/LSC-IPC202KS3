# Portable awk transformation; only known native board settings are changed.
NR==FNR {
    p=index($0,"=")
    a[substr($0,1,p-1)]=substr($0,p+1)
    next
}
FNR==1 {
    for(i=1;i<=2;i++) {
        c="main"
        if(i==2)c="sub"
        split(a[c ".resolution"],r,"x")
        v[c "_width"]=r[1]
        v[c "_height"]=r[2]
        v[c "_fps"]=a[c ".fps"]
        v[c "_goplen"]=a[c ".gop"]
        v[c "_target_kbps"]=a[c ".bitrate"]
        v[c "_max_kbps"]=a[c ".max_bitrate"]
        v[c "_br_mode"]=1
        if(a[c ".rate_control"]=="vbr")v[c "_br_mode"]=2
        v[c "_enc_out_type"]=0
        if(a[c ".codec"]=="h265")v[c "_enc_out_type"]=2
    }
    v["sensor_inv"]=a["image.sensor_inverted"]
    v["night_mode_def"]=1
    if(a["image.night_mode"]=="auto")v["night_mode_def"]=0
    v["date_format"]=0
    if(a["osd.date_format"]=="dmy")v["date_format"]=1
    if(a["osd.date_format"]=="mdy")v["date_format"]=2
    # Custom keys are consumed only by the optional local native startup stub.
    # Absence means leave native defaults untouched.
    if(a["image.anti_flicker"]=="50" || a["image.anti_flicker"]=="60") v["lsc_anti_flicker"]=a["image.anti_flicker"]
    if(a["image.day_night"]=="day") v["lsc_day_night"]=1
    if(a["image.day_night"]=="night") v["lsc_day_night"]=2
    for(i=1;i<=3;i++) {
        k="brightness"
        if(i==2) k="contrast"
        if(i==3) k="sharpness"
        if(a["image." k]!="" && a["image." k]!="stock")v["lsc_" k]=a["image." k]
    }
    for(i=1;i<=2;i++) {
        k="mic_volume"
        if(i==2) k="speaker_volume"
        if(a["audio." k]!="" && a["audio." k]!="stock")v["lsc_" k]=a["audio." k]
    }
    v["time_format"]=0
    if(a["osd.time_format"]=="12h")v["time_format"]=1
}
/^[ \t]*\[/ {
    if($0!~/^[ \t]*\[config\][ \t]*\r?$/)bad=1
    section++
}
{
    if($0~/^[ \t]*[A-Za-z0-9_]+[ \t]*=/) {
        key=$0
        sub(/=.*/,"",key)
        gsub(/[ \t]/,"",key)
        if(key in v) {
            seen[key]++
            if(seen[key]!=1 || section!=1)bad=1
            print key " = " v[key]
            next
        }
    }
    print
}
END {
    if(section!=1 || bad)exit 1
    for(key in v) {
        if(!seen[key]) {
            if(key!="date_format" && key!="time_format" && key!~/^lsc_/)exit 1
            print key " = " v[key]
        }
    }
}
