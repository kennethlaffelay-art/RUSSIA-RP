"""Opaque controlled curved-normal witness; actual native/C++ GLSL, not a Game screenshot."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
s=importlib.util.spec_from_file_location('matte_visual_GPU',OUT/'gpu_oracle.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 target=OUT/'opaque-visual-report.json';assert not target.exists()
 manifest=json.loads((OUT/'candidate-manifest.json').read_text('utf8'))
 row=next(r for r in manifest['profiles']if r['flags']=='0x2002'and r['GameQualityControlled']==0)
 m.SIZE=384;m.ALPHAS[:]=1.;case=m.cases()[0][1];case['alphaScale']=1.
 gpu=m.GPU();images={};values={}
 try:
  for stage in ('before','after'):
   p=gpu.program((W/row['stages'][stage+'.vertex']['path']).read_bytes(),(W/row['stages'][stage+'.fragment']['path']).read_bytes())
   pixels=gpu.draw(p,row,case);gpu.delete(p)
   path=OUT/('opaque-curved-'+stage+'.png');Image.fromarray(np.flipud(pixels),'RGBA').save(path);images[stage]=bind(path)
   center=np.array([1/3]*3)@m.POSITIONS[:,:2];x,y=np.floor((center+1)*m.SIZE/2).astype(int);values[stage]=pixels[y,x].tolist()
   if stage=='after':
    expected=m.oracle(row,case,m.weights(x,y));assert np.max(np.abs(pixels[y,x].astype(float)-expected))<=3
  assert values['before'][3]==values['after'][3]==255
  assert np.mean(values['after'][:3])>np.mean(values['before'][:3])+50
 finally:gpu.close()
 result={'schema':'rrp-matte-opaque-curved-normal-visual-witness-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),
  'actualGLVersion':gpu.c.version,'renderer':gpu.c.renderer,'profile':row['name'],'images':images,'centerRGBA':values,
  'scope':'Actual source-bound GLES before/after on one controlled opaque triangle with three smooth vertex normals. Makes the per-fragment Lambert change visible without texture/alpha compositing.',
  'sourceBinding':{Path(__file__).resolve().relative_to(W).as_posix():sha(Path(__file__)),(OUT/'gpu_oracle.py').relative_to(W).as_posix():sha(OUT/'gpu_oracle.py')},
  'artifactBinding':{'actualCPPCandidates':bind(OUT/'candidate-manifest.json')},
  'actualGame':False,'authoredModel':False,'physicalPhone':False,'FPSMeasured':False,
  'limits':['Synthetic low-poly curved-normal surface; not a screenshot of a real world object or proof of material prevalence.',
   'Flat constant normals may produce identical output; this witness isolates the intended normal-interpolation lighting benefit.']}
 target.write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps({'report':bind(target),'centerRGBA':values}),flush=True)
if __name__=='__main__':main()
