"""Reconstruct the exact pre-signed public APK. No signing key is needed."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import urllib.request
import zipfile

TASK_PACKAGES = pathlib.Path(__file__).resolve().parents[1] / "toolchain/python"
if TASK_PACKAGES.is_dir():
    sys.path.insert(0, str(TASK_PACKAGES))
import zstandard as zstd


def sha(path, algorithm="sha256"):
    digest = hashlib.new(algorithm)
    with path.open("rb") as source:
        for data in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(data)
    return digest.hexdigest()


def verify(path, record):
    if not path.is_file() or sha(path) != record["sha256"]:
        raise ValueError(f"SHA mismatch: {path.name}")
    if "bytes" in record and path.stat().st_size != record["bytes"]:
        raise ValueError(f"Size mismatch: {path.name}")


def download(record, dest, algorithm="sha256", checksum=None):
    expected = checksum or record["sha256"]
    if dest.exists() and sha(dest, algorithm) == expected:
        if "bytes" not in record or dest.stat().st_size == record["bytes"]:
            return dest
    temp = dest.with_suffix(dest.suffix + ".part")
    request = urllib.request.Request(record["url"], headers={"User-Agent": "RUSSIA-RP-public-reconstruction"})
    total = 0
    try:
        with urllib.request.urlopen(request, timeout=60) as source, temp.open("wb") as target:
            while data := source.read(1024 * 1024):
                total += len(data)
                if total > record.get("bytes", 2 * 1024**3):
                    raise ValueError("Download exceeds pinned size")
                target.write(data)
        if sha(temp, algorithm) != expected or ("bytes" in record and total != record["bytes"]):
            raise ValueError("Public input checksum/size mismatch")
        temp.replace(dest)
    finally:
        if temp.exists():
            temp.unlink()
    return dest


def safe_unzip(archive, root):
    root = root.resolve()
    with zipfile.ZipFile(archive) as source:
        total = 0
        for entry in source.infolist():
            path = pathlib.PurePosixPath(entry.filename.replace("\\", "/"))
            if path.is_absolute() or ".." in path.parts or any(":" in part for part in path.parts):
                raise ValueError("Unsafe SDK path")
            if (entry.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("SDK symbolic link is not materialized")
            dest = (root / path).resolve()
            if not dest.is_relative_to(root):
                raise ValueError("SDK path escapes extraction directory")
            if entry.is_dir():
                continue
            total += entry.file_size
            if entry.file_size > 256 * 1024**2 or total > 512 * 1024**2:
                raise ValueError("SDK extraction size exceeds bound")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with source.open(entry) as inp, dest.open("wb") as out:
                while data := inp.read(1024 * 1024):
                    out.write(data)
            mode = (entry.external_attr >> 16) & 0o777
            if mode:
                dest.chmod(mode)


def run(*arguments):
    subprocess.run([str(x) for x in arguments], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository-root", type=pathlib.Path, required=True)
    parser.add_argument("--payload", type=pathlib.Path, required=True)
    parser.add_argument("--work", type=pathlib.Path, required=True)
    args = parser.parse_args()
    if zstd.__version__ != "0.25.0":
        raise ValueError("zstandard 0.25.0 is required")
    meta = json.loads((args.payload / "metadata.json").read_text(encoding="utf-8"))
    version = meta.get("version", "")
    if meta["schema"] != "russia-rp-public-reconstruction-v1" or not re.fullmatch(r"\d+\.\d+\.\d+", version) or meta["tag"] != "russia-rp-v" + version:
        raise ValueError("Unexpected public release contract")
    for path, record in meta["payloads"].items():
        verify(args.payload / path, record)
    for path, record in meta["sourceLocks"].items():
        verify(args.repository_root / path, record)
    work = args.work.resolve(); work.mkdir(parents=True, exist_ok=True)
    base = download(meta["inputs"]["base"], work / "base-1.7.40.apk")
    defaults = download(meta["inputs"]["defaults"], work / "defaults.zip")
    tools = meta["toolchain"]
    sdk = download({"url": tools["buildToolsLinuxURL"], "bytes": tools["buildToolsLinuxBytes"]},
                   work / "build-tools-linux.zip", algorithm="sha1", checksum=tools["buildToolsLinuxSHA1"])
    safe_unzip(sdk, work / "android-build-tools")
    zipaligns = list((work / "android-build-tools").rglob("zipalign"))
    if len(zipaligns) != 1:
        raise ValueError("Expected one official Linux zipalign")
    zipalign = zipaligns[0]
    zipalign.chmod(zipalign.stat().st_mode | 0o100)
    prefix = meta.get("projectPrefix", "android/russia-rp/unified-" + version)
    if not re.fullmatch(r"android/russia-rp/unified-\d+\.\d+\.\d+", prefix):
        raise ValueError("Invalid repository project prefix")
    repo_project = args.repository_root / prefix
    unsigned, aligned = work / "unsigned.apk", work / "aligned.apk"
    arguments = [sys.executable, repo_project / "tools/assemble_public.py", "--base", base,
                 "--defaults", defaults, "--dex", args.payload / "launcher.dex", "--assets", args.payload / "assets", "--output", unsigned]
    if version != "2.0.0":
        arguments.extend(["--version", version, "--version-code", str(meta["versionCode"])])
    run(*arguments)
    run(zipalign, *tools["zipalignArguments"], unsigned, aligned)
    verify(aligned, meta["alignedDictionary"])
    dictionary = zstd.ZstdCompressionDict(aligned.read_bytes(), dict_type=zstd.DICT_TYPE_RAWCONTENT)
    decoder = zstd.ZstdDecompressor(dict_data=dictionary, max_window_size=1 << meta["delta"]["windowLog"])
    apk = work / meta["artifact"]["name"]
    try:
        total = 0
        with (args.payload / "bootstrap.zst").open("rb") as source, decoder.stream_reader(source) as decoded, apk.open("wb") as target:
            while data := decoded.read(1024 * 1024):
                total += len(data)
                if total > meta["artifact"]["bytes"]:
                    raise ValueError("Reconstructed APK exceeds pinned size")
                target.write(data)
        verify(apk, meta["artifact"])
        run(zipalign, "-c", "-P", "16", "4", apk)
        signer_jars = list((work / "android-build-tools").rglob("apksigner.jar"))
        if len(signer_jars) != 1:
            raise ValueError("Expected one official apksigner.jar")
        proof = subprocess.run(["java", "-jar", str(signer_jars[0]), "verify", "--verbose", "--print-certs", str(apk)],
                               check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
        if "Verified using v2 scheme (APK Signature Scheme v2): true" not in proof:
            raise ValueError("Reconstructed APK v2 signature is not valid")
        if "Signer #1 certificate SHA-256 digest: " + meta["artifact"]["signerCertificateSHA256"] not in proof:
            raise ValueError("Reconstructed APK signer differs")
        (work / "signature-verification.txt").write_text(proof, encoding="utf-8")
    except Exception:
        if apk.exists():
            apk.unlink()
        raise
    print(json.dumps({"apk": str(apk), "sha256": sha(apk), "exactSignedArtifact": True,
                      "privateKeyUsed": False, "published": False}))


if __name__ == "__main__":
    main()
