"""Explicit native Q3 0/1 baked gradient, avoiding unique-pair metadata dedup aliases."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
s=importlib.util.spec_from_file_location('prelit_independent_gpu',OUT/'gpu_prelit.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 path=OUT/'candidate-manifest.json';manifest=json.loads(path.read_text('utf8'));row=next(x for x in manifest['profiles']if x['flags']=='0x202a'and x['GameQualityControlled']==3)
 src={}
 for key,d in row['stages'].items():
  p=W/d['path'];assert sha(p)==d['sha256'];src[key]=p.read_bytes()
 c={**m.cases()[0][1],'ambient':[0,0,0],'diffuse':[1,1,1],'colors':[[0,0,0]]*3,'alphaScale':1.}
 positions=np.array([[-.95,-.95,0],[.95,-.95,0],[-.95,.95,0],[.95,-.95,0],[.95,.95,0],[-.95,.95,0]])
 rgb=np.tile(((positions[:,0]+.95)/1.9)[:,None],(1,3));v=np.c_[positions,np.tile([0,0,1],(6,1)),rgb,np.ones(6),np.zeros((6,2))].astype('<f4');gpu=m.GPU();failure=None;pixels=[];images={}
 try:
  # Native Game shoulder is present in textured Q3, not the untextured alias.
  # White constant full mip chain isolates that exact nonlinear baked curve.
  import ctypes as C
  gpu('glBindTexture',0xde1,gpu.texture.value)
  for level,size in enumerate((4,2,1)):
   white=np.full((size,size,4),255,np.uint8);gpu('glTexImage2D',0xde1,level,0x1908,size,size,0,0x1908,0x1401,m.P(white.ctypes.data))
  programs=[gpu.program(src['before.vertex'],src['before.fragment']),gpu.program(src['after.vertex'],src['before.fragment']),gpu.program(src['after.vertex'],src['after.fragment'])]
  pixels=[gpu.draw(p,row,c,v)for p in programs];assert np.array_equal(pixels[0],pixels[1])and np.array_equal(pixels[0],pixels[2]),'zero-light whole-image RGBA equality'
  samples=[];endpoint=.75+.25/(1+1.6*.25)
  for x in(63,64):
   y=64;t=(2*(x+.5)/128-1+.95)/1.9;expected=255*t*endpoint;naive=255*t
   assert abs(float(pixels[0][y,x,0])-expected)<=1 and abs(float(pixels[0][y,x,0])-naive)>=7
   samples.append({'pixelXY':[x,y],'bakedInputRGB':float(t),'nativeCurveBeforeInterpolationExpectedRGB8':float(expected),'naiveCurveAfterInterpolationRGB8':float(naive),'originalRGBA':pixels[0][y,x].tolist(),'candidateRGBA':pixels[2][y,x].tolist()})
  for label,a in zip(('before','normal-anchor','after'),pixels):
   p=OUT/('baked-gradient-'+label+'.png');Image.fromarray(np.flipud(a),'RGBA').save(p);images[label]=bind(p)
  for p in programs:gpu.delete(p)
 except BaseException as e:failure=repr(e)
 finally:gpu.close()
 report={'schema':'rrp-prelit-baked-gradient-anchor-v1','status':'passed'if failure is None else'failed','createdUTC':datetime.now(timezone.utc).isoformat(),'failure':failure,'actualGLVersion':gpu.c.version,'renderer':gpu.c.renderer,'profile':row['name'],'images':images,'samples':samples if failure is None else[],'zeroLightWholeImageOriginalAnchorCandidateRGBAExact':failure is None,'idealMidpointNative':(.75+.25/1.4)/2,'idealMidpointNaive':.5,'sourceBinding':{p.relative_to(W).as_posix():sha(p)for p in(Path(__file__),OUT/'gpu_prelit.py',m.BASE,m.BASE.parent/'host_egl.py')},'artifactBinding':{'actualCppCandidates':bind(path),'nativeInventory':bind(R/'research/prelit-matte-inventory/prelit-profile-manifest.json')},'ownedGLContextsClosed':True,'actualGame':False,'actualES2DriverQualified':False,'limits':['Controlled 0/1 vertex RGB gradient with native textured-Q3 nonlinear VS curve, white full-mip RGBA fixture and zero dynamic lights; not a live world model.','The60unique-pair oracle contains equal Q1/Q3 aliases; this separate explicit Q3 draw supplies the nonlinear baked-only counterexample.']}
 target=OUT/'baked-gradient-anchor-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'report':bind(target),'status':report['status'],'failure':failure}),flush=True)
 return 0 if failure is None else 1
if __name__=='__main__':raise SystemExit(main())
