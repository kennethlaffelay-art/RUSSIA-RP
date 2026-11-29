"""Repaint the original named blip slots so both radar renderers retain server coordinates."""
import io
from pathlib import Path
import struct
from PIL import Image
from resources import Texture

SHEET=Path(__file__).with_name('radar.png')

def symbols(data, thumbs, names, toc):
    columns=[line for line in names.decode('latin1').splitlines() if line.startswith('"')]
    entries=[(i,s.split('"')[1].lower()) for i,s in enumerate(columns,1) if 'affiliate=' not in s]
    keys=sorted(n[6:] for _,n in entries if n.startswith('radar_'))
    if len(keys)!=62:raise ValueError('Unexpected radar sprite catalog')
    art=Image.open(SHEET).convert('RGBA')
    bank,small=[],[]
    cursor=0
    for i,n in entries:
        tag,w,h,size,marker=struct.unpack_from('<IHHII',thumbs,cursor)
        if n.startswith('radar_'):
            j=keys.index(n[6:])
            x,y=j%8*64,j//8*64
            icon=art.crop((x,y,x+64,y+64))
            first,last=struct.unpack_from('<II',toc,4*i)
            source=bytes(data[first:last])
            _,width,height,_,run=struct.unpack_from('<IHHII',source)
            width &= 32767
            height &= 32767
            block=16 if (int.from_bytes(source[:4],'little')>>16)&15==3 else 8
            if (width,height)!=(64,64):raise ValueError((n,width,height))
            record=Texture(source,width,height,block,run)
            for side in (64,60,56,52,48,44,40,36,32):
                scaled=Image.new('RGBA',(64,64))
                scaled.paste(icon.resize((side,side),Image.Resampling.NEAREST),((64-side)//2,)*2)
                try:
                    packed=record.encode(scaled)
                except ValueError:
                    continue
                break
            else:raise ValueError('Image will not fit '+n)
            shown=Texture(packed,width,height,block,run).image()
            assert (tag&65535,w,h,size,marker)==(int.from_bytes(source[:2],'little'),1,1,8,0)
            bank.append((first,packed))
            small.append((cursor+16,shown.resize((1,1),Image.Resampling.BOX).tobytes()))
        cursor+=size+12
    assert cursor==len(thumbs)
    return [('texdb/txd/txd.dxt.dat',data,bank),('texdb/txd/txd.dxt.tmb',thumbs,small)]
