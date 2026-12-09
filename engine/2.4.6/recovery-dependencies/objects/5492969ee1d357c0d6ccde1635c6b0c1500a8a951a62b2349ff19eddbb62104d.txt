"""Independent actual-driver delta oracle for source-bound secondary specular V3."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,importlib.util,json,math,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1];INPUT=R/'research/headlight-feasibility'
BASE=R/'validation/matte-independent/gpu_oracle.py'
s=importlib.util.spec_from_file_location('reviewed_matte_gl_plumbing',BASE);base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
U=base.U;I=base.I;F=base.F;P=base.P;SIZE=128
POSITIONS=np.array([[-.95,-.95,0],[.95,-.95,0],[0,.95,0]],float)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def unit(x):
 a=np.asarray(x,float);n=np.linalg.norm(a,axis=-1,keepdims=True);return np.divide(a,n,out=np.zeros_like(a),where=n>0)
def reflect(v,n):return v-2*np.dot(v,n)*n
class GPU(base.GPU):
 def __init__(self):
  super().__init__();self.env=U();self('glGenTextures',1,C.byref(self.env))
  self.g['glEnable']=self.c.fn('glEnable',None,[U]);self.g['glBlendFuncSeparate']=self.c.fn('glBlendFuncSeparate',None,[U,U,U,U])
  for texture,rgba in((self.texture,[86,106,134,192]),(self.env,[30,40,50,255])):
   self('glBindTexture',0xde1,texture.value)
   for level,size in enumerate((4,2,1)):
    a=np.full((size,size,4),rgba,np.uint8);self('glTexImage2D',0xde1,level,0x1908,size,size,0,0x1908,0x1401,P(a.ctypes.data))
   for name,value in((0x2801,0x2703),(0x2800,0x2600),(0x2802,0x812f),(0x2803,0x812f)):self('glTexParameteri',0xde1,name,value)
 def program(self,v,f):
  shaders=[]
  for kind,text in((0x8b31,v),(0x8b30,f)):
   shader=self('glCreateShader',kind);raw=C.c_char_p(text);length=I(len(text));self('glShaderSource',shader,1,C.byref(raw),C.byref(length));self('glCompileShader',shader)
   ok=I();self('glGetShaderiv',shader,0x8b81,C.byref(ok));log=C.create_string_buffer(8192);self('glGetShaderInfoLog',shader,len(log),None,log);assert ok.value,log.value.decode();shaders.append(shader)
  p=self('glCreateProgram');self.programs.append(p)
  for shader in shaders:self('glAttachShader',p,shader)
  for i,name in enumerate((b'Position',b'Normal',b'GlobalColor',b'TexCoord0',b'BoneWeight',b'BoneIndices')):self('glBindAttribLocation',p,i,name)
  self('glLinkProgram',p);ok=I();self('glGetProgramiv',p,0x8b82,C.byref(ok));log=C.create_string_buffer(8192);self('glGetProgramInfoLog',p,len(log),None,log);assert ok.value,log.value.decode()
  for shader in shaders:self('glDeleteShader',shader)
  return p
 def draw(self,p,row,case,vertices=None):
  self('glViewport',0,0,SIZE,SIZE)
  for cap in(0xbe2,0xb71,0xbd0,0xb44,0xc11):self('glDisable',cap)
  if case['blend']!='off':
   self('glEnable',0xbe2);self('glBlendFuncSeparate',0x302 if case['blend']=='standard'else 1,0x303,1,0x303)
  self('glClearColor',.07,.11,.13,.2);self('glClear',0x4000);self('glUseProgram',p)
  obj=case['obj'];proj=np.linalg.inv(obj)
  uniforms={'ObjMatrix':obj,'ViewMatrix':np.eye(4),'ProjMatrix':proj,'CameraPosition':[0,0,3.8],
   'AmbientLightColor':[.06,.07,.09],'MaterialAmbient':[1,1,1,case['alpha']],'MaterialDiffuse':[.18,.23,.27,1],'MaterialEmissive':[0,0,0,0],
   'EnvMapCoefficient':case['E'],'DirLightDirection':[-.2,.5,.84261498],'DirLightDiffuseColor':[.2,.22,.25],
   'DirBackLightDirection':[.04,-.1,-.168523],'DirLight2Direction':case['L2'],'DirLight2DiffuseColor':case['C2'],
   'DirLight3Direction':case['L3'],'DirLight3DiffuseColor':case['C3'],'FogDistances':[0,0,1]if case['fog']else[100,0,1],
   'FogColor':[.12,.15,.2],'AlphaModulate':case['alphaMod']}
  for name,value in uniforms.items():self.set(p,name,value)
  bones=np.tile(np.array([[1,0,0,0],[0,1,0,0],[0,0,1,0]],'<f4'),(32,1));location=self('glGetUniformLocation',p,b'Bones[0]')
  if location>=0:self('glUniform4fv',location,96,P(bones.ctypes.data))
  for unitnum,name,texture in((0,b'Diffuse',self.texture),(1,b'EnvMap',self.env)):
   self('glActiveTexture',0x84c0+unitnum);self('glBindTexture',0xde1,texture.value);self('glUniform1i',self('glGetUniformLocation',p,name),unitnum)
  if vertices is None:
   count=3;normals=np.tile(case['normal'],(3,1));color=np.tile([1,1,1,.9],(3,1));uv=np.array([[0,0],[1,0],[.5,1]])
   weights=[.1,.2,.3,.4]if row['fourWeights']else[.2,.3,.5,0]
   vertices=np.concatenate((POSITIONS,normals,color,uv,np.tile(weights,(3,1)),np.tile([28,29,30,31],(3,1))),axis=1).astype('<f4')
  vertices=np.ascontiguousarray(vertices,dtype='<f4');count=len(vertices)
  self('glBindBuffer',0x8892,self.buffer.value);self('glBufferData',0x8892,vertices.nbytes,P(vertices.ctypes.data),0x88e4)
  for i,n,offset in((0,3,0),(1,3,12),(2,4,24),(3,2,40),(4,4,48),(5,4,64)):
   self('glEnableVertexAttribArray',i);self('glVertexAttribPointer',i,n,0x1406,0,80,P(offset))
  self('glDrawArrays',4,0,count);self('glFinish');pixels=np.empty((SIZE,SIZE,4),np.uint8);self('glReadPixels',0,0,SIZE,SIZE,0x1908,0x1401,P(pixels.ctypes.data));assert self('glGetError')==0
  return pixels
 def close(self):self('glDeleteTextures',1,C.byref(self.env));super().close()
def cases():
 b={'normal':[0,0,1],'obj':np.eye(4),'alpha':1.,'alphaMod':1.,'E':.65,'L2':[.35,0,math.sqrt(1-.35**2)],'L3':[-.28,.16,math.sqrt(1-.28**2-.16**2)],'C2':[.9,.75,.55],'C3':[.35,.55,.9],'fog':False,'blend':'off'}
 o=[]
 def add(n,**k):o.append((n,{**b,**k}))
 add('nominal');add('zero-secondary',C2=[0,0,0],C3=[0,0,0]);add('zero-E',E=0.)
 for mode in('off','standard','premultiplied'):
  add('zero-alpha-'+mode,alpha=0.,blend=mode);add('half-alpha-'+mode,alpha=.5,blend=mode)
 add('zero-alphaMod',alphaMod=0.);add('zero-alphaMod-premultiplied',alphaMod=0.,blend='premultiplied')
 add('native-RGB1.5',C2=[1.5]*3,C3=[1.5]*3,E=1.)
 add('negative-RGB',C2=[-.3,0,-.8],C3=[0,-.2,0]);add('backfacing',normal=[0,0,-1])
 add('zero-normal',normal=[0,0,0]);add('negative-NdotL',L2=[0,0,-1],L3=[0,0,-1]);add('fog',fog=True)
 add('C3-zero',C3=[0,0,0]);add('zero-L2',L2=[0,0,0]);add('nonunit-secondary',L2=[0,0,1.4],L3=[0,0,.8])
 add('normal-matrix-nonuniform',normal=unit([.4,.2,.8]),obj=np.diag([1.2,.8,.9,1.]))
 add('normal-matrix-mirror',normal=unit([.4,.2,.8]),obj=np.diag([-1.,1.,1.,1.]))
 return o
def point_data(x,y,obj):
 pos=np.array([2*(x+.5)/SIZE-1,2*(y+.5)/SIZE-1,0.]);return(obj@np.r_[pos,1])[:3]
def independent_extra(row,case,x,y):
 n=unit(np.linalg.solve(case['obj'][:3,:3].T,np.asarray(case['normal'],float)));v=unit(point_data(x,y,case['obj'])-[0,0,3.8]);refl=reflect(v,n)
 extra=np.zeros(3)
 for j in range(2,row['lights']+1):
  light=np.asarray(case['L'+str(j)],float);color=np.maximum(case['C'+str(j)],0)
  w=np.clip(np.dot(n,light),0,1)*np.clip(np.dot(refl,light),0,1)**10;extra+=color*w/(1+w)
 alpha=np.clip(case['alpha']*.9,0,1)*(192/255 if row['textured'] else 1.)
 if row['alphaModulated']:alpha*=case['alphaMod']
 extra*=.25*np.clip(case['E'],0,1)*np.clip(alpha,0,1)
 if row['fogged']and case['fog']:extra*=.08
 if case['blend']=='standard':extra*=alpha
 return extra*255
def main():
 manifest_path=INPUT/'secondary-manifest.json';manifest=json.loads(manifest_path.read_text('utf8'));assert sha(manifest_path)=='3b31fa7cd6e57fcf429f54dfe0944db7d4b4b3318ed482175809f360e915db13'
 for path,pin in manifest['sourceSHA256'].items():assert sha(W/path)==pin,(path,'source pin')
 gpu=GPU();rows=[];failure=None;comparisons=0;worst=0.;visuals={};points=[(64,46),(54,52),(74,52),(64,64),(64,80)]
 try:
  for row0 in manifest['profiles']:
   sources={}
   for key,item in row0['stages'].items():
    p=INPUT/item['file'];assert sha(p)==item['sha256'];sources[key]=p.read_bytes()
   row={**row0,'textured':b'uniform sampler2D Diffuse;'in sources['baseline.fragment'],'fogged':b'Out_FogAmt'in sources['baseline.fragment'],'fourWeights':b'BoneWeight.w'in sources['baseline.vertex']}
   programs=[gpu.program(sources[p+'.vertex'],sources[p+'.fragment'])for p in('baseline','candidate')];assert gpu.metadata(programs[0])==gpu.metadata(programs[1]),(row['name'],'active metadata')
   cs=[]
   for name,case in cases():
    before=gpu.draw(programs[0],row,case);after=gpu.draw(programs[1],row,case);assert np.array_equal(before[:,:,3],after[:,:,3]),(row['name'],name,'alpha bytes')
    exact=name.startswith('zero-alpha-')or name in('zero-secondary','zero-E','backfacing','zero-normal','negative-NdotL','negative-RGB')or(name.startswith('zero-alphaMod')and row['alphaModulated'])
    if exact:assert np.array_equal(before,after),(row['name'],name,'zero term RGBA')
    errs=[]
    for x,y in points:
     source_extra=independent_extra(row,case,x,y);expected=np.minimum(before[y,x,:3].astype(float)+source_extra,255)-before[y,x,:3] if case['blend']=='off' else source_extra;actual=after[y,x,:3].astype(float)-before[y,x,:3];e=np.abs(actual-expected);comparisons+=3;worst=max(worst,float(e.max()));errs.append(float(e.max()))
     assert e.max()<=2.1,(row['name'],name,(x,y),actual.tolist(),expected.tolist(),e.tolist())
    cs.append({'name':name,'alphaByteExact':True,'zeroTermByteExact':True if exact else None,'maxDeltaOracleByteError':max(errs)})
    if row['index']==5 and name=='nominal':
     for variant,pixels in(('before',before),('after',after)):
      p=OUT/('planar-'+variant+'.png');Image.fromarray(np.flipud(pixels),'RGBA').save(p);visuals[variant]=bind(p)
   rows.append({'index':row['index'],'name':row['name'],'metadataPreserved':True,'cases':cs})
   for p in programs:gpu.delete(p)
   if len(rows)%10==0:print('profiles',len(rows),'worst',worst,flush=True)
 except BaseException as e:failure=repr(e)
 finally:gpu.close()
 for path,pin in manifest['sourceSHA256'].items():assert sha(W/path)==pin
 report={'schema':'rrp-secondary-independent-host-oracle-v1','status':'passed'if failure is None else'failed','createdUTC':datetime.now(timezone.utc).isoformat(),'failure':failure,'actualGLVersion':gpu.c.version,'renderer':gpu.c.renderer,'requestedGLES':3,'actualES2DriverQualified':False,'profilesCompleted':len(rows),'profilesExpected':76,'casesPerProfile':len(cases()),'scalarDeltaOracleComparisons':comparisons,'maximumOracleByteError':worst,'profiles':rows,'visuals':visuals,'sourceBinding':{p.relative_to(W).as_posix():sha(p)for p in(Path(__file__),BASE,BASE.parent/'host_egl.py')},'artifactBinding':{'nativeCPPInputs':bind(manifest_path),'sceneSpec':bind(INPUT/'scene-spec.json')},'ownedGLContextsClosed':True,'actualGame':False,'physicalPhone':False,'AndroidDriver':False,'AVDStarted':False,'limits':['Independent extra-term oracle compares actual source-bound candidate-minus-baseline RGB8, preserving original lowp/UNORM rounding; tolerance2.1bytes, zero-term and alpha require byte equality.','Planar controlled triangle, constant authored-independent textures, nonzero3/4bone weights with identity matrices and final valid bone indices; no animation/world frequency/positional-lamp/FPS claim.','This proof does not yet include curved-panel temporal witnesses or actual integrated runtime link ownership.']}
 target=OUT/'gpu-secondary-oracle.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'report':bind(target),'status':report['status'],'failure':failure,'profiles':len(rows),'worst':worst}),flush=True)
 return 0 if failure is None else 1
if __name__=='__main__':raise SystemExit(main())
