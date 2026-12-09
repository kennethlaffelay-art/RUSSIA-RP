# Light transport component

This directory implements a bounded engine-owned render pass component through
10 December2026 05:00 Moscow. Published2.4.4/2.4.5 and previous research are
immutable. The parent stage instructions apply.

No Game/MP/native hook, APK, server, original cache or large asset bank is changed.
The component's queue is its OWN queue. It is not a proven sidecar for native RQ.
Source digests, explicit world scopes and consumer link results are contracts
for trusted engine integration, never permission to alias a stock shader/cache.

Runtime code must use bounded storage, no heap allocation and no blocking wait.
An unsuccessful submission routes to the original renderer or skips ONLY the
new pass. Preserve the underlying original game draw. Deferred lifecycle control
cannot be silently discarded or overtaken by a later mutation.
