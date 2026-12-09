# Directed lighting laboratory

This isolated stage belongs to the engine and graphics task through 9 December
2026 10:00 Moscow. It extends the OFF point-light shader research with a smooth
spotlight cone. All production and published 2.4.4/2.4.5 inputs remain immutable.

No live Game/MP/native hook, queue opcode, uniform ID, Android client install,
cache, asset bank, server or APK modification is allowed in this stage. New
spotlight uniforms are laboratory-only explicit GLES uniforms. Do not describe
them as supported by the native constant cache or as a completed headlight port.

Root owns shader generation and stage integration. Bridge owns reference/ CPU
math and adversarial cases. A separate reviewer owns validation/ GPU checks.
Keep formula assumptions and the unproven native transport/lifetime visible.
Only real test observations may be marked passed. Android SwiftShader, host GPU,
physical device and actual game are separate qualification scopes.
