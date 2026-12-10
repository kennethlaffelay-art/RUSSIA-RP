V6 immutable light transport — isolated OFFLAB component

This separate C++ component transports the twelve exact V6 shader policies. It
adds an ordered camera snapshot and an immutable object/mesh/raster submission
to the previously tested V4 lifecycle design. Its sink receives 48 float lanes
through 14 logical GLSL objects. The frozen V4 core, its 42-lane ABI, and the
2.4.6 production candidate are unchanged.

`light_transport_v6.h` has its own namespace, command type, bounded SPSC queue,
producer, consumer, and callback ABI. The immutable V4 header supplies primitive
types, strict light canonicalization, and bounded storage. This is a separate
engine-owned pass; no Game hook, native render queue, native uniform alias, APK
integration, or renderer certificate producer is implemented here.

Admission and immediate draw ownership

- `SourcePolicy` permits only the twelve SHA-qualified V6 vertex/fragment pairs.
  The sink must compile those exact bytes, query actual link status, reflect
  every required location/type/size, and retain an exclusive context-owned
  program. A producer ticket alone does not grant permission to alias a program.
- `setCamera()` queues a camera control in the same FIFO as create, destroy,
  enable, context, quiesce, and draw. Camera serials increase within a context;
  frames cannot move backwards. A draw copies that camera value and the consumer
  compares its frame, serial, context, and world origin to the current accepted
  camera. Context loss clears the camera and every program ownership record.
- Each draw contains the exact object matrix plus ticket, draw ID, camera serial,
  geometry serial, entity, frame, mesh revision/digest, material revision, and
  raster bounds. A geometry scope also captures its producer context. An old
  scope cannot authorize a new-context draw. Matrix and light data are value
  copies; the consumer never follows producer pointers.
- The final `range_v1::validateRange` runs before an owned sink callback. Unsafe
  geometry, stale bindings, malformed active lights, and invalid supplied
  certificates route to the original callback with no V6 uniform packet. This
  check also runs while lighting is disabled and for explicit Other/HUD geometry.
  The V6 vertex shader evaluates relative coordinates unconditionally, so an
  all-zero lighting packet cannot substitute for geometry admission.
- Only a range-safe owned draw may write a new packet. Legitimate disabled, HUD,
  or no-dynamic-light draws write all 48 lanes freshly to zero on that exclusive
  program. Unknown, failed-link, duplicate-program, stale-generation, old-epoch,
  and rejected-range routes receive no new-light payload. The first 42 lanes of
  an active packet retain the old canonical serialization exactly; two additional
  vec3 objects carry camera origin and CPU object-origin-relative-to-camera.

The range API validates the supplied immutable certificates. It cannot establish
that a caller's AABB, mesh digest, raster helper-lane envelope, or material lease
actually describes the geometry it will render. Tests deliberately demonstrate
that a forged bound can be internally coherent. Real camera/matrix/mesh capture,
certificate generation from native draw data, and immediate use of those exact
values remain integration obligations. No synthetic serial is presented as proof
of a real renderer event.

The range contract also requires safe native inputs outside the 48 lanes. The
controlled fixtures use finite AlphaModulate 0.7, normalized texture RGBA, and
finite ordinary view/projection/fog uniforms. `RangeResult.accepted` does not
validate every original shader uniform or arbitrary material/texture behavior.

Backpressure and lifetime

The core has 64 program slots, a 128-command queue, and eight geometry scopes.
Storage is bounded and there is no allocator, GL call, blocking flush, or spin
inside the render transport. The compiled test state including its large event
trace is 199,552 bytes on Windows x64; commands are 848 bytes.

A full draw queue returns `RouteOriginal`: the caller must render the original
draw exactly once. The first deferred control is retained in the one pending
slot. Later control calls returning `DeferredControl` are **not retained**;
their caller must keep the requested intent and retry after `flushControl()`.
This applies to camera, context, destroy, enable, create, and quiesce. A pending
control pauses new passes and prevents later controls from overtaking it.

One producer owns its mutable entries/scopes; one context-owning consumer owns
its program/link tables. The producer's release-store of head publishes a whole
value packet; the consumer acquire-loads head before copying it. The consumer's
release-store of tail follows its copy; the producer acquire-loads tail before
reusing that slot. No consumer table is read by the producer. This proves the
separate queue's data order, not compatibility with a native Game queue.

Integration pumps only `processOne()`. Public `execute()` is a test injection
surface that can bypass FIFO; it is not an integration route. Nested callback
pumps decline to consume later controls, so a queued destroy cannot retire a
program in the middle of its immediate owned draw callback.

`canDetach()` is a consumer-local quiescence acknowledgment. It does not join the
producer. The owner must wait for producer return/termination, end every scope,
finish callbacks, and honor the context-owned resource lifetime before freeing
the object or unloading its code. The acknowledgment can race a producer's final
post-publication local bookkeeping if the owner does not join it.

Evidence and reproducibility

`core-derivation.json`, `source-policy.json`, and the derivation scripts bind the
read-only V4 origin and exact V6 source pairs. Current successful compiled tests
execute 1,304 deterministic checks and 200,000 packets exchanged by two host
threads; all three NDK ABIs compile without undefined imports. Tests cover matrix
copying, camera control order, old scopes/epochs, reused objects/sources, strict
range rejection, full packets, pending intent, quiescence, and reentrant callbacks.
The exact compiled ARM32 and ARM64 artifacts also each execute all 1,304 checks
in bounded instruction VMs without external call stubs or a Game binary.

The owned host GPU fixture compiles and reflects all twelve V6 policies, performs
29 owned draws and 1,392 float-lane readbacks, and checks 39 native-RGBA-exact
cases. It includes a real failed GL link, duplicate active GL resource, resource
reuse/new generation, malformed range rejection while off/HUD, and a translated
camera with the copied object matrix. The context is ANGLE GLES3 on the host;
this evidence does not establish a physical mobile GPU or real EGL context loss.

The independent relative-shader/math and range-contract reports remain separate
evidence. The standalone Android software GLES2 ELF also passed: 6,127 checks plus
252 producer checks on two native threads, all twelve linked source policies,
33 owned draws, 1,584 uniform-lane readbacks, and 38 native-RGBA-exact comparisons.
Fifteen unsafe range cases routed original before any V6 upload. Its producer is
joined before GL teardown and every GL callback runs on the consumer thread.
All 1,278 canonical 2.4.6 pins, both APK stream hashes, the owned AVD configuration,
and the four installed package identities remained unchanged; the main client
stayed stopped with no process. No package or Activity was launched by this lab.

Each Android result has a source/binary-bound receipt and software GLES2 scope.
No TSAN pass, phone result, live game frame, FPS gain, actual EGL context loss,
or enabled production renderer is implied by these tests.
