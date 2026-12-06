"""Prepare public reconstruction payload for a locally signed APK; never publish.

No signing key, password, keystore, SDK binary or credential is read or copied.
The delta contains the already-public APK signature, not signing capability.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASK_PACKAGES = ROOT / "toolchain/python"
if TASK_PACKAGES.is_dir():
    sys.path.insert(0, str(TASK_PACKAGES))
import zstandard as zstd


def sha(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(data)
    return digest.hexdigest()


def identity(path: pathlib.Path) -> dict:
    return {"bytes": path.stat().st_size, "sha256": sha(path)}


def prepare(apk, aligned, dex, assets, output, build_report, project_root=ROOT, zstd_cli=None, project_prefix=None):
    if zstd.__version__ != "0.25.0":
        raise ValueError("Pinned Python zstandard 0.25.0 is required")
    report = json.loads(build_report.read_text(encoding="utf-8-sig"))
    version, version_code = report["version"], report["versionCode"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or not isinstance(version_code, int) or version_code < 1 or report["package"] != "com.russiarp.moshud":
        raise ValueError("Wrong APK release contract")
    output = output or project_root / "release" / version
    if not report["signatureVerified"] or report["sha256"] != sha(apk):
        raise ValueError("Signed APK is not the verified final artifact")
    if not report["zipAlignment16KiB"]:
        raise ValueError("APK alignment was not verified")
    with zipfile.ZipFile(apk) as archive:
        overlay = sorted((n for n in archive.namelist() if n.startswith("classes") and n.endswith(".dex")),
                         key=lambda n: int(n[7:-4] or "1"))[-1]
        if hashlib.sha256(archive.read(overlay)).hexdigest() != sha(dex):
            raise ValueError("Public overlay DEX differs from the signed APK")
    output.mkdir(parents=True, exist_ok=True)
    plan = json.loads((assets / "unified/source-plan.json").read_text(encoding="utf-8"))
    required = {
        "launcher.dex": dex,
        "assets/unified/source-plan.json": assets / "unified/source-plan.json",
        "assets/unified/target-manifest.json": assets / "unified/target-manifest.json",
    }
    payloads = {}
    for name, source in required.items():
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        payloads[name] = identity(dest)
    # A full raw-content dictionary is essential. Default short zstd windows
    # would retain only the APK tail and produce a needlessly large bootstrap.
    dictionary = zstd.ZstdCompressionDict(aligned.read_bytes(), dict_type=zstd.DICT_TYPE_RAWCONTENT)
    window_log = max(23, math.ceil(math.log2(max(1, aligned.stat().st_size + apk.stat().st_size))))
    if window_log > 30:
        raise ValueError("APK exceeds the bounded release delta window")
    # ZSTD's dedicated --patch-from path indexes the full reference. Python's
    # ordinary CDict path was tested but retained too little reference history,
    # producing an 83 MB frame; the official CLI produces a ~225 KB patch.
    zstd_cli = zstd_cli or ROOT / "toolchain/zstd-cli/zstd-v1.5.7-win64/zstd.exe"
    if not zstd_cli.is_file():
        raise ValueError("Official zstd 1.5.7 CLI is required for compact --patch-from encoding")
    encoder_sha = sha(zstd_cli)
    if encoder_sha != "8076aae03feac7c66b319579e82172eed168deed2a3f25e5e2d3c60f55e84111":
        raise ValueError("zstd CLI differs from the verified official Windows 1.5.7 asset")
    bootstrap = output / "bootstrap.zst"
    subprocess.run([str(zstd_cli), "--patch-from=" + str(aligned), "--long=" + str(window_log),
                    "-19", "-f", str(apk), "-o", str(bootstrap)], check=True)
    if bootstrap.stat().st_size > 16 * 1024**2:
        raise ValueError("Unexpectedly large signature delta; inspect inputs before publication")
    # Verify an exact streaming reconstruction before producing publish metadata.
    reconstructed = output / "reconstruction-check.apk"
    try:
        decompressor = zstd.ZstdDecompressor(dict_data=dictionary, max_window_size=1 << window_log)
        with bootstrap.open("rb") as source, reconstructed.open("wb") as dest:
            decompressor.copy_stream(source, dest)
        if identity(reconstructed) != identity(apk):
            raise ValueError("Release delta does not reconstruct the exact signed APK")
    finally:
        if reconstructed.exists():
            reconstructed.unlink()
    payloads["bootstrap.zst"] = identity(bootstrap)
    prefix = project_prefix or "android/russia-rp/unified-" + version
    if not re.fullmatch(r"android/russia-rp/unified-\d+\.\d+\.\d+", prefix):
        raise ValueError("Invalid repository project prefix")
    code = [project_root / "tools/assemble_public.py", project_root / "client/backend/axml.py",
            *sorted((project_root / "client/src/main/java").rglob("*.java"))]
    if any(p.stat().st_mtime_ns > build_report.stat().st_mtime_ns for p in code):
        raise ValueError("Source/assembler changed after this APK build; rebuild before preparing the final release")
    source_locks = {prefix + "/" + p.relative_to(project_root).as_posix(): identity(p) for p in code}
    base = plan["sources"]["apk"]
    defaults = plan["sources"]["legacy_defaults"]
    metadata = {
        "schema": "russia-rp-public-reconstruction-v1", "version": version, "versionCode": version_code,
        "package": "com.russiarp.moshud", "tag": "russia-rp-v" + version, "prerelease": True, "latest": False,
        "projectPrefix": prefix,
        "artifact": {"name": "RUSSIA-RP-" + version + ".apk", **identity(apk), "signerCertificateSHA256": report["signerSHA256"]},
        "alignedDictionary": identity(aligned), "payloads": payloads, "sourceLocks": source_locks,
        "inputs": {
            "base": {"url": "https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/moshud-rp-v1.7.40/RUSSIA-RP-1.7.40.apk", "sha256": base["sha256"], "bytes": 53604910, "githubAssetId": 811694212},
            "defaults": {"url": "https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/moshd9-cache-v1.7.38/defaults-" + defaults["sha256"] + ".zip", "sha256": defaults["sha256"], "bytes": 43575370, "githubAssetId": 809394033},
        },
        "toolchain": {"python": "3.12", "zstandard": "0.25.0", "zstd": list(zstd.ZSTD_VERSION),
                      "androidBuildTools": "36.0.0", "zipalignArguments": ["-f", "-P", "16", "4"],
                      "buildToolsLinuxURL": "https://dl.google.com/android/repository/build-tools_r36_linux.zip",
                      "buildToolsLinuxBytes": 63737259,
                      "buildToolsLinuxSHA1": "b0b6376977657e8ad9b969bacf4093601da2c6fb"},
        "delta": {"format": "zstd-raw-content-dictionary", "dictionary": "exact reconstructed aligned.apk",
                  "windowLog": window_log, "compressionLevel": 19, "longDistanceMatching": True,
                  "encoder": {"version": "zstd CLI 1.5.7", "sha256": encoder_sha,
                              "releaseURL": "https://github.com/meta/zstd/releases/tag/v1.5.7",
                              "archiveSHA256": "acb4e8111511749dc7a3ebedca9b04190e37a17afeb73f55d4425dbf0b90fad9",
                              "arguments": ["--patch-from=aligned.apk", "--long=" + str(window_log), "-19"]},
                  "reconstructionSHA256Verified": True, "privateKeyRequiredInCI": False},
        "claims": {"apkSignatureCopiedAsPublicBytes": True, "privateKeyPublished": False,
                   "runtimeProof": "See separate runtime reports; delta verification proves byte reproduction only."},
    }
    (output / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    notes = "RUSSIA RP " + version + ": исходный лаунчер RUSSIA, проверка и импорт Wake, сохранённый SA/CRMP backend.\n\n"
    notes += "Предварительный релиз. Подпись и точное побайтовое восстановление проверены; это не подтверждает игровой запуск на каждом телефоне.\n\n"
    notes += "APK SHA-256: `" + metadata["artifact"]["sha256"] + "`\n"
    (output / "release-notes.md").write_text(notes, encoding="utf-8")
    print(json.dumps({"artifact": metadata["artifact"], "bootstrap": payloads["bootstrap.zst"],
                      "windowLog": window_log, "exactReconstruction": True, "published": False}, ensure_ascii=False))
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", type=pathlib.Path, required=True)
    parser.add_argument("--aligned", type=pathlib.Path, default=ROOT / "client/build/aligned.apk")
    parser.add_argument("--dex", type=pathlib.Path, default=ROOT / "client/build/dex/classes.dex")
    parser.add_argument("--assets", type=pathlib.Path, default=ROOT / "client/src/main/assets")
    parser.add_argument("--output", type=pathlib.Path)
    parser.add_argument("--build-report", type=pathlib.Path, default=ROOT / "client/build/build-report.json")
    parser.add_argument("--zstd-cli", type=pathlib.Path)
    parser.add_argument("--project-prefix")
    args = parser.parse_args()
    prepare(args.apk, args.aligned, args.dex, args.assets, args.output, args.build_report, zstd_cli=args.zstd_cli, project_prefix=args.project_prefix)
