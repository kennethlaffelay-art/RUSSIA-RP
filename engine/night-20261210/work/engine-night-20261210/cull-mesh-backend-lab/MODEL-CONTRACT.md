# Conditional CPU model, not a GPU certificate

The only issuing domain is `CPUBinary32NearestHelperL1Two`, with opaque ID
`0x4350554633320001`. It names a mathematical CPU binary32 nearest-rounding
model. It does not name or qualify Intel, ANGLE, SwiftShader, an Android GLES
implementation, a GLSL compiler, or live interpolation. Unknown/GPU domain emits
provided=0 and retains all lights. Source hashes identify the necessary V7
radial guard; they do not prove any driver's arithmetic. This lab performs no
GPU/ADB operations and does not activate the cull in Game or a GPU fixture.

The fixed domain consists of four immutable layouts of one known triangle,
identity linear transform, camera (0,0,3) or (-32768,16384,3), and object origin
(cameraX+[0 or .125],cameraY,0). Active light coordinates are bounded by 2^20,
and 1e-4 < radius <=4. Local vertices have component magnitude below1. The
actual known local AABB contains origin, hence its affine world box contains
object translation T. The factory binds every Result field (accepted,
referencedCount,reserved,min/max/localAbs float bits and full SHA), owned known
fixture pointers/layout/revision, source pair, and all input/Authority frame,
context,generation,camera/entity/geometry/transform/light identities. evaluate
constructs numeric geometry internally from PreparedMesh and checks its object
and snapshot leases. Raw numeric structs remain caller data; this is not a
security boundary or proof of arbitrary pointer readability.

Assume three finite binary32 interpolation/helper coefficients with absolute
sum <=2 and separately rounded binary32 products/additions. Relative vertex
components have magnitude <=4. Three products plus two additions have exact
weighted term sum <=8; allowing an intentionally loose absolute roundoff <1
per operation bounds each interpolated component |q|<13. No condition that a
helper lies inside the actual triangle is required by this loose bound.

World light minus camera is below2^21, so its binary32 rounding error is <1.
Subtracting q is below2^22 and again has rounding error <1. In
L-T = d + q -(T-C) + subtraction roundoff, every remainder component is
less than13+3+1+1=18. Its Euclidean length is less than32.

The exact frozen V7 sources cannot contribute a light without passing their
nonnegative squared-distance/radius guard. Radius <=4 implies each modeled
|d_j|<8: a component >=8 already squares far beyond the radius squared. Within
this range, three squares, two nonnegative additions and radius squaring each
have binary32 absolute error far below1/16. Thus guard passage implies
||d||^2 < r^2+6/16 < r^2+1 and ||d||<r+1. Since T belongs to the actual box,
ideal distance(box,L) <=||L-T|| <r+33. Hardcoded slack64 exceeds this bound.
It is neither measured nor tunable. Other cone/normal/color/alpha gates can
only suppress a contribution and cannot weaken this necessary radial guard.

The operation model and helper bound are explicit mathematical premises,
not established GPU-driver behavior. A valid CPU-only result must never be
relabelled as a live driver error certificate. The independent peer's
DOMAIN-MATH.md records the same argument with its own preserved draft witness.

The old draft public factory compared digest without all AABB fields. Its
compiled happy-path tests passed, but the independent forged-AABB witness
showed that factory was not qualified. The original source and build remain
under history-draft-v1 and build/r-4d0374aa. The corrected compiled test retains
the near light for the exact reproduced forgery and rejects each changed
bound/count/reserved/lease/source premise. No old evidence has been erased.
