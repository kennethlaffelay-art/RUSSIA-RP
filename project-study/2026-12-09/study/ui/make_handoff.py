"""Pin the UI study's canonical, read-only deliverables; no product changes."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

OUT = Path(__file__).resolve().parent
W = OUT.parents[3]


def read(name):
    return json.loads((OUT / name).read_text(encoding="utf-8-sig"))


def main():
    migration = read("migration-receipt.json")
    for entry in migration["files"]:
        raw = (OUT / entry["name"]).read_bytes()
        assert len(raw) == entry["bytes"]
        assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
    provenance = read("source-provenance.json")
    registry = read("gui-registry-provenance.json")
    evidence = read("evidence.json")
    assert provenance["status"] == "passed"
    assert registry["status"] == "passed"
    files = []
    for p in sorted(OUT.iterdir()):
        if not p.is_file() or p.name == "HANDOFF.json":
            continue
        raw = p.read_bytes()
        files.append({"path": p.relative_to(W).as_posix(), "bytes": len(raw),
                      "sha256": hashlib.sha256(raw).hexdigest()})
    output = {
        "schema": "rrp-ui-study-canonical-handoff-v1",
        "createdUTC": datetime.now(timezone.utc).isoformat(),
        "status": "research-complete-readonly",
        "canonicalDirectory": OUT.relative_to(W).as_posix(),
        "originDirectory": "work/engine-morning-20261209/study/ui",
        "migration": "13 original files copied byte-identically; no deletion, no rebinding of old reports",
        "entrypoints": ["RULES.ru.txt", "CHANGE-MATRIX.ru.txt", "evidence.json"],
        "observations": [
            "Current APK 2.4.3/code97 package com.russiarp.client differs from the old moshud README.",
            "Application package, compiled resource package com.russiarp.hudx, and com.wn.blackrussia.game JNI namespace are separate contracts.",
            "15 editable source files match frozen compile/current CacheGate provenance; 13 old DEX are identical, classes3 and classes15 have separately qualified changes.",
            "Three current GUI registry methods match old code after pool-aware normalization; registered IDs are 0,1,2,3,22,25,27,28; legacy creator returns null.",
            "Packet254 uses a 13-byte header with32-bit UI/action/length; modern String JNI is ModifiedUTF8, while incoming server GUI payload is native-converted from CP1251.",
            "Classic dialogs, modern GUI, TextDraw, model IDs and Android views use distinct IDs/state/coordinate systems.",
            "Renderer adapter processes before swapBuffers; world/before-HUD path disabled in2.4.3; static component analysis does not prove a live scene."
        ],
        "counts": {
            "editableSourcePins": len(provenance["editableSources"]),
            "currentProtocolMethodReferenceChecks": len(provenance["currentProtocolMethodReferenceChecks"]),
            "normalizedRegistryMethods": len(registry["comparison"]),
            "claimsWithAuthorityLabels": len(evidence["claims"]),
            "primaryExternalSources": len(evidence["externalSources"])
        },
        "recommendedNextEvidence": [
            "Keep canonical integration contract separating Android package/resource IDs/JNI namespaces before donor imports.",
            "Use direction-specific wire fixtures for classic dialogs and modern GUI; test CP1251/ModifiedUTF8 boundaries without whole-payload double conversion.",
            "Qualify a donor UI by registry, complete schema, lifecycle/touch and server state, rather than copying art/classes alone.",
            "Test real ARM Game/auth/spawn/scene and HUD/renderer ordering separately from APK install and launcher-only ART tests.",
            "Test actual mobile aspect/safe-area/IME/context-loss and ABI/page-size targets before runtime claims."
        ],
        "limits": [
            "Current full APK body SHA inherited from the pinned build report, not rehashed in this bounded pass.",
            "No APK, DEX, SO, server, private keys/.env, billing, client cache or phone content modified.",
            "No Android/AVD/Game/server/native execution; selected payload hashes and ELF headers are static evidence only.",
            "JSON literal-key sites are partial static evidence, not a complete schema.",
            "Historical origins and receipts remain explicitly inherited, not recertified as a new Game run."
        ],
        "files": files
    }
    (OUT / "HANDOFF.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": output["status"], "files": len(files), "counts": output["counts"]}))


if __name__ == "__main__":
    main()
