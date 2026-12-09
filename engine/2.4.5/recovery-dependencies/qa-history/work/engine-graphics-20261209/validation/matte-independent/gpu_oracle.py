"""Independent host ANGLE pixel oracle for actual C++-transformed matte sources."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,importlib.util,json,math,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
HELPER=OUT/'host_egl.py'
s=importlib.util.spec_from_file_location('matte_host_egl',HELPER);egl=importlib.util.module_from_spec(s);s.loader.exec_module(egl)
U=C.c_uint;I=C.c_int;F=C.c_float;P=C.c_void_p
SIZE=128
POSITIONS=np.array([[-.95,-.95,0],[.95,-.95,0],[0,.95,0]],float)
CURVED=np.array([[1,0,.3],[-.5,math.sqrt(.75),.3],[-.5,-math.sqrt(.75),.3]])
ALPHAS=np.array([.2,.6,.9])
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def bind(path):return {'path':path.relative_to(W).as_posix(),'sha256':sha(path),'bytes':path.stat().st_size}
def unit(v):
 v=np.asarray(v,float);norm=np.linalg.norm(v,axis=-1,keepdims=True)
 return np.divide(v,norm,out=np.zeros_like(v),where=norm>0)
def matrix_normal(m,n):
 if abs(np.linalg.det(m))>1e-12:return unit(n@np.linalg.inv(m))
 scale=np.max(np.abs(m));return unit(n@m.T/scale)if scale else np.zeros_like(n)

class GPU:
 def __init__(self):
  self.c=egl.Context(SIZE,SIZE,3);self.g={};self.programs=[];self.buffer=U();self.texture=U()
  defs={'glCreateShader':(U,[U]),'glShaderSource':(None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)]),'glCompileShader':(None,[U]),'glGetShaderiv':(None,[U,U,C.POINTER(I)]),
   'glGetShaderInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glCreateProgram':(U,[]),'glAttachShader':(None,[U,U]),'glBindAttribLocation':(None,[U,U,C.c_char_p]),'glLinkProgram':(None,[U]),
   'glGetProgramiv':(None,[U,U,C.POINTER(I)]),'glGetProgramInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glDeleteShader':(None,[U]),'glDeleteProgram':(None,[U]),
   'glGetUniformLocation':(I,[U,C.c_char_p]),'glUniformMatrix4fv':(None,[I,I,U,P]),'glUniform1i':(None,[I,I]),'glUniform1f':(None,[I,F]),'glUniform3fv':(None,[I,I,P]),'glUniform4fv':(None,[I,I,P]),
   'glGetActiveUniform':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetActiveAttrib':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),
   'glGenBuffers':(None,[I,C.POINTER(U)]),'glBindBuffer':(None,[U,U]),'glBufferData':(None,[U,C.c_ssize_t,P,U]),'glEnableVertexAttribArray':(None,[U]),'glDisableVertexAttribArray':(None,[U]),'glVertexAttribPointer':(None,[U,I,U,U,I,P]),
   'glGenTextures':(None,[I,C.POINTER(U)]),'glActiveTexture':(None,[U]),'glBindTexture':(None,[U,U]),'glTexImage2D':(None,[U,I,I,I,I,I,U,U,P]),'glTexParameteri':(None,[U,U,I]),
   'glViewport':(None,[I,I,I,I]),'glDisable':(None,[U]),'glClearColor':(None,[F,F,F,F]),'glClear':(None,[U]),'glUseProgram':(None,[U]),'glDrawArrays':(None,[U,I,I]),
   'glReadPixels':(None,[I,I,I,I,U,U,P]),'glFinish':(None,[]),'glGetError':(U,[]),'glDeleteTextures':(None,[I,C.POINTER(U)]),'glDeleteBuffers':(None,[I,C.POINTER(U)])}
  for name,(result,args)in defs.items():self.g[name]=self.c.fn(name,result,args)
  self('glGenBuffers',1,C.byref(self.buffer));self('glGenTextures',1,C.byref(self.texture));self('glBindTexture',0xde1,self.texture.value)
  for level,size in enumerate((4,2,1)):
   data=np.empty((size,size,4),np.uint8);data[:]=[96,144,200,112]
   self('glTexImage2D',0xde1,level,0x1908,size,size,0,0x1908,0x1401,P(data.ctypes.data))
  for name,value in ((0x2801,0x2703),(0x2800,0x2600),(0x2802,0x812f),(0x2803,0x812f)):self('glTexParameteri',0xde1,name,value)
 def __call__(self,name,*args):return self.g[name](*args)
 def program(self,v,f):
  shaders=[]
  for kind,text in ((0x8b31,v),(0x8b30,f)):
   shader=self('glCreateShader',kind);raw=C.c_char_p(text);length=I(len(text));self('glShaderSource',shader,1,C.byref(raw),C.byref(length));self('glCompileShader',shader)
   ok=I();self('glGetShaderiv',shader,0x8b81,C.byref(ok));log=C.create_string_buffer(8192);self('glGetShaderInfoLog',shader,len(log),None,log);assert ok.value,log.value.decode();shaders.append(shader)
  p=self('glCreateProgram');self.programs.append(p)
  for shader in shaders:self('glAttachShader',p,shader)
  for i,name in enumerate((b'Position',b'Normal',b'GlobalColor',b'TexCoord0')):self('glBindAttribLocation',p,i,name)
  self('glLinkProgram',p);ok=I();self('glGetProgramiv',p,0x8b82,C.byref(ok));log=C.create_string_buffer(8192);self('glGetProgramInfoLog',p,len(log),None,log);assert ok.value,log.value.decode()
  for shader in shaders:self('glDeleteShader',shader)
  return p
 def metadata(self,p):
  out={}
  for field,enum,fn in (('uniforms',0x8b86,'glGetActiveUniform'),('attributes',0x8b89,'glGetActiveAttrib')):
   count=I();self('glGetProgramiv',p,enum,C.byref(count));items={}
   for index in range(count.value):
    length=I();size=I();typ=U();name=C.create_string_buffer(512);self(fn,p,index,len(name),C.byref(length),C.byref(size),C.byref(typ),name)
    items[name.value.decode()]=[typ.value,size.value]
   out[field]=items
  return out
 def set(self,p,name,value):
  location=self('glGetUniformLocation',p,name.encode())
  if location<0:return
  if isinstance(value,(int,float)):self('glUniform1f',location,float(value));return
  a=np.ascontiguousarray(value,dtype='<f4')
  if a.shape==(4,4):a=np.ascontiguousarray(a.T);self('glUniformMatrix4fv',location,1,0,P(a.ctypes.data))
  elif a.size==3:self('glUniform3fv',location,1,P(a.ctypes.data))
  elif a.size==4:self('glUniform4fv',location,1,P(a.ctypes.data))
  else:raise AssertionError((name,a.shape))
 def draw(self,p,row,case):
  self('glViewport',0,0,SIZE,SIZE)
  for cap in (0xbe2,0xb71,0xbd0,0xb44,0xc11):self('glDisable',cap)
  self('glClearColor',0,0,0,0);self('glClear',0x4000);self('glUseProgram',p)
  obj=case['obj'];proj=np.linalg.inv(obj)if abs(np.linalg.det(obj))>1e-12 else np.eye(4)
  # Singular cases preserve geometry with nonsingular ObjMatrix; zero-normal is separate.
  uniforms={'ObjMatrix':obj,'ViewMatrix':np.eye(4),'ProjMatrix':proj,'AmbientLightColor':case['ambient'],
   'MaterialAmbient':[.7,.6,.8,case['alphaScale']],'MaterialEmissive':[*case['emissive'],.7],'MaterialDiffuse':[.8,.65,.75,.9],
   'DirLightDirection':case['dirs'][0],'DirLightDiffuseColor':case['colors'][0],
   'DirLight2Direction':case['dirs'][1],'DirLight2DiffuseColor':case['colors'][1],
   'DirLight3Direction':case['dirs'][2],'DirLight3DiffuseColor':case['colors'][2],
   'CameraPosition':[0,0,0],'FogDistances':[-1000,0,1]if case['fog']else[0,0,0],
   'FogColor':[.12,.18,.23],'AlphaModulate':.65}
  for name,value in uniforms.items():self.set(p,name,value)
  self('glActiveTexture',0x84c0);self('glBindTexture',0xde1,self.texture.value);self('glUniform1i',self('glGetUniformLocation',p,b'Diffuse'),0)
  vertices=np.concatenate((POSITIONS,case['normals'],np.array([[.9,.1,.7,a]for a in ALPHAS]),np.array([[0,0],[1,0],[.5,1]])),axis=1).astype('<f4')
  self('glBindBuffer',0x8892,self.buffer.value);self('glBufferData',0x8892,vertices.nbytes,P(vertices.ctypes.data),0x88e4)
  for i,count,offset in ((0,3,0),(1,3,12),(2,4,24),(3,2,40)):
   self('glEnableVertexAttribArray',i);self('glVertexAttribPointer',i,count,0x1406,0,48,P(offset))
  self('glDrawArrays',4,0,3);self('glFinish');pixels=np.empty((SIZE,SIZE,4),np.uint8);self('glReadPixels',0,0,SIZE,SIZE,0x1908,0x1401,P(pixels.ctypes.data))
  assert self('glGetError')==0
  return pixels
 def delete(self,p):self('glUseProgram',0);self('glDeleteProgram',p);self.programs.remove(p)
 def close(self):
  self('glUseProgram',0)
  for p in self.programs:self('glDeleteProgram',p)
  self('glDeleteBuffers',1,C.byref(self.buffer));self('glDeleteTextures',1,C.byref(self.texture));self.c.close()

def cases():
 base={'obj':np.eye(4),'normals':unit(CURVED),'ambient':[.04,.05,.06],'emissive':[.02,.01,.03],
  'dirs':[[0,0,1],[.7,0,.7],[-.6,0,.8]],'colors':[[.7,.5,.3],[.2,.3,.5],[.1,.2,.15]],'alphaScale':.8,'fog':False}
 out=[]
 def add(name,**changes):out.append((name,{**base,**changes}))
 add('curved');add('constant-normal',normals=np.tile(unit([.2,.3,.9]),(3,1)))
 add('all-lights-off',ambient=[0,0,0],emissive=[0,0,0],colors=[[0,0,0]]*3)
 add('emissive-only',ambient=[0,0,0],emissive=[.4,.25,.15],colors=[[0,0,0]]*3)
 add('second-only',ambient=[0,0,0],emissive=[0,0,0],colors=[[0,0,0],[.4,.25,.6],[0,0,0]])
 add('third-only',ambient=[0,0,0],emissive=[0,0,0],colors=[[0,0,0],[0,0,0],[.5,.3,.2]])
 add('negative-secondary',normals=np.tile([0,0,1.],(3,1)),ambient=[0,0,0],emissive=[0,0,0],dirs=[[0,0,1],[0,0,-1],[0,0,-1]],colors=[[0,0,0],[.6,.4,.3],[.2,.5,.3]])
 add('nonunit-and-HDR',dirs=[[0,0,1.3],[1.2,0,.4],[-.2,0,1.1]],colors=[[1.5,.6,.8],[.8,1.3,.7],[.4,.7,1.2]])
 add('nonuniform-object',obj=np.diag([2.,1.,.5,1.]))
 add('mirrored-object',obj=np.diag([-1.,1.,1.,1.]))
 shear=np.eye(4);shear[:3,:3]=[[1,.4,0],[0,1,.2],[0,0,1]];add('sheared-object',obj=shear)
 add('zero-normal',normals=np.zeros((3,3)));add('fog-active',fog=True);add('alpha-per-vertex-clamp',alphaScale=2.)
 return out

def weights(x,y):
 ndc=np.array([2*(x+.5)/SIZE-1,2*(y+.5)/SIZE-1]);a=np.column_stack((POSITIONS[0,:2]-POSITIONS[2,:2],POSITIONS[1,:2]-POSITIONS[2,:2]))
 first=np.linalg.solve(a,ndc-POSITIONS[2,:2]);return np.array([*first,1-first.sum()])
POINTS=[]
for bary in ([1/3]*3,[.6,.2,.2],[.2,.6,.2],[.2,.2,.6],[.4,.35,.25]):
 ndc=np.array(bary)@POSITIONS[:,:2];x,y=np.floor((ndc+1)*SIZE/2).astype(int);POINTS.append((int(x),int(y),weights(x,y)))
def oracle(row,case,bary):
 transformed=matrix_normal(case['obj'][:3,:3],case['normals']);normal=unit(bary@transformed)
 d=np.dot(case['dirs'][0],normal);response=max((d+.12)/1.12,0)if row['primaryWrapPresent']else max(d,0)
 light=response*np.array(case['colors'][0])
 for n in range(1,row['directionalCount']):light+=max(np.dot(case['dirs'][n],normal),0)*np.array(case['colors'][n])
 color=np.array(case['ambient'])*[.7,.6,.8]*.94+case['emissive']+light*[.8,.65,.75]
 if row['colorShoulderPresent']:
  h=np.maximum(color-.75,0);color=np.clip(np.minimum(color,.75)+h/(1+1.6*h),0,1)
 else:color=np.clip(color,0,1)
 alpha=float(bary@np.clip(case['alphaScale']*ALPHAS,0,1))
 if row['textured']:color*=np.array([96,144,200])/255;alpha*=112/255
 if row['fogFlag']and case['fog']:color=color*.08+np.array([.12,.18,.23])*.92
 if row['alphaFlag']:alpha*=.65
 return np.array([*color,alpha])*255

def main():
 manifest_path=OUT/'candidate-manifest.json';manifest=json.loads(manifest_path.read_text('utf8'))
 for path,pin in manifest['sourceBinding'].items():assert sha(W/path)==pin
 rows=[];failure=None;gpu=GPU();scalar_checks=0;worst=0.;visuals={};checks=[]
 try:
  unique={}
  for row in manifest['profiles']:
   key=(row['stages']['before.vertex']['sha256'],row['stages']['before.fragment']['sha256']);unique.setdefault(key,row)
  assert len(unique)==60
  for index,row in enumerate(unique.values()):
   programs=[]
   for stage in ('before','after'):
    v=(W/row['stages'][stage+'.vertex']['path']).read_bytes();f=(W/row['stages'][stage+'.fragment']['path']).read_bytes()
    assert hashlib.sha256(v).hexdigest()==row['stages'][stage+'.vertex']['sha256']
    assert hashlib.sha256(f).hexdigest()==row['stages'][stage+'.fragment']['sha256'];programs.append(gpu.program(v,f))
   metadata=[gpu.metadata(p)for p in programs];assert metadata[0]==metadata[1],(row['name'],'reflection',metadata)
   profiles=[]
   for name,case in cases():
    before=gpu.draw(programs[0],row,case);after=gpu.draw(programs[1],row,case)
    assert np.array_equal(before[:,:,3],after[:,:,3]),(row['name'],name,'alpha bytes')
    errors=[]
    for x,y,bary in POINTS:
     expected=oracle(row,case,bary);error=np.abs(after[y,x].astype(float)-expected);worst=max(worst,float(error.max()));scalar_checks+=4
     assert error.max()<=3.0,(row['name'],name,(x,y),after[y,x].tolist(),expected.tolist(),error.tolist())
     errors.append(float(error.max()))
    if name in ('constant-normal','all-lights-off','emissive-only'):
     # Identity object transform means constant-normal original and new math agree.
     assert int(np.max(np.abs(before.astype(int)-after.astype(int))))<=1,(row['name'],name,'constant reference')
    profiles.append({'name':name,'maxOracleByteError':max(errors),'alphaByteExact':True})
    if row['flags']=='0x2022'and row['GameQualityControlled']==3 and name=='curved':
     for variant,pixels in (('before',before),('after',after)):
      path=OUT/('matte-curved-'+variant+'.png');Image.fromarray(np.flipud(pixels),'RGBA').save(path);visuals[variant]=bind(path)
     visuals['centerBeforeRGBA']=before[POINTS[0][1],POINTS[0][0]].tolist();visuals['centerAfterRGBA']=after[POINTS[0][1],POINTS[0][0]].tolist()
   rows.append({'name':row['name'],'metadataPreserved':True,'varyingVectors':row['varyingVectors'],'cases':profiles})
   for p in programs:gpu.delete(p)
   if index%10==9:print('actualGPU',index+1,'/60, worst byteerror',worst,flush=True)
 except BaseException as error:failure=repr(error)
 finally:gpu.close()
 report={'schema':'rrp-matte-independent-host-GLES-oracle-v1','status':'passed'if failure is None else'failed','createdUTC':datetime.now(timezone.utc).isoformat(),
  'failure':failure,'actualGLVersion':gpu.c.version,'renderer':gpu.c.renderer,'requestedGLES':3,'actualES2DriverQualified':False,
  'profileCountCompleted':len(rows),'expectedUniqueProfiles':60,'profiles':rows,'scalarOracleComparisons':scalar_checks,'maximumOracleByteError':worst,
  'visuals':visuals,'sourceBinding':{Path(__file__).resolve().relative_to(W).as_posix():sha(Path(__file__)),HELPER.relative_to(W).as_posix():sha(HELPER)},
  'artifactBinding':{'actualCPPCandidates':bind(manifest_path)},'AVDStarted':False,'actualGame':False,'physicalPhone':False,
  'reference':'Independent double-precision inverse-transpose via numpy inverse, per-vertex normalization/interpolated normal, native per-profile primary wrap/secondary Lambert/material/ambient/emissive/shoulder, unchanged texture/fog/alpha order.',
  'limits':['Host Intel ANGLE actual reported API only; no physical Android/ES2 driver, liveGame or FPS.',
   'Controlled triangle geometry and constant RGBA full-mip texture; no actual world material-frequency or authored-model coverage claim.',
   'CPU/RGBA8 oracle tolerance3byte accommodates ESSL precision/UNORM rounding; baseline-to-candidate alpha must remain byte-exact.']}
 for path,pin in manifest['sourceBinding'].items():assert sha(W/path)==pin
 target=OUT/'gpu-oracle-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'report':bind(target),'status':report['status'],'failure':failure,'profiles':len(rows),'scalarChecks':scalar_checks,'worst':worst}),flush=True)
 return 0 if failure is None else 1
if __name__=='__main__':raise SystemExit(main())
