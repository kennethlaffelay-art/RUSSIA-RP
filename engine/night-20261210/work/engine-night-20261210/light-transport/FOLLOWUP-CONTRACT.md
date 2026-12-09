# Caller contracts supplement

This document supplements component-proof.json SHA256
`a19b831d53485925c4f2c6a07794f13bf9d4242645813d76452199a3e3937778`.
It clarifies trusted integration requirements; frozen source and tests are unchanged.

1. The first control that could not fit is retained in the single pending slot.
   A later Create/Context/Enable/Destroy request receiving DeferredControl while
   that slot is occupied is **not retained**. The caller must retain its own
   requested intent, finish flushControl for the earlier request and retry the
   later request. DeferredControl is backpressure, never acknowledgement that
   every requested mutation has been scheduled. Existing tests deliberately
   verify that a later Context request does not overtake or survive the earlier
   deferred Destroy unless the caller retries it.

2. canDetach is a consumer-local Quiesce acknowledgement plus empty queue and
   no owned programs. It does not join the producer thread. A producer may still
   be returning from push/flushControl and applying its local quiesced state
   after the consumer sees the command. Before destroying component objects,
   freeing callback targets or unloading code, the caller must wait for the
   producer API to return, stop/join its thread and end all GeometryScope and
   callback lifetimes. No consumer-local flag authorizes concurrent destruction
   of an in-flight producer or scope object.

3. Ordered integration uses processOne on the single context-owning consumer
   thread. The public execute method exists for deterministic injection/tests;
   it can bypass FIFO and silently rejects reentrant direct calls. Trusted
   production integration must not dispatch arbitrary lifecycle commands through
   execute, pump from callbacks or mutate/destroy context/program ownership
   outside the ordered protocol.

These requirements are not proofs of native Game/RQ lifecycle, actual Android
thread teardown or plugin unload. No new runtime or release is enabled.
