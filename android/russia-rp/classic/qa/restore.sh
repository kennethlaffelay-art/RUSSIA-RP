#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")/../release" && pwd)
target=$1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl -fsSL --retry 3 'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v1.7.30-winter-vehicles/RUSSIA-RP-1.7.30-Winter-Vehicles.apk' -o "$work/reference.apk"
echo "ac2b0163930ffc700f9f98c73425a7f98377babb4f51fae172298b3f2525141c  $work/reference.apk" | sha256sum -c -
cat "$here"/classic9.zst.?? | zstd -qd --long=28 --patch-from="$work/reference.apk" -o "$work/base.apk"
echo "6cac594be81881ed54bb7c9bd808385a6b5e0ad6f4c5ce3a4ab1ad51c0836068  $work/base.apk" | sha256sum -c -
mv "$work/base.apk" "$target"
