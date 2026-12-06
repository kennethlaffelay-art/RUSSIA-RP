"""Recover the exact, already-signed test APK; this is not a source build."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import pathlib
import re
import sys
import urllib.request
import zipfile

import zstandard as zstd


def identity(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return {"bytes": path.stat().st_size, "sha256": digest.hexdigest()}


def verify(path, expected):
    if not path.is_file() or identity(path) != {key: expected[key] for key in ("bytes", "sha256")}:
        raise ValueError(f"Artifact size/SHA-256 mismatch: {path.name}")


def download_base(record, destination):
    if destination.exists():
        verify(destination, record)
        return destination
    partial = destination.with_suffix(".part")
    request = urllib.request.Request(record["url"], headers={"User-Agent": "RUSSIA-RP-exact-APK-reconstruction"})
    try:
        total = 0
        with urllib.request.urlopen(request, timeout=60) as source, partial.open("wb") as target:
            while block := source.read(1024 * 1024):
                total += len(block)
                if total > record["bytes"]:
                    raise ValueError("Base download exceeds its pinned size")
                target.write(block)
        verify(partial, record)
        partial.replace(destination)
    finally:
        if partial.exists():
            partial.unlink()
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload", type=pathlib.Path, required=True)
    parser.add_argument("--work", type=pathlib.Path, required=True)
    parser.add_argument("--base", type=pathlib.Path, help="Use an already-downloaded base, verified against the same pins")
    arguments = parser.parse_args()
    if zstd.__version__ != "0.25.0":
        raise ValueError("Pinned zstandard 0.25.0 is required")
    payload = arguments.payload.resolve()
    work = arguments.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((payload / "metadata.json").read_text(encoding="utf-8"))
    if metadata["schema"] != "russia-rp-exact-signed-apk-delta-v1" or metadata["version"] != "2.0.4" or metadata["versionCode"] != 85:
        raise ValueError("Unexpected artifact contract")
    artifact = metadata["artifact"]
    if artifact["name"] != "RUSSIA-RP-2.0.4.apk" or artifact["bytes"] != 140665623 or artifact["sha256"] != "1097b6eee9fc64193b867c85a3e1f10d9f77a08f1cc25f0598b83d179af7c889":
        raise ValueError("This payload must reproduce the reviewed test APK exactly")
    chunks = metadata["delta"]["chunks"]
    if not 1 <= len(chunks) <= 64:
        raise ValueError("Unexpected chunk count")
    encoded = []
    for index, record in enumerate(chunks):
        expected_name = f"apk-delta.part-{index:03d}.b64"
        if record["path"] != expected_name or not 1 <= record["bytes"] <= 250000:
            raise ValueError("Unexpected chunk path/size")
        chunk = payload / expected_name
        verify(chunk, record)
        encoded.append(chunk.read_bytes())
    delta = base64.b64decode(b"".join(encoded), validate=True)
    if len(delta) != metadata["delta"]["bytes"] or hashlib.sha256(delta).hexdigest() != metadata["delta"]["sha256"]:
        raise ValueError("Delta size/SHA-256 mismatch")
    if len(delta) > 16 * 1024**2 or metadata["delta"]["windowLog"] != 29:
        raise ValueError("Unexpected delta/window size")
    parameters = zstd.get_frame_parameters(delta)
    if parameters.window_size > 1 << 29:
        raise ValueError("Delta window exceeds the bounded decoder")
    if arguments.base:
        base = arguments.base.resolve()
        verify(base, metadata["base"])
    else:
        base = download_base(metadata["base"], work / "RUSSIA-RP-2.0.1.apk")
    dictionary = zstd.ZstdCompressionDict(base.read_bytes(), dict_type=zstd.DICT_TYPE_RAWCONTENT)
    decoder = zstd.ZstdDecompressor(dict_data=dictionary, max_window_size=1 << 29)
    destination = work / artifact["name"]
    try:
        count = 0
        with decoder.stream_reader(delta) as source, destination.open("wb") as target:
            while block := source.read(1024 * 1024):
                count += len(block)
                if count > artifact["bytes"]:
                    raise ValueError("Reconstructed APK exceeds its pinned size")
                target.write(block)
        verify(destination, artifact)
        with zipfile.ZipFile(destination) as archive:
            if archive.testzip() is not None:
                raise ValueError("Reconstructed APK failed ZIP CRC verification")
        proof = {"artifact": artifact["name"], **identity(destination), "exactReviewedSignedBytes": True,
                 "zipCRCVerified": True, "sourceRebuiltInCI": False, "signingKeyUsed": False,
                 "signatureAndAlignmentProof": "Local build report; not re-executed by this transport-only job",
                 "localSignatureVerified": metadata["localBuildProof"]["signatureVerified"],
                 "localZipAlignment16KiB": metadata["localBuildProof"]["zipAlignment16KiB"]}
        (work / "transport-verification.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    except Exception:
        if destination.exists():
            destination.unlink()
        raise
    print(json.dumps(proof))


if __name__ == "__main__":
    main()
