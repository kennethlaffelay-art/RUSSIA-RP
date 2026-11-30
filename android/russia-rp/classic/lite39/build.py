"""Build Moscow Lite 1.7.39 from the published 1.7.38 APK, retaining its cache channel."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
CLASSIC = HERE.parent
sys.path.insert(0, str(CLASSIC / "lite38"))
from package import Doc, put, sha

BASE = "5d45d25d01bab245cc1fb0548e5840a4a039f613321dd95a280f242e8fd8e1da"
COMPILERS = {
    "arm64-v8a": "aarch64-linux-android26-clang",
    "armeabi-v7a": "armv7a-linux-androideabi26-clang",
}


def map_library(source, compiler, abi, work):
    folder = work / abi
    folder.mkdir()
    (folder / "libshadowhook.so").write_bytes(source.read(f"lib/{abi}/libshadowhook.so"))
    cartography = CLASSIC / "moscow33"
    objects = []
    for path in (CLASSIC / "visuals/native/legend.c", cartography / "positions.c"):
        output = folder / (path.stem + ".o")
        subprocess.run([compiler, "-O2", "-fPIC", "-c", path, "-o", output], check=True)
        objects.append(output)
    library = folder / "librrpclassicmap.so"
    subprocess.run([str(compiler) + "++", "-std=c++17", "-O2", "-fPIC", "-shared",
                    "-static-libstdc++", "-fvisibility=hidden",
                    "-Wl,-z,max-page-size=16384,-soname,librrpclassicmap.so",
                    cartography / "shop_labels.cpp", HERE / "radar.cpp", *objects,
                    "-L" + str(folder), "-lshadowhook", "-ldl", "-llog", "-o", library],
                   check=True)
    return library.read_bytes()


def build_config(source, apktool, work):
    # Only reassemble the DEX containing the Android BuildConfig constants.
    with ZipFile(work / "input.apk", "w") as jar:
        jar.writestr("classes.dex", source.read("classes3.dex"))
    java = ["java", "-Xmx1200m", "-jar", apktool]
    decoded = work / "decoded"
    subprocess.run([*java, "d", "-r", "-j", "2", work / "input.apk", "-o", decoded], check=True)
    config = decoded / "smali/com/wn/blackrussia/BuildConfig.smali"
    text = config.read_text()
    for before, after in [('VERSION_CODE:I = 0x4e', 'VERSION_CODE:I = 0x4f'),
                          ('VERSION_NAME:Ljava/lang/String; = "1.7.38"',
                           'VERSION_NAME:Ljava/lang/String; = "1.7.39"')]:
        assert text.count(before) == 1
        text = text.replace(before, after)
    config.write_text(text)
    subprocess.run([*java, "b", "-j", "2", decoded, "-o", work / "code.apk"], check=True)
    with ZipFile(work / "code.apk") as jar:
        return jar.read("classes.dex")


def build(base, ndk, apktool, output):
    assert sha(base) == BASE
    assert sha(apktool) == "56d59c524fc764263ba8d345754d8daf55b1887818b15cd3b594f555d249e2db"
    compiler_dir = ndk / "toolchains/llvm/prebuilt/linux-x86_64/bin"
    with TemporaryDirectory() as tmp, ZipFile(base) as source:
        work = Path(tmp)
        doc = Doc(source.read("AndroidManifest.xml"))
        root = doc.elements()[0]
        assert root.get("versionCode") == 78
        root.set("versionCode", 16, 79)
        root.set("versionName", 3, doc.pool.add("1.7.39"))
        edits = {"AndroidManifest.xml": doc.encode(), "classes3.dex": build_config(source, apktool, work)}
        for abi, name in COMPILERS.items():
            edits[f"lib/{abi}/librrpclassicmap.so"] = map_library(source, compiler_dir / name, abi, work)
            library = f"lib/{abi}/libmultiplayer.so"
            raw = source.read(library)
            assert raw.count(b"RUSSIA RP 1.7.38") == 2
            edits[library] = raw.replace(b"RUSSIA RP 1.7.38", b"RUSSIA RP 1.7.39")
        with ZipFile(output, "w") as target:
            for entry in source.infolist():
                name = entry.filename
                if re.fullmatch(r"META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|DSA|EC))", name, re.I):
                    continue
                raw = edits[name] if name in edits else source.read(entry)
                put(target, name, raw, entry.compress_type)


if __name__ == "__main__":
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
