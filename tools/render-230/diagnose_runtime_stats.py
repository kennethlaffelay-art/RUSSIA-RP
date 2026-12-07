"""Bounded, offline interpretation of existing RUSSIA RP native statistics.

Input is untrusted self-reported JSON. No device, network, JNI, account lookup,
FPS estimate, source modification or claim of a verified Game frame is made.
"""
import argparse
import hashlib
import json
import pathlib
import sys

MAX_BYTES = 65536
MAX_NODES = 2048
UNKNOWN = "UNKNOWN"
UNSUPPORTED = {
    "unsupported-game-ABI", "game-abi-not-supported", "unsupported-page-size",
    "native-binary-pin-mismatch", "unrecognised-native-binary",
    "native-symbol-or-live-prologue-mismatch", "native-prologue-or-symbol-changed",
    "existing-link-interceptor-or-unresolved-slot", "unrecognised-existing-callback",
    "unrecognised-displaced-callback", "build-body-changed", "build-symbol-shape",
    "build-symbol-range", "manager-symbol-size-mismatch", "shader-flags-symbol-mismatch",
}
FALLBACK = {
    "frame-budget-exceeded", "cpu-enqueue-budget-exceeded", "native-state-unavailable",
    "scratch-allocation-failed", "native-filter-operation-failed",
    "native-state-restore-failed", "unexpected-native-camera-lifecycle",
    "owner-thread-changed", "partial-install-disabled-pass-through",
    "got-permission-restore-failed-pass-through", "disabled-pass-through",
    "disabled-pass-through", "memory-pressure", "memory-state-unavailable",
    "scene-module-unavailable", "native_api_unavailable", "native-exception",
    "inactive_java_adapter", "backing-elf-unavailable", "backing-elf-unavailable",
    "game-or-multiplayer-not-loaded", "manager-already-initialized-no-raster-reset",
    "manager-already-initialized-or-ABI-mismatch", "not-installed", "not-configured",
    "unknown-session", "shutdown", "superseded-context-session", "wrong-context",
    "wrong-display", "wrong-render-thread", "filter-configuration-refused",
    "required-PLT-relocation-missing", "raster-plt-relocation-not-found",
    "link-plt-relocation-not-found", "got-write-denied", "got-write-permission-denied",
    "got-callback-changed-concurrently", "got-permission-restore-failed",
    "unsafe-got-page", "unsafe-got-page-protection", "duplicate-updates-in-manager-epoch",
}
TRANSIENT = {
    "delete-pending-caller-program", "failed-relink-caller-program",
    "shutdown-deferred-delete-pending-program", "shutdown-deferred-failed-relink-program",
    "active-transform-feedback", "shutdown-deferred-active-transform-feedback",
    "active-caller-query", "no-readable-draw-surface", "surface-exceeds-renderer-budget",
    "preexisting-GL-error-consumed", "session-retired-before-composite",
}
OTHER_KNOWN = {"configured", "installed-pre-initialization", "already-installed",
               "installed-guarded-link-clones", "diagnostics-unavailable"}


class BadInput(ValueError):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BadInput("duplicate-json-key")
        result[key] = value
    return result


def bounded_shape(value):
    pending = [(value, 0)]
    nodes = 0
    while pending:
        item, depth = pending.pop()
        nodes += 1
        if depth > 12 or nodes > MAX_NODES:
            raise BadInput("json-shape-limit")
        if isinstance(item, dict):
            if any(not isinstance(k, str) or len(k) > 256 for k in item):
                raise BadInput("json-key-limit")
            pending.extend((v, depth + 1) for v in item.values())
        elif isinstance(item, list):
            pending.extend((v, depth + 1) for v in item)
        elif isinstance(item, str) and len(item) > 4096:
            raise BadInput("json-string-limit")


def load_json(name):
    if name is None:
        return None, {"state": "NOT_SUPPLIED"}
    try:
        with pathlib.Path(name).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise BadInput("input-size-limit")
        obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                         parse_constant=lambda _: (_ for _ in ()).throw(BadInput("nonfinite-json-number")))
        if type(obj) is not dict:
            raise BadInput("object-required")
        bounded_shape(obj)
        return obj, {"state": "READ", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    except FileNotFoundError:
        return None, {"state": "MISSING"}
    except (OSError, UnicodeError, ValueError, RecursionError):
        # Do not echo raw exception text, paths, unknown keys or input values.
        return None, {"state": "INVALID_OR_UNREADABLE"}


def flag(obj, name, issues):
    value = obj.get(name)
    if value is None:
        return UNKNOWN
    if type(value) is not bool:
        issues.append(name + ":invalid-boolean")
        return UNKNOWN
    return value


def count(obj, name, issues):
    value = obj.get(name)
    if value is None:
        return UNKNOWN
    if type(value) is not int or not 0 <= value <= 2**64 - 1:
        issues.append(name + ":invalid-counter")
        return UNKNOWN
    return value


def reason(obj, issues):
    value = obj.get("failReason", obj.get("reason"))
    if value is None:
        return UNKNOWN
    if not isinstance(value, str):
        issues.append("reason:invalid-string")
        return UNKNOWN
    if not value:
        return "NONE_REPORTED"
    if value in UNSUPPORTED | FALLBACK | TRANSIENT | OTHER_KNOWN:
        return value
    return "OTHER_NATIVE_REASON"  # Never echo arbitrary text from an unknown input.


def section(obj, primary, counters, installation="installed"):
    if type(obj) is not dict:
        return {"installation": UNKNOWN, "currentPermission": UNKNOWN,
                "activity": UNKNOWN, "reportedCounters": {}, "framesVisuallyChanged": UNKNOWN,
                "reason": UNKNOWN, "interpretation": UNKNOWN, "issues": ["module-data-not-present"]}
    issues = []
    installed = flag(obj, installation, issues) if installation else UNKNOWN
    enabled = flag(obj, "enabled", issues)
    numbers = {n: count(obj, n, issues) for n in counters}
    why = reason(obj, issues)
    work = numbers.get(primary, UNKNOWN)
    activity = UNKNOWN if work == UNKNOWN else ("COUNTER_ACTIVITY_REPORTED" if work > 0 else "NONE_REPORTED")
    if why in UNSUPPORTED:
        interpretation = "UNSUPPORTED_OR_PIN_MISMATCH_REPORTED"
    elif why in FALLBACK or enabled is False:
        interpretation = "DISABLED_OR_SAFE_FALLBACK_REPORTED"
    elif why in TRANSIENT:
        interpretation = "LAST_REPORTED_CALL_SKIPPED"
    elif enabled is True:
        interpretation = "PERMITTED_AT_SNAPSHOT_NOT_VISUAL_PROOF"
    else:
        interpretation = UNKNOWN
    if issues:
        activity = UNKNOWN  # Malformed counters cannot establish a positive result.
    return {"installation": installed, "currentPermission": enabled, "activity": activity,
            "reportedCounters": numbers, "framesVisuallyChanged": UNKNOWN, "reason": why,
            "interpretation": interpretation, "issues": issues,
            "positiveCountersMayBeHistorical": True}


def diagnose(renderer=None, scene=None):
    post = section(renderer, "framesProcessed", ("framesSeen", "framesProcessed", "framesSkipped",
                   "qualityReductions", "preexistingErrorsConsumed", "gpuSamples"), installation=None)
    if type(renderer) is dict:
        post["nativeStatsResponsePresent"] = bool(set(renderer) & {"session", "framesSeen", "framesProcessed", "failReason"})
        post["frameProcessingReported"] = post["reportedCounters"].get("framesProcessed", UNKNOWN)
    stock = material = soft = hooks = None
    if type(scene) is dict:
        stock = scene.get("stockResolution")
        if stock is None and ("upgraded" in scene or scene.get("schema") == 1):
            stock = scene  # Old standalone stock-resolution statistics.
        material, soft, hooks = (scene.get(k) for k in ("materials", "softShadows", "softShadowInstallation"))
    result = {
        "postprocess": post,
        "stockShadowResolution": section(stock, "upgraded", ("calls", "eligible", "upgraded", "allocationFallback", "budgetSkipped", "noContextSkipped", "textureLimitSkipped", "nativeExceptions")),
        "vehicleMaterials": section(material, "improvedPrograms", ("calls", "improvedPrograms", "unknownProfiles", "noContext", "cloneCompileFallback", "cloneLinkFallback", "fragmentHighpUnavailable", "nativeExceptions")),
        "softShadows": section(soft, "substitutions", ("managerEpochs", "eligible", "filtered", "substitutions", "failures", "skipped", "budgetDisabled", "restoreFailures", "liveMaps"), installation="configured"),
        "softShadowHookInstallation": {"attached": UNKNOWN, "routeInstalled": UNKNOWN, "reason": UNKNOWN},
    }
    result["softShadows"]["installationMeaning"] = "KERNEL_CONFIGURED_ONLY; see separate hook installation"
    if type(scene) is dict:
        issues = []
        why = reason(scene, issues)
        skipped = flag(scene, "javaInstallSkipped", issues)
        interpretation = ("JAVA_INSTALL_SKIPPED_REPORTED" if skipped is True else
                          "DIAGNOSTICS_UNAVAILABLE_REPORTED" if why == "diagnostics-unavailable" else
                          "SCENE_MODULE_UNAVAILABLE_REPORTED" if why == "scene-module-unavailable" else
                          "COMBINED_INSTALL_FLAG_ONLY")
        result["sceneAdapter"] = {
            "combinedInstallFlag": flag(scene, "enabled", issues),
            "installedAsReported": flag(scene, "installed", issues),
            "libraryLoadedAsReported": flag(scene, "libraryLoaded", issues),
            "javaInstallSkipped": skipped, "reason": why,
            "interpretation": interpretation, "issues": issues,
            "meaning": "Aggregate install/Java adapter report only; child module activity may remain UNKNOWN",
        }
    for key, meaning in {
        "postprocess": "framesProcessed reports native processing calls, not measured visual changes",
        "stockShadowResolution": "upgraded counts successful shadow raster allocations, not rendered frames",
        "vehicleMaterials": "improvedPrograms counts accepted shader program changes, not draw calls or frames",
        "softShadows": "filtered counts map updates; substitutions counts projected texture bindings, not frames",
    }.items():
        result[key]["counterMeaning"] = meaning
    if type(hooks) is dict:
        issues = []
        result["softShadowHookInstallation"] = {"attached": flag(hooks, "attached", issues),
            "routeInstalled": flag(hooks, "active", issues), "reason": reason(hooks, issues), "issues": issues}
    if type(scene) is dict and scene.get("javaInstallSkipped") is True:
        issues = []
        result["javaSceneInstall"] = {"skipped": True, "libraryLoaded": flag(scene, "libraryLoaded", issues),
                                     "reason": reason(scene, issues)}
    return {"schema": "rrp-offline-runtime-diagnostics-v1", "status": "DIAGNOSTIC_ONLY",
        "provenance": "UNVERIFIED_SELF_REPORTED_JSON", "snapshotFreshness": UNKNOWN,
        "modules": result,
        "notEstablishedByThisTool": ["physical ARM Game execution", "visible image improvement",
                                     "phone FPS", "true HDR", "native HUD separation"],
        "notes": ["Installation and enabled flags do not prove any processed frame.",
                  "Material programs and shadow allocations/map updates are not frame counts.",
                  "A positive counter may describe earlier work before a current fallback.",
                  "Absent fields remain UNKNOWN; this tool does not acquire device files."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--renderer", help="Existing raw getRendererStatsJSON JSON file")
    parser.add_argument("--scene", help="Existing scene-renderer-status.json file")
    parser.add_argument("--output", help="Write a NEW report file instead of stdout")
    args = parser.parse_args(argv)
    renderer, a = load_json(args.renderer)
    scene, b = load_json(args.scene)
    report = diagnose(renderer, scene)
    report["inputs"] = {"renderer": a, "scene": b}
    content = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    try:
        if args.output:
            with pathlib.Path(args.output).open("x", encoding="utf-8") as stream:
                stream.write(content)
        else:
            sys.stdout.write(content)
    except OSError:
        print("output-unavailable-or-already-exists", file=sys.stderr)
        return 2
    return 2 if any(v["state"] in ("MISSING", "INVALID_OR_UNREADABLE") for v in (a, b)) else 0


if __name__ == "__main__":
    raise SystemExit(main())
