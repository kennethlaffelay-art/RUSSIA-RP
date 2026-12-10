Bounded V6 uniform upload cache — isolated OFFLAB optimization

This separate header caches complete canonical 48-float packets supplied by the
V6 sink. The frozen V6 transport/proof and production 2.4.6 files are unchanged.
It reduces calls to the 14 logical GLSL uniform objects when their exact float
bits remain resident in an exclusively owned program. Call counts are measured;
no FPS or live Game performance claim is made.

The cache is owned by ONE context thread and ONE private program owner. Every
unknown/external GL uniform mutation, relink, location-table replacement, program
reuse, or context transition must invalidate it before use. Cross-thread writes
must be marshalled and ordered by that owner. This non-atomic table is not a
multi-thread uniform tracker. Known native matrix/material writes inside the same
owned sink may be disjoint only after explicitly auditing their actual locations
against all 14 cached locations; otherwise invalidate conservatively.

The owner MUST bind the intended GL program before apply AND draw, including on
a cache hit. A hit makes zero Write callbacks, so binding cannot be delegated
only to Write. `drawReady()` establishes uniform residency under these contracts;
it does not establish actual program binding, current EGL ownership, source or
ticket authorization, geometry/raster safety, or camera freshness. Those remain
the V6 consumer and private sink's responsibilities.

Typical owned-sink sequence:

1. Retain the current V6 source/generation/context and admitted draw snapshots.
2. Bind `key.binding.program` and perform audited, disjoint ordinary native state
   writes. Build the key from the complete ticket, source ID, actual GLuint,
   context epoch, and 14 actual reflected locations.
3. Call `cache.apply(key, canonicalPacket, checkedWriter, writerState)`.
4. Draw the admitted candidate only when `result.drawReady()` is true. Otherwise
   skip/defer that candidate or route its original draw; never draw partial new
   uniforms. `committed == false` alone is not failure: a capacity fallback can
   finish all 14 writes successfully and be draw-ready without a cache entry.

An initial packet writes all 14 objects. An identical packet writes zero. If
only ObjectOriginRelative changes, it writes one vec3 object. Comparisons are
bitwise, so positive and negative zero are distinct. All 48 lanes must be finite
before any callback; masks, source/range admission and actual snapshot ownership
are not reconstructed here. A changed complete key forces a full 14-object
upload, including a new ticket reusing the same actual GLuint. Old aliases for
that handle/context are cleared. The cache does not make an old ticket valid.

Every entry becomes invalid before its first required write. The new full
packet commits only after every required callback reports success and no
invalidation occurs. Failure at any position leaves the whole entry cold, so
the next accepted attempt writes all 14 objects. Callbacks must accurately report
the GL operation's result. The cache cannot roll back GL writes, which is why a
failed/interrupted attempt must not draw its candidate.

Invalidation is allowed reentrantly on the owning thread. It interrupts an active
upload and prevents commit. Reentrant `apply` is refused without writes and
invalidates the table, also interrupting its outer operation. The caller must
handle both results. No callback may retain a pointer into the temporary staged
packet. Input key and packet are copied before callbacks, so callback mutation
of the caller's original values cannot change a partly issued upload.

Storage is bounded: the default 64-entry cache is 19,568 bytes on Windows x64.
There is no allocator, GL call, thread operation, blocking wait, or eviction of
another live program in the core. Capacity exhaustion uses an uncached complete
14-write path for every such draw. Retirement should call `forgetProgram`; a
context transition should invalidate all entries. A mutation-serial exhaustion
also falls back permanently to uncached complete uploads until a new cache is
constructed. Cache copies/moves are disabled to prevent transferring valid
residency into another owner accidentally.

Current compiled evidence executes 2,303 deterministic checks on the host. The
same code compiles for three Android ABIs without undefined imports, and the
exact ARM32/ARM64 artifacts each execute those 2,303 checks in bounded instruction
VMs. Cases cover every lane's NaN/Inf rejection, signed zero, all 14 spans,
key/generation/context/location changes, write failures at positions 1 through
14, reentrant invalidation/apply, copied input mutation, and full-capacity
fallback without dropping a draw or evicting an existing entry.

Actual GPU evidence, when sealed, is a separate source/binary-bound report under
gpu/. No real renderer integration, physical phone, TSAN, universal external
mutation detection, driver timing or FPS result is implied by CPU call counts.
