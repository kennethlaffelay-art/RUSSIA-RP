# Disposable device. First verify a clean installation, then run the same APK over 1.7.37.
adb install --no-incremental -g "$app" | tee evidence/slim-clean-install.txt
adb uninstall "$pkg"
if test "${QA_PRODUCTION_SIGNATURE:-0}" = 1; then
  prior="$RUNNER_TEMP/previous37.apk"
  upgrade="$app"
else
  apksigner sign --ks qa.p12 --ks-pass pass:android-test --out previous-test.apk "$RUNNER_TEMP/previous37.apk"
  prior=previous-test.apk
  upgrade=client-qa.apk
fi
adb install --no-incremental -g "$prior"
state="/sdcard/Android/data/$pkg/files"
adb shell mkdir -p "$state"
adb shell "echo keep-37 > '$state/upgrade-sentinel'"
adb install --no-incremental -r -g "$upgrade" | tee evidence/slim-upgrade.txt
adb shell cat "$state/upgrade-sentinel" | grep keep-37
adb shell dumpsys package "$pkg" | grep -F versionCode=78 >evidence/slim-package.txt
native=$(adb shell pm path "$pkg" | tr -d '\r' | sed -n '1s/^package://p')
adb shell test -s "${native%/*}/lib/arm64/libGame.so"
adb shell appops set --uid "$pkg" MANAGE_EXTERNAL_STORAGE allow
adb push Weik/. /sdcard/Weik/ >push.log
adb shell 'cd /sdcard/Weik && sha256sum data/timecyc.dat texdb/gta3/gta3.dxt.dat' >evidence/weik-before.txt
rm -r "$jobdir/Weik"
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
adb shell settings put secure immersive_mode_confirmations confirmed
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
adb shell am start -W -n "$component" | tee evidence/launcher.txt
for tick in $(seq 1 240); do
  if adb shell test -s /sdcard/RMHD/SAMP/settings.ini; then break; fi
  if (( tick % 20 == 0 )) && ! adb shell pidof "$pkg" >/dev/null; then adb logcat -b crash -d; exit 1; fi
  sleep 1
done
adb shell test -s /sdcard/RMHD/SAMP/settings.ini
adb shell am force-stop "$pkg"
if test "${QA_PRODUCTION_SIGNATURE:-0}" = 1; then
  adb uninstall "$pkg"
  adb install --no-incremental -g client-qa.apk
fi
