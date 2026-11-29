# Disposable phone only. Keep Moscow installed while exercising HD's separate Android identity.
adb install --no-incremental -g "$RUNNER_TEMP/previous36.apk"
adb install --no-incremental -g "$RUNNER_TEMP/moscow.apk"
adb shell appops set --uid "$pkg" MANAGE_EXTERNAL_STORAGE allow
adb push Weik/. /sdcard/Weik/ >push.log
adb shell 'cd /sdcard/Weik && sha256sum data/timecyc.dat texdb/gta3/gta3.dxt.dat' >evidence/weik-before.txt
rm -rf "$jobdir/Weik"
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
adb shell settings put secure immersive_mode_confirmations confirmed
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
adb shell am start -W -n "$component" >evidence/launcher.txt
for tick in $(seq 1 180); do
  if test "$tick" = 8 || (( tick % 30 == 0 )); then
    adb shell df -h /data >evidence/import-storage.txt
    adb shell "ls -la /sdcard/ | grep -E 'Weik|RMHD|import' || true" >evidence/import-files.txt
    adb shell uiautomator dump /sdcard/import-window.xml >/dev/null || true
    adb pull /sdcard/import-window.xml evidence/import-window.xml >/dev/null || true
    adb logcat -b crash -d >evidence/import-crash.txt
    if ! adb shell pidof "$pkg" >/dev/null; then
      cat evidence/import-crash.txt
      exit 1
    fi
  fi
  if adb shell test -s /sdcard/RMHD/SAMP/settings.ini; then break; fi
  sleep 1
done
if ! adb shell test -s /sdcard/RMHD/SAMP/settings.ini; then
  cat evidence/import-files.txt evidence/import-storage.txt
  cat evidence/import-window.xml
  exit 1
fi
adb shell pm path com.russiarp.moscow
adb shell pm path "$pkg"
adb shell am force-stop "$pkg"
# Instrumentation and target must share the disposable testing certificate.
adb uninstall "$pkg"
adb install --no-incremental -g client-qa.apk
