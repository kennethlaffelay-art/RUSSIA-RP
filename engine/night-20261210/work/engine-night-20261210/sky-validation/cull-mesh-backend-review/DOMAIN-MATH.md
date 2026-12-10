Independent CPU-domain error argument, conditional on complete input binding

This argument concerns the specified CPU binary32 operation model only. It does
not certify a GPU driver, GLSL compiler, interpolator or real helper invocation.
Exact V7 source hashes identify the intended operations and distance guard;
they do not prove that a physical GPU executes this floating-point model.

The domain consists of the four immutable layouts of the same triangle. Raw
local coordinates have magnitude below1. The linear matrix is identity, the
camera is either(0,0,3) or(-32768,16384,3), and object translation is that camera
XY plus x-offset0 or.125, with object z0. Thus the object origin relative to the
camera has component magnitude at most3, and each binary32 relative vertex
component has magnitude at most4. The known local AABB contains local origin;
its ideal affine world AABB therefore contains object translation T.

For three finite binary32 interpolation/helper coefficients with sum of absolute
values<=2, exact weighted absolute terms sum to at most8. Each of three rounded
products has absolute error less than1, and each of two rounded additions has
absolute error less than1. These deliberately loose bounds give absolute
interpolated relative component |q|<13. No condition that the helper point lies
inside the geometric triangle is needed for this loose enclosure.

Active world light-center components have magnitude<=2^20 and camera components
<=32768, so exact L-C has magnitude<2^21. Its binary32 rounding error is less
than1. Subtracting q has magnitude<2^22 and again rounding error less than1.
With d the modeled shader delta, each component of the remainder in

    L-T = d + q - (T-C) + subtraction-rounding terms

has magnitude less than13+3+1+1=18. Its Euclidean magnitude is therefore less
than18*sqrt(3)<32.

The fixed source must pass its nonnegative squared-distance guard before a
light contributes, and active radius r<=4. If any |d_component|>=8, its rounded
square alone exceeds16; monotone additions of nonnegative terms cannot then
pass the radius-squared guard. Hence all |d_component|<8 in a contributing case.
Within this range, each of three squared terms, two nonnegative additions and
the radius-squared multiplication has absolute binary32 roundoff far below
1/16. Consequently the guard implies

    exact ||d||^2 < r^2 + 6/16 < r^2+1,
    exact ||d|| < r+1.

The ideal box-to-center distance is no greater than ||L-T||, so contribution
implies ideal box distance <r+33. The fixed slack64 safely exceeds this very
loose CPU-model bound. This uses finite bounded operations and no tunable or
measured approximation. A tiny/zero normal, cone/color/alpha or other rejecting
gate can only suppress contribution and cannot weaken this necessary guard.

All premises must be bound by the factory: exact computed geometry fields,
known immutable layouts/semantics, copied transform/camera/light bits, valid
source/ticket/context/frame/object identities and fixed CPU-model domain. A
digest-only match to caller-supplied arbitrary AABB fields is insufficient; the
preserved draft-v1 counterexample demonstrates that missing binding. A forged
AABB can fail the premise that T belongs to the actual known geometry box.

The caller cannot supply a production-driver ID to this factory. Unknown/GPU
domain or stale/incoherent premises must emit no CPU envelope and retain the
original masks. Even a valid CPU-only result must not be relabelled as a live
GPU-error certificate. Generic public numeric structs remain caller data and
are not cryptographic or resource-ownership attestation.
