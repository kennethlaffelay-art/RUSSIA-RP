# Install both authentic release APKs on the disposable Android device.
adb install --no-incremental -g "$RUNNER_TEMP/previous37.apk" | tee evidence/hd-install.txt
adb install --no-incremental -g "$app" | tee evidence/lite-install.txt
adb shell pm path "${QA_PREVIOUS_PACKAGE:-com.russiarp.moshd9}" | tee evidence/hd-package.txt
adb shell pm path "$pkg" | tee evidence/lite-package.txt
adb shell dumpsys package "$pkg" | grep -F "versionCode=${QA_LITE_VERSION_CODE:-78} " >evidence/lite-version.txt
native=$(adb shell pm path "$pkg" | tr -d '\r' | sed -n '1s/^package://p')
adb shell test -s "${native%/*}/lib/arm64/libGame.so"
adb push Weik/. /sdcard/Weik/ >push.log
adb shell 'cd /sdcard/Weik && sha256sum data/timecyc.dat texdb/gta3/gta3.dxt.dat' >evidence/weik-before.txt
rm -r "$jobdir/Weik"
bash "$classic/lite38/standalone/launch-import.sh" evidence/launcher.txt
# Gameplay instrumentation needs the target and recorder to use the same test signer.
adb uninstall "$pkg"
adb install --no-incremental -g client-qa.apk
