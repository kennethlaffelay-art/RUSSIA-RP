Supplement to the unchanged README and CPU peer76ef4514.

A fresh private cache belongs to each backend construction/restart. Numeric
ticket generations, context epochs, GL names, source IDs and locations can all
repeat in an independently restarted owner. Sharing its predecessor's valid
cache without an explicit invalidateAll would incorrectly treat matching IDs as
residency proof. The combined V7 Backend owns its cache as a noncopyable member;
its construction creates fresh empty state.

Actual host GPU evidence is now present in gpu/gpu-report.json SHA256
60ddd2d6b97ea648bd60340f38ced3c52439c58751e784f8dd7b48079aa494b0.
It passed 32 scenarios with 27 ready GL draws, 1,392 all48-lane readbacks, and
259 real Write callbacks. It proves 14→0→1 writes, signed-zero bit detection,
HUD/re-enable, real same-GLuint relink with 11 actual location changes, external
mutation repair, partial failure/interruption/reentrant refusal, and uncached
full14 capacity fallback. The A→B→explicit-bindA zero-write hit checks the caller
binding obligation. Every non-ready candidate draw is skipped.

Some single-field identity probes are intentionally synthetic finite cache tests;
they do not authorize relabelling a source policy or imply an admissible camera,
geometry/raster/material lease. Known native initialization locations are audited
as disjoint from all14 cached locations. No Game hook, native render queue,
physical device, actual EGL context destruction, TSAN, GPU timing or FPS result
is claimed. Source/range admission and immediate intended-program binding remain
separate obligations even when drawReady reports uniform residency.
