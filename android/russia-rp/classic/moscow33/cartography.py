"""Render the native 12 by 12 map using the vehicle paths from this cache."""
import re
import struct
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from resources import Texture

TILE = 512
WORLD = 6000
GRID = 12


def cartography(tiles, triangles):
    import cv2
    canvas = Image.new("RGB", (256 * GRID,) * 2)
    for n, data in tiles.items():
        tag,w,h,_,marker = struct.unpack_from("<IHHII",data)
        assert (w & 32767,h & 32767) == (256,256)
        tile = Texture(data,256,256,8,marker).image()
        canvas.paste(tile, ((n % GRID)*256, (n // GRID)*256))
    rgb = np.asarray(canvas)
    red,green,blue = rgb.transpose(2,0,1).astype(np.int16)
    # The original atlas contains orange navigation pins with shadows and red leaders.
    # They are scenery in the bitmap, independent of the actual server POIs.
    hot = ((red > green + 52) & (red > blue + 46) & (red > 105)).astype(np.uint8)
    mask = cv2.dilate(hot, np.ones((7,7),np.uint8))
    _, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    for i,(x,y,w,h,area) in enumerate(stats[1:],1):
        if 27 <= w <= 90 and 30 <= h <= 120 and area > 450:
            cv2.ellipse(mask,(x+w//2+2,y+h//2+4),(w//2+4,h//2+9),0,0,360,1,-1)
    clean = cv2.inpaint(rgb,mask,6,cv2.INPAINT_TELEA)
    red,green,blue=clean.transpose(2,0,1).astype(np.float32)
    chroma=clean.max(2).astype(float)-clean.min(2)
    neutral=np.clip(1-chroma/47,0,1)
    water=np.clip((blue-red-4)/17,0,1)*np.clip((blue-green+2)/12,0,1)
    lum=.23*red+.55*green+.22*blue
    base=23 + .12*lum + neutral*np.maximum(0,lum-35)*.69
    pixels=np.stack((base+4*water,base+1+6*water,base+5+17*water),axis=2)
    out=Image.fromarray(np.clip(pixels,0,255).astype('uint8')).resize((GRID*TILE,)*2,Image.Resampling.LANCZOS)
    pavement=np.zeros((GRID*TILE, GRID*TILE),np.uint8)
    faces=np.rint((triangles*np.array([1.,-1.])+WORLD/2)*(GRID*TILE/WORLD)).astype(np.int32)
    for face in faces:
        cv2.fillConvexPoly(pavement,face,255,lineType=cv2.LINE_AA)
    # A flat road fill retains local surface detail, junction shapes and exact turn widths.
    pavement=cv2.GaussianBlur(pavement,(3,3),.55)
    # Compound collision meshes include large grass or concrete slabs alongside
    # the road. Register them against the mapped grey street pixels before drawing.
    street=((chroma<35)&(lum>48)&(water<.15)).astype(np.uint8)*255
    street=cv2.dilate(street,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
    support=cv2.resize(street,(GRID*TILE,GRID*TILE),interpolation=cv2.INTER_LINEAR)
    pavement=np.minimum(pavement,support)
    ground=np.array(out)
    fill=np.maximum(ground,np.array([86,88,101],np.uint8))
    mix=np.asarray(pavement,dtype=np.float32)[:,:,None]/255
    out=Image.fromarray((ground*(1-mix)+fill*mix).astype(np.uint8))
    return out


def record(image, original):
    tag,w,h,_,run=struct.unpack_from("<IHHII",original)
    side=image.width
    assert image.height==side and side in (64,512)
    block = 16 if (tag>>16)&15==3 else 8
    old=Texture(original,w&32767,h&32767,block,run)
    has_mips=len(old.raw)>((old.size[0]+3)//4)*((old.size[1]+3)//4)*block
    levels=[]
    while True:
        out=BytesIO()
        image.save(out,format="DDS",pixel_format="DXT5" if block==16 else "DXT1")
        levels.append(out.getvalue()[128:])
        if not has_mips or image.width==1:break
        image=image.resize((image.width//2,)*2,Image.Resampling.LANCZOS)
    payload=b"".join(levels)
    return struct.pack("<IHHII",tag,(w&32768)|side,(h&32768)|side,len(payload)+4,0)+payload
