"""Bounded authored level0 decode, explicitly allowing legacy partial mip prefixes."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_texture_prepare_parent',R/'prepare_textures.py');parent=importlib.util.module_from_spec(s);s.loader.exec_module(parent)
m=parent.m;W=parent.W;CACHE=parent.CACHE
def sha(b):return hashlib.sha256(b).hexdigest()
def read_level0(record):
 assert 16<=len(record)<=2*1024**2
 key,fmt,w,hf,length=struct.unpack_from('<HHHHI',record);assert length==len(record)-12 and fmt in m.FORMATS;h=hf&0x7fff
 assert 0<w<=1024 and 0<h<=1024
 raw=m.unrle(record[12:],m.FORMATS[fmt][1]if fmt in(0x83f0,0x83f3)else 4)
 sizes=[m.mip_size(fmt,x,y)for x,y in m.dimensions(w,h)]if hf&0x8000 else[m.mip_size(fmt,w,h)]
 prefixes=np.cumsum(sizes).tolist();assert len(raw)in prefixes,'Unexplained partial-mip DAT tail'
 levels=prefixes.index(len(raw))+1;top=raw[:sizes[0]];assert len(top)==sizes[0]
 return {'format':fmt,'width':w,'height':h,'top':top,'decodedBytes':len(raw),'declaredMipFlag':bool(hf&0x8000),'storedMipLevels':levels,'fullMipLevels':len(sizes),'completeMipChain':levels==len(sizes)}
def main():
 models=json.loads((R/'models.json').read_bytes());names=sorted({mat['texture']for model in models['models']for mat in model['materials']if mat['texture']});found={};checked=[]
 for bank in('loader_skin','gta3','samp','player','playerhi','gta_int'):
  folder=CACHE/bank;meta=folder/(bank+'.txt');tocp=folder/(bank+'.dxt.toc');dat=folder/(bank+'.dxt.dat')
  if not meta.is_file()or not tocp.is_file()or not dat.is_file():continue
  rows=m.metadata(meta);tr=tocp.read_bytes();assert len(tr)==(len(rows)+1)*4;toc=struct.unpack('<'+'I'*(len(rows)+1),tr);assert toc[0]==dat.stat().st_size
  checked.append({'bank':bank,'metadataSHA256':sha(meta.read_bytes()),'tocSHA256':sha(tr),'datBytes':dat.stat().st_size,'entireDATReadOrCopied':False})
  for i,row in enumerate(rows):
   if row['name']not in names or toc[i+1]==0xffffffff:continue
   off=toc[i+1]
   with dat.open('rb')as f:
    f.seek(off);header=f.read(12);size=struct.unpack_from('<I',header,8)[0];assert size<2*1024**2 and off+12+size<=dat.stat().st_size;record=header+f.read(size)
   parsed=read_level0(record);rgba=m.decode(parsed['format'],parsed['width'],parsed['height'],parsed['top']);assert row['name']not in found,'Ambiguous bank resolution needs explicit choice'
   out=R/('texture-v2-'+str(len(found))+'.npz');rawout=R/('texture-v2-'+str(len(found))+'.record.bin');assert not out.exists()and not rawout.exists();rawout.write_bytes(record);np.savez_compressed(out,pixels=rgba)
   with np.load(out,allow_pickle=False)as n:assert n['pixels'].tobytes()==rgba.tobytes()
   found[row['name']]={'bank':bank,'row':i,'metadata':row,'recordOffset':off,'recordBytes':len(record),'recordFile':rawout.name,'recordSHA256':sha(record),'encodedTopSHA256':sha(parsed['top']),**{k:v for k,v in parsed.items()if k not in('top','format')},'format':hex(parsed['format']),'decodedRGBA_SHA256':sha(rgba.tobytes()),'alphaMin':int(rgba[:,:,3].min()),'alphaMax':int(rgba[:,:,3].max()),'dataset':out.name,'datasetSHA256':sha(out.read_bytes())}
 result={'schema':'rrp246-authored-skin-texture-level0-input-v2','found':found,'notFoundInCheckedTEXDBs':[n for n in names if n not in found],'checkedBanks':checked,'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in(parent.HELPER,R/'prepare_textures.py',Path(__file__),R/'texture-layout-diagnostics.json')},'cacheChanged':False,'originalPixelsDecodedNotRegenerated':True,'strictFullMipParserRejectedLegacyPartialChains':True,'limits':['Only level0 is sampled with identical GL_LINEAR in every A/B path. The legacy partial mip chains are preserved and NOT qualified as complete.','A missing name in checked banks is not proof of failure in the full native TXD/runtime resolver. Such a model uses explicitly labeled neutral texture.','No authored GPU record or decoded pixel is changed; tails must match exact legal mip-prefix byte lengths.']}
 p=R/'textures-v2.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'found':{k:{'bank':v['bank'],'size':[v['width'],v['height']],'alpha':[v['alphaMin'],v['alphaMax']],'storedMips':v['storedMipLevels'],'completeChain':v['completeMipChain']}for k,v in found.items()},'notFoundInCheckedBanks':result['notFoundInCheckedTEXDBs'],'reportSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
