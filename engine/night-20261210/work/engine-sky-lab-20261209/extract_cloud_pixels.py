"""Preserve four authored BC3 records and decode their original top pixels."""
from pathlib import Path
import hashlib,io,json,struct
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parent;W=R.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def rgb565(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def independent_bc3(raw,w,h):
 out=np.empty((h,w,4),np.uint8);assert len(raw)==w*h and w%4==h%4==0
 for by in range(h//4):
  for bx in range(w//4):
   b=raw[(by*(w//4)+bx)*16:][:16];a0,a1=b[0],b[1]
   aa=[a0,a1]+([( (7-i)*a0+i*a1)//7 for i in range(1,7)]if a0>a1 else[((5-i)*a0+i*a1)//5 for i in range(1,5)]+[0,255])
   c0,c1,ci=struct.unpack_from('<HHI',b,8);p0,p1=rgb565(c0),rgb565(c1);palette=[p0,p1,tuple((2*x+y)//3 for x,y in zip(p0,p1)),tuple((x+2*y)//3 for x,y in zip(p0,p1))];ai=int.from_bytes(b[2:8],'little')
   for j in range(16):out[by*4+j//4,bx*4+j%4]=(*palette[(ci>>(j*2))&3],aa[(ai>>(j*3))&7])
 return out
def main():
 p=R/'cloud-records.json';m=json.loads(p.read_bytes());dat=W/m['bank']['path'];assert dat.stat().st_size==m['bank']['bytes'];out=R/'authored';out.mkdir(exist_ok=True);rows=[]
 with dat.open('rb')as f:
  for row in m['rows']:
   f.seek(row['offset']);record=f.read(row['bytes']);assert sha(record)==row['sha256'];key,fmt,w,h,size=struct.unpack_from('<HHHHI',record);assert fmt==0x83f3 and w==row['width']and h==row['height']and record[12:16]==b'\0'*4
   raw=record[16:];assert len(raw)==w*h
   header=struct.pack('<7I',124,0x81007,h,w,len(raw),0,1)+b'\0'*44+struct.pack('<II4s5I',32,4,b'DXT5',0,0,0,0,0)+struct.pack('<5I',0x1000,0,0,0,0)
   with Image.open(io.BytesIO(b'DDS '+header+raw))as image:image.load();rgba=np.array(image.convert('RGBA'),np.uint8)
   independent=independent_bc3(raw,w,h);delta=np.abs(independent.astype(np.int16)-rgba.astype(np.int16));assert np.array_equal(independent[:,:,3],rgba[:,:,3])and delta.max()<=2
   outputs={}
   for ext,b in(('record',record),('rgba',rgba.tobytes())):
    dest=out/(row['name']+'.'+ext);assert not dest.exists();dest.write_bytes(b);outputs[ext]={'path':dest.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
   png=out/(row['name']+'.png');assert not png.exists();Image.fromarray(rgba).save(png);outputs['png']={'path':png.relative_to(W).as_posix(),'bytes':png.stat().st_size,'sha256':sha(png.read_bytes())}
   rows.append({'name':row['name'],'width':w,'height':h,'nativeAlphaMode':2,'RGBAMin':rgba.min((0,1)).tolist(),'RGBAMax':rgba.max((0,1)).tolist(),'nonzeroAlphaPixels':int((rgba[:,:,3]>0).sum()),'translucentPixels':int(((rgba[:,:,3]>0)&(rgba[:,:,3]<255)).sum()),'independentAlphaExact':True,'independentDecoderWorstRGBByte':int(delta[:,:,:3].max()),'outputs':outputs})
 report={'schema':'rrp-authored-cloud-pixels-v1','inventorySHA256':sha(p.read_bytes()),'extractorSHA256':sha(Path(__file__).read_bytes()),'records':rows,'originalTopCompressedBytesUnchanged':True,'originalCacheChanged':False,'originalPixelsEdited':False,'runtimeEnabled':False,'actualGame':False,'limits':['Pillow DDS top-level BC3 decoder is used for preview RGBA; separate integer BC3 decoder verifies alpha exactly and RGB within2bytes.','No authored texture or mip is rewritten. No whole119MB DAT is read or copied.','Native alphaMode2 is recorded as metadata; the live cloud blend mode is not inferred.']}
 dest=R/'authored-cloud-pixels.json';assert not dest.exists();dest.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(dest.read_bytes()),'records':[{k:v for k,v in row.items()if k!='outputs'}for row in rows]}))
if __name__=='__main__':main()
