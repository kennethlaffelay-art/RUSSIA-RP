# Recovering the private renderer source snapshot

This is a source and evidence backup. It does not contain signing keys, the AES key,
SDK/NDK/JDK binaries, emulator images, player data, or the runtime game cache.
A build on a clean machine has not been verified. Rebuilding can change ZIP metadata,
compiler output and signatures; it is not claimed to reproduce the released APK hash.
The public release capsule instead reconstructs the exact already signed APKs.

## Decrypt and verify

Keep the 32-byte AES key separately in private storage. Its original location is
`%USERPROFILE%/.codex/private/russia-rp-unified/renderer-source-aes256.key`.
The public encrypted file cannot be recovered if this key is lost. The signing key
is separate and cannot be recovered from this source snapshot or an APK.

With Node.js, run the public release helper, supplied beside this document and the
ciphertext (a copy also resides inside the private source archive):

```powershell
node decrypt_source_backup.cjs renderer-source.zip.enc restored-source.zip C:/private/renderer-source-aes256.key
```

Download the helper and this document from the release when recovering onto an
empty machine. Check their release manifest hashes before running the helper.
The helper refuses to overwrite an existing ZIP, authenticates the AES-GCM tag and
the complete 60-byte header, checks the plaintext length/SHA-256 and promotes the
ZIP only after verification. An authentication failure removes its temporary output.

For independent tooling, the binary format is: 8-byte magic `RRPBK01\0`, 12-byte IV,
8-byte little-endian plaintext length, 32-byte plaintext SHA-256, ciphertext, then
a 16-byte GCM tag. The first 60 bytes are the AES-256-GCM additional authenticated
data. Check the encrypted file's full SHA-256 against `source-backup.json` first.

Extract into a new workspace, preserving the `work/...` directory tree. Verify every
member's length and SHA-256 against `SOURCE-SNAPSHOT.json` before running code.
Inspect ZIP paths before extraction; absolute paths, `..` and symlinks are unnecessary.
The source archive manifest records the tested game/Lab APK and native source hashes.
Its source locks were checked before and after snapshot creation.

## Restore the build environment

The archived `work/unified-launch-20261206/toolchain/toolchain.json` records trusted
tool paths and official package pins. Its absolute Windows paths belong to the old
machine. Rebase all of them to the new workspace and installed JDK; never interpret
these old paths as portable installation instructions. The original build used a
Java 25 JDK for javac, java and keytool; use that major version and confirm the
compiler's version locally. The JDK binary is not
archived or hash-pinned by this snapshot; an identical toolchain is not guaranteed.

The Android SDK pins are recorded in `toolchain.json` under `packages`:

- Android build tools 36.0.0: `https://dl.google.com/android/repository/build-tools_r36_windows.zip`.
- Platform Android 36 ext19: `https://dl.google.com/android/repository/platform-36-ext19_r01.zip`.

Check each package's exact byte length and recorded SHA-1/SHA-256 before extraction.
Rebase `android_jar`, `d8_jar`, `apksigner_jar`, `zipalign`, `aapt2` and
`core_lambda_stubs` to those verified packages. The scripts use Windows classpath
separators and executable names; a Linux build needs explicit adaptation.

NDK r27d (`27.3.13750724`) is pinned in
`work/native-renderer-20261206/toolchain/ndk-plan.json` to the official Android archive.
`bootstrap_ndk.py` can fetch it through the included dependency
`work/unified-launch-20261206/cache/download_pinned.py` and regenerate
`toolchain/ndk.json`. Keep the workspace under a short Windows path. The current
bootstrap places the NDK at `WS.parents[1]/rrp-ndk-r27d`; inspect that resolved path
and adapt it to a suitable writable tools directory before using a different layout.
Do not delete an existing SDK or NDK installation to recover this project.

## Restore assets, compile and validate

Download the public `RUSSIA-RP-2.0.6.apk` into `outputs` at the workspace root:
`https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.0.6/RUSSIA-RP-2.0.6.apk`.
Its mandatory SHA-256 is
`78ba88be5c642f5d90dced77cd6f717ed95572bc7e70a223a74bfe5d41e59745`.
Run the following from the workspace root after rebasing tool paths:

```powershell
python work/native-renderer-20261206/restore_client_assets.py
python work/native-renderer-20261206/integration/Java/compile_wrappers.py
python work/native-renderer-20261206/bootstrap_ndk.py
python work/native-renderer-20261206/build_native.py
python work/native-renderer-20261206/build_lab.py
python work/native-renderer-20261206/build_game.py
```

Asset restoration extracts only the source-locked build assets from that pinned APK.
The generated compile-only donor JAR is intentionally excluded from source pathname
checks; regenerate it from the archived Java signatures. Its classes must remain
classpath-only and must never be packaged into the client.

Signing requires the existing private `russia-rp-unified.p12` and `keystore.pass` in
the private profile directory expected by the scripts. Without them, inspect/compile
sources and build the native libraries, but do not claim a signed compatible update.
Never include those files or the source AES key in a public commit or source archive.

The archived build reports contain historical absolute paths; regenerate reports
after rebuilding. If `build_game.py` finds an existing output, its matching local
build report must identify that file; use a clean outputs directory for a fresh
recovery rather than overwriting a separately downloaded signed release.
Run the complete strict GLES2 and GLES3 Lab suites and game install smoke checks
against the rebuilt APK hashes before preparing any new release. Diagnostic observer
or presentation-isolation runs do not substitute for strict final GPU QA. Physical
ARM gameplay, visual appearance and phone performance require separate device tests.
