"""Replace a disposable APK signature with the offline signer's public v2/v3 records.

Apksigner first normalizes the unsigned ZIP layout. Only the Android signature
block and end-of-directory pointer are replaced. The release SHA covers every byte.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

MAGIC = b"APK Sig Block 42"
V2, V3, PADDING = 0x7109871a, 0xf05368c0, 0x42726577


def digest(file):
    file.seek(0)
    return hashlib.file_digest(file, "sha256").hexdigest()


def public_block(records):
    pairs = bytearray()
    assert [int(row["id"],16) for row in records] == [V2,V3]
    for row in records:
        value = base64.b64decode(row["publicSigner"], validate=True)
        assert len(value) < 8192
        pairs.extend(struct.pack("<QI",4+len(value),int(row["id"],16)) + value)
    pad = -(32 + len(pairs) + 12) % 4096
    pairs.extend(struct.pack("<QI",4+pad,PADDING)+bytes(pad))
    size = struct.pack("<Q",24+len(pairs))
    return size + pairs + size + MAGIC


def restore(normalized, target, records):
    normalized.seek(-22,os.SEEK_END)
    eoc_offset=normalized.tell()
    eoc=bytearray(normalized.read())
    assert eoc[:4]==b"PK\x05\x06" and eoc[-2:]==bytes(2)
    cd=struct.unpack_from("<I",eoc,16)[0]
    normalized.seek(cd-24)
    length,magic=struct.unpack("<Q16s",normalized.read(24))
    assert magic==MAGIC and 24<=length<65536
    start=cd-length-8
    normalized.seek(start)
    assert struct.unpack("<Q",normalized.read(8))[0]==length
    normalized.seek(0)
    remaining=start
    while remaining:
        piece=normalized.read(min(remaining,1024*1024))
        if not piece:raise ValueError("Truncated APK")
        target.write(piece)
        remaining-=len(piece)
    block=public_block(records)
    target.write(block)
    normalized.seek(cd)
    target.write(normalized.read(eoc_offset-cd))
    struct.pack_into("<I",eoc,16,start+len(block))
    target.write(eoc)
    target.flush()


def main(unsigned,jar,release,destination):
    metadata=json.loads((release/"checksums.json").read_text())["moscow"]
    records=json.loads((release/"android-signatures.json").read_text())
    with unsigned.open("rb") as source:
        assert digest(source)==metadata["unsigned"]
    with tempfile.TemporaryDirectory() as td:
        key=Path(td)/"temporary.p12"
        subprocess.run(["keytool","-genkeypair","-keystore",str(key),"-storetype","PKCS12",
                        "-storepass","temporary","-alias","temporary","-keyalg","RSA","-keysize","3072",
                        "-dname","CN=Disposable Android ZIP layout","-validity","1"],check=True)
        with os.fdopen(os.memfd_create("normalized-android-zip"),"w+b") as normalized:
            subprocess.run(["java","-jar",str(jar),"sign","--v1-signing-enabled","false",
                            "--v2-signing-enabled","true","--v3-signing-enabled","true","--v4-signing-enabled","false",
                            "--ks",str(key),"--ks-pass","pass:temporary","--out","/proc/self/fd/"+str(normalized.fileno()),
                            str(unsigned)],pass_fds=(normalized.fileno(),),check=True)
            with destination.open("w+b") as target:
                restore(normalized,target,records)
                assert target.tell()==metadata["size"] and digest(target)==metadata["signed"]
    subprocess.run(["java","-jar",str(jar),"verify","--verbose","--print-certs",str(destination)],check=True)


if __name__=="__main__":main(*(Path(arg) for arg in sys.argv[1:]))
