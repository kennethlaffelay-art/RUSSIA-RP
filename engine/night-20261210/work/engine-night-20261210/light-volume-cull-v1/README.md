Conservative three-light/static-AABB broadphase — OFF component

This allocation-free module proposes a subset of a three-bit active mask.
It never enables a bit, uploads uniforms or admits a draw. It transforms a
computed STATIC local AABB through a finite affine binary32 matrix. A sphere
is excluded only when a DOWN-rounded distance-squared lower bound to the
expanded world AABB is STRICTLY greater than an UP-rounded (radius+slack)^2.
Touching/overlap keep the light. There is no cone, visibility or occlusion test.

A truthful explicit ErrorEnvelope must certify this implication for ALL possibly
contributing shader/interpolator/helper samples:

    distance(ideal affine AABB, ideal center) <= ideal radius + slack

Slack covers actual GPU matrix/camera-relative subtraction, interpolation/helper
positions, light/radius uncertainty and the named source/driver error contract.
It is not inferred from CPU bounds or assumed zero. provided=1 and matching
fields are caller promises, not evidence that the implication is true. No live
error-envelope producer is implemented. A zero slack requires its own proof.

The envelope binds nonzero trusted entity/geometrySerial/meshRevision/
transformSerial, full meshSHA, lightSnapshotSerial/activeMask, frame/context/
programGeneration/sourceContractID/driverContractID/cameraSerial, exact camera
F32 bits, copied matrix bits and active sphere bits. Any missing/stale mismatch
keeps ALL original bits, including camera-only changes. The mesh Result must be
the correct immutable output of its owned static-buffer computation. Forged or
mutated bounds/digest/leases break caller preconditions; there is no renderer,
memory ownership, mutation or cryptographic attestation here.

Statuses have separate meanings:

- Qualified: numeric proposal valid UNDER a truthful matching envelope. It does
  not prove geometry, shader, native material, raster or live draw safety.
- KeepAllUncertain: original mask retained because error evidence is unknown,
  stale, invalid or arithmetic is unbounded. Existing admission still applies.
- NoActive: valid numeric mesh/matrix/camera and empty mask; no light enabled.
- Quarantine: malformed mask/mesh/nonaffine or nonfinite matrix/camera/active
  sphere. Original mask retained for diagnosis, NEVER authorization to draw
  unsafe original geometry. Caller must quarantine and use its separately
  validated safe original fallback or skip. No partial bit-clears escape.

Inactive light payload is ignored. Finite negative radii reject; zero-radius
spheres are valid numeric points. FLT_MAX products may fit CPU binary64 while
failing the existing GPU/range contract; Qualified never bypasses that contract.
A future consumer must recanonicalize under its existing policy. This function
does not apply proposedMask to any frozen shader/packet/consumer.

Numeric enclosure argument

Binary32 values decode by integer bits into exact binary64, including subnormals
under DAZ/FTZ. Affine bottom-row checks use bits as well. Coefficient-sign-selected
local extrema multiply/add through volatile binary64 stores, each expanded one
ULP outward, with no fast-math, contraction or reassociation. Tiny arithmetic
results expand to +/-MIN_NORMAL. An adjacent-normal outward step can create a
positive lower/negative upper subnormal: DAZ-to-zero broadens that endpoint in
the safe direction. The resulting intervals enclose all exact affine corners.

Distance to this expanded box cannot exceed distance to the true affine mesh.
Nonnegative gaps, squares and sums round DOWN; calculated negative lower bounds
clamp to0. Radius+slack and its square round UP; a positive subnormal slack first
expands to MIN_NORMAL so DAZ cannot reduce it. Nonfinite operations abandon the
cull. Strict lower>upper proves outside; equality never clears. Source positions,
matrices, radii and artistic values are not clamped or renormalized.

Evidence remains separate:

- build/r-35bdfa8a/report.json:255 host checks, three actual NDK ABI builds with
  zero undefined imports. r-cc93a8ed retains the first fixture compile error
  (extra parenthesis), fixed without editing the header.
- build/r-35bdfa8a/native-vm.json:the same255 checks execute in bounded ARM32 and
  ARM64 instruction VMs, not Android processes/GPUs.
- property-report.json:3,000 random inputs/3,077 actual calls,7,965 exact Decimal
  corner enclosures,4,584 sphere proofs,3,206 clears and1,378 overlap/touch keeps.
  Decimal uses2,500digits and zero admission tolerance;2,048 exact F32 decodes.
  SVD supplies noncommuting/nonuniform/singular transforms and21,240 independent
  spectral-norm corner sanity checks; Decimal is the conservative proof oracle.
  Twelve real STATIC postbox/pumpkin cases cover identity,±32768,mirror,shear,
  tiny and nonuniform scales. No undeformed skin AABB claim.
- environment-report.json:a separate host-x86 bridge using the frozen header
  executes1,760 culls in nearest/down/up/toward-zero MXCSR modes, DAZ/FTZ off/on;
  all exact Decimal bounds/strict clears pass, plus880 F32 decodes. Full thread
  MXCSR is restored before return. FENV_ACCESS/rounding-math helper artifacts
  remain separate from unchanged three-ABI code, not a GPU error certificate.

No GL/ADB, APK, Game hook, live source/camera capture, live error/raster
certificate producer, physical phone, GPU timing or FPS claim. Frozen mesh,
V6/V7/cache/shaders and canonical production246 remain unchanged.
