Docs-only clarification for component-proof.json SHA256
6fa65f8ee2bd4f9ab8591ea0c35be4aa773a9848a6f1e1a24f1c19873249824b.
The frozen core, README, source policy, build artifacts and report are unchanged.

A LinkProof rejected by Consumer does not become an owned ProgramBinding. The
consumer deliberately does not call retire on that unaccepted raw program name:
it could identify a foreign or already-owned duplicate resource. Retiring it
without ownership would be incorrect.

The backend build/sink must clean up any resource it newly allocated but does
not successfully transfer to the consumer, while preserving an already-owned
duplicate. This cleanup is a trusted backend obligation; the current callback
API does not provide a general post-rejection allocation cleanup handshake.
The controlled host/Android fixtures clean their newly failed GL links, keep an
already-owned duplicate, and reject the Android wrong source before compiling.
Those finite cases do not prove arbitrary future backend allocation handling.

This clarification adds no runtime behavior or live renderer integration. Its
scope is resource ownership around rejected build results, alongside the existing
pending-control, detach/join, context-thread and supplied-range-certificate
obligations in the frozen README.
