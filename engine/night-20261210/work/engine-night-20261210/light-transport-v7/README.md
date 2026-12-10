Isolated V7 backend — explicit policy, frozen transport, private upload cache

This new backend supplies the twelve exact V7 shader pairs to the immutable
151fe386 V6 transport implementation through its existing SourcePolicy pointer
and count constructor. The default frozen V6 policy still rejects every V7
source pair. No V6 header, qualification report, default policy, or production
2.4.6 source/APK is edited. V7 intentionally replaces the legacy absolute point
lighting path; V6 point-byte-identity expectations are not its oracle.

Every Backend instance constructs its own fresh queue, producer, consumer,
consumer-only location table, and noncopyable upload cache. This prevents a
previous backend's matching numeric ticket1/context1/GLuint/sourceId from being
mistaken for new residency. The immutable supplied policy must outlive the
instance. Require configured() before publishing/using the producer; an invalid
hook configuration must stay on the caller's original rendering path.

The build hook compiles the exact policy bytes, computes their identities, checks
actual GL link status, reflects all 14 active name/type/size/location bindings,
and returns LinkProof plus the 14 locations. The location table is a value copy,
not an ownership grant. The frozen consumer still enforces source identity,
epoch, exclusivity, duplicate handles, generation, camera order and range gates
before it can call the backend's owned-draw adapter.

For every admitted owned draw, the adapter checks the location record against
the complete binding, binds the intended program BEFORE cache.apply (including
zero-write hits), then draws the candidate only if uniform residency is ready.
It uses the exact immutable draw matrix and snapshot supplied by the consumer.
Bind, write, interruption, or refusal failures route original without drawing a
partially updated candidate. Capacity exhaustion still performs all14 writes
and draws if they succeed. Known native matrix/material writes inside the same
sink must be audited disjoint from the 14 cached locations; any unknown/external
uniform mutation must invalidate residency. Retirement forgets the cache before
the owner retires its accepted program resource.

Build-result resource ownership remains explicit

A rejected raw LinkProof.program never becomes an owned ProgramBinding. Neither
the frozen consumer nor this adapter can blindly retire it: it may be a foreign
or already-owned duplicate. Hooks::build must clean up newly allocated resources
that it does not transfer successfully, or retain them in its own resource
registry for safe cleanup. Preserve an already-owned duplicate.

This includes the adapter's rejection of an invalid, missing, or duplicate
location table after Hooks::build returns. A new allocation with those locations
is marked unlinked and does not reach retire. The build hook must validate its
locations and clean/retain any unaccepted allocation before returning, according
to its private ownership ledger. There is no general post-rejection allocation
acceptance handshake in this API. Controlled fixtures manage their own compiled
resources; their finite cases do not prove an arbitrary future backend's ledger.

Concurrency and diagnostics

One producer owns producer methods/scopes. One context thread pumps processOne
and owns link tables/cache/GL callbacks. Producer code never reads those tables.
processOne refuses callback reentry. A detach acknowledgment is not a producer
join: finish producer return, scopes and callbacks before destruction/unloading.
The first deferred control is retained; later DeferredControl intents require
caller retention and retry, exactly as documented for the frozen transport.

lastUpload is the most recent cache.apply result, not a draw-authorization API.
A range gate, missing table or bind failure can route original before apply, so
that diagnostic can still describe an earlier attempt. The adapter's internal
bind/result checks control drawing; callers must not use a historical diagnostic
to issue a new candidate draw. Core owned-draw counters count admitted attempts;
backend candidate/cache-original counters distinguish the actual later outcome.

Current compiled tests execute 258 checks on the host and the exact ARM32/ARM64
artifacts, and compile all three Android ABIs without undefined imports. They
cover all12 new policies/defaultV6 rejection, integrated14→0→1 with a program
switch before a hit, HUD/off/re-enable, bind/write/reentrant failure fallback,
full-capacity14 without dropping a draw, invalid range/location/source/link,
duplicate GL name, generation/context transitions and retirement invalidation.

Actual combined GPU evidence has its own source/binary-bound receipt when
available. Shader/math, frozen transport, standalone cache, and combined-backend
evidence remain separate scopes. Real Game source/camera/matrix/mesh capture,
raster/material certificate production, native queue compatibility and physical
phone performance are not implemented or established here. Supplied coherent
certificates do not establish that they describe actual renderer data.
