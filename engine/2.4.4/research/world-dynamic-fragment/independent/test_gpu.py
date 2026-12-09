"""Independent planar triangle oracle for OFF V2 face-lighting experiment."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,sys
sys.dont_write_bytecode=True
import numpy as np
OUT=Path(__file__).resolve().parent;PARENT=OUT.parent;ROOT=OUT.parents[2];WS=ROOT.parents[1]
CAR=ROOT/'research/car-preview';sys.path.insert(0,str(CAR))
spec=importlib.util.spec_from_file_location('rrp_off_world_gl',CAR/'render_car.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
Context=helper.egl.Context;helper.egl.Context=lambda *a,**k:Context(64,64,3)
MANIFEST_SHA='40efd50a26661967e373980f564816c5316d2c531a6efeda5e68d20611dd501e'
POS=np.asarray([[-.8,-.7,0.],[.8,-.7,0.],[0.,.8,0.]],np.float64)
COL=np.asarray([[.2,.3,.1,1.],[.9,.65,.3,.6],[.45,.95,.6,.85]],np.float64)
AMB=np.asarray([.15,.16,.17]);MATAMB=np.asarray([.35,.25,.4,.85]);MATDIFF=np.asarray([.8,.7,.6,1.])
DIR=np.asarray([[.1,.2,1.],[0.,0.,1.],[.6,.2,.77]],np.float64)
RGB=np.asarray([[1.4,.4,.1],[.3,.55,.8],[.65,.25,.2]],np.float64)
TEX=np.asarray([170,140,110,171],np.uint8);CLEAR=np.asarray([.04,.05,.06,.25])
def sha(b):return hashlib.sha256(b).hexdigest()
def curve(v,shoulder):
 if not shoulder:return np.clip(v,0,1)
 # Independent piecewise expression, distinct from the generated GLSL helper.
 return np.clip(np.where(v<=.75,v,.75+(v-.75)/(1+1.6*(v-.75))),0,1)
def metadata(r,p,uniform):
 I=C.c_int;count=I();r.call('glGetProgramiv',p,0x8b86 if uniform else 0x8b89,C.byref(count));result={}
 for i in range(count.value):
  length=I();size=I();typ=C.c_uint();name=C.create_string_buffer(256)
  r.call('glGetActiveUniform'if uniform else'glGetActiveAttrib',p,i,len(name),C.byref(length),C.byref(size),C.byref(typ),name);result[name.value.decode()]=[typ.value,size.value]
 return result
def program(r,v,f):
 vs=r.shader(0x8b31,v);fs=r.shader(0x8b30,f);p=r.call('glCreateProgram');r.call('glAttachShader',p,vs);r.call('glAttachShader',p,fs)
 for i,n in enumerate(('Position','GlobalColor','TexCoord0','Normal')):r.call('glBindAttribLocation',p,i,n.encode())
 r.call('glLinkProgram',p);ok=C.c_int();r.call('glGetProgramiv',p,0x8b82,C.byref(ok));log=C.create_string_buffer(8192);r.call('glGetProgramInfoLog',p,len(log),None,log);assert ok.value==1,log.value.decode();r.programs.append(p);r.call('glDeleteShader',vs);r.call('glDeleteShader',fs);return p
def tag(dynamic,valid):return -(1+dynamic+8*valid)/128
def states():
 rows=[]
 for valid in range(8):
  for dynamic in range(8):
   if dynamic&~valid:continue
   rows.append({'name':f'role-{valid}-{dynamic}','valid':valid,'dynamic':dynamic,'tag':tag(dynamic,valid)})
 assert len(rows)==27
 rows += [{'name':'zero-tag','tag':0.,'off':True},{'name':'default-positive-tag','tag':1.,'off':True},
  {'name':'outside-code-low','tag':.0078125,'off':True},{'name':'outside-code-high','tag':-65/128,'off':True},
  {'name':'half-code','tag':-1.5/128,'off':True},{'name':'invalid-subset','tag':tag(2,1),'off':True},
  {'name':'zero-lights','tag':tag(6,7),'rgb':np.zeros((3,3)).tolist(),'off':True},
  {'name':'zero-texture-alpha','tag':tag(6,7),'textureAlpha':0,'off':True},
  {'name':'zero-vertex-alpha','tag':tag(6,7),'vertexAlpha':0.,'off':True},
  {'name':'backface-light','tag':tag(2,7),'directions':[[.1,.2,1.],[0.,0.,-1.],[.6,.2,.77]],'off':True},
  {'name':'nonuniform-positive','tag':tag(6,7),'matrix':np.diag([.8,1.1,.9,1.]).tolist()},
  {'name':'positive-shear','tag':tag(6,7),'matrix':[[.8,.2,.1,0],[.1,.9,.15,0],[.25,.1,.8,0],[0,0,0,1]]},
  {'name':'mirror-disabled','tag':tag(6,7),'matrix':np.diag([-1.,1.,1.,1.]).tolist(),'off':True},
  {'name':'singular-disabled','tag':tag(6,7),'matrix':np.diag([1.,1.,0.,1.]).tolist(),'off':True},
  {'name':'near-singular-disabled','tag':tag(6,7),'matrix':np.diag([1.,1.,1.e-14,1.]).tolist(),'off':True},
  {'name':'sun-excluded-zero','tag':tag(6,7),'sunRGB':[0.,0.,0.]},
  {'name':'sun-excluded-bright','tag':tag(6,7),'sunRGB':[1.5,1.5,1.5]},
  {'name':'straight-alpha-blend','tag':tag(6,7),'blend':'straight'},
  {'name':'one-alpha-blend','tag':tag(6,7),'blend':'one'},
  {'name':'AlphaModulate-zero','tag':tag(6,7),'alphaModulate':0.}]
 return rows
def inputs(case):
 matrix=np.asarray(case.get('matrix',np.eye(4)),np.float64);colors=COL.copy()
 if'VertexAlpha'in case:colors[:,3]=case['VertexAlpha']
 if'vertexAlpha'in case:colors[:,3]=case['vertexAlpha']
 rgb=np.asarray(case.get('rgb',RGB),np.float64).copy()
 if'sunRGB'in case:rgb[0]=case['sunRGB']
 tex=TEX.copy();tex[3]=case.get('textureAlpha',int(TEX[3]));return matrix,colors,rgb,tex
def draw(r,p,case):
 matrix,colors,rgb,tex=inputs(case);v=np.concatenate((POS,colors,np.full((3,2),.5)),axis=1).astype('<f4');r.call('glBindBuffer',0x8892,r.vbo);r.call('glBufferData',0x8892,v.nbytes,C.c_void_p(v.ctypes.data),0x88e4)
 r.call('glViewport',0,0,r.w,r.h);r.call('glDisable',0xb71);r.call('glDisable',0xb44);r.call('glDisable',0xbd0);r.call('glDisable',0xc11);r.call('glFrontFace',0x901);r.call('glClearColor',*CLEAR);r.call('glClear',0x4000);r.call('glUseProgram',p)
 if case.get('blend'):
  r.call('glEnable',0xbe2);r.call('glBlendEquation',0x8006);r.call('glBlendFuncSeparate',0x302 if case['blend']=='straight'else 1,0x303,1,0x303)
 else:r.call('glDisable',0xbe2)
 for n in('ViewMatrix','ProjMatrix'):r.matrix(p,n,np.eye(4))
 r.matrix(p,'ObjMatrix',matrix);r.vec(p,'AmbientLightColor',AMB);r.vec(p,'MaterialAmbient',MATAMB);r.vec(p,'MaterialDiffuse',MATDIFF);r.vec(p,'MaterialEmissive',[.1,.2,.3,case['tag']]);r.scalar(p,'AlphaModulate',case.get('alphaModulate',.7));r.vec(p,'CameraPosition',[0,0,3]);r.vec(p,'FogDistances',[0,0,.2]);r.vec(p,'FogColor',[.12,.16,.2]);r.sampler(p,'Diffuse',0)
 directions=np.asarray(case.get('directions',DIR))
 for i,suffix in enumerate(('','2','3')):r.vec(p,'DirLight'+suffix+'Direction',directions[i]);r.vec(p,'DirLight'+suffix+'DiffuseColor',rgb[i])
 r.call('glActiveTexture',0x84c0);r.call('glBindTexture',0xde1,r.textureID);pixels=np.asarray(tex,dtype=np.uint8).reshape(1,1,4);r.call('glTexImage2D',0xde1,0,0x1908,1,1,0,0x1908,0x1401,C.c_void_p(pixels.ctypes.data))
 for index,size,offset in((0,3,0),(1,4,12),(2,2,28)):r.call('glEnableVertexAttribArray',index);r.call('glVertexAttribPointer',index,size,0x1406,0,36,C.c_void_p(offset))
 r.call('glDisableVertexAttribArray',3);r.call('glVertexAttrib4f',3,0,0,1,1);r.call('glDrawArrays',4,0,3);r.call('glFinish');out=np.empty((r.h,r.w,4),np.uint8);r.call('glReadPixels',0,0,r.w,r.h,0x1908,0x1401,C.c_void_p(out.ctypes.data));assert r.call('glGetError')==0;return out
def oracle(case,shoulder,fog,alphaModulated):
 matrix,colors,rgb,tex=inputs(case);world=(matrix@np.concatenate((POS,np.ones((3,1))),axis=1).T).T[:,:3]
 screen=world[:,:2];bary_matrix=np.vstack((screen.T,np.ones(3)));yy,xx=np.mgrid[0:64:3,0:64:3];pts=np.stack((2*(xx.ravel()+.5)/64-1,2*(yy.ravel()+.5)/64-1,np.ones(xx.size)))
 weights=np.linalg.solve(bary_matrix,pts).T;inside=np.all(weights>.06,axis=1);weights=weights[inside];x=xx.ravel()[inside];y=yy.ravel()[inside];assert len(x)>40
 base=AMB*MATAMB[:3]+colors[:,:3];original=weights@curve(base,shoulder);interpolated_base=weights@base;alpha=weights@np.clip(MATAMB[3]*colors[:,3],0,1);am=case.get('alphaModulate',.7)if alphaModulated else 1.
 new=original.copy();code=-128*case['tag'];rounded=math.floor(code+.5);valid=1<=rounded<=64 and abs(code-rounded)<.001;dynamic=0
 if valid:
  packed=rounded-1;dynamic=packed%8;v=packed//8;valid=not(dynamic&~v)
 if valid and dynamic and np.linalg.det(matrix[:3,:3])>1.e-12:
  normal=np.cross(world[1]-world[0],world[2]-world[0]);normal/=np.linalg.norm(normal);directions=np.asarray(case.get('directions',DIR));light=np.zeros(3)
  for i in range(3):
   if dynamic&(1<<i):light+=max(float(np.dot(normal,directions[i])),0)*np.maximum(rgb[i],0)
  light*=MATDIFF[:3];coverage=np.clip(tex[3]/255*alpha*am,0,1)
  if np.any(light>0):new=np.clip(original+(curve(interpolated_base+light,shoulder)-curve(interpolated_base,shoulder))*coverage[:,None],0,1)
 a=np.concatenate((tex[:3]/255*original,(tex[3]/255*alpha)[:,None]),axis=1);b=np.concatenate((tex[:3]/255*new,(tex[3]/255*alpha)[:,None]),axis=1)
 if fog:
  dist=np.clip(np.linalg.norm(world-[0,0,3],axis=1)*.2,0,1);height=np.clip((160-world[:,2])/155,0,1)**1.6;amount=(weights@(dist*height))*.92
  for out in(a,b):out[:,:3]=out[:,:3]*(1-amount[:,None])+np.asarray([.12,.16,.2])*amount[:,None]
 for out in(a,b):
  out[:,3]*=am
  if case.get('blend'):
   factor=out[:,3]if case['blend']=='straight'else np.ones(len(out));out[:,:3]=out[:,:3]*factor[:,None]+CLEAR[:3]*(1-out[:,3,None]);out[:,3]=out[:,3]+CLEAR[3]*(1-out[:,3])
 return x,y,np.clip(a,0,1)*255,np.clip(b,0,1)*255
def main():
 p=argparse.ArgumentParser();p.add_argument('--gpu-lease',choices=('granted',),required=True);p.parse_args();manifest=PARENT/'prototype-v2-manifest.json';assert sha(manifest.read_bytes())==MANIFEST_SHA;m=json.loads(manifest.read_text());assert len(m['profiles'])==12 and m['runtimeEnabled']is False
 pins={manifest.relative_to(WS).as_posix():MANIFEST_SHA}
 for name,digest in m['sourceBinding'].items():assert sha((WS/name).read_bytes())==digest;pins[name]=digest
 r=helper.Renderer();U=C.c_uint;I=C.c_int;add={'glFrontFace':(None,[U]),'glDrawArrays':(None,[U,I,I]),'glGetActiveUniform':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetActiveAttrib':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p])}
 r.g.update({n:r.c.fn(n,t,args)for n,(t,args)in add.items()});r.vbo=r.buffer(0x8892,np.zeros((3,9),'<f4'));r.textureID=r.texture(TEX.reshape(1,1,4));rows=[];failures=[];total=0;worst=0.;offExact=0;sunChecks=0
 try:
  for profile in m['profiles']:
   stages={}
   for kind in('native','candidate'):
    raw=[]
    for stage in('vertex','fragment'):
     item=profile[kind][stage];data=(WS/item['path']).read_bytes();assert sha(data)==item['sha256'];pins[item['path']]=item['sha256'];raw.append(data)
    stages[kind]=program(r,*raw)
   before=metadata(r,stages['native'],True);after=metadata(r,stages['candidate'],True);expected={'MaterialEmissive':[0x8b52,1],'MaterialDiffuse':[0x8b52,1]}
   for suffix in('','2','3'):expected['DirLight'+suffix+'Direction']=[0x8b51,1];expected['DirLight'+suffix+'DiffuseColor']=[0x8b51,1]
   assert {n:after[n]for n in before}==before and {n:v for n,v in after.items()if n not in before}==expected
   assert metadata(r,stages['native'],False)==metadata(r,stages['candidate'],False)
   cases=states();sun=[];caseRows=[]
   if profile['flags']=='0x42e':cases.append({'name':'AlphaModulate-fraction','tag':tag(6,7),'alphaModulate':.25})
   for case in cases:
    a=draw(r,stages['native'],case);b=draw(r,stages['candidate'],case);assert np.array_equal(a[:,:,3],b[:,:,3]);x,y,oa,ob=oracle(case,profile['curve']=='native-shoulder',profile['flags']!='0x2a',profile['flags']=='0x42e');ea=np.abs(a[y,x,:].astype(float)-oa);eb=np.abs(b[y,x,:].astype(float)-ob);error=max(float(ea[:,:3].max()),float(eb[:,:3].max()));worst=max(worst,error);total+=len(x)*2
    if error>3. or max(float(ea[:,3].max()),float(eb[:,3].max()))>1.1:failures.append({'flags':profile['flags'],'q':profile['quality'],'case':case['name'],'RGBErrorByte':error,'alphaErrorByte':max(float(ea[:,3].max()),float(eb[:,3].max()))})
    disabled=case.get('off',False)or(case['name']=='AlphaModulate-zero'and profile['flags']=='0x42e')or(case.get('dynamic')==0)
    if disabled:assert np.array_equal(a,b),('disabled RGBA mismatch',profile['flags'],profile['quality'],case['name']);offExact+=1
    if case['name'].startswith('sun-excluded'):sun.append(b)
    caseRows.append({'name':case['name'],'samples':len(x),'maxRGBErrorByte':error,'alphaByteExact':True,'disabledNativeRGBAByteExact':bool(disabled)})
   assert len(sun)==2 and np.array_equal(sun[0],sun[1]);sunChecks+=1;rows.append({'flags':profile['flags'],'quality':profile['quality'],'metadataAdded':expected,'cases':caseRows})
  report={'schema':'rrp-OFF-world-dynamic-v2-independent-GPU-oracle-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':not failures,'runtimeEnabled':False,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'framebufferBits':r.bits,'width':r.w,'height':r.h,'profiles':rows,'independentPixelComparisons':total,'maxRGBErrorByte':worst,'RGBToleranceByte':3.,'alphaOracleToleranceByte':1.1,'disabledNativeRGBAByteExactChecks':offExact,'sunMaskedUniformChangeByteExactChecks':sunChecks,'sourceBinding':pins,'oracleSourceSHA256':sha(Path(__file__).read_bytes()),'reusedGLHelperSHA256':sha((CAR/'render_car.py').read_bytes()),'actualGameOrProducer':False,'nativeHookInstalled':False,'physicalPhoneOrARMGPU':False,'failures':failures,'limits':['Planar CCW triangles with finite bounded positive matrices; mirror/singular disable controls only, no live winding proof.','Native tag/light freshness and role ownership remain unproved; all uniforms controlled.','No true point-light distance/cone/shadow input.','Wire-code tests are representable values, not universal rejection of nearby host floats after lowp quantization.','Only the current actual IntelANGLE3 driver is covered; no AndroidES2 or physical device claim.']}
 finally:r.close()
 assert all(sha((WS/name).read_bytes())==digest for name,digest in pins.items());OUT.mkdir(exist_ok=True);target=OUT/'gpu-oracle-v2.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':report['passed'],'comparisons':total,'worstRGBByte':worst,'offExact':offExact,'sunChecks':sunChecks,'failures':len(failures),'reportSHA256':sha(target.read_bytes())}))
 if failures:raise SystemExit(1)
if __name__=='__main__':main()
