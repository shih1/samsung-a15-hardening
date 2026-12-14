#!/usr/bin/env bash
set -euo pipefail

echo "=== Verifying OS & Hardware Security Flags ==="
adb shell '
echo "Model: $(getprop ro.product.model) | CSC: $(getprop ro.csc.sales_code)"
echo "Android: $(getprop ro.build.version.release) | PDA: $(getprop ro.build.PDA)"
echo "Security Patch: $(getprop ro.build.version.security_patch)"
echo "Verified Boot: $(getprop ro.boot.verifiedbootstate)"
echo "Knox Warranty Bit: $(getprop ro.boot.warranty_bit)"
echo "Crypto: $(getprop ro.crypto.state) / $(getprop ro.crypto.type)"
'

echo "=== Uninstalling Preloaded Bloatware ==="
adb shell '
for pkg in \
  com.facebook.katana com.linkedin.android com.netflix.mediaclient com.spotify.music \
  com.microsoft.office.officehubrow com.microsoft.office.outlook \
  com.sec.android.app.kidshome com.samsung.android.game.gamehome \
  com.samsung.android.app.spage com.samsung.android.app.watchmanager \
  com.samsung.android.oneconnect com.samsung.android.voc \
  com.samsung.ecomm.global.gbr com.samsung.sree \
  com.samsung.android.calendar com.samsung.android.app.notes com.samsung.android.app.reminder \
  com.sec.android.app.sbrowser com.sec.android.app.shealth com.sec.android.app.voicenote \
  com.sec.android.app.fm com.google.android.apps.docs com.google.android.apps.photos \
  com.google.android.apps.youtube.music com.google.android.videos; do
  res=$(pm uninstall -k --user 0 "$pkg" 2>&1 || true)
  echo "$pkg -> $res"
done | grep -v "not installed" || true
'

echo "=== Disabling Protected System Bloat & Telemetry ==="
adb shell '
for pkg in \
  com.aura.oobe.samsung.gl com.samsung.android.app.omcagent com.google.android.setupwizard \
  com.facebook.appmanager com.facebook.services com.facebook.system \
  com.microsoft.skydrive com.samsung.android.rubin.app com.sec.android.diagmonagent \
  com.sec.android.app.personalization com.sec.android.app.chromecustomizations \
  com.android.providers.partnerbookmarks com.google.android.partnersetup \
  com.samsung.android.kidsinstaller com.samsung.android.aremoji \
  com.samsung.android.game.gametools com.samsung.android.game.gos \
  com.samsung.android.app.watchmanagerstub com.sec.android.app.samsungapps \
  com.sec.android.easyMover com.samsung.android.smartswitchassistant \
  com.samsung.android.scloud com.samsung.android.spayfw \
  com.samsung.android.samsungpass com.samsung.android.samsungpassautofill \
  com.samsung.android.dynamiclock com.google.android.apps.bard \
  com.google.android.apps.tachyon com.google.android.youtube com.google.android.gm \
  com.google.android.googlequicksearchbox com.google.android.apps.maps \
  com.google.android.apps.messaging com.android.chrome; do
  res=$(pm disable-user --user 0 "$pkg" 2>&1 || true)
  echo "$pkg -> $res"
done
'

echo "=== Applying Privacy, Wi-Fi Calling & UI Hardening ==="
adb shell '
# Encrypted DNS (Quad9 DNS-over-TLS)
settings put global private_dns_mode hostname
settings put global private_dns_specifier dns.quad9.net

# Disable background scanning & telemetry
settings put global wifi_scan_always_enabled 0
settings put global ble_scan_always_enabled 0
settings put global send_action_app_error 0
settings put secure send_action_app_error 0
settings put global mobile_data_always_on 0

# Lock screen privacy & Lockdown mode
settings put secure lock_screen_allow_private_notifications 0
settings put secure lockdown_in_power_menu 1

# Disable Circle to Search
settings put secure search_press_hold_nav_handle_enabled 0
settings put secure search_all_entry_points_enabled 0

# Enable Wi-Fi Calling (IMS)
settings put global wfc_ims_enabled 1
settings put global wfc_ims_mode 1
settings put system wifi_call_enable1 1
settings put system wifi_call_preferred1 1

# Snappier UI animations
settings put global window_animation_scale 0.5
settings put global transition_animation_scale 0.5
settings put global animator_duration_scale 0.5
'

echo "=== Remaining Launcher Apps ==="
adb shell 'cmd package query-activities -a android.intent.action.MAIN -c android.intent.category.LAUNCHER | grep "packageName=" | awk -F= "{print \$2}" | sort -u'
