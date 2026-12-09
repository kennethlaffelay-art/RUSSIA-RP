"""Independent full-color oracle for actual native car-family C++ candidates."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,math,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1];INPUT=R/'lighting/car-next';CAP=R/'research/car-feasibility'
HELP=R/'validation/secondary-independent/gpu_secondary.py';s=importlib.util.spec_from_file_location('owned_secondary_gl_api',HELP);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);SIZE=128
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
class GPU(m.GPU):
 def set(self,p,name,value):
  if hasattr(self,'currentCase'):
   c=self.currentCase
   overrides={'AmbientLightColor':c['ambient'],'MaterialAmbient':[.7,.6,.8,c['alpha']],'MaterialDiffuse':c['diffuse'],'MaterialEmissive':[*c['emissive'],0],'DirLightDiffuseColor':c['primaryRGB'],'DirLightDirection':c['primaryDir'],'CameraPosition':c['camera']}
   value=overrides.get(name,value)
  super().set(p,name,value)
 def draw(self,p,row,case,vertices=None):
  self.currentCase=case
  if vertices is None:
   n=case['normals'];color=np.array([[1,1,1,a]for a in case['globalAlphas']]);uv=np.array([[0,0],[1,0],[.5,1]])
   vertices=np.concatenate((m.POSITIONS,n,color,uv,np.tile([1,0,0,0],(3,1)),np.zeros((3,4))),axis=1).astype('<f4')
  return super().draw(p,row,case,vertices)
def cases():
 b={**m.cases()[0][1],'normals':m.unit([[1,0,.4],[-.5,.866,.4],[-.5,-.866,.4]]),'ambient':[.04,.05,.06],'emissive':[.02,.01,.03],'diffuse':[.7,.6,.8,1],'primaryRGB':[.7,.5,.3],'primaryDir':[0,0,1.], 'camera':[0,0,3.8],'alpha':.8,'globalAlphas':[.2,.6,.9]}
 o=[]
 def add(n,**k):o.append((n,{**b,**k}))
 add('curved-normal');add('constant-normal',normals=np.tile(m.unit([.2,.3,.9]),(3,1)))
 add('zero-E',E=0.);add('zero-all-light',E=0.,ambient=[0,0,0],emissive=[0,0,0],primaryRGB=[0,0,0],C2=[0,0,0],C3=[0,0,0])
 add('emissive-only',E=0.,ambient=[0,0,0],emissive=[.4,.2,.3],primaryRGB=[0,0,0],C2=[0,0,0],C3=[0,0,0])
 add('second-only',E=0.,ambient=[0,0,0],emissive=[0,0,0],primaryRGB=[0,0,0],C2=[.4,.25,.6],C3=[0,0,0])
 add('third-only',E=0.,ambient=[0,0,0],emissive=[0,0,0],primaryRGB=[0,0,0],C2=[0,0,0],C3=[.5,.3,.2])
 add('negative-secondary',E=0.,normals=np.tile([0,0,1.],(3,1)),ambient=[0,0,0],emissive=[0,0,0],primaryRGB=[0,0,0],L2=[0,0,-1],L3=[0,0,-1])
 add('primary-specular',normals=np.tile([0,0,1.],(3,1)),ambient=[0,0,0],emissive=[0,0,0],diffuse=[0,0,0,1],C2=[0,0,0],C3=[0,0,0],E=.6)
 add('nonunit-and-HDR',primaryDir=[0,0,1.3],primaryRGB=[1.5,.6,.8],L2=[1.2,0,.4],C2=[.8,1.3,.7],L3=[-.2,0,1.1],C3=[.4,.7,1.2])
 add('nonuniform-object',obj=np.diag([2.,1.,.5,1.]));add('mirrored-object',obj=np.diag([-1.,1.,1.,1.]))
 shear=np.eye(4);shear[:3,:3]=[[1,.4,0],[0,1,.2],[0,0,1]];add('sheared-object',obj=shear)
 add('zero-normal',normals=np.zeros((3,3)));add('fog-active',fog=True);add('alpha-per-vertex-clamp',alpha=2.)
 add('zero-alpha-premul',alpha=0.,blend='premultiplied');add('standard-blend',blend='standard');add('premultiplied-blend',blend='premultiplied')
 add('near-view-threshold',camera=[0,0,.05],normals=np.tile([0,0,1.],(3,1)));add('view-zero-center',camera=[0,0,0],normals=np.tile([0,0,1.],(3,1)))
 return o
def bary(x,y):
 ndc=np.array([2*(x+.5)/SIZE-1,2*(y+.5)/SIZE-1]);a=np.column_stack((m.POSITIONS[0,:2]-m.POSITIONS[2,:2],m.POSITIONS[1,:2]-m.POSITIONS[2,:2]));b=np.linalg.solve(a,ndc-m.POSITIONS[2,:2]);return np.r_[b,1-b.sum()]
def rr_unit(v):
 return v/math.sqrt(v@v)if v@v>1e-5 else np.array([0,0,1.])
def oracle(row,c,x,y):
 weights=bary(x,y);ns=m.unit(c['normals']@np.linalg.inv(c['obj'][:3,:3]));varynormal=weights@ns;normal=m.unit(varynormal)
 position=(c['obj']@np.r_[weights@m.POSITIONS,1.])[:3];varyview=position-c['camera'];view=m.unit(varyview);refl=m.reflect(view,normal)
 dot=normal@c['primaryDir'];response=max((dot+.12)/1.12,0)if row['quality']>0 else max(dot,0)
 lighting=response*np.array(c['primaryRGB']);lights=1+(int(row['flags'],16)&0x4000!=0)+(int(row['flags'],16)&0x8000!=0)
 for j in range(2,lights+1):lighting+=max(normal@c['L'+str(j)],0)*np.array(c['C'+str(j)])
 lighting=np.array(c['ambient'])*[.7,.6,.8]*.94+c['emissive']+lighting*np.array(c['diffuse'][:3])
 if row['quality']>0:
  h=np.maximum(lighting-.75,0);lighting=np.minimum(lighting,.75)+h/(1+1.6*h)
 lighting=np.clip(lighting,0,1);color=lighting*np.array([86,106,134])/255;alpha=float(weights@np.clip(c['alpha']*np.array(c['globalAlphas']),0,1))*192/255
 env=np.array([30,40,50])/255
 if row['quality']>=2:
  n=rr_unit(varynormal);v=rr_unit(varyview*.015625);face=1-np.clip(abs(n@v),0,1);f2=face*face;weight=np.clip(c['E']*(.19+.52*f2+.19*f2*f2*face)*(1.18+(.92-1.18)*(color@[.213,.715,.072])),0,.84);color=np.sqrt(np.maximum(color*color*(1-weight)+env*env*weight,0))
 else:
  face=1-abs(view@normal);fresnel=.31+.69*face*face;weight=np.clip(c['E']*(1.6-.6*color[1])*fresnel,0,.9);color+=(env-color)*weight
 spec=max(float(refl@c['primaryDir']),0)**10*c['E']*2;color+=np.array(c['primaryRGB'])*spec/(.72+spec)
 if(int(row['flags'],16)&0x400)and c['fog']:color=color*.08+np.array([.12,.15,.2])*.92
 color=np.clip(color,0,1)
 if c['blend']!='off':
  color=color*(alpha if c['blend']=='standard'else 1)+np.array([.07,.11,.13])*(1-alpha);alpha=alpha+.2*(1-alpha)
 return np.clip(np.r_[color,alpha],0,1)*255
def main():
 path=INPUT/'transform-verification.json';manifest=json.loads(path.read_text('utf8'));assert sha(path)=='8d56b87ed6ed411452e789f58b528d879ae3b08984f99a5f6e7426cbc47bb1b9'
 build=json.loads((INPUT/'probe-build-report.json').read_text('utf8'))
 for name,pin in build['sourceSHA256'].items():assert sha(W/name)==pin
 capture=json.loads((CAP/'final-capture-proof.json').read_text('utf8'));profiles=json.loads((INPUT/'profiles.json').read_text('utf8'));mapping={r['profile']:r for r in profiles['exactRows']};gpu=GPU();rows=[];failure=None;checks=0;worst=0.;visuals={};points=[(64,46),(54,52),(74,52),(64,64),(64,80)]
 try:
  for row in manifest['profiles']:
   ids=mapping[row['profile']];original=next(r for r in capture['profiles']if r['stages']['vertex']['sha256']==ids['vertexSHA256']and r['stages']['fragment']['sha256']==ids['fragmentSHA256']);sources={}
   for st,d in original['stages'].items():
    p=CAP/d['file'];assert sha(p)==d['sha256'];sources['before.'+st]=p.read_bytes()
   for st in('vertex','fragment'):
    d=row['stages']['normal.'+st];p=INPUT/d['file'];assert sha(p)==d['sha256'];sources['after.'+st]=p.read_bytes()
   programs=[gpu.program(sources[k+'.vertex'],sources[k+'.fragment'])for k in('before','after')];assert gpu.metadata(programs[0])==gpu.metadata(programs[1]),(row['profile'],'active metadata')
   cs=[]
   for name,c in cases():
    before=gpu.draw(programs[0],{},c);after=gpu.draw(programs[1],{},c);assert np.array_equal(before[:,:,3],after[:,:,3]),(row['profile'],name,'alpha bytes');errors=[]
    for x,y in points:
     expected=oracle(row,c,x,y);err=np.abs(after[y,x].astype(float)-expected);checks+=4;worst=max(worst,float(err.max()));errors.append(float(err.max()));assert err.max()<=3.,(row['profile'],name,(x,y),after[y,x].tolist(),expected.tolist(),err.tolist())
    if name in('zero-all-light','emissive-only'):assert np.max(np.abs(before.astype(int)-after.astype(int)))<=1,(row['profile'],name,'baseline reference')
    cs.append({'name':name,'maxOracleByteError':max(errors),'alphaByteExact':True})
    if row['profile']==19 and name=='curved-normal':
     for variant,pixels in(('before',before),('after',after)):
      p=OUT/('car-normal-'+variant+'.png');Image.fromarray(np.flipud(pixels),'RGBA').save(p);visuals[variant]=bind(p)
   rows.append({'profile':row['profile'],'flags':row['flags'],'quality':row['quality'],'requiredVectors':row['requiredVectors'],'metadataPreserved':True,'cases':cs})
   for p in programs:gpu.delete(p)
   if len(rows)%4==0:print('car',len(rows),'/24 worst',worst,flush=True)
 except BaseException as e:failure=repr(e)
 finally:gpu.close()
 for name,pin in build['sourceSHA256'].items():assert sha(W/name)==pin
 report={'schema':'rrp-car-independent-host-full-oracle-v1','status':'passed'if failure is None else'failed','createdUTC':datetime.now(timezone.utc).isoformat(),'failure':failure,'actualGLVersion':gpu.c.version,'renderer':gpu.c.renderer,'profilesCompleted':len(rows),'expectedProfiles':24,'casesPerProfile':len(cases()),'scalarOracleComparisons':checks,'maximumOracleByteError':worst,'profiles':rows,'visuals':visuals,'sourceBinding':{**build['sourceSHA256'],**{p.relative_to(W).as_posix():sha(p)for p in(Path(__file__),HELP,m.BASE,m.BASE.parent/'host_egl.py')}},'artifactBinding':{'actualCppCandidates':bind(path),'nativeProfileCapture':bind(CAP/'final-capture-proof.json'),'profileMapping':bind(INPUT/'profiles.json'),'actualCppBuild':bind(INPUT/'probe-build-report.json')},'ownedGLContextsClosed':True,'actualGame':False,'actualES2DriverQualified':False,'AVDStarted':False,'limits':['Independent CPU double-precision inverse-transpose/interpolation/primary and secondary light/material/coat-or-legacy-reflection/spec/fog/blend oracle, constant full-mip RGBA textures only.','No authored car/Game/physicalphone/FPS claim. Reflection coordinate sampling of nonconstant environment is not covered by this constant-texture oracle.','Baseline native per-vertex shading intentionally differs on curved normals; candidate alpha and active metadata must remain exact.','rrCoat rrUnit scaled-view threshold is retained, independently tested atnear-camera and zero-center cases.']}
 target=OUT/'gpu-car-oracle.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'report':bind(target),'status':report['status'],'failure':failure,'profiles':len(rows),'worst':worst}),flush=True)
 return 0 if failure is None else 1
if __name__=='__main__':raise SystemExit(main())
