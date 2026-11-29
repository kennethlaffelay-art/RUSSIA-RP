"""Package the Moscow update without changing its application ID or storage path."""
import hashlib
import json
from icons import SLOTS
import re
import struct
import subprocess
import sys
import zlib
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from PIL import Image
from lighting import headlights
import road_lamps
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"branding"))
from android_xml import Doc

OLD="aad9a3774fb232f855beb72adaf3070ee1fb7524f8a83e8cce5745f9386665d9"


def badge(raw):
    im=Image.open(BytesIO(raw)).convert("RGBA")
    assert im.size==(584,146)
    label=im.crop((126,0,474,55))
    label_box=label.getchannel("A").getbbox()
    assert label_box
    word=im.crop((126,57,474,146));multiple=im.crop((474,55,584,146))
    word_box=word.getchannel("A").getbbox(); badge_box=multiple.getchannel("A").getbbox()
    assert word_box and badge_box
    edge=im.crop((0,0,118,146)).getchannel("A").getbbox()[3]
    im.paste((0,0,0,0),(126,55,584,146))
    im.paste(word,(126,edge-word_box[3]));im.paste(multiple,(474,edge-badge_box[3]))
    # Put the lower edge of «Сервер» just above the top of «МОСКВА».
    word_top=edge-word_box[3]+word_box[1]
    label_y=word_top-4-label_box[3]
    im.paste((0,0,0,0),(126,0,474,55))
    im.paste(label.crop(label_box),(126+label_box[0],label_y+label_box[1]))
    assert im.crop((126,57,474,146)).getchannel("A").getbbox()[3]+57==edge
    buf=BytesIO();im.save(buf,"WEBP",lossless=True,exact=True);return buf.getvalue()


def dex_version(raw):
    if b"1.7.32" not in raw:return raw
    data=bytearray(raw.replace(b"1.7.32",b"1.7.36"))
    data[12:32]=hashlib.sha1(data[32:]).digest()
    struct.pack_into("<I",data,8,zlib.adler32(data[12:])&0xffffffff)
    return bytes(data)


def build(base,graphics,compiled,destination):
    with base.open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==OLD
    here=Path(__file__).parent
    with ZipFile(base) as apk:
        doc=Doc(apk.read("AndroidManifest.xml"));root=doc.elements()[0]
        assert root.get("versionCode")==72 and doc.pool.values[root.get("package")]=="com.russiarp.moscow"
        root.set("versionCode",16,76);root.set("versionName",3,doc.pool.add("1.7.36"))
        edits={"AndroidManifest.xml":doc.encode(),"res/SJ.webp":badge(apk.read("res/SJ.webp")),
               "classes12.dex":(compiled/"dex/classes.dex").read_bytes()}
        # BuildConfig contains the numeric version in addition to the name.
        apktool=compiled/"apktool.jar"
        assert hashlib.sha256(apktool.read_bytes()).hexdigest()=="56d59c524fc764263ba8d345754d8daf55b1887818b15cd3b594f555d249e2db"
        seed=compiled/"config.apk"
        with ZipFile(seed,"w") as subset:
            for n in ("AndroidManifest.xml","resources.arsc"):subset.writestr(n,apk.read(n))
            subset.writestr("classes.dex",apk.read("classes3.dex"))
        command=["java","-Xmx1200m","-jar",str(apktool)]
        decoded=compiled/"smali-config";subprocess.run([*command,"d","-r","-j","2",str(seed),"-o",str(decoded)],check=True)
        cfg=next(decoded.rglob("com/wn/blackrussia/BuildConfig.smali"))
        source=cfg.read_text()
        assert "VERSION_CODE:I = 0x48" in source
        cfg.write_text(source.replace("VERSION_CODE:I = 0x48","VERSION_CODE:I = 0x4c"))
        output=compiled/"config-new.apk";subprocess.run([*command,"b","-j","2",str(decoded),"-o",str(output)],check=True)
        with ZipFile(output) as assembled:edits["classes3.dex"]=dex_version(assembled.read("classes.dex"))
        for p in graphics.rglob("*"):
            if p.is_file() and "terrain" not in p.relative_to(graphics).parts:
                edits[p.relative_to(graphics).as_posix()]=p.read_bytes()
        categories=json.loads(edits["assets/classic9/categories.json"])
        for category in categories:
            category["sprites"]=[id for id,key in SLOTS.values() if key==category["key"]]
        edits["assets/classic9/categories.json"]=json.dumps(categories,ensure_ascii=False).encode()
        expected={}
        for line in edits["assets/graphics64/index.tsv"].decode().splitlines():
            row=line.split("\t")
            if row[6].startswith("map33-"):
                expected.setdefault(row[0],[]).append(row[3])
        assert len(expected)==7
        expected[road_lamps.NAME]=road_lamps.extend(apk,edits,(compiled/"particle.txd").read_bytes())
        edits["assets/classic9/endpoints.json"]=json.dumps(expected).encode()
        for abi in ("arm64-v8a","armeabi-v7a"):
            for name in ("Game","multiplayer"):
                key=f"lib/{abi}/lib{name}.so";data=headlights(apk.read(key),abi,name)
                if name=="multiplayer":
                    assert data.count(b"1.7.32")==2
                    data=data.replace(b"1.7.32-Classic.9\0",b"1.7.36\0"+bytes(len(b"-Classic.9"))).replace(b"1.7.32%.0s",b"1.7.36%.0s")
                    assert len(data)==len(apk.read(key))
                edits[key]=data
            path="lib/"+abi+"/librrpclassicmap.so";edits[path]=(compiled/path).read_bytes()
        with ZipFile(destination,"w") as out:
            def put(n,data,compression):
                entry=ZipInfo(n,(2026,1,1,0,0,0));entry.compress_type=compression
                if not compression:
                    align=16384 if n.endswith(".so") else 4
                    pad=(-(out.fp.tell()+34+len(n.encode())))%align
                    entry.extra=struct.pack("<HH",0xbeef,pad)+bytes(pad)
                out.writestr(entry,data)
            for item in apk.infolist():
                n=item.filename
                if re.fullmatch(r"META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))",n,re.I):continue
                raw=edits.pop(n) if n in edits else apk.read(n)
                if n.endswith(".dex"):raw=dex_version(raw)
                put(n,raw,item.compress_type)
            for n,raw in sorted(edits.items()):put(n,raw,8)


if __name__=="__main__":build(*(Path(v) for v in sys.argv[1:]))
