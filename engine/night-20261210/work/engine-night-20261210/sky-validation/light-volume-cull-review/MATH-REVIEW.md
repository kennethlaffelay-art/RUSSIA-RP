Independent scope and arithmetic review

The ideal object box is the affine image enclosure of the supplied local AABB.
For each matrix row, choosing the appropriate local endpoint according to the
coefficient sign gives exact real extrema. Each binary64 product and addition is
expanded outward before the next operation, so the resulting world intervals
contain those extrema. Binary32 values are decoded through integer fields,
including subnormals, rather than a potentially DAZ floating conversion.

For an exact operation with a finite normal binary64 result, moving one ULP in
the required direction encloses correctly rounded nearest or directed results.
If the result is tiny or flushed to zero, expanding to negative/positive minimum
normal encloses the lost subnormal result. A normal-boundary expansion can
produce a positive lower or negative upper subnormal endpoint; subsequent DAZ
maps those toward zero, which expands rather than shrinks the enclosure. The
required compiler contract excludes fast math/reassociation; volatile operation
stores separate multiplication and addition. The independent probe additionally
uses explicit contraction-off compilation and actual host FTZ/DAZ controls.

Distance from the sphere center to the enlarged box is no greater than distance
to the ideal box. Subtracting downward, clamping negative gaps to zero, squaring
downward and adding downward therefore gives a conservative nonnegative lower
bound. Radius plus nonnegative certified distance slack is added and squared
upward. A bit is cleared only when the lower squared distance is strictly larger
than this upper squared radius. Exact touch cannot clear. Any aborted arithmetic
returns the whole original mask, discarding earlier tentative clears.

Finite binary32 products in the affine rows are below 2^256 in magnitude. Three
terms plus translation remain far below binary64 overflow; squared box gaps
remain below about 2^520. Very large binary64 slack can overflow its radius
bound, in which case the whole mask is retained. This numeric fact establishes
neither GPU arithmetic safety nor native view/projection/fog safety; frozen
range549e and native material/raster admission remain separate requirements.

The exact identity match is only coherence checking. The error envelope must
promise that every shader/interpolator/helper sample that could contribute
implies ideal box-to-center distance no greater than ideal radius plus slack.
No live source/driver error producer has been implemented. Forged matching
identities, bounds, digests or envelopes cannot be authenticated by this pure
function. Unknown or stale camera/context/program/source/driver/light/object
contracts keep all bits; invalid geometry quarantines while retaining the mask.
Callers must use a separately validated safe original fallback or skip a
quarantined input; retaining its mask does not authorize drawing unsafe geometry.
They must not reinterpret quarantine as qualified data. Proposed masks are
always a subset of the input; inactive bits
are never enabled.

This is a three-sphere numeric broadphase over static local geometry. It does
not replace source ownership, immutable buffer capture, deformation bounds,
spot-cone evaluation, draw freshness or actual renderer certificate production.
No GL, Android, Game or physical GPU execution is claimed by this review.
