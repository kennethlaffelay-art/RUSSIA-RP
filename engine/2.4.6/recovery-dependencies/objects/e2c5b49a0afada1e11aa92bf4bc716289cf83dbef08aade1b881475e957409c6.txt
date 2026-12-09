"""Independent full-color/differential oracle; actual original, normal anchor, candidate."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,importlib.util,json,math,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1];BASE=R/'validation/matte-independent/gpu_oracle.py'
s=importlib.util.spec_from_file_location('reviewed_matte_gl_api',BASE);base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
U,I,F,P=base.U,base.I,base.F,base.P;SIZE=128;POSITIONS=base.POSITIONS
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
unit=base.unit
class GPU(base.GPU):
 def __init__(self):
  super().__init__();self.g['glEnable']=self.c.fn('glEnable',None,[U]);self.g['glBlendFuncSeparate']=self.c.fn('glBlendFuncSeparate',None,[U,U,U,U])
 def draw(self,p,row,c,vertices=None):
  self('glViewport',0,0,SIZE,SIZE)
  for cap in(0xbe2,0xb71,0xbd0,0xb44,0xc11):self('glDisable',cap)
  if c['blend']!='off':self('glEnable',0xbe2);self('glBlendFuncSeparate',0x302 if c['blend']=='standard'else 1,0x303,1,0x303)
  self('glClearColor',.02,.04,.06,.2);self('glClear',0x4000);self('glUseProgram',p)
  uniforms={'ObjMatrix':c['obj'],'ViewMatrix':np.eye(4),'ProjMatrix':np.linalg.inv(c['obj']),'AmbientLightColor':c['ambient'],
   'MaterialAmbient':[*c['materialAmbient'],c['alphaScale']],'MaterialDiffuse':[*c['diffuse'],1],'MaterialEmissive':[*c['emissive'],.7],
   'DirLightDirection':c['dirs'][0],'DirLightDiffuseColor':c['colors'][0],'DirLight2Direction':c['dirs'][1],'DirLight2DiffuseColor':c['colors'][1],
   'DirLight3Direction':c['dirs'][2],'DirLight3DiffuseColor':c['colors'][2],'CameraPosition':[0,0,3.8],
   'FogDistances':[0,0,1]if c['fog']else[100,0,1],'FogColor':[.12,.18,.23],'AlphaModulate':c['alphaMod']}
  for name,value in uniforms.items():self.set(p,name,value)
  self('glActiveTexture',0x84c0);self('glBindTexture',0xde1,self.texture.value);self('glUniform1i',self('glGetUniformLocation',p,b'Diffuse'),0)
  if vertices is None:vertices=np.concatenate((POSITIONS,c['normals'],np.c_[c['globalRGB'],c['alphas']],np.array([[0,0],[1,0],[.5,1]])),axis=1).astype('<f4')
  vertices=np.ascontiguousarray(vertices,dtype='<f4');self('glBindBuffer',0x8892,self.buffer.value);self('glBufferData',0x8892,vertices.nbytes,P(vertices.ctypes.data),0x88e4)
  for i,n,offset in((0,3,0),(1,3,12),(2,4,24),(3,2,40)):
   self('glEnableVertexAttribArray',i);self('glVertexAttribPointer',i,n,0x1406,0,48,P(offset))
  self('glDrawArrays',4,0,len(vertices));self('glFinish');pixels=np.empty((SIZE,SIZE,4),np.uint8);self('glReadPixels',0,0,SIZE,SIZE,0x1908,0x1401,P(pixels.ctypes.data));assert self('glGetError')==0
  return pixels
def cases():
 b={'obj':np.eye(4),'normals':unit(base.CURVED),'ambient':[.04,.05,.06],'materialAmbient':[.7,.6,.8],'diffuse':[.8,.65,.75],'emissive':[0,0,0],
  'dirs':[[0,0,1],[.7,0,.7],[-.6,0,.8]],'colors':[[.7,.5,.3],[.2,.3,.5],[.1,.2,.15]],'alphaScale':.8,'alphaMod':.65,'alphas':np.array([.2,.6,.9]),
  'globalRGB':np.array([[.05,.9,.2],[1.,.1,.4],[.4,.4,1.]]),'fog':False,'blend':'off'}
 o=[]
 def add(n,**k):o.append((n,{**b,**k}))
 add('variable-baked-color');add('constant-normal',normals=np.tile(unit([.2,.3,.9]),(3,1)))
 add('zero-light-variable-baked',colors=[[0,0,0]]*3);add('zero-light-HDR-baked',colors=[[0,0,0]]*3,globalRGB=np.array([[0,0,0],[2,1.5,1],[.5,.9,1.7]]))
 add('zero-light-emissive-unused',colors=[[0,0,0]]*3,emissive=[1.5,1.2,.8])
 add('second-only',colors=[[0,0,0],[.4,.25,.6],[0,0,0]]);add('third-only',colors=[[0,0,0],[0,0,0],[.5,.3,.2]])
 add('negative-secondary',normals=np.tile([0,0,1.],(3,1)),dirs=[[0,0,1],[0,0,-1],[0,0,-1]],colors=[[0,0,0],[.4,.3,.6],[.2,.4,.3]])
 add('negative-native-colors',colors=[[-.7,.3,-.4],[.3,-.5,.8],[-.2,.4,-.6]])
 add('nonunit-and-HDR',dirs=[[0,0,1.3],[1.2,0,.4],[-.2,0,1.1]],colors=[[1.5,.6,.8],[.8,1.3,.7],[.4,.7,1.2]])
 add('nonuniform-object',obj=np.diag([2.,1.,.5,1.]));add('mirrored-object',obj=np.diag([-1.,1.,1.,1.]))
 shear=np.eye(4);shear[:3,:3]=[[1,.4,0],[0,1,.2],[0,0,1]];add('sheared-object',obj=shear)
 add('zero-normal',normals=np.zeros((3,3)));add('fog-active',fog=True);add('alpha-per-vertex-clamp',alphaScale=2.)
 add('zero-alpha-premultiplied',alphaScale=0.,blend='premultiplied');add('standard-blend',blend='standard');add('premultiplied-blend',blend='premultiplied')
 for scale in(.1,.001,.00001):add('fade-'+str(scale),colors=(np.array(b['colors'])*scale).tolist())
 add('zero-light-01-gradient',ambient=[0,0,0],diffuse=[1,1,1],colors=[[0,0,0]]*3,globalRGB=np.array([[0,0,0],[1,1,1],[.5,.5,.5]]))
 return o
def curve(row,c):
 c=np.asarray(c,float)
 if row['colorShoulderPresent']:
  h=np.maximum(c-.75,0);c=np.minimum(c,.75)+h/(1+1.6*h)
 return np.clip(c,0,1)
def diffuse(row,c,normals):
 d=np.asarray(normals)@np.array(c['dirs'][0]);response=np.maximum((d+.12)/1.12,0)if row['primaryWrapPresent']else np.maximum(d,0);light=response[...,None]*c['colors'][0]
 for j in range(1,row['directionalCount']):light+=np.maximum(np.asarray(normals)@c['dirs'][j],0)[...,None]*c['colors'][j]
 return light*c['diffuse']
def oracle(row,c,bary,mode):
 normals=unit(c['normals']@(np.linalg.inv(c['obj'][:3,:3])if mode!='original'else c['obj'][:3,:3].T))
 baked=np.array(c['ambient'])*c['materialAmbient']+c['globalRGB']*c['diffuse'];gouraud=diffuse(row,c,normals);color=bary@curve(row,baked+gouraud)
 if mode=='candidate'and np.any(np.asarray(c['colors'][:row['directionalCount']])!=0):
  normal=unit(bary@normals);delta=curve(row,bary@baked+diffuse(row,c,normal))-curve(row,bary@baked+bary@gouraud);color=np.clip(color+delta,0,1)
 alpha=float(bary@np.clip(c['alphaScale']*c['alphas'],0,1))
 if row['textured']:color*=np.array([96,144,200])/255;alpha*=112/255
 if row['fogFlag']and c['fog']:color=color*.08+np.array([.12,.18,.23])*.92
 if row['alphaFlag']:alpha*=c['alphaMod']
 if c['blend']!='off':color=color*(alpha if c['blend']=='standard'else 1)+np.array([.02,.04,.06])*(1-alpha);alpha=alpha+.2*(1-alpha)
 return np.clip(np.r_[color,alpha],0,1)*255
def main():
 path=OUT/'candidate-manifest.json';manifest=json.loads(path.read_text('utf8'));assert sha(path)=='b2ab570c9b36492072b9a82fa3cc0671e49a50b5197717a07ed60de4cf71a995'
 for name,pin in manifest['sourceBinding'].items():assert sha(W/name)==pin
 gpu=GPU();rows=[];failure=None;checks=0;worst=0.;visuals={};counter=None
 try:
  unique={}
  for row in manifest['profiles']:unique.setdefault((row['stages']['before.vertex']['sha256'],row['stages']['before.fragment']['sha256']),row)
  assert len(unique)==60
  for row in unique.values():
   src={}
   for key,d in row['stages'].items():
    p=W/d['path'];assert sha(p)==d['sha256'];src[key]=p.read_bytes()
   programs=[gpu.program(src['before.vertex'],src['before.fragment']),gpu.program(src['after.vertex'],src['before.fragment']),gpu.program(src['after.vertex'],src['after.fragment'])]
   metas=[gpu.metadata(p)for p in programs];assert metas[0]==metas[1]==metas[2],(row['name'],'active metadata')
   cs=[]
   for name,c in cases():
    images=[gpu.draw(p,row,c)for p in programs];assert np.array_equal(images[0][:,:,3],images[1][:,:,3])and np.array_equal(images[0][:,:,3],images[2][:,:,3]),(row['name'],name,'alpha bytes')
    zero=name.startswith('zero-light');reference=name in('constant-normal','zero-normal','negative-secondary')
    if zero:assert np.array_equal(images[0],images[2])and np.array_equal(images[0],images[1]),(row['name'],name,'baked-only native exact')
    if reference:assert np.max(np.abs(images[1].astype(int)-images[2].astype(int)))<=1,(row['name'],name,'constant light reference')
    if name=='fade-1e-05':assert np.max(np.abs(images[1].astype(int)-images[2].astype(int)))<=1,(row['name'],'fade discontinuity')
    errors=[]
    for mode,img in zip(('original','anchor','candidate'),images):
     if mode=='original'and name=='zero-normal':continue # Native normalize(vec3(0)) has no defined CPU numeric target.
     for x,y,bary in base.POINTS:
      expected=oracle(row,c,bary,mode);err=np.abs(img[y,x].astype(float)-expected);checks+=4;worst=max(worst,float(err.max()));errors.append(float(err.max()));assert err.max()<=3.,(row['name'],name,mode,(x,y),img[y,x].tolist(),expected.tolist(),err.tolist())
    cs.append({'name':name,'maxFullRGBAOracleByteError':max(errors),'alphaByteExact':True,'bakedOnlyNativeExact':True if zero else None})
    if row['flags']=='0x202a'and row['GameQualityControlled']==3 and name=='variable-baked-color':
     for variant,img in zip(('before','normal-anchor','after'),images):
      p=OUT/('prelit-'+variant+'.png');Image.fromarray(np.flipud(img),'RGBA').save(p);visuals[variant]=bind(p)
   if row['flags']=='0x200a'and row['GameQualityControlled']==3:
    c={**cases()[0][1],'ambient':[0,0,0],'diffuse':[1,1,1],'colors':[[0,0,0]]*3,'alphaScale':1.};positions=np.array([[-.95,-.95,0],[.95,-.95,0],[-.95,.95,0],[.95,-.95,0],[.95,.95,0],[-.95,.95,0]])
    rgb=np.tile(((positions[:,0]+.95)/1.9)[:,None],(1,3));v=np.c_[positions,np.tile([0,0,1],(6,1)),rgb,np.ones(6),np.zeros((6,2))].astype('<f4');before=gpu.draw(programs[0],row,c,v);after=gpu.draw(programs[2],row,c,v);assert np.array_equal(before,after),'01quad baked gradient changed'
    x=y=64;t=(2*(x+.5)/SIZE-1+.95)/1.9;native=255*t*curve(row,[1,1,1])[0];naive=255*curve(row,[t,t,t])[0];assert abs(float(before[y,x,0])-native)<=1 and abs(float(before[y,x,0])-naive)>=7
    for variant,img in(('before',before),('after',after)):
     p=OUT/('baked-01-gradient-'+variant+'.png');Image.fromarray(np.flipud(img),'RGBA').save(p);visuals['bakedGradient:'+variant]=bind(p)
    counter={'pixelXY':[x,y],'bakedInputAtPixel':float(t),'nativeCurveBeforeInterpolationExpectedRGB8':float(native),'naiveCurveAfterInterpolationRGB8':float(naive),'actualBeforeRGBA':before[y,x].tolist(),'actualAfterRGBA':after[y,x].tolist(),'allPixelsByteExact':True}
   rows.append({'name':row['name'],'varyingVectors':row['varyingVectors'],'metadataPreserved':True,'cases':cs})
   for p in programs:gpu.delete(p)
   if len(rows)%10==0:print('prelit',len(rows),'/60 worst',worst,flush=True)
 except BaseException as e:failure=repr(e)
 finally:gpu.close()
 for name,pin in manifest['sourceBinding'].items():assert sha(W/name)==pin
 report={'schema':'rrp-prelit-independent-host-differential-oracle-v1','status':'passed'if failure is None else'failed','createdUTC':datetime.now(timezone.utc).isoformat(),'failure':failure,'actualGLVersion':gpu.c.version,'renderer':gpu.c.renderer,'profilesCompleted':len(rows),'expectedUniqueProfiles':60,'casesPerProfile':len(cases()),'scalarFullRGBAOracleComparisons':checks,'maximumOracleByteError':worst,'profiles':rows,'baked01NonlinearCounterexample':counter,'visuals':visuals,'sourceBinding':{**manifest['sourceBinding'],**{p.relative_to(W).as_posix():sha(p)for p in(Path(__file__),BASE,BASE.parent/'host_egl.py')}},'artifactBinding':{'actualCppCandidates':bind(path),'nativeProfileInventory':bind(R/'research/prelit-matte-inventory/prelit-profile-manifest.json')},'ownedGLContextsClosed':True,'actualGame':False,'actualES2DriverQualified':False,'AVDStarted':False,'limits':['Actual Intel ANGLE ES3 controlled triangle and constant full-mip RGBA texture only; no physicalAndroid/ES2/Game/world-frequency/FPS claim.','Double-precision CPU independent reference evaluates original legacy normals, corrected-Gouraud anchor and fragment light delta separately; active metadata and alpha remain exact.','Differential correction preserves the native baked nonlinear appearance residual; it is not a physically complete unmixing of baked lights.','Native original normalize(vec3(0)) has undefined numeric result; this one original-only CPU assertion is excluded, actual alpha and corrected-anchor/candidate finite-target checks remain active. V1 failed research reference is preserved.',
   'Very small invertible matrices may use the existing numerical-degeneracy normal fallback, not newly changed here.']}
 target=OUT/'gpu-prelit-oracle.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'report':bind(target),'status':report['status'],'failure':failure,'profiles':len(rows),'worst':worst}),flush=True)
 return 0 if failure is None else 1
if __name__=='__main__':raise SystemExit(main())
