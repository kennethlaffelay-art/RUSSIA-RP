# Runs only on the disposable Android QA instance, with the reference cache already staged.
old=com.russiarp.winter27.classic
release="$RUNNER_TEMP/moscow.apk"
fixture="$RUNNER_TEMP/upgrade-fixture.apk"
mkdir -p evidence
for file in "$release" "$fixture"; do
  apksigner verify --print-certs "$file" >evidence/"$(basename "$file")"-cert.txt
  grep -Fqi 117b19ca45499954602776b7b0e8b953faac9f5d8c0ee21d0c874054c4af86d1 evidence/"$(basename "$file")"-cert.txt
done
launch_moscow_test() {
  local package=$1 label=$2 component
  component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$package" | tr -d '\r' | tail -1)
  case "$component" in "$package"/*) ;; *) echo "Launcher missing: $package"; return 1;; esac
  adb shell am start -W -n "$component" | tee "evidence/launcher-$label.txt"
  grep -Fq 'Status: ok' "evidence/launcher-$label.txt"
  sleep 3
  adb shell pidof "$package" >>"evidence/launcher-$label.txt"
  adb shell am force-stop "$package"
}
adb install --no-incremental -g original.apk
adb install --no-incremental -g "$fixture"
adb shell appops set --uid "$old" MANAGE_EXTERNAL_STORAGE allow
adb shell appops set --uid "$pkg" MANAGE_EXTERNAL_STORAGE allow
adb push Weik/. /sdcard/Weik/ >push.log
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
launch_moscow_test "$old" classic-before
launch_moscow_test "$pkg" moscow-before
sentinel="/sdcard/Android/data/$pkg/files/moscow-update-test.txt"
adb shell mkdir -p "/sdcard/Android/data/$pkg/files"
adb shell "echo moscow-release-test > '$sentinel'"
adb install --no-incremental -r -g "$release" | tee evidence/signed-upgrade.txt
grep -Fq Success evidence/signed-upgrade.txt
adb shell cat "$sentinel" | grep -Fq moscow-release-test
adb shell pm path "$old" | tee evidence/classic-package.txt
adb shell pm path "$pkg" | tee evidence/moscow-package.txt
grep -Fq 'package:' evidence/classic-package.txt
grep -Fq 'package:' evidence/moscow-package.txt
launch_moscow_test "$pkg" moscow-after
launch_moscow_test "$old" classic-after
# Further native renderer and offline instrumentation use the isolated QA certificate.
adb uninstall "$pkg"
adb install --no-incremental -g client-qa.apk
