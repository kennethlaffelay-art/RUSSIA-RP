"""One separate low-light control for the saturated real-PRELIT roof witness."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
s=importlib.util.spec_from_file_location('frozen_world_preview',OUT/'render_world.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
class LowLightGPU(m.GPU):
 def set(self,p,name,value):
  if name=='DirLightDiffuseColor':value=np.asarray(value)*.25
  super().set(p,name,value)
def main():
 inputs=json.loads((OUT/'models.json').read_text('utf8'));model=next(x for x in inputs['models'] if x['PRELIT']);manifest_path=R/'validation/prelit-independent/candidate-manifest.json';j=json.loads(manifest_path.read_text('utf8'));row=next(x for x in j['profiles'] if x['flags']=='0x202a' and x['GameQualityControlled']==3);src={}
 for key,d in row['stages'].items():p=W/d['path'];assert sha(p)==d['sha256'];src[key]=p.read_bytes()
 with np.load(W/model['dataset']['path'],allow_pickle=False) as read:arrays={key:read[key].copy() for key in read.files}
 gpu=LowLightGPU();failure=None;views=[];images={}
 try:
  programs=[gpu.program(src[k+'.vertex'],src[k+'.fragment']) for k in ('before','after')]
  for view,camera in inputs['scene']['views'].items():
   before,after=[gpu.draw(p,model,arrays,camera,True) for p in programs];mask=before[:,:,3]>0;assert np.array_equal(before[:,:,3],after[:,:,3]);delta=after[:,:,:3].astype(int)-before[:,:,:3].astype(int)
   zero=[gpu.draw(p,model,arrays,camera,False) for p in programs];assert np.array_equal(zero[0],zero[1]),'real baked-only preservation'
   for label,pixels in (('before',before),('after',after)):
    p=OUT/f'postbox1-lowlight-{view}-{label}.png';assert not p.exists();Image.fromarray(np.flipud(pixels[:,:,:3]),'RGB').save(p);images[p.name]=bind(p)
   views.append({'name':view,'meanAbsoluteObjectRGBDifference':float(np.abs(delta[mask]).mean()),'maximumAbsoluteRGBDifference':int(np.abs(delta[mask]).max()),'changedObjectFraction':float(np.any(delta!=0,axis=2)[mask].mean()),'beforeRGB255Fraction':float(np.mean(before[:,:,:3][mask]==255)),'afterRGB255Fraction':float(np.mean(after[:,:,:3][mask]==255)),'alphaCoverageExact':True,'zeroLightBakedWholeRGBAExact':True})
  for p in programs:gpu.delete(p)
 except BaseException as e:failure=repr(e)
 finally:gpu.close()
 report={'schema':'rrp-real-prelit-lowlight-control-v1','status':'passed' if failure is None else 'failed','createdUTC':datetime.now(timezone.utc).isoformat(),'failure':failure,'scope':'Same real postbox mesh, original/final244source and camera, reduced commonprimaryRGB0.2/0.18/0.15; separate control does not replace unchanged initial witness.','views':views,'images':images,'actualGLVersion':gpu.c.version,'renderer':gpu.c.renderer,'sourceBinding':{p.relative_to(W).as_posix():sha(p) for p in (Path(__file__),OUT/'render_world.py',m.HELPER,m.HELPER.parent/'host_egl.py')},'artifactBinding':{'CPUModels':bind(OUT/'models.json'),'originalComparison':bind(OUT/'comparison-report.json'),'actualCppInputs':bind(manifest_path)},'actualGame':False,'ownedGLContextsClosed':True,'limits':['Neutral white fixture textures/material binding and controlled light only, not a Game frame or actual phone.','If this mesh remains unchanged, that outcome is reported honestly; no requirement forces a visible delta on this particular asset.']}
 p=OUT/'postbox-lowlight-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'report':bind(p),'status':report['status'],'views':views}),flush=True)
 return 0 if failure is None else 1
if __name__=='__main__':raise SystemExit(main())
