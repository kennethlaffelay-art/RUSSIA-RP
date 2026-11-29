#!/usr/bin/env bash
set -euo pipefail
classic="$GITHUB_WORKSPACE/android/russia-rp/classic"
job="$RUNNER_TEMP/build-classic"
mkdir -p "$job/tools/classes" "$job/tools/dex"
cd "$job"
bash "$classic/qa/restore.sh" base.apk
fetch() { curl -fsSL --retry 3 "$1" -o "$2"; }
fetch 'https://github.com/sunshineq1/cash-samp-russia/releases/download/v1.0/Weik.zip' stock.zip
echo '090aaaf02b2697e8a6945cf4e0a82aa28c459a85d426f7a3a038e0aa8871050b  stock.zip' | sha256sum -c -
unzip -q stock.zip 'Weik/texdb/txd/*' 'Weik/texdb/gta3/*' 'Weik/models/particle.txd'
fetch 'https://github.com/iBotPeaches/Apktool/releases/download/v2.11.1/apktool_2.11.1.jar' tools/apktool.jar
echo '56d59c524fc764263ba8d345754d8daf55b1887818b15cd3b594f555d249e2db  tools/apktool.jar' | sha256sum -c -
sudo apt-get -qq update
sudo apt-get -qq install -y python3-pil python3-numpy
export PYTHONPATH="$GITHUB_WORKSPACE/reference/winter/2027"
python3 -m venv synth
synth/bin/pip -q install 'Pillow==12.2.0' numpy
synth/bin/python "$classic/visuals/cache.py" base.apk Weik assets
ndk=$(find "$ANDROID_HOME/ndk" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)
cc="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
for pair in 'arm64-v8a aarch64' 'armeabi-v7a armv7a'; do
  read -r abi triple <<<"$pair"
  mkdir -p "tools/lib/$abi"
  "$cc/${triple}-linux-androideabi26-clang" --version >/dev/null 2>&1 && compiler="$cc/${triple}-linux-androideabi26-clang" || compiler="$cc/${triple}-linux-android26-clang"
  "$compiler" -shared -fPIC -O2 -Wl,-z,max-page-size=16384,-soname,librrpclassicmap.so "$classic/visuals/native/legend.c" -ldl -o "tools/lib/$abi/librrpclassicmap.so"
done
api="$ANDROID_HOME/platforms/android-35/android.jar"
bt=$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)
javac -source 8 -target 8 -classpath "$api" -d tools/classes "$classic"/visuals/java/com/russiarp/map/*.java
jar cf tools/map.jar -C tools/classes .
"$bt/d8" --min-api 26 --lib "$api" --output tools/dex tools/map.jar
synth/bin/python "$classic/visuals/package.py" base.apk assets tools "$RUNNER_TEMP/classic-candidate.apk"
cp assets/cache-checks.json "$RUNNER_TEMP/cache-checks.json"
