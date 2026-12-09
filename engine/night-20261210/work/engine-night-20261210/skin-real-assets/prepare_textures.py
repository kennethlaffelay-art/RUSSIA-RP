"""Read only selected authored level-zero texture records, not entire banks."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2];CACHE=W/'work/unified-launch-20261206/cache/materialized-g20-r2/texdb'
HELPER=W/'work/engine-upgrade-20261208/assets/texture_mips.py'
s=importlib.util.spec_from_file_location('rrp_authored_tex_reader',HELPER);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def sha(b):return hashlib.sha256(b).hexdigest()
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
   parsed=m.parse_record(record);w,h=parsed['width'],parsed['height'];assert w*h<=1024**2;top=parsed['raw'][:parsed['sizes'][0]];rgba=m.decode(parsed['format'],w,h,top);assert row['name']not in found,'Ambiguous bank resolution needs explicit choice'
   out=R/('texture-'+str(len(found))+'.npz');assert not out.exists();np.savez_compressed(out,pixels=rgba)
   with np.load(out,allow_pickle=False)as n:assert n['pixels'].tobytes()==rgba.tobytes()
   found[row['name']]={'bank':bank,'row':i,'metadata':row,'recordOffset':off,'recordBytes':len(record),'recordSHA256':sha(record),'encodedTopSHA256':sha(top),'format':hex(parsed['format']),'width':w,'height':h,'decodedRGBA_SHA256':sha(rgba.tobytes()),'alphaMin':int(rgba[:,:,3].min()),'alphaMax':int(rgba[:,:,3].max()),'dataset':out.name,'datasetSHA256':sha(out.read_bytes())}
 result={'schema':'rrp246-authored-skin-texture-input-v1','found':found,'notFoundInCheckedTEXDBs':[n for n in names if n not in found],'checkedBanks':checked,'sourceBinding':{HELPER.relative_to(W).as_posix():sha(HELPER.read_bytes()),Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())},'cacheChanged':False,'originalPixelsDecodedNotRegenerated':True,'limits':['TEXDB lookup is bounded to the explicitly checked banks; a missing name here is not proof of failure in the full native TXD/runtime resolver.','Level0 authored pixels only; identical GL_LINEAR sampling in every A/B path, no mipmap-quality claim.','Models with unavailable authored texture must be rendered with an explicitly labeled neutral texture, or omitted from authored-texture comparisons.']}
 p=R/'textures.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'found':{k:{'bank':v['bank'],'size':[v['width'],v['height']],'alpha':[v['alphaMin'],v['alphaMax']]}for k,v in found.items()},'notFoundInCheckedBanks':result['notFoundInCheckedTEXDBs'],'reportSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
