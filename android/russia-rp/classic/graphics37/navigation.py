"""Grade the original georeferenced atlas as one image before cutting native radar tiles."""
import re
import struct
import numpy as np
from scipy import ndimage
from PIL import Image, ImageFilter
from materials import unpack

SIDE=512

def atlas(text,toc,bank):
    canvas=Image.new('RGB',(3072,3072))
    count=0
    for i,line in enumerate([l for l in text.splitlines() if l.startswith(b'"')],1):
        match=re.match(rb'^"radar(\d+)"',line,re.I)
        if not match:continue
        n=int(match[1]);a,b=struct.unpack_from('<II',toc,i*4)
        im,_=unpack(bank[a:b])
        if im.size!=(256,256):raise ValueError('Unexpected stock tile dimensions')
        canvas.paste(im.convert('RGB'),(256*(n%12),256*(n//12)));count+=1
    if count!=144:raise ValueError('Incomplete radar')
    pix=np.array(canvas)
    # Remove the small set of POIs painted into stock map art, preserving server blips.
    r,g,b=pix.transpose(2,0,1).astype(np.int16)
    mask=(r>133)&(r>g+68)&(r>b+59)
    labels,num=ndimage.label(ndimage.maximum_filter(mask,size=5))
    for j,sl in enumerate(ndimage.find_objects(labels),1):
        if not sl:continue
        y,x=sl;h=y.stop-y.start;w=x.stop-x.start
        if not (9<=w<=120 and 8<=h<=125):continue
        y0,y1=max(0,y.start-14),min(3072,y.stop+18)
        x0,x1=max(0,x.start-14),min(3072,x.stop+16)
        local=labels[y0:y1,x0:x1]==j
        local=ndimage.binary_fill_holes(ndimage.binary_dilation(local,iterations=4))
        nearest=ndimage.distance_transform_edt(local,return_distances=False,return_indices=True)
        view=pix[y0:y1,x0:x1];view[local]=view[tuple(nearest)][local]
    r,g,b=pix.transpose(2,0,1).astype(np.float32)
    lum=.24*r+.55*g+.21*b
    water=np.clip((b-r-4)/20,0,1)*np.clip((b-g+2)/14,0,1)
    chroma=pix.max(2).astype(np.float32)-pix.min(2)
    neutral=np.clip(1-chroma/45,0,1)
    light=20+.27*lum+neutral*np.maximum(lum-38,0)*.68
    out=np.stack((light-2*water,light+3+14*water,light+8+25*water),2)
    # Filtering crosses every former tile boundary, before the game applies its own zoom.
    im=Image.fromarray(np.clip(out,0,255).astype('uint8')).resize((SIDE*12,)*2,Image.Resampling.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(radius=1.25,percent=88,threshold=3))
