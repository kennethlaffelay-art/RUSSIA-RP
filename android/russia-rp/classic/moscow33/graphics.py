import bisect
import json
import re
import struct
import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from PIL import Image

from cache import PREFIX, digest, installed
from cartography import TILE, cartography, record
from icons import SLOTS, atlas
from world import projected_roads


def table(data, toc, edits):
    edits.sort()
    ends=[]; shifts=[0]; parts=[]; cursor=0
    for start,end,new in edits:
        assert cursor<=start<end<=len(data)
        parts.extend((data[cursor:start],new))
        cursor=end;ends.append(end)
        shifts.append(shifts[-1]+len(new)-(end-start))
    parts.append(data[cursor:])
    newtable=b"".join(struct.pack("<I",v if v==0xffffffff else v+shifts[bisect.bisect_right(ends,v)]) for (v,) in struct.iter_unpack("<I",toc))
    return b"".join(parts),newtable


def build(root, base, out):
    graphics=out/"assets/graphics64"; tiles=graphics/"tiles";tiles.mkdir(parents=True,exist_ok=True)
    style=out/"assets/classic9";style.mkdir(parents=True,exist_ok=True)
    with ZipFile(base) as apk:
        rows=[s.split("\t") for s in apk.read(PREFIX+"index.tsv").decode().splitlines()]
        extra={};entries=json.loads(apk.read("assets/classic9/categories.json"))
        sheet,icons=atlas(entries,Image.open(BytesIO(apk.read("assets/classic9/legend.png"))).convert("RGBA"))
        for entry in entries:
            entry["sprites"]=[id for id,key in SLOTS.values() if entry["key"]==key]
        sheet.save(style/"legend.png");(style/"categories.json").write_text(json.dumps(entries,ensure_ascii=False))
        triangles=projected_roads(root)
        terrain=style/"terrain";terrain.mkdir(exist_ok=True)
        for manifest in ("assets/classic/weik-stock.json","assets/json/weik-cache.json"):
            files=json.loads(apk.read(manifest))["files"]
            for db in ("gta3","txd"):
                prefix="texdb/"+db+"/"+db+"."
                def load(ext):
                    return installed(apk,rows,files,prefix+ext,lambda n:(root/n).read_bytes())
                data=load("dxt.dat"); toc=load("dxt.toc"); text=load("txt")
                lines=[s for s in text.decode("latin1").splitlines() if s.startswith('"')]
                offsets={}; source={}; edits=[]
                for i,line in enumerate(lines,1):
                    key=line.split('"')[1].lower()
                    if "affiliate=" in line:continue
                    if not (re.fullmatch(r"radar\d+",key) if db=="gta3" else key.startswith("radar_") and key[6:] in SLOTS):continue
                    a,b=struct.unpack_from("<II",toc,4*i);assert 0<=a<b<=len(data)
                    offsets[key]=(a,b);source[key]=data[a:b]
                if db=="gta3":
                    assert len(source)==144
                    # Use the original colors to identify water, roads and baked-in icons.
                    index=(root/(prefix+"dxt.toc")).read_bytes();stock=(root/(prefix+"dxt.dat")).read_bytes()
                    stock_names=[v for v in (root/(prefix+"txt")).read_text("latin1").splitlines() if v.startswith('"')]
                    raw={}
                    for i,line in enumerate(stock_names,1):
                        key=line.split('"')[1].lower()
                        if re.fullmatch(r"radar\d+",key):
                            a,b=struct.unpack_from("<II",index,i*4);raw[int(key[5:])]=stock[a:b]
                    picture=cartography(raw,triangles)
                    proof=out.parent/"map-preview.jpg"
                    picture.resize((1120,1120),Image.Resampling.LANCZOS).save(proof,quality=90)
                    picture.resize((1024,1024),Image.Resampling.LANCZOS).save(terrain/"overview.webp",quality=89,method=4)
                    def artwork(key):
                        n=int(key[5:]);x=(n%12)*TILE;y=(n//12)*TILE
                        return picture.crop((x,y,x+TILE,y+TILE))
                else:
                    assert len(source)==len(SLOTS)
                    def artwork(key):return icons[SLOTS[key[6:]][1]]
                thumb_source=load("dxt.tmb")
                thumbs=bytearray(thumb_source);cursor=0
                for line in lines:
                    if "affiliate=" in line:continue
                    key=line.split('"')[1].lower()
                    tag,w,h,length,marker=struct.unpack_from("<IHHII",thumbs,cursor)
                    end=cursor+length+12
                    if key in offsets:
                        im=artwork(key);a,b=offsets[key];edits.append((a,b,record(im,source[key])))
                        if db=="gta3":
                            im.save(terrain/(str(int(key[5:]))+".webp"),quality=91,method=4)
                        assert marker==0 and length-4==w*h*4
                        thumbs[cursor+16:end]=im.convert("RGBA").resize((w,h),Image.Resampling.BOX).tobytes()
                    cursor=end
                assert cursor==len(thumbs)
                newdata,newtoc=table(data,toc,edits)
                def append(ext,old,new,method,payload):
                    h=digest(payload);asset="map33-"+h[:26]+".bin";(graphics/asset).write_bytes(payload)
                    row=[prefix+ext,digest(old),str(len(old)),digest(new),str(len(new)),method,asset]
                    assert extra.setdefault((row[0],row[1]),row)==row
                desc=bytearray(struct.pack(">4sQI",b"HDR2",len(data),len(edits)))
                for a,b,new in edits:
                    h=digest(new);(tiles/h).write_bytes(new);desc.extend(struct.pack(">QII32s",a,b-a,len(new),bytes.fromhex(h)))
                append("dxt.dat",data,newdata,"B",bytes(desc));append("dxt.toc",toc,newtoc,"F",newtoc)
                append("dxt.tmb",thumb_source,bytes(thumbs),"F",bytes(thumbs))
                if db=="gta3":
                    adjusted=re.sub(rb'(?mi)^"radar\d+"[^\r\n]*',lambda m:re.sub(rb'(width|height)=256',rb'\1=512',m[0]),text)
                    assert adjusted!=text;append("txt",text,adjusted,"F",adjusted)
                print(db,len(offsets),len(data),len(newdata),flush=True)
        expected={}
        for row in extra.values():
            expected.setdefault(row[0],[]).append(row[3])
        (style/"endpoints.json").write_text(json.dumps(expected,sort_keys=True))
        (graphics/"index.tsv").write_text("\n".join("\t".join(r) for r in [*rows,*extra.values()])+"\n")


if __name__=="__main__":
    build(*(Path(v) for v in sys.argv[1:]))
