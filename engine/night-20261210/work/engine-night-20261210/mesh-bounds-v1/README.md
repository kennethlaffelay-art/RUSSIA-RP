Owned static mesh bounds — OFF component

`mesh_bounds.h` computes exact local AABB and per-axis absolute maxima from the
positions actually referenced by a draw. It reads little-endian IEEE754 binary32
x/y/z, an explicit vertex byte offset/stride/count, and optional tightly packed
u16/u32 index storage with its own offset/count. Draw first/count selects either
vertices or indices. A nonzero stride of at least12 is required. There is no
baseVertex, compression, packed position format, skin deformation, normal/UV
regeneration, primitive topology processing, GL call or Game hook.

The caller must own a genuinely readable allocation of the declared length and
keep it immutable throughout compute. Metadata checks cannot establish whether
an arbitrary pointer is mapped/readable, owns the current GL buffer, belongs to
this renderer, or remained unchanged after this call. No thread mutates these
spans during the computation. Copy/retain results under a real revision lease
before use. Compute once at owned upload/revision, not on every draw/frame.

Each source span is capped at64MiB and work at2^20 referenced positions. An
explicit smaller reference budget is allowed; zero or a budget above the fixed
maximum rejects. Every descriptor extent, draw range, multiplication/addition
and actual component/index read is checked before dereference. The descriptor's
complete declared array extent must fit its span, even when only a draw subset
is referenced. Only referenced vertex values must be finite. Unused vertices,
attributes and padding do not expand the draw's bounds. Arrays mode ignores the
index descriptor altogether. u16/u32 here describe CPU bytes, not a claim that a
particular GLES device accepts unsigned-int element draws.

Empty draws, malformed/out-of-range metadata, invalid indices, NaN and infinity
return an all-zero88-byte Result with accepted=0. Caller must route original;
there is no permissive partial result. Finite coordinates are never clamped.
Binary32 bounds are selected by integer bit ordering, preserving finite
subnormal extrema even if the host uses FTZ; AABB zero endpoints are canonical
positive zero. A finite FLT_MAX bound can be computed but the separate range
adapter rejects it because the frozen range policy requires localAbs<=4096.

The complete32-byte SHA-256 covers this versioned semantic stream:

    ASCII8 "RRP-MB1\0"
    LEu32 mode: 0 arrays, 1 indexed (u16/u32 storage distinction excluded)
    LEu64 reference count
    repeated in draw order:
        LEu64 logical vertex index
        LEu32 x bits, LEu32 y bits, LEu32 z bits

Reference order, duplicate references and raw signed-zero bits are retained.
Equivalent physical offsets/strides and u16/u32 index widths give the same
digest when their semantic indexed sequence matches. Arrays and indexed modes
remain distinct. This is a full semantic index/position digest, not a whole-VBO,
attribute, memory ownership, renderer identity, mutation or cryptographic
attestation. The streaming fixed-stack SHA implementation uses the same standard
rounds/constants as the frozen material helper; hashlib independently verifies
raw SHA vectors and each accepted semantic stream. No padded dynamic vector is
used by the component.

`range_adapter.h` copies the computed localAbs and full digest into frozen549e
GeometryBounds using explicit caller-supplied TrustedGeometryLease entity,
geometrySerial and meshRevision. Those IDs are not discovered/authenticated.
The adapter checks finite localAbs<=4096 and nonzero IDs/digest; it cannot detect
a caller fabricating a Result or stale lease. A deliberate forged-result test
demonstrates that limit. Actual immutable buffer capture/ownership, revision
generation, camera/program/draw freshness, native material prerequisites and
raster/perspective/helper-lane certificate production remain separate gates.

Evidence is source-bound and separate:

- build/r-e499c10b/report.json:268 deterministic actual host checks and all three
  NDK ABI builds with zero undefined imports; allocation-free freestanding code.
- build/r-e499c10b/native-vm.json:the same268 checks execute separately on ARM32
  and ARM64 in bounded instruction VMs. These are not Android processes.
- property-report.json:1,600 randomized binary32/layout inputs,2,420 actual
  compute calls,653 zero-result rejections,1,905 hashlib comparisons and162
  equivalent-storage digest checks. Real STATIC postbox1/pumpkin01 local buffers
  match independent numpy min/max exactly, including unaligned stride37/offset7
  layouts and u16→u32 storage changes. No animated skin AABB claim.
- edge-report.json:18 additional malformed index metadata cases, null-index and
  exact2^20-reference work-boundary calls. The maximum accepted semantic stream
  independently matches hashlib; the same input rejects under a smaller budget.
- history-edge-v1 retains a fixture expectation corrected before v2 success:
  four u16 indices fit in12bytes, so its original rejection assertion was wrong.
  The parser was unchanged; the corrected case uses floor(byteLength/width)+1.

No GL/ADB, APK, Game buffer, shader, frozen V6/V7/cache, production246 source or
qualification report was edited. No FPS, timing, physical GPU, actual live draw,
renderer certificate or security guarantee follows from these bounded tests.
