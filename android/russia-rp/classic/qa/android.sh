#!/usr/bin/env bash
set -euo pipefail
src="$GITHUB_WORKSPACE/reference/winter/2027"
jobdir="$RUNNER_TEMP/winter"
mkdir -p "$jobdir/evidence"
cd "$jobdir"
sudo apt-get -qq update
sudo apt-get -qq install -y adb aapt apksigner fonts-dejavu-core python3-pil python3-venv
if ! sudo modprobe binder_linux; then
  sudo apt-get -qq install -y "linux-modules-extra-$(uname -r)"
  sudo modprobe binder_linux
fi
docker run --name qa-phone --privileged -d -p 127.0.0.1:5555:5555 redroid/redroid:12.0.0-latest androidboot.use_memfd=1 androidboot.redroid_gpu_mode=guest androidboot.redroid_width=1280 androidboot.redroid_height=720
export ANDROID_SERIAL=127.0.0.1:5555
for n in $(seq 1 90); do
  adb connect "$ANDROID_SERIAL" >/dev/null || true
  if test "$(timeout 3 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1; then break; fi
  sleep 2
done
adb shell getprop sys.boot_completed | grep -q 1
fetch() { curl -fsSL --retry 3 "$1" -o "$2"; }
origin="https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download"
classic="$GITHUB_WORKSPACE/android/russia-rp/classic"
bash "$classic/qa/restore.sh" original.apk
apksigner verify --verbose --print-certs original.apk >evidence/signature.txt
grep -Fqi 721b7ac1ac7317b4e3f89edfdf7364169de640d6f52b75cc0976f306fc20b23b evidence/signature.txt
fetch "$origin/winter-cache-20/cache-aec496b553b3528483d9dea231440bc861a9c910588d99de20c67b0b5afbbe5c.zip" cache20.zip
fetch https://github.com/sunshineq1/cash-samp-russia/releases/download/v1.0/Weik.zip world.zip
echo '090aaaf02b2697e8a6945cf4e0a82aa28c459a85d426f7a3a038e0aa8871050b  world.zip' | sha256sum -c -
unzip -q world.zip
rm world.zip
pkg=com.russiarp.winter27.classic
if test "${EDITION:-baseline}" = moscow; then pkg=com.russiarp.moscow; fi
root=Weik
if test "${EDITION:-baseline}" = moscow; then root=RRM9; fi
if test "${EDITION:-baseline}" = moscow-hd; then
  pkg=com.russiarp.moshd9; root=RMHD
  if test "${QA_STANDALONE:-0}" = 1; then pkg=${QA_LITE_PACKAGE:-com.russiarp.moslt9}; root=RMLT; fi
fi
app=original.apk
mkdir -p recorder
fetch https://storage.googleapis.com/r8-releases/raw/8.3.37/r8.jar recorder/r8.jar
if test "${EDITION:-baseline}" = candidate; then
  app="$RUNNER_TEMP/classic-candidate.apk"
elif [[ "${EDITION:-baseline}" = moscow || "${EDITION:-baseline}" = moscow-hd ]]; then
  app="$RUNNER_TEMP/moscow.apk"
fi
python3 "$src/qa/stage.py" Weik original.apk cache20.zip
keytool -genkeypair -keystore qa.p12 -storetype PKCS12 -storepass android-test -keyalg RSA -keysize 2048 -alias qa -dname 'CN=Isolated Android QA' -validity 5
apksigner sign --ks qa.p12 --ks-pass pass:android-test --out client-qa.apk "$app"
mkdir -p recorder/classes recorder/dex
fetch https://raw.githubusercontent.com/Sable/android-platforms/1e98db1a199e8f7f85541af26bfc27019501b132/android-31/android.jar recorder/android.jar
echo 'd53c940da56e816deb259c3b43b667b43d82d8615029ee10fa5bff641ef0123d  recorder/android.jar' | sha256sum -c -
echo '900dfbc649519969fc5a4c7520d6b7355338e565fa1249874e0190b8d61b1199  recorder/r8.jar' | sha256sum -c -
javac -source 8 -target 8 -classpath recorder/android.jar -d recorder/classes "${QA_CAPTURE:-$src/qa/WorldCapture.java}" "$classic/qa/CacheUpgrade.java"
java -cp recorder/r8.jar com.android.tools.r8.D8 --min-api 26 --lib recorder/android.jar --output recorder/dex recorder/classes/com/russiarp/qa/*.class
cat >recorder/AndroidManifest.xml <<XML
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.russiarp.qa.capture">
  <uses-sdk android:minSdkVersion="26" android:targetSdkVersion="28"/>
  <application android:label="World capture"/>
  <instrumentation android:name="com.russiarp.qa.CacheUpgrade" android:targetPackage="$pkg"/>
  <instrumentation android:name="com.russiarp.qa.WorldCapture" android:targetPackage="$pkg"/>
</manifest>
XML
aapt package -f -M recorder/AndroidManifest.xml -I recorder/android.jar -F recorder/unsigned.apk
zip -qj recorder/unsigned.apk recorder/dex/classes.dex
apksigner sign --ks qa.p12 --ks-pass pass:android-test --out recorder/test.apk recorder/unsigned.apk
fetch https://github.com/openmultiplayer/open.mp/releases/download/v1.6.7.3218/open.mp-linux-x86.tar.gz omp.tar.gz
echo '0f7bfe70bb68ea780fe24a910b69412046e53d10feb65a9d4a9de8ff1f7f1329  omp.tar.gz' | sha256sum -c -
tar xzf omp.tar.gz
fetch https://github.com/katursis/Pawn.RakNet/releases/download/1.6.0-omp/pawnraknet-1.6.0-omp-linux.tar.gz plates-qa.tar.gz
echo '0cdc9690ea421dead02560f6c550c68ea17540d00a27eed4c8b6e3b0841afbe6  plates-qa.tar.gz' | sha256sum -c -
tar xOf plates-qa.tar.gz pawnraknet.so >Server/components/pawnraknet.so
tar xOf plates-qa.tar.gz Pawn.RakNet.inc >Server/qawno/include/Pawn.RakNet.inc
cp "${QA_ROUTE:-$src/qa/plaza.pwn}" Server/gamemodes/plaza.pwn
expected_frames=${QA_FRAMES:-38}
python3 - <<'PY'
from pathlib import Path
import json
p=Path('Server/config.json');d=json.loads(p.read_bytes())
d.update(announce=False,max_players=2,enable_query=False)
d['network'].update(bind='127.0.0.1',port=7777)
d['pawn'].update(main_scripts=['plaza 1'],side_scripts=[],legacy_plugins=[])
d['rcon'].update(enable=False)
p.write_text(json.dumps(d))
PY
docker build -q -t qa-loopback - <<'DOCKER'
FROM debian:bookworm-slim
RUN dpkg --add-architecture i386 && apt-get -qq update && apt-get -qq install -y --no-install-recommends qemu-user libc6:i386 libstdc++6:i386 libatomic1:i386 zlib1g:i386
DOCKER
docker run --name qa-server --network container:qa-phone -v "$PWD/Server:/input:ro" --tmpfs /stage:rw,exec,size=256m -w /stage -d qa-loopback sh -ec 'cp -a /input/. .; LD_LIBRARY_PATH=qawno qemu-i386 qawno/pawncc gamemodes/plaza.pwn -iqawno/include -ogamemodes/plaza.amx; exec qemu-i386 ./omp-server'
for check in $(seq 1 30); do
  docker logs qa-server >evidence/server.txt 2>&1
  if test "$(docker inspect -f '{{.State.Running}}' qa-server)" != true; then
    cat evidence/server.txt
    exit 1
  fi
  if grep -Eqi 'server started|started server|loaded .*\.amx' evidence/server.txt; then break; fi
  sleep 0.2
done
if test "${EDITION:-baseline}" = candidate; then
  apksigner sign --ks qa.p12 --ks-pass pass:android-test --out old-qa.apk original.apk
  adb install --no-incremental -g old-qa.apk
  adb install --no-incremental -r -g client-qa.apk | tee evidence/qa-upgrade.txt
elif test "${EDITION:-baseline}" = moscow; then
  source "$classic/moscow/coexist.sh"
elif test "${EDITION:-baseline}" = moscow-hd; then
  if test "${QA_STANDALONE:-0}" = 1; then
    source "$classic/lite38/standalone/clean-install.sh"
  elif test "${QA_SLIM:-0}" = 1; then
    source "$classic/lite38/install-test.sh"
  else
    source "$classic/graphics37/device-install.sh"
  fi
else
  adb install --no-incremental -g client-qa.apk
fi
adb install --no-incremental -t recorder/test.apk
adb shell appops set --uid "$pkg" MANAGE_EXTERNAL_STORAGE allow
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
adb shell settings put secure immersive_mode_confirmations confirmed
if [[ "${EDITION:-baseline}" != moscow && "${EDITION:-baseline}" != moscow-hd ]]; then adb push Weik/. "/sdcard/$root/" >push.log; fi
if test "${QA_SLIM:-0}" = 1; then
  source "$classic/lite38/download-test.sh"
fi
adb shell am instrument -w com.russiarp.qa.capture/com.russiarp.qa.CacheUpgrade >evidence/cache-upgrade.txt 2>&1
cat evidence/cache-upgrade.txt
grep -Fq 'verified offline, zero archive requests' evidence/cache-upgrade.txt
# Keep test traffic on the disposable open.mp instance after launcher defaults are installed.
adb pull "/sdcard/$root/SAMP/settings.ini" settings.ini
sed -Ei 's/^(host[[:blank:]]*=).*/\1 127.0.0.1/; s/^(port[[:blank:]]*=).*/\1 7777/' settings.ini
adb push settings.ini "/sdcard/$root/SAMP/settings.ini"
adb logcat -c
# Launch the real native activity with the loopback settings already written.
record_dir="/sdcard/Android/data/$pkg/files"
adb shell am instrument -w com.russiarp.qa.capture/com.russiarp.qa.WorldCapture >evidence/recorder.txt 2>&1 &
recorder_pid=$!
for n in $(seq 1 30); do
  if adb shell pidof "$pkg" >/dev/null; then break; fi
  sleep 1
done
snapshot_ui() {
  adb shell rm -f "$record_dir/ui.txt"
  adb shell touch "$record_dir/ui.request"
  for attempt in $(seq 1 35); do
    if adb shell test -s "$record_dir/ui.txt"; then
      adb pull "$record_dir/ui.txt" "$1" >/dev/null
      return
    fi
    sleep 0.1
  done
  return 1
}
map_header() {
  python3 - "$1" <<'PYHEADER'
import re,sys
for line in open(sys.argv[1]):
    if 'TextView' in line and ('Раскрыть легенду' in line or 'Свернуть легенду' in line):
        m=re.search(r'@(-?\d+),(-?\d+) (\d+)x(\d+)',line)
        if m:
            x,y,w,h=map(int,m.groups());print(x+w//2,y+h//2);sys.exit(0)
sys.exit(1)
PYHEADER
}
await_legend() {
  local dest=$1 required=$2
  for attempt in $(seq 1 8); do
    snapshot_ui "$dest"
    if grep -Fq "$required" "$dest"; then return 0; fi
    sleep 0.45
  done
  return 1
}
declare -A seen
for n in $(seq 1 660); do
  docker logs qa-server >evidence/server.txt 2>&1
  if test "$(docker inspect -f '{{.State.Running}}' qa-server)" != true; then
    cat evidence/server.txt
    exit 1
  fi
  stage=$(awk '/RRP QA FRAME [0-9]+/{print $NF}' evidence/server.txt | tail -1)
  if [[ -n "$stage" && -z "${seen[$stage]:-}" ]]; then
    if test "$stage" = 0; then
      if test "${QA_NATIVE_MAP:-0}" = 1; then
        snapshot_ui evidence/join-window.txt
        adb exec-out screencap -p > evidence/before-game.png
      fi
      adb shell touch "$record_dir/spawn.complete"
      sleep 1
    fi
    adb shell dumpsys SurfaceFlinger --timestats -clear -enable >/dev/null
    sleep 2
    if test "$stage" = 0; then
      adb shell dumpsys activity activities | grep -E 'topResumedActivity|mResumedActivity' >evidence/focus.txt || true
      adb shell uiautomator dump /sdcard/qa-window.xml >/dev/null || true
      adb pull /sdcard/qa-window.xml evidence/window.xml >/dev/null || true
      adb shell dumpsys SurfaceFlinger --list >evidence/surfaces.txt
    fi
    if test "${QA_MAP_PROBE:-0}" = 1; then
      if test "$stage" = "${QA_MAP_FIRST:-13}"; then
        adb exec-out screencap -p >evidence/minimap-before.png
        snapshot_ui evidence/minimap-window.txt
        if test "${QA_NATIVE_MAP:-0}" = 1; then
          # Classic hides the gameplay HUD before showing the native pause preview.
          # Wait for that transition before touching the preview (or for a direct map open).
          for attempt in $(seq 1 12); do
            snapshot_ui evidence/map-window.txt
            if grep -Fq 'Раскрыть легенду' evidence/map-window.txt; then break; fi
            if grep -Fq 'ProgressBar' evidence/map-window.txt; then
              if test "$attempt" = 3 || test "$attempt" = 7; then
                adb shell input keyevent KEYCODE_BACK
              else
                adb shell input tap 238 140
              fi
            else
              cp evidence/map-window.txt evidence/pause-window.txt
              adb exec-out screencap -p >evidence/pause-preview.png
              adb shell input tap 640 230
            fi
            sleep 1.2
          done
          await_legend evidence/map-window.txt 'Раскрыть легенду' || echo 'Native map opening failed'
        else
          adb shell input tap 238 140
          if ! await_legend evidence/map-window.txt 'Раскрыть легенду'; then
            adb shell input tap 238 140
            await_legend evidence/map-window.txt 'Раскрыть легенду' || echo 'Map did not open; capturing the remaining server transitions'
          fi
        fi
      elif test "$stage" = "$(( ${QA_MAP_FIRST:-13} + 1 ))"; then
        if read -r header_x header_y < <(map_header evidence/map-window.txt); then
          adb shell input tap "$header_x" "$header_y"
        fi
        await_legend evidence/menu-window.txt 'Свернуть легенду' || echo 'Expanded legend missing; proof will report the failed check'
      elif test "${QA_NATIVE_MAP:-0}" = 1 && test "$stage" = "$(( ${QA_MAP_FIRST:-13} + 2 ))"; then
        for action in touch back touch; do
          if test "$action" = back; then
            adb shell input keyevent KEYCODE_BACK
          else
            adb shell input tap 1222 683
          fi
          sleep 1
          snapshot_ui evidence/map-closed.txt
          if ! grep -Fq 'легенду' evidence/map-closed.txt; then break; fi
        done
      fi
    fi
    if test "${QA_MAP_LIFETIME:-0}" = 1 && (( stage >= 17 )); then
      for sample in 1 2 3; do
        snapshot_ui "evidence/markers-$stage-$sample.txt"
        sleep .2
      done
    fi
    if [[ "$stage" = 3 && ( "${EDITION:-baseline}" = moscow-hd || "${QA_DRIVE_CAPTURE:-0}" = 1 ) ]]; then
      python3 "$classic/graphics37/qa/drive.py" evidence/motion.mp4
    fi
    adb exec-out screencap -p >"evidence/scene-$stage.png"
    adb shell rm -f "$record_dir/world.png"
    adb shell touch "$record_dir/capture.request"
    for tick in $(seq 1 36); do
      if test "$tick" = 18; then adb shell touch "$record_dir/capture.request"; fi
      if adb shell test -s "$record_dir/world.png"; then
        adb pull "$record_dir/world.png" "evidence/world-$stage.png" >/dev/null
        break
      fi
      sleep 0.1
    done
    adb shell dumpsys SurfaceFlinger --timestats -dump >"evidence/timestats-$stage.txt"
    while IFS= read -r surface; do
      adb shell "dumpsys SurfaceFlinger --latency '$surface'" >frames.tmp
      if awk 'NF==3 && $2>0 && $2<9e18 {n++} END {exit !(n>=5)}' frames.tmp; then
        cp frames.tmp "evidence/frames-$stage.txt"
        break
      fi
    done < <(adb shell dumpsys SurfaceFlinger --list | tr -d '\r' | grep SurfaceView | grep -F "$pkg")
    seen[$stage]=yes
    if test "${QA_CAPTURE_ACK:-0}" = 1; then
      [[ $stage =~ ^[0-9]+$ ]]
      docker exec qa-server touch "/stage/scriptfiles/frame-$stage.ack"
    fi
  fi
  if grep -q 'RRP QA END' evidence/server.txt; then break; fi
  if ! adb shell pidof "$pkg" >/dev/null; then break; fi
  sleep 1
done
adb logcat -b crash -d >evidence/crash.txt
if test "${QA_NATIVE_MAP:-0}" = 1; then
  adb logcat -d -s MoscowShop >evidence/shop-filter.txt
  grep -q 'shop label filter ready' evidence/shop-filter.txt
fi
adb shell "tail -120 /sdcard/$root/reBRClientLog.txt" >evidence/client.txt || true
grep -q 'RRP QA END' evidence/server.txt
adb shell touch "$record_dir/route.complete"
wait "$recorder_pid"
grep -q 'INSTRUMENTATION_CODE: -1' evidence/recorder.txt
test "${#seen[@]}" = "$expected_frames"
for ((frame=0; frame<expected_frames; frame++)); do test -s "evidence/world-$frame.png"; done
test "$(sha256sum evidence/scene-*.png | cut -d' ' -f1 | sort -u | wc -l)" -ge "${QA_MIN_UNIQUE:-7}"

QA_FRAMES=$expected_frames python3 - <<'PYTEST'
from pathlib import Path
from PIL import Image, ImageStat
frames=sorted(Path("evidence").glob("world-*.png"))
import os
assert len(frames)==int(os.environ['QA_FRAMES'])
for p in frames:
    with Image.open(p) as im:
        low=im.convert("L").resize((128,72))
        if max(low.getdata())<40 or ImageStat.Stat(low).stddev[0]<6:
            raise AssertionError(f"Blank native game surface in {p.name}")
PYTEST


if test "${EDITION:-baseline}" = moscow; then
  # Re-test the unmodified Classic admission code against the cache left by Moscow.
  cache_hashes >evidence/weik-after-moscow.txt
  cmp evidence/weik-before-moscow.txt evidence/weik-after-moscow.txt
  original_pkg=com.russiarp.winter27.classic
  adb uninstall "$original_pkg"
  apksigner sign --ks qa.p12 --ks-pass pass:android-test --out classic-probe.apk original.apk
  adb install --no-incremental -g classic-probe.apk
  adb shell appops set --uid "$original_pkg" MANAGE_EXTERNAL_STORAGE allow
  sed -i "s/android:targetPackage=\"$pkg\"/android:targetPackage=\"$original_pkg\"/g" recorder/AndroidManifest.xml
  aapt package -f -M recorder/AndroidManifest.xml -I recorder/android.jar -F recorder/old.apk
  zip -qj recorder/old.apk recorder/dex/classes.dex
  apksigner sign --ks qa.p12 --ks-pass pass:android-test --out recorder/classic.apk recorder/old.apk
  adb uninstall com.russiarp.qa.capture
  adb install --no-incremental -t recorder/classic.apk
  adb shell am instrument -w com.russiarp.qa.capture/com.russiarp.qa.CacheUpgrade > evidence/classic-cache-after-moscow.txt
  cat evidence/classic-cache-after-moscow.txt
  grep -Fq 'verified offline, zero archive requests' evidence/classic-cache-after-moscow.txt
fi

