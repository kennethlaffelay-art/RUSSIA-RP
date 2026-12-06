# Recovering the 2.2.0 scene module and client

The encrypted source backup contains original renderer and shadow-module source,
Java integration, build scripts, format inspectors and verification evidence. It
contains no signing key, AES key, SDK/JDK binaries, emulator images or player data.
The 49 MB texture payloads and remaining client assets are recovered from the
public signed APK. A clean-machine build and byte-identical recompilation have
not been verified.

Download the release's `decrypt_source_backup.cjs` and verify the encrypted ZIP
SHA-256 against `source-backup.json`. With Node.js, run:

```powershell
node decrypt_source_backup.cjs scene-source.zip.enc restored.zip C:/private/renderer-source-aes256.key
```

The existing 32-byte AES key remains separately at
`%USERPROFILE%/.codex/private/russia-rp-unified/renderer-source-aes256.key`.
It is the same private source-backup key used for 2.1.0. The encrypted archive
cannot be recovered without it. The signing key and password are separate.
Neither key is uploaded. The helper authenticates the AES-256-GCM header/tag,
checks the plaintext length and SHA-256, and refuses to replace an existing ZIP.

Preserve the ZIP's `work/...` directory tree in a fresh workspace and verify every
member against `SOURCE-SNAPSHOT.json` before running code. Extract no absolute
paths, parent traversal or symlinks. Restore client assets with the included
`restore_client_assets.py` from this public artifact in `outputs`:

- `RUSSIA-RP-2.2.0.apk`, 233666765 bytes,
  SHA-256 `f96f2156060a39b6c7436adcfa8f7120767070eae4d68e3e4b86051656588c03`.
- The build's preserved base is `RUSSIA-RP-2.1.0.apk`, 179545229 bytes,
  SHA-256 `7b9419c1f52aa09d715da0048789c5e8ec6c05f83592f15e9583ae795555a91c`.
- Its latest winter interface is verified against `RUSSIA-RP-2.0.7.apk`,
  180843474 bytes, SHA-256
  `d7a7a490794fbfe440a20ea1f63835752b54bd52fdb7a934cf781efe7e652fa9`.

They are available under the corresponding `russia-rp-v2.2.0`,
`russia-rp-v2.1.0` and `russia-rp-v2.0.7` releases of
`kennethlaffelay-art/RUSSIA-RP` on GitHub.
Source restoration checks all asset hashes and never replaces modified files.
Recreating the reviewed source snapshot does not recreate private signing keys.

The saved `work/unified-launch-20261206/toolchain/toolchain.json` contains trusted
Android build-tools/platform pins and machine-specific paths. Java 25 was used;
its binary is not included or pinned. Install a supported JDK and the exact
recorded official Android SDK packages, verify their sizes/hashes, and rebase
`java`, `javac`, `keytool`, `android_jar`, `d8_jar`, `apksigner_jar`, `aapt2`,
`zipalign` and `core_lambda_stubs` paths. The current scripts target Windows.

NDK r27d (`27.3.13750724`) is pinned in the archived `toolchain/ndk-plan.json`.
`bootstrap_ndk.py` uses the included `download_pinned.py` to install the verified
official archive at a short Windows path. Inspect/rebase that path for the new
workspace. The shadow prototype's `build_prototype.py` additionally has an
explicit `NDK` tools path that must be rebased. Do not remove an existing SDK/NDK.

After restoring assets and tool paths, regenerate compile-only signatures with
`integration/Java/compile_wrappers.py`, then build the native sources and client.
Compile-only donor classes must remain classpath dependencies. The old renderer
and new shadow module have different native build reports and JNI contracts;
`build_game.py` validates both. Changing source/tool paths invalidates old build
locks: regenerate reports and repeat relevant tests before publishing a rebuild.

Signing a compatible update requires the external `russia-rp-unified.p12` and
`keystore.pass` in the private profile directory expected by the scripts.
Without them, source/native compilation is possible, but a compatible signed
update cannot be recreated from an APK or this archive.

The shadow fixtures prove relocation chaining, bounds and fallbacks in Android
x86_64; they do not prove ARM gameplay or GPU allocation/performance. The Android
cache test proves app-UID activation and all 313 output hashes. Actual appearance,
shadow activation and performance on a physical ARM phone remain separate tests.
