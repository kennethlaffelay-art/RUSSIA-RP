"""Generate two colour-corrected low-beam textures and extend each supported cache chain."""
import hashlib
import json
import math
import struct

NAME = "models/particle.txd"
PREFIX = "assets/graphics64/"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def apply_ranges(source, patch):
    start = 8 if patch.startswith(b"RRG2\0\0\0\0") else 0
    magic, size, count = struct.unpack_from(">4sQI", patch, start)
    assert magic == b"WS14" and len(source) == size
    result = bytearray(source)
    cursor = start + 16
    for _ in range(count):
        offset, length = struct.unpack_from(">QI", patch, cursor)
        cursor += 12
        assert offset + length <= size and cursor + length <= len(patch)
        result[offset:offset+length] = patch[cursor:cursor+length]
        cursor += length
    assert cursor == len(patch)
    return result


def mask(width, height, paired):
    pixels = bytearray()
    def smooth(t):
        t = max(0., min(t, 1.))
        return t*t*(3.-2.*t)
    for y in range(height):
        distance = 1.-(y+.5)/height
        envelope = smooth(distance/.085)*smooth((.95-distance)/.62)
        spread = (.15 if paired else .22) + .50*distance
        for x in range(width):
            side = 2.*(x+.5)/width-1.
            profile = sum(math.exp(-2.*((side-center)/spread)**2)
                          for center in ((-.25,.25) if paired else (0.,)))
            value = round(228*min(1.,profile)*envelope)
            if x in (0,width-1) or y in (0,height-1):value=0
            # The winter road pass multiplies the channels by its warm night grade.
            # The raster stores BGRX. Balance the projected light after that pass.
            pixels.extend((value,round(value*.77),round(value*.60),255))
    return bytes(pixels)


def textures(source):
    kind, size, _ = struct.unpack_from("<III", source)
    assert kind == 0x16 and size+12 == len(source)
    cursor=12
    edits={}
    while cursor<len(source):
        kind,size,_=struct.unpack_from("<III",source,cursor)
        header=cursor+24
        cursor+=12+size
        assert cursor<=len(source)
        if kind!=0x15:continue
        name=bytes(source[header+8:header+40]).split(b"\0")[0]
        if name not in (b"headlight",b"headlight1"):continue
        fmt,w,h,depth,mips,_,_,length=struct.unpack_from("<IHH4BI",source,header+76)
        assert (fmt,depth,mips,length)==(22,32,1,w*h*4) and header+92+length<=cursor
        assert name not in edits
        edits[name]=(header+92,mask(w,h,name==b"headlight"))
    assert len(edits)==2
    return b"RRG2"+bytes(4)+struct.pack(">4sQI",b"WS14",len(source),2)+b"".join(
        struct.pack(">QI",offset,len(data))+data for offset,data in sorted(edits.values()))


def extend(apk, assets, stock):
    index=PREFIX+"index.tsv"
    rows=[line.split("\t") for line in assets[index].decode().splitlines()]
    transitions={row[1]:row for row in rows if row[0]==NAME}
    targets=[]
    for manifest in ("assets/classic/weik-stock.json","assets/json/weik-cache.json"):
        first=json.loads(apk.read(manifest))["files"][NAME][0]
        source=stock if digest(stock)==first else apply_ranges(stock,apk.read("assets/weik-defaults/"+NAME+".patch"))
        assert digest(source)==first
        for _ in range(7):
            row=transitions.get(digest(source))
            if row is None:break
            assert row[5]=="P"
            source=apply_ranges(source,apk.read(PREFIX+row[6]))
            assert digest(source)==row[3]
        previous=digest(source)
        assert previous in ("486aa58229d907eea0ec3736cd593043035e8114d349508cdd7b42ec93d7fa19","c0f0c0a354197338f43ac714bf00ae2c1f004edb76e6e7984ab4c0cd20fdfb2d")
        delta=textures(source)
        asset="low-beam-"+digest(delta)[:24]+".bin"
        assets[PREFIX+asset]=delta
        target=digest(apply_ranges(source,delta))
        rows.append([NAME,previous,str(len(source)),target,str(len(source)),"P",asset])
        targets.append(target)
    assets[index]=("\n".join("\t".join(row) for row in rows)+"\n").encode()
    return targets
