"""Create the standalone Moscow client from the tested Classic 9 candidate."""
import hashlib
import re
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "branding"))
from android_xml import Doc

CLASSIC = "com.russiarp.winter27.classic"
MOSCOW = "com.russiarp.moscow"
BASE_SHA256 = "9c4f84caf22211c044f325a68e1bc59205a2147d970a4067a9fb80bacaa93763"
APKTOOL_SHA256 = "56d59c524fc764263ba8d345754d8daf55b1887818b15cd3b594f555d249e2db"


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def manifest(data, version, code):
    doc = Doc(data)
    root = doc.elements()[0]
    assert doc.pool.values[root.get("package")] == CLASSIC
    doc.pool.values = [s.replace(CLASSIC, MOSCOW) for s in doc.pool.values]
    root.set("versionName", 3, doc.pool.add(version))
    root.set("versionCode", 16, code)
    application = next(e for e in doc.elements() if e.tag == "application")
    application.set("label", 3, doc.pool.add("RUSSIA RP · МОСКВА"))
    splash = next(e for e in doc.elements() if e.tag == "activity" and
                  doc.pool.values[e.get("name")] == "blackrussia.online.activities.SplashActivity")
    # Keep the game's real activity registered, and give its launcher filter to the importer.
    from android_xml import Element, U, H
    clone = Element(doc, splash.encode())
    position = doc.parts.index(splash)
    end = next(i for i in range(position + 1, len(doc.parts))
               if isinstance(doc.parts[i], bytes) and H(doc.parts[i], 0) == 0x103
               and doc.pool.values[U(doc.parts[i], 20)] == "activity")
    doc.parts[end + 1:end + 1] = [clone, doc.parts[end]]
    splash.set("name", 3, doc.pool.add("com.russiarp.moscow.setup.CacheImportActivity"))
    return doc.encode()


def reassemble(apk, apktool, work):
    indexes = (1, 3, 7, 9, 10)
    with ZipFile(work / "input.apk", "w") as subset:
        for name in ("AndroidManifest.xml", "resources.arsc"):
            subset.writestr(name, apk.read(name))
        for index, real in enumerate(indexes, 1):
            target = "classes.dex" if index == 1 else f"classes{index}.dex"
            subset.writestr(target, apk.read("classes.dex" if real == 1 else f"classes{real}.dex"))
    command = ["java", "-Xmx1500m", "-jar", str(apktool.resolve())]
    decoded = work / "decoded"
    subprocess.run([*command, "d", "-r", "-j", "2", str(work / "input.apk"), "-o", str(decoded)], check=True)
    changes = {CLASSIC: MOSCOW, "russia-rp-v": "moscow-rp-v",
               "client-update.json": "moscow-update.json", "1.7.32-Classic.9": "1.7.32",
               '"/Weik/"': '"/RRM9/"', '"Weik"': '"RRM9"' }
    seen = set()
    for path in decoded.rglob("*.smali"):
        source = path.read_text()
        result = source
        for old, new in changes.items():
            if old in source:
                seen.add(old)
                result = result.replace(old, new)
        if result != source:
            path.write_text(result)
    if seen != changes.keys():
        raise ValueError(f"Missing application identifiers: {changes.keys() - seen}")
    subprocess.run([*command, "b", "-j", "2", str(decoded), "-o", str(work / "output.apk")], check=True)
    with ZipFile(work / "output.apk") as compiled:
        return {("classes.dex" if real == 1 else f"classes{real}.dex"):
                    compiled.read("classes.dex" if index == 1 else f"classes{index}.dex")
                    for index, real in enumerate(indexes, 1)}


def write_apk(apk, edits, output, importer):
    with ZipFile(output, "w") as result:
        for item in apk.infolist():
            name = item.filename
            if re.fullmatch(r"META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|EC|DSA))", name, re.I):
                continue
            entry = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            entry.compress_type = item.compress_type
            if not entry.compress_type:
                alignment = 16384 if name.endswith(".so") else 4
                pad = (-(result.fp.tell() + 34 + len(name.encode()))) % alignment
                entry.extra = struct.pack("<HH", 0xBEEF, pad) + bytes(pad)
            result.writestr(entry, edits[name] if name in edits else apk.read(name))
        result.writestr(ZipInfo("classes13.dex", (2026, 1, 1, 0, 0, 0)), importer, compress_type=8)


def main(base, apktool, destination, importer_dex):
    if digest(base) != BASE_SHA256 or digest(apktool) != APKTOOL_SHA256:
        raise ValueError("Unrecognized Android build input")
    destination.mkdir(parents=True, exist_ok=True)
    with ZipFile(base) as apk, TemporaryDirectory() as tmp:
        edits = reassemble(apk, apktool, Path(tmp))
        for abi in ("arm64-v8a", "armeabi-v7a"):
            member = f"lib/{abi}/libmultiplayer.so"
            raw = apk.read(member)
            before = b"/storage/emulated/0/Weik/"
            if raw.count(before) != 1:
                raise ValueError("Unexpected native cache path in " + member)
            edits[member] = raw.replace(before, b"/storage/emulated/0/RRM9/")
        importer = importer_dex.read_bytes()
        for version, code, name in (("1.7.31", 71, "upgrade-fixture"), ("1.7.32", 72, "moscow")):
            edits["AndroidManifest.xml"] = manifest(apk.read("AndroidManifest.xml"), version, code)
            write_apk(apk, edits, destination / (name + ".apk"), importer)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
