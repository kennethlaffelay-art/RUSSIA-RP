# Disposable phone only. Keep Moscow installed while exercising HD's separate Android identity.
adb install --no-incremental -g "$RUNNER_TEMP/previous36.apk"
adb install --no-incremental -g "$RUNNER_TEMP/moscow.apk"
adb shell appops set --uid "$pkg" MANAGE_EXTERNAL_STORAGE allow
adb push Weik/. /sdcard/Weik/ >push.log
adb shell 'cd /sdcard/Weik && sha256sum data/timecyc.dat texdb/gta3/gta3.dxt.dat' >evidence/weik-before.txt
rm -rf "$jobdir/Weik"
adb shell input keyevent KEYCODE_WAKEUP
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
adb shell am start -W -n "$component" >evidence/launcher.txt
for tick in $(seq 1 250); do
  if adb shell test -s /sdcard/RMHD/SAMP/settings.ini; then break; fi
  sleep 1
done
adb shell test -s /sdcard/RMHD/SAMP/settings.ini
adb shell pm path com.russiarp.moscow
adb shell pm path "$pkg"
adb shell am force-stop "$pkg"
# Instrumentation and target must share the disposable testing certificate.
adb uninstall "$pkg"
adb install --no-incremental -g client-qa.apk
