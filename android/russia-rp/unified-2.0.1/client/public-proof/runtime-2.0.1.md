# Android runtime — 2.0.1 compatibility guard

Installed APK: version 2.0.1 / code 82, SHA-256 `47c9af43635d909aeb085b56c5e81e85ea42dfef2e317b30e066030313b392eb`, 135,256,905 bytes. This is separate from the retained 2.0.0 crash report.

On the task-local API 30 Google APIs emulator, update installation succeeded and the launcher cold-started in 519 ms. Android retained the prior forced `armeabi-v7a` package ABI despite the install override requesting ARM64; this report therefore records an actual **32-bit translated** 2.0.1 test, not a second ARM64 test.

The actual APK completed its full 313-file SHA check and wrote the new ready PIN `93fd078a5527c052fbd43f05f31e76fa45cb8b8fe0f72372674e2723f0ff87e2`. RMLT's existing runtime log is no longer a managed download target. UI screenshot: `cache-check.png`.

Play called the donor's public ShadowHook API with the exact UNIQUE-mode config verified in Game's original class initializer. It returned 12. The launcher displayed: «Игровой движок не поддерживает эту среду запуска. Ошибка инициализации: 12». The process remained PID **7992** before/after, the resumed activity remained the source launcher, no Multiplayer activity was started and no FATAL EXCEPTION / native fatal signal occurred. Screenshot and UI evidence: `safe-error.png`, `safe-error.xml`; logs: `preflight.logcat.txt`, `pid-check.json`.

The guard runs before game native libraries are loaded by Game's class initializer. It uses no private fields, synthetic root pointers, JNI replacement or native patch. The compiled helper separately passed four JVM cases: success zero, direct error 12, latched error and missing API. The real native-ARM zero/success path is **not** verified by this emulator; a physical ARM game/render/server session remains untested. Earlier 2.0.0 ARM64 and ARMv7 attempts both exposed the translator's ShadowHook linker failure.

This verifies stable launcher/cache behavior and safe refusal of the known unsupported runtime. It does not claim that a rendered game or server connection passed on this emulator.
