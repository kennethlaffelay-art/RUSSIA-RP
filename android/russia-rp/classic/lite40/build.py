"""Build the standalone Lite HUD client from the published Moscow Lite 1.7.38."""
import hashlib
import importlib.util
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import zlib

HERE = Path(__file__).resolve().parent
CLASSIC = HERE.parent
spec = importlib.util.spec_from_file_location("radar39", CLASSIC / "lite39/build.py")
radar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(radar)
OLD = "com.russiarp.moslt9"
NEW = "com.russiarp.moshud"
VERSION = "1.7.40"

def manifest(raw):
    doc = radar.Doc(raw)
    for i, value in enumerate(doc.pool.values):
        if value == OLD or value.startswith(OLD + "."):
            doc.pool.values[i] = NEW + value[len(OLD):]
    root = doc.elements()[0]
    assert root.get("versionCode") == 78
    root.set("versionCode", 16, 80)
    root.set("versionName", 3, doc.pool.add(VERSION))
    app = next(e for e in doc.elements() if e.tag == "application")
    app.set("label", 3, doc.pool.add("RUSSIA RP · МОСКВА Lite HUD"))
    return doc.encode()

def edit_code(source, name, jar, directory):
    directory.mkdir()
    with ZipFile(directory / "input.apk", "w") as z:
        z.writestr("classes.dex", source.read(name))
    decoded = directory / "decoded"
    java = ["java", "-Xmx1200m", "-jar", jar]
    subprocess.run([*java, "d", "-r", "-j", "2", directory/"input.apk", "-o", decoded], check=True)
    if name == "classes12.dex":
        base = decoded / "smali/com/russiarp/map"
        p = base / "ClassicOverlay.smali"
        text = p.read_text()
        # Remove only the extra projected places layer, leaving map legend and server badge attached.
        text, fields = re.subn(r'^\.field private final places:Lcom/russiarp/map/PlacesView;\n', '', text, flags=re.M)
        text, inits = re.subn(r'    \.line 58\n    new-instance v0, Lcom/russiarp/map/PlacesView;.*?(?=    \.line 60\n)', '    const/4 v3, -0x1\n\n', text, flags=re.S)
        text, draws = re.subn(r'    \.line 101\n    iget-object v7, p0, Lcom/russiarp/map/ClassicOverlay;->places:.*?(?=    \.line 102\n)', '', text, flags=re.S)
        assert (fields, inits, draws) == (1, 1, 1) and 'PlacesView' not in text
        (base / "PlacesView.smali").unlink()
        p.write_text(text)
    else:
        p = decoded / "smali/com/wn/blackrussia/BuildConfig.smali"
        text = p.read_text()
        for before, after in [('VERSION_CODE:I = 0x4e','VERSION_CODE:I = 0x50'),
                              ('VERSION_NAME:Ljava/lang/String; = "1.7.38"','VERSION_NAME:Ljava/lang/String; = "1.7.40"'),
                              (OLD,NEW)]:
            assert text.count(before) == 1
            text = text.replace(before,after)
        p.write_text(text)
    subprocess.run([*java, "b", "-j", "2", decoded,"-o",directory/"out.apk"],check=True)
    with ZipFile(directory/"out.apk") as z:
        return z.read("classes.dex")

def updater(data):
    # All three new literals have the same encoded length and preserve DEX string ordering.
    before = data
    for old, new, count in [(OLD,NEW,1),("moslt9-rp-v","moshud-rp-v",2),("moslt9-update","moshud-update",1)]:
        assert len(old)==len(new) and data.count(old.encode())==count
        data=data.replace(old.encode(),new.encode())
    n,ids=struct.unpack_from('<II',data,56)
    prev_old=prev_new=b''
    for i in range(n):
        start=struct.unpack_from('<I',data,ids+i*4)[0]
        while data[start]&128:start+=1
        start+=1
        end=data.index(0,start)
        old,new=before[start:end],data[start:end]
        if old!=new or prev_old!=prev_new:
            assert prev_old>=old or prev_new<new
        prev_old,prev_new=old,new
    data=bytearray(data)
    data[12:32]=hashlib.sha1(data[32:]).digest()
    struct.pack_into('<I',data,8,zlib.adler32(data[12:])&0xffffffff)
    return data

def build(base, ndk, jar, output):
    assert radar.sha(base)==radar.BASE and radar.sha(jar)=="56d59c524fc764263ba8d345754d8daf55b1887818b15cd3b594f555d249e2db"
    with TemporaryDirectory() as temp, ZipFile(base) as src, ZipFile(output,"w") as dst:
        work=Path(temp)
        edits={"AndroidManifest.xml":manifest(src.read("AndroidManifest.xml")),
               "classes7.dex":updater(src.read("classes7.dex"))}
        for name in ("classes3.dex","classes12.dex"):
            edits[name]=edit_code(src,name,jar,work/name)
        for abi,compiler in radar.COMPILERS.items():
            edits[f"lib/{abi}/librrpclassicmap.so"]=radar.map_library(src,ndk/"toolchains/llvm/prebuilt/linux-x86_64/bin"/compiler,abi,work)
            n=f"lib/{abi}/libmultiplayer.so"
            raw=src.read(n)
            assert raw.count(b"RUSSIA RP 1.7.38")==2
            edits[n]=raw.replace(b"RUSSIA RP 1.7.38",b"RUSSIA RP 1.7.40")
        for entry in src.infolist():
            n=entry.filename
            if re.fullmatch(r"META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|DSA|EC))",n,re.I):continue
            radar.put(dst,n,edits[n] if n in edits else src.read(entry),entry.compress_type)

if __name__=="__main__":build(*(Path(arg).resolve() for arg in sys.argv[1:]))
