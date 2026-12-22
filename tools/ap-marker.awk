# Whitelist the stock hostapd marker structure without including any credentials.
# Owner-provided original marker or privately generated marker; never print values.
BEGIN {
    fixed["interface"]="wlan0"; fixed["ctrl_interface"]="/tmp/hostapd"
    fixed["ignore_broadcast_ssid"]="0"; fixed["wmm_enabled"]="1"
    fixed["ht_capab"]="[SHORT-GI-20]"; fixed["macaddr_acl"]="0"
    fixed["auth_algs"]="1"; fixed["wpa_pairwise"]="TKIP CCMP"; fixed["rsn_pairwise"]="CCMP"
    fixed["channel"]="1"; fixed["hw_mode"]="g"; fixed["ieee80211n"]="1"
    fixed["wpa"]="2"; fixed["wpa_key_mgmt"]="WPA-PSK"
}
{
    # No extra directives, CR, BOM, whitespace-only lines, or duplicate keys.
    eq=index($0,"="); if(eq<2){bad=1;next}
    k=substr($0,1,eq-1); v=substr($0,eq+1)
    if(++seen[k]!=1){bad=1;next}
    if(k=="ssid") {if(length(v)<1 || length(v)>32 || v!~/^[A-Za-z0-9_.@+-]+$/)bad=1}
    else if(k=="wpa_passphrase") {if(length(v)<8 || length(v)>63 || v!~/^[A-Za-z0-9_.@+-]+$/)bad=1}
    else if(!(k in fixed) || v!=fixed[k])bad=1
}
END {
    for(k in fixed)if(seen[k]!=1)bad=1
    if(seen["ssid"]!=1 || seen["wpa_passphrase"]!=1)bad=1
    exit(bad!=0)
}
