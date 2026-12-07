"""Small offline behavioral smoke; creates only bounded synthetic local files."""
import contextlib
import hashlib
import io
import json
import pathlib
import tempfile
import diagnose_runtime_stats as d

HERE = pathlib.Path(__file__).resolve().parent
checks = []


def check(value, name):
    if not value:
        raise AssertionError(name)
    checks.append(name)


def main():
    missing = d.diagnose()
    check(all(m.get("activity", "UNKNOWN") == "UNKNOWN" for m in missing["modules"].values()), "missing-input-never-positive")
    partial = d.diagnose({"enabled": True})["modules"]["postprocess"]
    check(partial["installation"] == "UNKNOWN" and partial["activity"] == "UNKNOWN", "enabled-only-is-not-work-proof")
    fallback = d.diagnose({"enabled": False, "framesSeen": 12, "framesProcessed": 10,
                           "framesSkipped": 2, "failReason": "frame-budget-exceeded"})["modules"]["postprocess"]
    check(fallback["activity"] == "COUNTER_ACTIVITY_REPORTED" and fallback["interpretation"] == "DISABLED_OR_SAFE_FALLBACK_REPORTED", "past-processing-kept-separate-from-current-fallback")
    unsupported = d.diagnose(scene={"schema": 1, "installed": False, "enabled": False,
                                   "reason": "game-abi-not-supported", "upgraded": 0})
    check(unsupported["modules"]["stockShadowResolution"]["interpretation"] == "UNSUPPORTED_OR_PIN_MISMATCH_REPORTED", "legacy-unsupported-reason")
    check(unsupported["modules"]["vehicleMaterials"]["activity"] == "UNKNOWN", "legacy-does-not-invent-new-module-data")
    raw = {"schema": 2, "enabled": True,
           "stockResolution": {"installed": True, "enabled": True, "upgraded": 2},
           "materials": {"installed": True, "enabled": True, "improvedPrograms": 3},
           "softShadows": {"configured": True, "enabled": True, "filtered": 5, "substitutions": 0},
           "softShadowInstallation": {"attached": True, "active": True, "reason": "installed-pre-initialization"}}
    combined = d.diagnose(scene=raw)
    check(combined["modules"]["softShadows"]["activity"] == "NONE_REPORTED" and combined["modules"]["softShadows"]["reportedCounters"]["filtered"] == 5, "generated-shadow-is-not-projected-counter")
    check(combined["modules"]["softShadowHookInstallation"]["routeInstalled"] is True, "hook-route-reported-separately")
    check(all(m.get("framesVisuallyChanged", "UNKNOWN") == "UNKNOWN" for m in combined["modules"].values()), "positive-counters-do-not-certify-visual-frame")
    check(d.diagnose(scene={"enabled": True})["modules"]["softShadows"]["activity"] == "UNKNOWN", "combined-enabled-not-per-module-proof")
    skipped = d.diagnose(scene={"javaInstallSkipped": True, "libraryLoaded": True, "failReason": "memory-pressure"})
    check(skipped["modules"]["javaSceneInstall"]["skipped"] and skipped["modules"]["softShadows"]["installation"] == "UNKNOWN", "loaded-java-skip-is-not-installed-effect")
    unavailable = d.diagnose(scene={"enabled": False, "installed": False, "failReason": "scene-module-unavailable"})
    check(unavailable["modules"]["sceneAdapter"]["interpretation"] == "SCENE_MODULE_UNAVAILABLE_REPORTED", "canonical-java-unavailable-reason-retained")
    check(unavailable["modules"]["sceneAdapter"]["installedAsReported"] is False and unavailable["modules"]["softShadows"]["activity"] == "UNKNOWN", "unavailable-parent-does-not-invent-child-counters")
    failed_stats = d.diagnose(scene={"schema": 2, "enabled": False, "reason": "diagnostics-unavailable"})
    check(failed_stats["modules"]["sceneAdapter"]["interpretation"] == "DIAGNOSTICS_UNAVAILABLE_REPORTED", "dispatcher-unavailable-snapshot-retained")
    for bad in (True, -1, 0.5, "9"):
        check(d.diagnose({"enabled": True, "framesProcessed": bad})["modules"]["postprocess"]["activity"] == "UNKNOWN", "malformed-counter-" + type(bad).__name__)
    private = d.diagnose({"enabled": False, "failReason": "synthetic-private-value", "account": "synthetic-private-value"})
    check("synthetic-private-value" not in json.dumps(private), "unknown-values-not-echoed")
    with tempfile.TemporaryDirectory(prefix="smoke-", dir=HERE) as name:
        root = pathlib.Path(name).resolve()
        assert root.is_relative_to(HERE.resolve())  # Bounds before automatic recursive cleanup.
        p = root / "input.json"
        for label, text in (("duplicate", '{"enabled":true,"enabled":false}'), ("nan", '{"x":NaN}'),
                            ("depth", '{"x":' + '['*20 + '0' + ']'*20 + '}'),
                            ("oversized", '{"x":"' + 'a'*d.MAX_BYTES + '"}')):
            p.write_text(text, encoding="utf-8")
            check(d.load_json(p)[1]["state"] == "INVALID_OR_UNREADABLE", "bounded-reject-" + label)
        check(d.load_json(root / "absent.json")[1]["state"] == "MISSING", "missing-file-remains-missing")
        p.write_text('{"framesProcessed":1,"enabled":true}', encoding="utf-8")
        out = root / "report.json"
        check(d.main(["--renderer", str(p), "--output", str(out)]) == 0, "portable-cli-valid-input")
        before = out.read_bytes()
        with contextlib.redirect_stderr(io.StringIO()):
            check(d.main(["--renderer", str(p), "--output", str(out)]) == 2, "output-no-overwrite")
        check(out.read_bytes() == before, "existing-output-byte-preserved")
    paths = [HERE / "diagnose_runtime_stats.py", HERE / "RUNTIME-DIAGNOSTICS.txt", HERE / "test_diagnostics.py"]
    report = {"schema": "rrp-offline-runtime-diagnostics-smoke-v1", "status": "passed", "passed": len(checks),
              "failed": 0, "checks": checks, "sourceSHA256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
              "syntheticInputsOnly": True, "networkDeviceADBGameAPKAccessed": False}
    path = HERE / "smoke-report.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": len(checks), "failed": 0, "reportSHA256": hashlib.sha256(path.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    main()
