"""Read-only peer findings for the explicitly disabled world observer prototype."""
import hashlib
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent.parent
files = [ENGINE / 'world' / name for name in ('handoff.json', 'world_observer.cpp', 'world_observer.h')]
pins = {str(p.relative_to(ENGINE)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
handoff = json.loads(files[0].read_text())
assert handoff['installedHooks'] == 0 and handoff['productionGameBridgeEnabled'] is False
report = {
    'schema': 'rrp-world-disabled-prototype-peer-review-v1',
    'status': 'research-only-no-enable-approval',
    'sourcePins': pins,
    'releaseImpact': 'No release blocker while bridge remains OFF with zero installed hooks.',
    'observedSafeguards': [
        'Config gate requires pinnedNativeABIAndReuseObserversProven and all original function/provider pointers before enabling.',
        'Each original ALT/draw producer/draw consumer/existingFlush/existingReset is forwarded once when present, outside the registry mutex.',
        'Prototype does not locate symbols, install hooks, mutate native queue payloads or introduce a native Flush/semaphore wait.',
        'TLS natural-ALT origin, session identity, exact opcode15/mode1/first0/count4 payload and128 bounded tags restrict associations.',
        'Completed watermark rejects late publications; observed address regression/duplicates/capacity/session changes invalidate or skip.',
        'Renderer callback runs after the original consumer and outside the registry mutex; current EGL/FBO/viewport gate belongs to root API.'
    ],
    'unresolvedConditionsBeforeAnyFutureEnable': [
        'Prove closure of every native/MP queue allocation, address reuse, reset, rewind, mode transition and Kill path; checking ring identity alone cannot detect reuse at the same address.',
        'Snapshot plus packet memcpy relies on an externally proven native memory lifetime lease. Registry mutex protects metadata, not native queue allocation/readability.',
        'A ready tag is removed under mutex then delivered after unlocking. An epoch reset between removal and beforeHUD can still deliver the old tag if renderer session is unchanged; native lifetime serialization or a generation-aware delivery lease must exclude this interleaving.',
        'Threaded first-copy publication occurs before the complete ALT function returns. Exact-one-copy source proof must remain valid; an unexpected later second copy cannot retroactively retract an already delivered first tag.',
        'Threaded and immediate associations are synthetic/proof-driven; live Game per-frame HUD exclusion, startup patch mode and platform GPU lifetime are not demonstrated.',
        'No added native semaphore wait does not mean wait-free code: the metadata registry uses std::mutex. Installer must exclude lock inversion and teardown races.'
    ],
    'recommendation': 'Preserve the disabled handoff and source. Do not install hooks until lifetime/reuse closure and real ARM scene association have independent evidence.',
    'productionFilesEdited': False,
    'hooksInstalledByReviewer': 0,
    'runtimeRaceReproducedOnNativeGame': False,
    'reviewMethod': 'Read-only source/proof/handoff review. Conditional interleavings identify required future proof, not a claim that the disabled release exercised these paths.'
}
out = HERE / 'world-disabled-prototype-review.json'
out.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'status': report['status'], 'sha256': hashlib.sha256(out.read_bytes()).hexdigest()}))
