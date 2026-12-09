"""Focused narrow-cone witness: vertices dark, fragment interior illuminated."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,importlib.util,json,hashlib,sys
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('frozen_spot_oracle',H/'test_spot_gpu.py');v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 m=json.loads((v.R/'spot-prototype-v4-manifest.json').read_text());assert sha((v.R/'spot-prototype-v4-manifest.json').read_bytes())==v.MANIFEST
 row=next(x for x in m['profiles']if x['flags']=='0x2a'and x['quality']==3)
 c={'name':'all-vertices-outside-narrow-cone','tag':v.ttag(1,1),'spotMask':1,'points':[[0,0,.8],[.5,-.2,.75],[-.1,.5,1.2]],'radii':[2.,1.8,2.],'inner':[.985,.94,.92],'outer':[.90,.65,.60]}
 r=v.old.helper.Renderer();U=C.c_uint;I=C.c_int
 for n,t,a in [('glFrontFace',None,[U]),('glDrawArrays',None,[U,I,I])]:r.g[n]=r.c.fn(n,t,a)
 r.vbo=r.buffer(0x8892,np.zeros((3,9),'<f4'));r.textureID=r.texture(v.old.TEX.reshape(1,1,4));images=[];results={}
 try:
  for kind in ('native','parentV3','candidate'):
   b=[]
   for stage in ('vertex','fragment'):
    d=row[kind][stage];p=v.W/d['path'];assert v.bind(p)==d;b.append(p.read_bytes())
   p=v.old.program(r,*b);results[kind]=v.draw(r,p,c)
  x,y,native,spot,light,cone=v.oracle(c,row['curve']=='native-shoulder',False,False)
  error=max(float(np.abs(results['native'][y,x,:3].astype(float)-native[:,:3]).max()),float(np.abs(results['candidate'][y,x,:3].astype(float)-spot[:,:3]).max()));assert error<=3.
  point=np.asarray(c['points'][0]);axis=np.asarray([0,0,-1.]);delta=v.old.POS-point;cosine=(delta/np.linalg.norm(delta,axis=1)[:,None])@axis
  assert np.all(cosine<.9)
  ys,xs=np.mgrid[0:64,0:64];ndc=np.stack([2*(xs.ravel()+.5)/64-1,2*(ys.ravel()+.5)/64-1,np.ones(xs.size)])
  weights=np.linalg.solve(np.vstack([v.old.POS[:,:2].T,np.ones(3)]),ndc).T;inside=np.all(weights>.07,axis=1);positions=weights@v.old.POS
  ray=positions-point;pixel_cosine=(ray/np.linalg.norm(ray,axis=1)[:,None])@axis
  outside=inside&(pixel_cosine<.9-1.e-4);bright=inside&(pixel_cosine>.985+1.e-4)
  a=results['native'].reshape(-1,4);b=results['candidate'].reshape(-1,4)
  assert np.array_equal(a[outside],b[outside])and np.count_nonzero(outside)>250
  delta_rgb=np.max(np.abs(b[:,:3].astype(int)-a[:,:3].astype(int)),axis=1)
  assert np.count_nonzero(bright)>10 and np.max(delta_rgb[bright])>=8
  assert np.array_equal(results['native'][:,:,3],results['candidate'][:,:,3])
  for key,name in [('native','native'),('parentV3','point-v3'),('candidate','spot-v4')]:
   raw=H/('narrow-'+name+'.rgba');png=H/('narrow-'+name+'.png');assert not raw.exists()and not png.exists();raw.write_bytes(results[key].tobytes());Image.fromarray(np.flipud(results[key]),'RGBA').resize((256,256),Image.Resampling.NEAREST).save(png);images.extend([v.bind(raw),v.bind(png)])
  d={'schema':'rrp-OFF-spot-v4-narrow-spatial-witness-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),'case':c,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'nativeResolution':[64,64],'displayPNGResolution':[256,256],'displayConversion':'flipud plus exact4x nearest pixel repetition, no rerender','vertexConeCosines':cosine.tolist(),'allThreeVerticesOutsideCone':True,'interiorConeFullSamples':int(np.count_nonzero(bright)),'interiorOutsideConeRGBAExactSamples':int(np.count_nonzero(outside)),'interiorMaximumRGBDeltaByte':int(np.max(delta_rgb[bright])),'oracleRGBErrorByte':error,'alphaByteExact':True,'sourceBinding':{Path(__file__).relative_to(v.W).as_posix():sha(Path(__file__).read_bytes()),(H/'test_spot_gpu.py').relative_to(v.W).as_posix():sha((H/'test_spot_gpu.py').read_bytes())},'artifactBinding':{'mainGPUReport':v.bind(H/'gpu-oracle-v4.json'),'manifest':v.bind(v.R/'spot-prototype-v4-manifest.json'),'images':images},'actualGame':False,'nativeTransport':False,'limits':['A controlled owned triangle, not real Game geometry or a screenshot.','New spotlight uniforms remain laboratory-only; no native producer or live headlight integration.']}
 finally:r.close()
 target=H/'spatial-witness-v4.json';assert not target.exists();target.write_text(json.dumps(d,indent=2)+'\n','utf8');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'outsideExact':d['interiorOutsideConeRGBAExactSamples'],'interiorFull':d['interiorConeFullSamples'],'RGBDelta':d['interiorMaximumRGBDeltaByte']}))
if __name__=='__main__':main()
