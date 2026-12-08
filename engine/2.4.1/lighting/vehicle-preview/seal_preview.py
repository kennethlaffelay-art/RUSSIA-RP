"""Bind the frozen source/data to already completed independent GPU receipts."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(path):
    return {"file": str(path.relative_to(ENGINE)).replace("\\", "/"),
            "sha256": sha(path), "bytes": path.stat().st_size}


build = json.loads((HERE / "build-report.json").read_text())
manifest = json.loads((HERE / "dataset-manifest.json").read_text())
settings = json.loads((HERE / "comparison-settings.json").read_text())
analysis = json.loads((HERE / "readback-analysis.json").read_text())
peer_path = ENGINE / "validation/vehicle-preview-independent-qualification.json"
peer = json.loads(peer_path.read_text())
assert peer["status"] == "passed"
assert sha(HERE / "build/vehicle-fixture") == build["binarySHA256"]
assert sha(HERE / "dataset/vehicle.bin") == build["datasetSHA256"]
for path, digest in build["sourceSHA256"].items():
    assert sha(Path(path)) == digest, f"Frozen source changed: {path}"
assert peer["sourcePins"] == build["sourceSHA256"]
assert {row["GLES"] for row in peer["actualGLES"]} == {2, 3}
assert len(analysis["readbacks"]) == 2
readbacks = []
for run in peer["actualGLES"]:
    report_path = ENGINE / Path(run["file"])
    assert sha(report_path) == run["sha256"]
    host = json.loads(report_path.read_text())
    actual = host["fixture"]
    assert host["exitCode"] == 0 and actual["passed"] and not actual["failures"]
    assert actual["checks"] == run["checks"] == 30 and actual["views"] == run["views"] == 3
    assert actual["actualGLVersion"].startswith(f"OpenGL ES {run['GLES']}.")
    images = []
    for name, pins in run["images"].items():
        raw = report_path.parent / name
        png = report_path.parent / (name + ".png")
        assert sha(raw) == pins["rawSHA256"] and sha(png) == pins["PNG_SHA256"]
        images.append({"raw": record(raw), "losslessDisplayPNG": record(png)})
    readbacks.append({"requestedGLES": run["GLES"],
                      "actualGLVersion": actual["actualGLVersion"],
                      "checks": run["checks"], "report": record(report_path),
                      "images": images})
for view in range(3):
    for variant in ("before", "after"):
        key = f"view{view}-{variant}.rgba"
        assert peer["actualGLES"][0]["images"][key]["rawSHA256"] == peer["actualGLES"][1]["images"][key]["rawSHA256"]
output = {
    "schema": "rrp-real-vehicle-preview-producer-qualification-v1",
    "status": "passed-scoped-resource-preview",
    "createdUTC": datetime.now(timezone.utc).isoformat(),
    "binary": record(HERE / "build/vehicle-fixture"),
    "dataset": record(HERE / "dataset/vehicle.bin"),
    "sourcePinsVerifiedAgainstBuild": build["sourceSHA256"],
    "documents": [record(HERE / name) for name in (
        "build-report.json", "dataset-manifest.json", "comparison-settings.json",
        "readback-analysis.json", "README.txt", "prepare_vehicle.py", "build_vehicle.py",
        "record_settings.py", "analyze_preview.py", "seal_preview.py")],
    "independentQualification": record(peer_path),
    "actualGPU": readbacks,
    "actualGPUChecksTotal": 60,
    "APIsHaveByteIdenticalReadbacks": True,
    "sameGeometryTextureCameraAndLightingInBoth": settings["sameGeometryTexturesMatricesCameraAndLightsInBoth"],
    "interpretation": analysis["interpretation"],
    "imageAnalysis": analysis["readbacks"],
    "scope": peer["scope"],
    "limits": peer["producerLimitations"] + peer["additionalLimits"],
    "productionRuntimeOrResourcePackChanged": False,
    "nativeGameFrameDemonstrated": False,
    "phonePerformanceDemonstrated": False,
    "newPointOrSpotLightsOrShadowsDemonstrated": False,
    "artworkOrReadbackPixelsEdited": False,
}
target = HERE / "vehicle-preview-qualification.json"
target.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"status": output["status"], "checks": 60,
                  "sealSHA256": sha(target), "binarySHA256": build["binarySHA256"],
                  "APIsHaveByteIdenticalReadbacks": True}))
