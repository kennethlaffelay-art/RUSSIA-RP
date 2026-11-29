cache="/sdcard/Android/data/$pkg/cache/classic-hd"
# Start with a real partial download and exercise the normal launcher's cache admission.
hash=$(unzip -p "$app" assets/classic38/packs.tsv | awk -F '\t' '$1=="P" && $2=="graphics"{print $3}')
test "${#hash}" = 64
file="graphics-$hash.zip"
curl -fsSL --retry 3 -r 0-1048575 "https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/moshd9-cache-v1.7.38/$file" -o graphics-prefix
test "$(stat -c %s graphics-prefix)" = 1048576
adb push graphics-prefix /sdcard/Download/qa-graphics-prefix
adb logcat -c
adb shell am instrument -w -e warm 1 -e seed "$file" com.russiarp.qa.capture/com.russiarp.qa.CacheUpgrade | tee evidence/slim-first-download.txt
grep -Fq 'Existing cache prepared for offline reuse' evidence/slim-first-download.txt
adb shell sha256sum "$cache/$file" | grep -F "$hash" >evidence/slim-cache-digest.txt
adb shell test ! -f "$cache/$file.part"
adb shell ls -l "$cache" >evidence/slim-cache-files.txt
# Simulate Android reclaiming the package download after the HD files have been applied.
# CacheUpgrade blocks any outgoing request while checking the complete installed world twice.
adb shell "rm -f '$cache'/*.zip"
