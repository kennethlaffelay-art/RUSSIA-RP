#!/usr/bin/env bash
set -euo pipefail
pkg=${QA_LITE_PACKAGE:-com.russiarp.moslt9}
adb shell appops set --uid "$pkg" MANAGE_EXTERNAL_STORAGE allow
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
adb shell settings put secure immersive_mode_confirmations confirmed
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
test "$component" = "$pkg/com.russiarp.moscow.setup.LiteImportActivity"
adb shell am start -W -n "$component" | tee "$1"
grep -Fq 'Status: ok' "$1"
for tick in $(seq 1 240); do
  if adb shell test -s /sdcard/RMLT/SAMP/settings.ini; then break; fi
  if (( tick % 20 == 0 )) && ! adb shell pidof "$pkg" >/dev/null; then adb logcat -b crash -d; exit 1; fi
  sleep 1
done
adb shell test -s /sdcard/RMLT/SAMP/settings.ini
adb shell am force-stop "$pkg"
