Append-only classification of the frozen combined Android result62b915120c69.
Execution receipt SHA256:
6ba7b27635e01db737c15ec9f5d80742adfa80d19b41a312dee7f34b2c191b11
Raw report SHA256:
731dfb938f0c72c0eb8c749cea4791ddc11bd6cbdeb67e7d1ca3ba7cfed35260

The raw historical nativeRGBAExactComparisons=52 counter groups two different
operations. They must be reported separately:

- 29 owned zero48-packet draws perform a candidate/native two-image RGBA-exact
  runtime comparison.
- 23 original callbacks render the native source directly once. These establish
  routing/native execution without new-light writes inside that callback; they
  are not 23 additional candidate/native two-image comparisons.

The 53 owned draws perform source-bound all48 uniform readbacks, whole-image
alpha checks, and runtime V7 CPU-oracle checks. The reported worst RGB error is
0.363934 byte under the unchanged3-byte RGB/1.1-byte alpha targets. Per-draw raw
RGB pixels are not persisted in the receipt. Independent source review and CPU
target recomputation do not constitute independent raw GPU pixel remeasurement.

The original callback's newUniformCalls=0 describes that callback itself. Cache
failure/interruption may already have written part of the candidate packet:
the fixture deliberately fails after three writes and interrupts after two,
suppresses both candidate draws, and repairs all14 objects before later drawing.
A separate bind failure performs no candidate draw. Never interpret original
routing as rolling back or erasing preceding partial GL uniform writes.

The 17 zero-write draws still bind their intended program before apply and read
back all48 resident lanes. Known ordinary native locations are audited disjoint.
The two-native-thread pipeline and all1278 canonical/config/package guards passed.
This remains a standalone software GLES2 fixture, with no Game queue/source owner,
real renderer certificate producer, physical phone, actual EGL context loss, GPU
timing or FPS result. Frozen source/build/raw/receipt bytes are unchanged.
