#!/usr/bin/env bash
set -euo pipefail
src="$GITHUB_WORKSPACE/android/russia-rp/classic/lite38/standalone"
cd "$RUNNER_TEMP/winter"
pkg=com.russiarp.moslt9
adb uninstall "$pkg"
# The preceding device test verified these files against the 1.7.37 HD manifest.
adb shell test ! -d /sdcard/RMHD
adb shell mv /sdcard/RMLT /sdcard/RMHD
adb shell 'echo hd-donor > /sdcard/RMHD/SAMP/lite-qa-sentinel'
adb install --no-incremental -g "$RUNNER_TEMP/moscow.apk"
bash "$src/launch-import.sh" evidence/hd-import-launcher.txt
adb shell cat /sdcard/RMLT/SAMP/lite-qa-sentinel | grep -Fx hd-donor
adb shell cat /sdcard/RMHD/SAMP/lite-qa-sentinel | grep -Fx hd-donor
adb uninstall "$pkg"
adb install --no-incremental -g client-qa.apk
adb shell appops set --uid "$pkg" MANAGE_EXTERNAL_STORAGE allow
adb shell am instrument -w com.russiarp.qa.capture/com.russiarp.qa.CacheUpgrade | tee evidence/hd-import-offline.txt
grep -Fq 'verified offline, zero archive requests' evidence/hd-import-offline.txt
adb shell pm path com.russiarp.moshd9 | grep -F package:
