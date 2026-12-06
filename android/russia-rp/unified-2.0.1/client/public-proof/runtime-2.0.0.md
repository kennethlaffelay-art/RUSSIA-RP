# Android emulator runtime — 2.0.0

APK installed: `outputs/RUSSIA-RP-2.0.0.apk`, 135,256,905 bytes, SHA-256 `9b52b2302b59d59d7625b77fb97ee77603459895528c0c33398b0f260177db85`.

Fresh task-local API 30 Google APIs x86_64 AVD booted in 33.6 seconds with WHPX acceleration, software GLES and `libndk_translation.so`. Both ARM64 and ARMv7 ABIs were advertised. AVD/user/emulator directories are under this folder; ADB uses isolated server port 5038, device `emulator-5580`. No physical phone or existing Android data was used.

## Launcher, permission and cache checks

- Install succeeded; new LauncherActivity cold start 565 ms, PID 5622, correct resumed activity, no launcher fatal exception.
- Screenshot/UI hierarchy show the Russian RUSSIA launcher and its controls (`launcher.png`, `launcher.xml`).
- The access button opened the correct Android all-files permission screen; enabling its switch yielded MANAGE_EXTERNAL_STORAGE allow.
- Wake button opened the system SAF tree picker (`wake-picker.png/.xml`). This verifies opening the picker on this emulator; a real phone's Wake selection/import was not tested.
- Public materialized generation-20 cache: 314 files / 3,433,137,406 bytes copied into the fresh device's RMLT in 19.8 s. The actual APK performed its SHA checks, created local defaults and a ready marker, and enabled Play without changing PID (`cache-result.png/.xml`).

## Native game attempts

New launcher Play with test nickname invoked the preserved Multiplayer activity. Native Game/multiplayer loaded, selected `/storage/emulated/0/RMLT/`, created EGL and audio, then aborted before a rendered game or server connection. ShadowHook 1.0.10 initialization had already returned **12** (`INIT_LINKER`). The missing NvUtilInit hook left multiplayer's storage pointer null.

The first attempt was untraced. A metadata-only single-NVEvent-thread syscall trace independently showed attempts to open literal `(null)loader/texdbs.cfg`, `(null)texdb/...`, `(null)fonts/arial_bold.ttf` and `(null)SAMP/fonts/arial_bold.ttf`, ending ENOENT and the ImGui AddFontFromFileTTF assertion. The actual font exists with its pinned 352,224-byte hash and valid SFNT header. No font contents, private logs, credentials or syscall read/write buffers were printed.

Control: fresh process → original MainActivity → Multiplayer produced the same ShadowHook 12, null-prefixed font paths and SIGABRT. Thus running the old Main did not supply a missing Java bootstrap step. Another test forced `armeabi-v7a`: install succeeded, primary ABI changed, source launcher cold start 630 ms succeeded, and native game again failed with ShadowHook 12 / the same assertion. These results identify a blocker in both emulator native-translation hook paths, rather than proving a failure on native ARM hardware.

The all-thread strace diagnostic interfered with process scheduling and caused an ANR; that diagnostic was discarded for behavior claims. The successful single-thread trace and the original untraced crash are retained separately. No native library, private global pointer, cache path or font path was patched to hide the failure.

## Scope and next result

Launcher, normal permission flow, picker opening and full on-device cache SHA validation passed. **Native game/rendering/server connection did not pass on this emulator.** Physical ARM startup remains unverified. Separate audit `server/font-native-root-audit.json` contains the ELF hook/writer evidence.

During this test the managed target list was found to include `reBRClientLog.txt`; this mutable log is excluded in the separately prepared 2.0.1 cache contract (313 files). All results above describe installed 2.0.0, not an uninstalled future version. The AVD remains available for the parent to retest the updated launcher/gate.
