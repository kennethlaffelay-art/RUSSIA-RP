"""Independent bounded TEXDB RLE and scalar BC1_RGB decode; no author decoder used."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, struct
import numpy as np
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'skin-real-assets'

def sha(b):return hashlib.sha256(b).hexdigest()

def decompress(record):
 key,fmt,w,hf,size=struct.unpack_from('<HHHHI',record);assert fmt==0x83f0 and len(record)==size+12
 h=hf&0x7fff;body=record[12:];assert 0<w<=1024 and 0<h<=1024 and len(body)>=4
 if body[:4]==bytes(4):raw=body[4:]
 else:
  marker=body[0];pos=4;output=bytearray()
  while pos<len(body):
   if body[pos]==marker:
    assert pos+10<=len(body);count=body[pos+1];assert count>0;block=body[pos+2:pos+10];pos+=10
   else:assert pos+8<=len(body);count=1;block=body[pos:pos+8];pos+=8
   assert len(output)+count*8<=2*1024**2;output.extend(block*count)
  assert pos==len(body);raw=bytes(output)
 levels=[];x,y=w,h
 while True:
  levels.append(((x+3)//4)*((y+3)//4)*8)
  if x==y==1:break
  x,y=max(1,x//2),max(1,y//2)
 if not hf&0x8000:levels=levels[:1]
 totals=np.cumsum(levels).tolist();assert len(raw)in totals
 return w,h,raw[:levels[0]],totals.index(len(raw))+1,len(levels),len(raw)

def endpoint(word):
 r=(word>>11)&31;g=(word>>5)&63;b=word&31
 return np.array([(r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2)],dtype=np.int32)

def decode(top,w,h):
 out=np.empty((h,w,4),np.uint8);out[:,:,3]=255;offset=0;black_mode_blocks=black_pixels=0
 for by in range(0,h,4):
  for bx in range(0,w,4):
   c0,c1,bits=struct.unpack_from('<HHI',top,offset);offset+=8;a,b=endpoint(c0),endpoint(c1)
   palette=[a,b,(2*a+b)//3,(a+2*b)//3]if c0>c1 else[a,b,(a+b)//2,np.zeros(3,dtype=np.int32)]
   black_mode_blocks+=c0<=c1
   for y in range(4):
    for x in range(4):
     code=(bits>>(2*(4*y+x)))&3
     if by+y<h and bx+x<w:
      out[by+y,bx+x,:3]=palette[code];black_pixels+=int(c0<=c1 and code==3)
 assert offset==len(top)
 return out,black_mode_blocks,black_pixels

def main():
 meta=json.loads((A/'textures-v2.json').read_bytes());pins={};rows=[]
 for name,row in meta['found'].items():
  recordpath=A/row['recordFile'];record=recordpath.read_bytes();assert sha(record)==row['recordSHA256'];pins[recordpath.relative_to(W).as_posix()]=sha(record)
  w,h,top,stored,total,rawlen=decompress(record);assert(w,h,stored,total,rawlen)==(row['width'],row['height'],row['storedMipLevels'],row['fullMipLevels'],row['decodedBytes'])
  assert sha(top)==row['encodedTopSHA256'];pixels,blackblocks,blackpixels=decode(top,w,h)
  p=A/row['dataset'];assert sha(p.read_bytes())==row['datasetSHA256'];pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
  with np.load(p,allow_pickle=False)as data:authored=data['pixels'].copy()
  difference=np.abs(pixels.astype(np.int16)-authored.astype(np.int16));maximum=int(difference.max());assert maximum==0,(name,maximum)
  assert sha(pixels.tobytes())==row['decodedRGBA_SHA256']
  rows.append({'texture':name,'dimensions':[w,h],'decodedRGBA_SHA256':sha(pixels.tobytes()),'independentRGBAByteExact':True,'comparedChannels':pixels.size,'threeColorBlackModeBlocks':blackblocks,'opaqueBlackCode3Pixels':blackpixels,'storedMipLevels':stored,'fullMipLevels':total,'completeMipChain':stored==total})
 pins[(A/'textures-v2.json').relative_to(W).as_posix()]=sha((A/'textures-v2.json').read_bytes());pins[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__).read_bytes())
 result={'schema':'rrp-authored-skin-independent-BC1-decode-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','sourceBinding':pins,'textures':rows,'totalComparedRGBAChannels':sum(x['comparedChannels']for x in rows),'cacheModified':False,'GLExecuted':False,'externalFormatReference':'https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_compression_s3tc.txt','limits':['Independent scalar RGB565bit-expansion/BC1palette and boundedRLE implementation matched every stored authoredlevel0 decoded byte. This is not a physical-driver compressed-format readback.','Format0x83F0isRGBBC1:alpha255includingthree-colorcode3black. NoRGBAone-bit-alpha semantics are imposed.','Both records have exact legal partial-mip prefixes; onlylevel0is qualified and sampled. Original records/cache/padding/tails remain unchanged.']}
 p=R/'bc1-independent-review.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':'passed','sha256':sha(p.read_bytes()),'channels':result['totalComparedRGBAChannels'],'textures':rows}))
if __name__=='__main__':main()
