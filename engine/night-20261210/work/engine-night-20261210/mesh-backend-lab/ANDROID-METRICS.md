Frozen Android execution receipt ca89b7b9662c0560c32c8f32f93fe8c90ecb0b9a9d55e5570450d1f2ee196e15.

The historical raw nativeRGBAExactComparisons=62 counter means:

- 33 owned zero48-packet candidate/native paired RGBA-exact runtime checks;
- 29 direct original-callback native renders, without a second comparison image.

Six of those29 original routes explicitly follow new-mesh quarantine and use a
separate known-valid original triangle. They perform their own native draw/read;
the quarantined candidate performs no GL upload/draw/readback. This is not a
claim that corrupt new index data was safely rendered as its own original.

65 owned draws check all48 resident lanes (3,120 comparisons), whole-image alpha,
and the source-bound V7 CPU oracle. Reported worst RGB error is0.363934 byte with
unchanged RGB3/alpha1.1 targets. Raw per-draw RGB arrays are not persisted, so peer
CPU target recomputation is not independent raw GPU pixel remeasurement.

The540 real uniform writes include535 successful owned-event writes plus3+2
partial writes before deliberately failed/interrupted candidate attempts. Those
candidates are not drawn and later require fresh14 repair. Original callback
newUniformCalls=0 describes only that callback, not rollback of earlier writes.
17 zero-write hits still bind their intended program and read back all48 values.

Computed bounds/full semantic digest are checked on all65 admitted draws. Four
layout fixtures have the same referenced geometry; whole storage and descriptor
differences remain explicit. Six buffers are uploaded from accepted owned spans.
All runtime results are standalone software GLES2 assertions, with no live Game
ownership, general raster certificate producer, physical GPU phone or FPS claim.
