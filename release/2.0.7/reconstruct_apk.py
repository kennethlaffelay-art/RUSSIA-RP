"""Recover the final reviewed, already-signed APK; no source build or signing."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import pathlib
import re
import urllib.request
import zipfile

import zstandard as zstd

VERSION = "2.0.7"
VERSION_CODE = 88
PACKAGE = "com.russiarp.client"
EXPECTED_ARTIFACT_BYTES = 180843474
EXPECTED_ARTIFACT_SHA256 = "d7a7a490794fbfe440a20ea1f63835752b54bd52fdb7a934cf781efe7e652fa9"
MAX_DELTA_BYTES = 96 * 1024**2
MAX_CHUNKS = 1024
MAX_CHUNK_BYTES = 1000000
BASE = {
    "name": "RUSSIA-RP-2.0.6.apk",
    "url": "https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.0.6/RUSSIA-RP-2.0.6.apk",
    "bytes": 178053977,
    "sha256": "78ba88be5c642f5d90dced77cd6f717ed95572bc7e70a223a74bfe5d41e59745",
}


def identity(file):
    digest = hashlib.sha256()
    with file.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(data)
    return {"bytes": file.stat().st_size, "sha256": digest.hexdigest()}


def verify(file, record):
    if not file.is_file() or identity(file) != {key: record[key] for key in ("bytes", "sha256")}:
        raise ValueError(f"Pinned size/SHA-256 mismatch: {file.name}")


def download_base(destination):
    if destination.exists():
        verify(destination, BASE)
        return destination
    partial = destination.with_suffix(".part")
    request = urllib.request.Request(BASE["url"], headers={"User-Agent": "RUSSIA-RP-exact-APK-reconstruction"})
    try:
        count = 0
        with urllib.request.urlopen(request, timeout=60) as source, partial.open("wb") as target:
            while data := source.read(1024 * 1024):
                count += len(data)
                if count > BASE["bytes"]:
                    raise ValueError("Base exceeds pinned size")
                target.write(data)
        verify(partial, BASE)
        partial.replace(destination)
    finally:
        if partial.exists():
            partial.unlink()
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload", type=pathlib.Path, required=True)
    parser.add_argument("--work", type=pathlib.Path, required=True)
    parser.add_argument("--base", type=pathlib.Path)
    args = parser.parse_args()
    if zstd.__version__ != "0.25.0":
        raise ValueError("Pinned zstandard 0.25.0 is required")
    payload, work = args.payload.resolve(), args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((payload / "metadata.json").read_text(encoding="utf-8"))
    if (metadata.get("schema"), metadata.get("version"), metadata.get("versionCode"), metadata.get("package")) != ("russia-rp-exact-signed-apk-delta-v1", VERSION, VERSION_CODE, PACKAGE):
        raise ValueError("Unexpected artifact contract")
    if metadata["base"] != BASE:
        raise ValueError("Unexpected public base")
    artifact = metadata["artifact"]
    if artifact["name"] != "RUSSIA-RP-2.0.7.apk" or artifact["bytes"] != EXPECTED_ARTIFACT_BYTES or artifact["sha256"] != EXPECTED_ARTIFACT_SHA256:
        raise ValueError("Payload must reproduce the final reviewed APK exactly")
    proof = metadata["localBuildProof"]
    if proof["signatureVerified"] is not True or proof["zipAlignment16KiB"] is not True:
        raise ValueError("Final signature/alignment proof missing")
    delta_record = metadata["delta"]
    if delta_record["format"] != "zstd-raw-content-dictionary" or delta_record["windowLog"] != 29:
        raise ValueError("Unexpected delta/window")
    if not 0 < delta_record["bytes"] <= MAX_DELTA_BYTES:
        raise ValueError("Unexpected delta size")
    chunks = delta_record["chunks"]
    if not 1 <= len(chunks) <= MAX_CHUNKS:
        raise ValueError("Unexpected chunk count")
    encoded = []
    for index, record in enumerate(chunks):
        name = f"apk-delta.part-{index:03d}.b64"
        if record["path"] != name or not 1 <= record["bytes"] <= MAX_CHUNK_BYTES:
            raise ValueError("Unexpected chunk path/size")
        file = payload / name
        verify(file, record)
        encoded.append(file.read_bytes())
    if sum(map(len, encoded)) > ((MAX_DELTA_BYTES + 2) // 3) * 4:
        raise ValueError("Encoded delta exceeds bounded size")
    delta = base64.b64decode(b"".join(encoded), validate=True)
    if len(delta) != delta_record["bytes"] or hashlib.sha256(delta).hexdigest() != delta_record["sha256"]:
        raise ValueError("Delta hash/size mismatch")
    if zstd.get_frame_parameters(delta).window_size > 1 << 29:
        raise ValueError("Delta window exceeds the bounded decoder")
    base = args.base.resolve() if args.base else download_base(work / BASE["name"])
    verify(base, BASE)
    dictionary = zstd.ZstdCompressionDict(base.read_bytes(), dict_type=zstd.DICT_TYPE_RAWCONTENT)
    decoder = zstd.ZstdDecompressor(dict_data=dictionary, max_window_size=1 << 29)
    destination = work / artifact["name"]
    try:
        count = 0
        with decoder.stream_reader(delta) as source, destination.open("wb") as target:
            while data := source.read(1024 * 1024):
                count += len(data)
                if count > artifact["bytes"]:
                    raise ValueError("Recovered APK exceeds pinned size")
                target.write(data)
        verify(destination, artifact)
        with zipfile.ZipFile(destination) as archive:
            if archive.testzip() is not None:
                raise ValueError("Recovered APK ZIP CRC failure")
        result = {"artifact": artifact["name"], **identity(destination), "exactReviewedSignedBytes": True,
                  "zipCRCVerified": True, "sourceRebuiltInCI": False, "signingKeyUsed": False,
                  "signatureAndAlignmentProof": "Final local build report, bound to these exact bytes",
                  "localSignatureVerified": True, "localZipAlignment16KiB": True,
                  "armGameplayVerified": False}
        (work / "transport-verification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except Exception:
        if destination.exists():
            destination.unlink()
        raise
    print(json.dumps(result))


if __name__ == "__main__":
    main()
