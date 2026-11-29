"""Winter albedo and mip generation for the texture names used by the Moscow world."""
import hashlib
import re
import struct
from io import BytesIO

import numpy as np
from PIL import Image, ImageFilter

FOLIAGE = re.compile(r'tree|birch|pine(?:lo|branch|leaf)|branch|bush|kust|crone|listv|berez|leaves|leafbrk|fishleaf|_hedge|sosna|elka|txgrass|^leaf$|^trava|grassblade|^firtree|spruce|kbtree')
BARK = re.compile(r'bark|tree_trunk|stvol|pinebrk|tree_stub')
ROAD = re.compile(r'asphalt|asfalt|tarmac|road|dorog|pavement|pave|paver|bordur|sidewalk|shosse|bridgedeck|busstop_floor')
GROUND = re.compile(r'grass|gazon|zeml|ground|dirtscree|dirtroad|mountdirt|sandland|gravel|trava|soil|dirtgrass|sandplace|^des_dirt|^dirt\d|groundl|fieldland|lawn')
ROOF = re.compile(r'roof|krysh|krish|shifer')
OBJECT = re.compile(r'facad|kirpich|brick|stucco|concrete|beton|wall|woodplank|siding|bord_|plaster')
ACCESSORY = re.compile(r'bracelet|bandana|watch|glasses|handbag|rucksack|backpack|helmet|^mask|_mask|^beret|santahat|ushanka|earring|headphones|beltbag|goldchain|^acc_')
PROBE = {'chrome','vehicleenvmap128','xvehicleenv128','envmap','vehiclespecdot64'}
SKIP = re.compile(r'icon|radar|background|sign|poster|dirtywall|floor_ind|_interior|roof_underside|_ceiling|bandanaleaf|fishleather|doorhandle|door_roof|font|invslot|thumbnail|billboard|roadtrain|roadster|sandwich|routeboard|fireroad|cabbage|underbody|woodborder')

def family(bank,name):
    if name in PROBE and bank in ('txd','gta_int','loader_car'):return 'reflection'
    if bank=="txd" and name not in PROBE and not re.match(r"^(?:txgrass|newpavement|paver|leaf$|bushes$|trees$|gameleaf)",name):return None
    if bank=='loader_skin':return 'accessory' if ACCESSORY.search(name) else 'skin'
    if bank=='loader_car':return 'vehicle'
    if SKIP.search(name):return None
    if ACCESSORY.search(name):return 'accessory'
    if BARK.search(name):return 'bark'
    if FOLIAGE.search(name):return 'foliage'
    if ROAD.search(name):return 'road'
    if GROUND.search(name):return 'ground'
    if ROOF.search(name):return 'roof'
    if OBJECT.search(name):return 'object'
    return None

def dimensions(kind,size):
    limit={'vehicle':256,'skin':128,'accessory':256,'road':256,'roof':128,
           'ground':256,'foliage':256,'bark':128,'object':64,'reflection':256}[kind]
    return tuple(v*2 for v in size) if max(size)<=limit else size

def unpack(raw):
    tag,w,h,length,marker=struct.unpack_from('<IHHII',raw)
    fmt=tag>>16
    if fmt not in (0x83f0,0x83f1,0x83f3,0x8033,0x1401):return None
    block={0x83f0:8,0x83f1:8,0x83f3:16,0x8033:2,0x1401:4}[fmt]
    run_unit=4 if fmt in (0x8033,0x1401) else block
    if marker==0:payload=raw[16:]
    else:
        out=bytearray();pos=16
        while pos<len(raw):
            count=1
            if raw[pos]==marker:
                count=raw[pos+1];pos+=2
            out.extend(raw[pos:pos+run_unit]*count);pos+=run_unit
        if pos!=len(raw):raise ValueError('Malformed texture run')
        payload=out
    size=(w&32767,h&32767)
    if fmt in (0x8033,0x1401):
        top=size[0]*size[1]*block
        if len(payload)<top:return None
        if fmt==0x1401:
            im=Image.frombytes('RGBA',size,bytes(payload[:top]))
        else:
            v=np.frombuffer(payload,dtype='<u2',count=size[0]*size[1]).reshape(size[::-1])
            rgba=np.stack([((v>>shift)&15)*17 for shift in (12,8,4,0)],2).astype('uint8')
            im=Image.fromarray(rgba)
        return im,len(payload)>top
    top=((size[0]+3)//4)*((size[1]+3)//4)*block
    if len(payload)<top:return None  # Some menu textures store a cropped atlas region.
    im=Image.frombytes('RGBA',size,bytes(payload[:top]),'bcn',(3 if block==16 else 1,))
    return im,len(payload)>top

def encode(image,source,mips):
    tag,w,h,_,_=struct.unpack_from('<IHHII',source)
    fmt=tag>>16
    width,height=image.size
    levels=[]
    while True:
        if fmt==0x8033:
            q=(np.asarray(image,dtype=np.uint16)+8)//17
            levels.append(((q[:,:,0]<<12)|(q[:,:,1]<<8)|(q[:,:,2]<<4)|q[:,:,3]).astype('<u2').tobytes())
        elif fmt==0x1401:levels.append(image.convert('RGBA').tobytes())
        else:
            buf=BytesIO()
            image.save(buf,'DDS',pixel_format='DXT5' if fmt==0x83f3 else 'DXT1')
            levels.append(buf.getvalue()[128:])
        if not mips or image.size==(1,1):break
        image=image.resize(tuple(max(n//2,1) for n in image.size),Image.Resampling.BOX)
    data=b''.join(levels)
    return struct.pack('<IHHII',tag,width|(w&32768),height|(h&32768),len(data)+4,0)+data

def paint(im,kind,name):
    size=dimensions(kind,im.size)
    original=im.resize(size,Image.Resampling.LANCZOS) if size!=im.size else im
    # Resample in premultiplied alpha so foliage and decals keep clean edges.
    rgb=original.convert('RGB')
    sharp=rgb.filter(ImageFilter.UnsharpMask(radius=1.0,percent=88,threshold=4))
    a=np.asarray(sharp,dtype=np.float32)
    lum=a@np.array([.2126,.7152,.0722],np.float32)
    if kind=='reflection':
        # A wider highlight suppresses shimmer between reflection refreshes.
        a=np.asarray(rgb.filter(ImageFilter.GaussianBlur(max(.6,min(size)/100))),np.float32)
        a=9+.89*a
    elif kind in ('ground','roof','road','foliage','bark'):
        shade=np.clip(lum/255,0,1)
        green=np.clip((a[:,:,1]-a[:,:,0]+12)/55,0,1)
        broad=np.asarray(rgb.convert('L').filter(ImageFilter.GaussianBlur(2)),np.float32)
        detail=np.clip((lum-broad)/50,-1,1)
        seed=int.from_bytes(hashlib.sha256(name.encode('utf-8')).digest()[:4],'little')
        grain=np.random.default_rng(seed).normal(0,1.5,shade.shape).astype(np.float32)
        snow=112+104*shade+12*detail+grain
        if kind=='road':
            # Keep lane paint and tire-worn asphalt distinct from compacted snow.
            weight=.30+.24*shade
        elif kind=='roof':weight=.50+.26*shade
        elif kind=='bark':weight=.14+.24*shade
        elif kind=='foliage':weight=np.clip(.25+.38*green+.29*shade+.12*detail,0,.94)
        else:weight=.73+.17*green
        a=a*(1-weight[:,:,None])+np.stack((snow-3,snow+1,snow+7),2)*weight[:,:,None]
    else:
        # Local contrast reveals existing seams, cast details and cloth shading.
        a=lum[:,:,None]+(a-lum[:,:,None])*(1.085 if kind!='skin' else 1.045)
        a+=np.minimum(lum,255-lum)[:,:,None]*(.065 if kind!='skin' else .045)
    out=Image.fromarray(np.clip(a,0,255).astype('uint8'))
    out.putalpha(original.getchannel('A'))
    return out
