"""Independent host GLES spotlight oracle; OFF laboratory uniforms only."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,sys
sys.dont_write_bytecode=True
import numpy as np
H=Path(__file__).resolve().parent;R=H.parent;W=R.parents[1]
OLD=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/test_point_gpu.py'
spec=importlib.util.spec_from_file_location('frozen_point_v3_gl_plumbing',OLD);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
MANIFEST='d8ec37f02a949d9e4679834c720b6c91b6d17fdc445094e986f4341b1200afc8'
AXES=np.asarray([[0,0,-1.],[.2,.1,-1.],[-.2,.1,-1.]])
INNER=np.asarray([.96,.94,.92]);OUTER=np.asarray([.70,.65,.60])
RGB_TOL=3.;ALPHA_TOL=1.1
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'sha256':sha(b),'bytes':len(b)}
def ttag(dynamic=7,valid=7):return -(1+dynamic+8*valid)/128.
def f32(v):
 with np.errstate(over='ignore',invalid='ignore'):a=np.asarray(v,dtype=np.float32)
 return a.astype(np.float64)
def values(c):
 axes=f32(c.get('axes',AXES));inner=f32(c.get('inner',INNER));outer=f32(c.get('outer',OUTER));mask=float(f32(c.get('spotMask',7)))
 return axes,inner,outer,mask
def valid_host(axes,inner,outer,mask):
 return bool(np.all(np.isfinite(axes))and np.all(np.isfinite(inner))and np.all(np.isfinite(outer))and math.isfinite(mask)and 0<=mask<=7 and mask==math.floor(mask))
def cases():
 out=[]
 for valid in range(8):
  for dynamic in range(8):
   if not dynamic&~valid:out.append(dict(name=f'roles-{valid}-{dynamic}',tag=ttag(dynamic,valid),spotMask=5,nativeExact=dynamic==0))
 for mask in range(8):out.append(dict(name=f'mixed-spot-point-mask-{mask}',tag=ttag(),spotMask=mask,pointExact=mask==0))
 point=[[0,0,.8],[.5,-.2,.75],[-.1,.5,1.2]]
 out += [dict(name='cone-spatial-transition',tag=ttag(1,1),points=point,spotMask=1,radii=[2.,1.8,2.]),
  dict(name='cone-axis-away',tag=ttag(1,1),axes=[[0,0,1.],AXES[1],AXES[2]],spotMask=1,nativeExact=True),
  dict(name='tag-zero-native-exact',tag=0.,spotMask=7,nativeExact=True),
  dict(name='tag-default-native-exact',tag=1.,spotMask=7,nativeExact=True),
  dict(name='zero-vertex-alpha',tag=ttag(),spotMask=7,vertexAlpha=0.,nativeExact=True),
  dict(name='zero-texture-alpha',tag=ttag(),spotMask=7,textureAlpha=0,nativeExact=True),
  dict(name='straight-alpha',tag=ttag(),spotMask=7,blend='straight'),
  dict(name='premultiplied-one-alpha',tag=ttag(),spotMask=7,blend='one'),
  dict(name='zero-coverage-premultiplied',tag=ttag(),spotMask=7,textureAlpha=0,blend='one',nativeExact=True),
  dict(name='AlphaModulate-zero',tag=ttag(),spotMask=7,alphaModulate=0.),
  dict(name='AlphaModulate-fraction',tag=ttag(),spotMask=7,alphaModulate=.25),
  dict(name='all-negative-colors',tag=ttag(),spotMask=7,rgb=(-np.ones((3,3))).tolist(),nativeExact=True),
  dict(name='positive-shear',tag=ttag(),spotMask=7,matrix=[[.8,.2,.1,0],[.1,.9,.15,0],[.25,.1,.8,0],[0,0,0,1]]),
  dict(name='positive-nonuniform',tag=ttag(),spotMask=7,matrix=np.diag([.8,1.1,.9,1.]).tolist()),
  dict(name='mirror-disabled',tag=ttag(),spotMask=7,matrix=np.diag([-1.,1.,1.,1.]).tolist(),nativeExact=True),
  dict(name='singular-disabled',tag=ttag(),spotMask=7,matrix=np.diag([1.,1.,0.,1.]).tolist(),nativeExact=True),
  dict(name='mask0-ignores-invalid-axis-cone',tag=ttag(),spotMask=0,axes=np.zeros((3,3)).tolist(),inner=[-.9]*3,outer=[.9]*3,pointExact=True),
  dict(name='invalid-slot0-only-others-remain',tag=ttag(),spotMask=5,axes=[[0,0,0],AXES[1],AXES[2]]),
  dict(name='sun-masked-dark',tag=ttag(6,7),spotMask=7,sunRGB=[0,0,0]),
  dict(name='sun-masked-bright-moving',tag=ttag(6,7),spotMask=7,sunRGB=[1.5,1.5,1.5],sunPoint=[100,100,100],sunRadius=4096)]
 for scale in (1.e-6,1.,1.e6):out.append(dict(name='axis-normalization-'+str(scale),tag=ttag(),spotMask=7,axes=(AXES*scale).tolist(),axisInvariant=True))
 invalid=[('zero-axis',[0,0,0],.96,.70),('tiny-axis',[0,0,-1.e-13],.96,.70),('axis-at-minimum',[0,0,-1.e-12],.96,.70),('huge-axis',[0,0,-1.e13],.96,.70),('inverted-cone',[0,0,-1],.7,.9),('zero-width-cone',[0,0,-1],.8,.8),('subminimum-width',[0,0,-1],.80005,.8),('outer-below-minus1',[0,0,-1],.8,-1.1),('inner-above1',[0,0,-1],1.1,.7)]
 for name,axis,inner,outer in invalid:
  out.append(dict(name='invalid-'+name,tag=ttag(1,1),spotMask=1,axes=[axis,AXES[1],AXES[2]],inner=[inner,INNER[1],INNER[2]],outer=[outer,OUTER[1],OUTER[2]],nativeExact=True))
 for mask in (-1.,8.,.25,7.25):out.append(dict(name='invalid-mask-'+str(mask),tag=ttag(),spotMask=mask,hostContractBypass=True,nativeExact=True))
 out.append(dict(name='fractional-mask-tolerance-probe',tag=ttag(),spotMask=.0005,hostContractBypass=True,pointExact=True))
 return out
def draw(r,p,c):
 axes,inner,outer,mask=values(c)
 assert np.all(np.isfinite(axes))and np.all(np.isfinite(inner))and np.all(np.isfinite(outer))and math.isfinite(mask)
 if not c.get('hostContractBypass'):assert valid_host(axes,inner,outer,mask)
 r.call('glUseProgram',p)
 for i in range(3):r.vec(p,'rrpH_Spot'+str(i+1),list(axes[i])+[outer[i]])
 r.vec(p,'rrpH_Cone',list(inner)+[mask])
 return old.draw(r,p,c)
def curve(x,shoulder):
 if not shoulder:return np.minimum(np.maximum(x,0.),1.)
 lo=np.minimum(x,.75);hi=np.maximum(x-.75,0.)
 return np.clip(lo+hi/(1.+1.6*hi),0.,1.)
def oracle(c,shoulder,fog,alphaModulated):
 # Independent geometry/interpolation and cone/radial equations. No call to
 # the producer CPU reference or old point oracle is used.
 mat,tr,col,tex,rgb,points,radii,diff=old.inputs(c)
 world=(mat@np.c_[old.POS,np.ones(3)].T).T[:,:3]
 grid=np.arange(1,64,3);xx,yy=np.meshgrid(grid,grid)
 ndc=np.stack([2*(xx.ravel()+.5)/64-1,2*(yy.ravel()+.5)/64-1,np.ones(xx.size)])
 weights=np.linalg.solve(np.vstack([(world-tr)[:,:2].T,np.ones(3)]),ndc).T
 inside=np.all(weights>.07,axis=1);weights=weights[inside];x=xx.ravel()[inside];y=yy.ravel()[inside];assert len(x)>35
 baked=old.AMB*old.MATAMB[:3]+col[:,:3];original=weights@curve(baked,shoulder);interpolated=weights@baked
 alpha=weights@np.clip(old.MATAMB[3]*col[:,3],0.,1.);mod=c.get('alphaModulate',.7)if alphaModulated else 1.
 axes,inner,outer,smask=values(c);code=-128*c['tag'];integer=math.floor(code+.5);packed=integer-1
 valid_code=1<=integer<=64 and abs(code-integer)<.001;dynamic=(packed&7)if valid_code else 0;valid=(packed>>3)if valid_code else 0
 code_ok=valid_code and not(dynamic&~valid)
 rounded=math.floor(smask+.5);mask_ok=0<=rounded<=7 and abs(smask-rounded)<.001
 light=np.zeros((len(weights),3));spot_weights=np.zeros((3,len(weights)))
 if code_ok and dynamic and np.linalg.det(mat[:3,:3])>1.e-12 and mask_ok:
  n=np.cross(world[1]-world[0],world[2]-world[0]);n/=np.linalg.norm(n);pos=weights@world
  for i in range(3):
   if not(dynamic&(1<<i))or not(1.e-4<radii[i]<=4096):continue
   to=points[i]-pos;sq=np.sum(to*to,axis=1);distance=np.sqrt(np.maximum(sq,1.e-30));unit=to/distance[:,None]
   lambert=np.maximum(unit@n,0.);radial=np.maximum(1.-sq/radii[i]**2,0.)**2
   radial[(sq<=1.e-8)|(sq>=radii[i]**2)]=0.
   cone=np.ones(len(weights))
   if rounded&(1<<i):
    size=np.max(np.abs(axes[i]));width=inner[i]-outer[i]
    if not(1.e-12<size<=1.e12 and -1<=outer[i]and inner[i]<=1 and width>=1.e-4):cone[:]=0
    else:
     axis=axes[i]/np.linalg.norm(axes[i]);cosine=(-unit)@axis
     t=np.clip((cosine-outer[i])/width,0.,1.);cone=t**2*(3.-2.*t)
   spot_weights[i]=cone;light+=(lambert*radial*cone)[:,None]*np.maximum(rgb[i],0.)
  light*=np.maximum(diff[:3],0.)
 coverage=np.clip(tex[3]/255*alpha*mod,0.,1.)
 shifted=np.clip(original+(curve(interpolated+light,shoulder)-curve(interpolated,shoulder))*coverage[:,None],0.,1.)
 a=np.c_[tex[:3]/255*original,tex[3]/255*alpha];b=np.c_[tex[:3]/255*shifted,tex[3]/255*alpha]
 if fog:
  vertexFog=np.clip(np.linalg.norm(world-(tr+[0,0,3]),axis=1)*.2,0.,1.)*np.clip((160-world[:,2])/155,0.,1.)**1.6
  factor=(weights@vertexFog)*.92
  for img in (a,b):img[:,:3]=img[:,:3]*(1-factor[:,None])+np.asarray([.12,.16,.2])*factor[:,None]
 for img in (a,b):
  img[:,3]*=mod
  if c.get('blend'):
   src=img[:,3]if c['blend']=='straight'else np.ones(len(img));img[:,:3]=img[:,:3]*src[:,None]+old.CLEAR[:3]*(1-img[:,3,None]);img[:,3]+=old.CLEAR[3]*(1-img[:,3])
 return x,y,np.clip(a,0.,1.)*255,np.clip(b,0.,1.)*255,light,spot_weights
def metadata_resources(fragment):
 types={'float':1,'vec2':1,'vec3':1,'vec4':1,'sampler2D':1,'mat3':3,'mat4':4}
 import re
 declarations=re.findall(r'\buniform\s+(?:(?:lowp|mediump|highp)\s+)?(float|vec[234]|mat[34]|sampler2D)\s+(\w+)\s*;',fragment)
 return {'declaredFragmentUniformVectorsConservative':sum(types[t]for t,n in declarations),'declaredUniformNames':[n for t,n in declarations]}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=['granted'],required=True);ap.parse_args()
 manifest=R/'spot-prototype-v4-manifest.json';assert sha(manifest.read_bytes())==MANIFEST;m=json.loads(manifest.read_text());assert len(m['profiles'])==12 and m['runtimeEnabled']is False
 pins={manifest.relative_to(W).as_posix():MANIFEST,OLD.relative_to(W).as_posix():sha(OLD.read_bytes()),Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())}
 for desc in (m['parent'],m['generator']):assert bind(W/desc['path'])==desc;pins[desc['path']]=desc['sha256']
 # Nonfinite and noninteger host-contract controls are rejected before GLES
 # upload. Deliberate shader-gate probes below are separately labelled bypasses.
 hostRejects=[]
 for name,a,inner,outer,mask in [('NaN-axis',np.full((3,3),np.nan),INNER,OUTER,7),('Inf-inner',AXES,[np.inf]*3,OUTER,7),('float32-overflow-axis',np.full((3,3),1.e100),INNER,OUTER,7),('fractional-mask',AXES,INNER,OUTER,.0005),('negative-mask',AXES,INNER,OUTER,-1)]:
  assert not valid_host(f32(a),f32(inner),f32(outer),float(f32(mask)));hostRejects.append(name)
 r=old.helper.Renderer();U=C.c_uint;I=C.c_int
 added={'glFrontFace':(None,[U]),'glDrawArrays':(None,[U,I,I]),'glGetActiveUniform':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetActiveAttrib':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetShaderPrecisionFormat':(None,[U,U,C.POINTER(I),C.POINTER(I)])}
 r.g.update({n:r.c.fn(n,t,args)for n,(t,args)in added.items()});prange=(I*2)();precision=I();r.call('glGetShaderPrecisionFormat',0x8b30,0x8df2,prange,C.byref(precision));assert precision.value>=23
 r.vbo=r.buffer(0x8892,np.zeros((3,9),'<f4'));r.textureID=r.texture(old.TEX.reshape(1,1,4));rows=[];fail=[];total=0;worst=0.;native_exact=0;point_exact=0;sun_checks=0;witnesses=[];images=[]
 try:
  for row in m['profiles']:
   programs={};stage_text={}
   for kind in ('native','parentV3','candidate'):
    sources=[]
    for stage in ('vertex','fragment'):
     desc=row[kind][stage];p=W/desc['path'];assert bind(p)==desc;pins[desc['path']]=desc['sha256'];sources.append(p.read_bytes())
    programs[kind]=old.program(r,*sources);stage_text[kind]=sources
   before=old.metadata(r,programs['parentV3'],True);after=old.metadata(r,programs['candidate'],True)
   extra={n:[0x8b52,1]for n in ('rrpH_Spot1','rrpH_Spot2','rrpH_Spot3','rrpH_Cone')}
   assert {n:after[n]for n in before}==before and {n:v for n,v in after.items()if n not in before}==extra
   assert old.metadata(r,programs['native'],False)==old.metadata(r,programs['parentV3'],False)==old.metadata(r,programs['candidate'],False)
   resources=metadata_resources(stage_text['candidate'][1].decode());assert resources['declaredFragmentUniformVectorsConservative']<=16
   reports=[];sun=[];axes=[]
   for c in cases():
    a=draw(r,programs['native'],c);point=draw(r,programs['parentV3'],c);b=draw(r,programs['candidate'],c)
    assert np.array_equal(a[:,:,3],b[:,:,3])and np.array_equal(point[:,:,3],b[:,:,3]),('alpha',row['flags'],row['quality'],c['name'])
    x,y,ea,eb,light,cone=oracle(c,row['curve']=='native-shoulder',row['flags']!='0x2a',row['flags']=='0x42e')
    error=max(float(np.abs(a[y,x,:3].astype(float)-ea[:,:3]).max()),float(np.abs(b[y,x,:3].astype(float)-eb[:,:3]).max()));ae=max(float(np.abs(a[y,x,3].astype(float)-ea[:,3]).max()),float(np.abs(b[y,x,3].astype(float)-eb[:,3]).max()))
    total+=len(x)*2*4;worst=max(worst,error)
    if error>RGB_TOL or ae>ALPHA_TOL:fail.append({'flags':row['flags'],'quality':row['quality'],'case':c['name'],'RGBErrorByte':error,'alphaErrorByte':ae})
    native_off=c.get('nativeExact',False)or(c['name']=='AlphaModulate-zero'and row['flags']=='0x42e')
    if native_off:assert np.array_equal(a,b),('nativeExact',row['flags'],row['quality'],c['name']);native_exact+=1
    if c.get('pointExact'):assert np.array_equal(point,b),('pointExact',row['flags'],row['quality'],c['name']);point_exact+=1
    if c['name'].startswith('sun-masked-'):sun.append(b)
    if c.get('axisInvariant'):axes.append(b)
    if c['name']=='cone-spatial-transition':
     zero=int(np.count_nonzero(cone[0]==0));partial=int(np.count_nonzero((cone[0]>0)&(cone[0]<1)));full=int(np.count_nonzero(cone[0]==1));assert zero>0 and partial>0 and full>0
     assert not np.array_equal(point,b)and not np.array_equal(a,b)
     witnesses.append({'flags':row['flags'],'quality':row['quality'],'zeroConeSamples':zero,'transitionConeSamples':partial,'fullConeSamples':full,'pointSpotPixelsDiffer':True})
     if row['flags']=='0x2a'and row['quality']==3:
      from PIL import Image
      for kind,pixels in [('native',a),('point-v3',point),('spot-v4',b)]:
       raw=H/('spatial-'+kind+'.rgba');png=H/('spatial-'+kind+'.png');assert not raw.exists()and not png.exists();raw.write_bytes(pixels.tobytes());Image.fromarray(np.flipud(pixels),'RGBA').save(png);images.extend([bind(raw),bind(png)])
    reports.append({'name':c['name'],'samples':len(x),'maxRGBErrorByte':error,'alphaByteExact':True,'nativeRGBAByteExact':bool(native_off),'V3PointRGBAByteExact':bool(c.get('pointExact')),'hostContractDeliberatelyBypassed':bool(c.get('hostContractBypass')),'lightRange':[float(light.min()),float(light.max())]})
   assert len(sun)==2 and np.array_equal(*sun);sun_checks+=1
   assert len(axes)==3 and all(np.array_equal(axes[0],x)for x in axes[1:])
   rows.append({'flags':row['flags'],'quality':row['quality'],'newActiveUniforms':extra,'resources':resources,'cases':reports})
  result={'schema':'rrp-OFF-spot-v4-independent-host-GPU-oracle-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed'if not fail else'failed','passed':not fail,'runtimeEnabled':False,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'framebufferBits':r.bits,'width':r.w,'height':r.h,'fragmentHighp':{'range':list(prange),'precisionBits':precision.value},'profiles':rows,'independentScalarPixelComparisons':total,'maxRGBErrorByte':worst,'RGBToleranceByte':RGB_TOL,'alphaOracleToleranceByte':ALPHA_TOL,'allCaseAlphaByteExact':True,'disabledNativeRGBAByteExactChecks':native_exact,'V3PointRGBAByteExactChecks':point_exact,'sunMaskedChangeByteExactChecks':sun_checks,'spatialConeWitnesses':witnesses,'hostRejectedBeforeUpload':hostRejects,'witnessArtifacts':images,'sourceBinding':pins,'actualGame':False,'nativeHookInstalled':False,'nativeUniformTransportProven':False,'newUniformsLaboratoryOnly':True,'physicalPhoneOrARMGPU':False,'failures':fail,'limits':['Controlled planar triangles, explicit finite LAB-owned uniforms and the actual IntelANGLE hostGLES3 driver only. No Game or Android execution is claimed here.','Smoothstep cone uses raw RGB and per-fragment spatial attenuation; it is not equivalent to native object-centre kind1 lighting, which may already attenuate/cone-weight RGB.','Four new vec4uniforms are LAB-only; no native ID/cache/queue/producer, thread lifetime or successful Game link exists for them.','Host contract rejects nonfinite actualfloat32 uploads and noninteger masks. Deliberate malformed shader-gate probes bypass this contract. The shader mask gate has .001 tolerance, so fractional .0005 maps to0and matchesV3; universal noninteger rejection is not claimed.','No shadows, cookie texture, volumetric/PBR renderer, performance/FPS or physical device result.']}
 finally:r.close()
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());target=H/'gpu-oracle-v4.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps({'passed':result['passed'],'comparisons':total,'worstRGBByte':worst,'nativeExact':native_exact,'pointExact':point_exact,'failures':len(fail),'reportSHA256':sha(target.read_bytes())}))
 if fail:raise SystemExit(1)
if __name__=='__main__':main()
