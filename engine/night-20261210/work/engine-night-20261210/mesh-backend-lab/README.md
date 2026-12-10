Owned mesh bytes → computed bounds → V7 backend → private cache → GPU

This new standalone OFF lab connects frozen mesh parser daacc1be and adapter
86c6b8aa to frozen backend3734/core151fe/cache3d4f. Earlier code/proofs are unchanged.
It computes geometry bounds from the SAME retained immutable CPU position/index
bytes passed to GLBufferData, instead of supplying a handwritten localAbs value.

Four fixtures represent one canonical triangle in different physical layouts:
stride36 arrays; prefix8/stride44 arrays; stride36 with u16 indices at offset2;
prefix4/stride40 with u32 indices at offset4. Position/color/UV offsets and every
draw mode/count are explicit. u32 elements require the actual driver extension;
unsupported contexts stop before candidate uploads. These are four layout
fixtures, not four recovered Game assets or a general GL format implementation.

A real native producer thread runs PreparedMesh::prepare once per owned revision.
It checks the referenced triangle, computes the frozen parser's exact AABB and
full semantic SHA256, and hashes whole vertex/index storage. Retained storage is
static const fixture data. The context thread uploads those exact pointer/length
pairs to six candidate buffers, checks GL sizes/errors, then draws those buffers
with the declared stride/offset and array/u16/u32 paths. It does not recompute the
mesh on every frame. Whole-storage SHA covers padding/attributes, while semantic
SHA covers draw mode, ordered references and raw referenced xyz bits.

For each draw, the frozen range adapter stamps the computed localAbs/full32-byte
digest with the current geometry lease. Bounds, draw-range and raster-envelope
records all carry that same digest/revision. Frozen camera/source/generation and
range gates precede backend/cache use. The intended program is bound before every
apply, including zero-write hits; all48 lanes are read back on every ready draw.

The four original/large-translation/object-offset helper envelopes were already
independently reviewed for this exact triangle. The same referenced position
bits/order across all layouts preserve those controlled envelopes. No general
renderer clipping/helper/material certificate producer is implemented. Coherent
IDs/certificates alone do not authenticate a live renderer snapshot.

Quarantine is deliberately separate from original geometry. Six NEW malformed
spans (null/short/overflowing-offset/short-stride, owned NaN position, invalid
owned index) fail preparation and expose no candidate upload bytes. They cause
no candidate upload, draw or GPU readback. Metadata checks reject before an
out-of-range dereference; NaN/index-value rejection may safely read the owned
CPU bytes needed to validate them. The original callback uses a separately
retained, known-valid original triangle A. It never interprets the corrupt new
indices, and this lab does not claim that corrupted arbitrary assets can safely
fall back through their same invalid data.

Owned readable allocation length and immutability are caller preconditions.
PreparedMesh cannot establish that an arbitrary pointer is mapped, belongs to
Game/GL, or remains unchanged. It is a restricted static-triangle adapter; skin
deformation, new UV/normal generation, baseVertex, compressed formats, arbitrary
topology, real renderer resource capture/revision and native queue compatibility
remain outside its scope. Native material/texture/view/projection/fog safety is
still controlled fixture input. Full-storage hashes and API pointer identity are
source-bound evidence, not cryptographic GPU-memory attestation.

Evidence:645 host checks, all3 NDK ABI builds without undefined imports, and645
checks each on the exact ARM32/ARM64 artifacts in bounded instruction VMs. The
standalone Android software GLES2 run passed13,523 checks+487 producer checks,
four layouts/six candidate uploads,65 computed-bounds draws/3,120 all48 readbacks,
17 zero-write verified draws and actual14→0→1 writes. Sixty-five source-bound V7
oracle assertions reported max0.363934 byte under unchanged RGB3/alpha1.1 limits.
All1278 canonical inputs/APK stream hashes/config/four-package identities stayed
unchanged; the installed main client stayed stopped. No APK/Activity/Game launch.

See ANDROID-METRICS.md for precise runtime assertion/counter classification.
Compiled-only V1 is preserved under android/history-v1 before the final startup
capability guard; it was never executed. No raw per-draw RGB persistence, physical
phone, actual EGL context loss, TSAN, GPU timing, battery/thermal or FPS result.
