"""Inspect raw legacy record dimensions/mip lengths without accepting a decode."""
from pathlib import Path
import importlib.util,json,struct
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_texture_prepare',R/'prepare_textures.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
result=[]
for bank,name in [('loader_skin','New_texture_petro9'),('gta3','COPGRL1')]:
 folder=p.CACHE/bank;rows=p.m.metadata(folder/(bank+'.txt'));i=next(i for i,row in enumerate(rows)if row['name']==name);toc=struct.unpack('<'+'I'*(len(rows)+1),(folder/(bank+'.dxt.toc')).read_bytes());off=toc[i+1]
 with(folder/(bank+'.dxt.dat')).open('rb')as f:f.seek(off);header=f.read(12);key,fmt,w,hf,length=struct.unpack('<HHHHI',header);body=f.read(length)
 raw=p.m.unrle(body,p.m.FORMATS[fmt][1]if fmt in(0x83f0,0x83f3)else 4);h=hf&0x7fff
 result.append({'name':name,'bank':bank,'row':i,'key':key,'format':hex(fmt),'width':w,'heightField':hf,'height':h,'recordBodyBytes':length,'decodedBytes':len(raw),'topBytes':p.m.mip_size(fmt,w,h),'fullChainBytes':sum(p.m.mip_size(fmt,x,y)for x,y in p.m.dimensions(w,h)),'prefixes':[sum(p.m.mip_size(fmt,x,y)for x,y in list(p.m.dimensions(w,h))[:j])for j in range(1,len(list(p.m.dimensions(w,h)))+1)]})
(R/'texture-layout-diagnostics.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
