HEADLESS ANDROID SCENE-LIBRARY LAB — OWN PACKAGES ONLY

Builder: python build_labs.py --report <current scene-build-report.json>
It pins every source/artifact in that report, checks actual ELF machine, exactly
three JNI exports, NEEDED allowlist and16KiB LOAD alignment. Each small APK has
the exact corresponding production librrpshadows.so and two Java classes. Official
apksigner V2 and zipalign16KiB verify the final packages; aapt2 confirms no Activity,
service, receiver, provider or permission. TargetSDK30, minimum26, debuggable.

The three package names are exactly
  com.russiarp.graphics244qa.q01a2324a.arm32
  com.russiarp.graphics244qa.q01a2324a.arm64
  com.russiarp.graphics244qa.q01a2324a.x64
No package or application component of the installed game is addressed by this
builder or runner. Instrumentation has no UI and targets only its own package.
It reads only its own /proc/self/maps and own files/report-<nonce>.json.

Signing uses a separate, newly generated ephemeral LAB PKCS12/key password in
the user's private .codex/private-lab profile. No production key is read or used.
The public report includes only certificate SHA256, never private signing data.
ARM64/x64 APKs can exceed1MiB because the exact uncompressed production SOs are
preserved; each complete LAB artifact is bounded below2MiB. No large APK copy or
AVD image is created. Builds use immutable source-content/native-receipt folders.

Runner, only after the parent grants the GPU lease:
  python run_labs.py --lab-report <lab-build-report.json> --allow-lab-install --gpu-lease granted
The runner is fixed to existing ADB server5038 / emulator-5580, asserts emulator
identity, and never starts/stops/restarts an AVD. It installs only the exact three
LAB packages. A preexisting package is refused unless its current device APK SHA
equals a previously saved local artifact whose official signer matches this
runner's ownership receipt. Foreign/main package names are always rejected.
No package is uninstalled or cleared. Only own LAB processes are force-stopped.

Instrumentation performs five cycles of no-current-context, requested GLES2
offscreen32x32 pbuffer, and requested GLES3 pbuffer. It records actual version,
renderer/vendor and limits, repeatedly install/JSON-stats/disable. Game and MP
must be absent from its own process. Install must return false, all reported
enabled/installed flags remain false, hook counts zero, stats schema/full nested
objects valid. Context ownership remains intact and every pbuffer is released.
The report records actual context versions rather than assuming requested=actual.
Contextless-only execution is available explicitly, with no EGL contexts created.

This verifies Android loader/JNI/fail-closed behavior and offscreen context
lifecycle. ARM code is translated on the existing x86 emulator; it is not native
ARM hardware, a physical phone, Game startup, shader pixel qualification, actual
hook installation, a gameplay frame, FPS or thermal performance. No network
permission, UI flow or production application/data operation is present.

No install or GPU execution is implied by a successful build report. Actual
matrix receipts are separate and bind the exact native/artifact/source hashes.
