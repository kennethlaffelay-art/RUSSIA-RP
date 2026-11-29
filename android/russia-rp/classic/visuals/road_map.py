"""Build a dark radar and two road-light masks for the mobile DXT/RenderWare cache."""
import argparse
import hashlib
import json
import re
import struct
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np


def map_color(r, g, b):
    """Map land, water, roads and pale labels into the navigator's night palette."""
    lum = .24*r + .55*g + .21*b
    chroma = max(r,g,b) - min(r,g,b)
    neutral = max(0., 1.-chroma/38.)
    water = min(1.,max(0., (b-r-7)/22.))*min(1.,max(0., (b-g+2)/12.))
    # Keep the high end for streets, painted detail and settlement names.
    level = 18. + lum*.20 + neutral * max(0.,lum-38.)*.52 + max(0.,lum-155.)*.43
    return tuple(min(255,round(level + bias + water*extra))
                 for bias,extra in ((0,8),(1,9),(5,21)))


@lru_cache(maxsize=65536)
def endpoint(value):
    channels = (round((value>>11)*255/31),round(((value>>5)&63)*255/63),round((value&31)*255/31))
    r,g,b = map_color(*channels)
    return round(r*31/255)<<11 | round(g*63/255)<<5 | round(b*31/255)


def dark_record(source):
    tag, width, height, length, marker = struct.unpack_from('<IHHII', source)
    if (tag >> 16) & 15 or len(source) != length+12 or (width&32767)!=256 or (height&32767)!=256:
        raise ValueError('Expected a 256-square DXT1 radar record')
    result = bytearray(source)
    pos = 16
    while pos < len(result):
        tagged = marker and source[pos]==marker
        if tagged:
            if source[pos+1] == 0:
                raise ValueError('Empty block run')
            pos += 2
        a,b,selectors = struct.unpack_from('<HHI',source,pos)
        x,y = endpoint(a), endpoint(b)
        if (a>b) != (x>y):
            if x!=y:
                x,y = y,x
                # Swap endpoint pairs while retaining index-3 transparency in three-color mode.
                selectors ^= 0x55555555 if a>b else (~(selectors>>1) & 0x55555555)
            elif a>b:
                x = min(65535,x+1)
                if x==y:
                    y-=1
        if marker and not tagged and (x & 255)==marker:
            # The first byte of an untagged block may not look like the stream's run marker.
            x = next(v for v in (x+1,x-1,x+2,x-2) if 0<=v<65536 and (v>y)==(a>b))
        struct.pack_into('<HHI',result,pos,x,y,selectors)
        pos += 8
    if pos!=len(result):
        raise ValueError('Damaged radar texture record')
    return bytes(result)


def radar_edits(root):
    folder = root/'texdb/gta3'
    lines = (folder/'gta3.txt').read_text('latin1').splitlines()
    names = [line for line in lines if line.startswith('"')]
    data = (folder/'gta3.dxt.dat').read_bytes()
    toc = (folder/'gta3.dxt.toc').read_bytes()
    thumbs = (folder/'gta3.dxt.tmb').read_bytes()
    at = 0
    dat_edits,thumb_edits,tiles = [],[],set()
    for index,line in enumerate(names,1):
        if 'affiliate=' in line:
            continue
        tag,w,h,n,flag=struct.unpack_from('<IHHII',thumbs,at)
        end=at+12+n
        if end>len(thumbs) or n<4:
            raise ValueError('Invalid thumbnail extent')
        name=line.split('"')[1]
        match=re.fullmatch(r'radar(\d+)',name,re.I)
        if match:
            number=int(match[1])
            if number in tiles:raise ValueError('Duplicate radar tile')
            tiles.add(number)
            start,stop=struct.unpack_from('<II',toc,4*index)
            if not 0<=start<stop<=len(data) or (tag&65535)!=(struct.unpack_from('<I',data,start)[0]&65535):
                raise ValueError('Radar directory mismatch')
            dat_edits.append((start,dark_record(data[start:stop])))
            if ((tag>>16)&15,w,h,n,flag)!=(1,8,8,260,0):
                raise ValueError('Unexpected radar thumbnail format')
            pixels=bytearray(thumbs[at+16:end])
            for p in range(0,len(pixels),4):
                pixels[p:p+3]=bytes(map_color(*pixels[p:p+3]))
            thumb_edits.append((at+16,pixels))
        at=end
    if at!=len(thumbs) or tiles!=set(range(144)):
        raise ValueError('Expected all 144 original radar tiles')
    yield 'texdb/gta3/gta3.dxt.dat',data,dat_edits
    yield 'texdb/gta3/gta3.dxt.tmb',thumbs,thumb_edits


def road_mask(w,h,paired):
    y,x = np.mgrid[:h,:w]
    x=2*(x+.5)/w-1
    distance=1-(y+.5)/h
    width=(.075 if paired else .14)+(.43 if paired else .70)*distance
    profile=np.zeros((h,w))
    for lamp in ((-.25,.25) if paired else (0.,)):
        side=(x-lamp*(1+.23*distance))/width
        profile+=np.exp(-2.1*side**2)
    near=np.clip(distance/.095,0,1)
    far=np.clip((1-distance)/.48,0,1)
    envelope=(near**2*(3-2*near))*(far**2*(3-2*far))
    light=np.minimum(1.,profile)*envelope*(.91-.29*distance)
    # Black perimeter prevents a hard rectangle in the additive road pass.
    light[[0,-1],:]=0
    light[:,[0,-1]]=0
    bgra=np.empty((h,w,4),np.uint8)
    bgra[:,:,:3]=np.rint(light[:,:,None]*[232,236,231])
    bgra[:,:,3]=255
    return bgra.tobytes()


def particle_edits(root):
    name='models/particle.txd'
    source=(root/name).read_bytes()
    kind,n,_=struct.unpack_from('<III',source)
    if kind!=0x16 or n+12!=len(source):raise ValueError('Invalid particle dictionary')
    edits,seen=[],set()
    at=12
    while at<len(source):
        kind,n,_=struct.unpack_from('<III',source,at)
        header=at+24
        at+=n+12
        if at>len(source):raise ValueError('Invalid particle extent')
        if kind!=0x15:continue
        key=source[header+8:header+40].split(b'\0')[0]
        if key not in (b'headlight',b'headlight1'):continue
        fmt,w,h,depth,mips,_,_,size=struct.unpack_from('<IHH4BI',source,header+76)
        if key in seen or (fmt,depth,mips,size)!=(22,32,1,w*h*4) or header+92+size>at:
            raise ValueError('Unexpected road mask format')
        seen.add(key)
        edits.append((header+92,road_mask(w,h,key==b'headlight')))
    if len(seen)!=2:raise ValueError('Missing a road-light mask')
    return name,source,edits


def build(root,out):
    manifest={}
    out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():raise FileExistsError(out)
    with TemporaryDirectory(dir=out.parent) as temp:
        stage=Path(temp)/'visuals'
        for name,original,edits in (*radar_edits(root),particle_edits(root)):
            changed=bytearray(original)
            ranges=bytearray(struct.pack('>IQI',0x57533134,len(original),len(edits)))
            end=0
            for pos,b in sorted(edits):
                if not end<=pos<pos+len(b)<=len(original):raise ValueError('Overlapping ranges')
                end=pos+len(b)
                changed[pos:end]=b
                ranges.extend(struct.pack('>QI',pos,len(b)))
                ranges.extend(b)
            dst=stage/(name+'.patch')
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(ranges)
            manifest[name]={'source_sha256':hashlib.sha256(original).hexdigest(),
                            'result_sha256':hashlib.sha256(changed).hexdigest(),'size':len(original)}
        (stage/'files.json').write_text(json.dumps(manifest,indent=2)+'\n')
        stage.rename(out)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    build(args.root,args.out)
