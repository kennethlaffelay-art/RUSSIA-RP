"""Independent real-texture hardware anisotropy versus supersampled GPU reference."""
import pathlib,sys,ctypes as C,json,hashlib,math,datetime,shutil,importlib.util
import numpy as np
from PIL import Image
from host_egl import Context,ROOT,WS
from native_policy import Policy,sha,U,I,F,P,CORE
RECORD=WS/'work/engine-upgrade-20261208/assets/records-opaque/r7s_494b289f837eb7780001.record'
RECORD_SHA='93fc2389e9e0c2e5382fe36840056719e9a60dcadf2af261192fa012cc352e02'
TEXHELPER=WS/'work/engine-upgrade-20261208/assets/texture_mips.py';spec=importlib.util.spec_from_file_location('independent_mip_loader',TEXHELPER);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class GPU:
 def __init__(self):
  self.c=Context(16,16,3);self.policy=Policy(self.c);self.g={};self.ts=[];self.fs=[];self.bs=[];self.ps=[]
  defs={'glCreateShader':(U,[U]),'glShaderSource':(None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)]),'glCompileShader':(None,[U]),'glGetShaderiv':(None,[U,U,C.POINTER(I)]),'glGetShaderInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glCreateProgram':(U,[]),'glAttachShader':(None,[U,U]),'glBindAttribLocation':(None,[U,U,C.c_char_p]),'glLinkProgram':(None,[U]),'glGetProgramiv':(None,[U,U,C.POINTER(I)]),'glDeleteShader':(None,[U]),'glDeleteProgram':(None,[U]),'glGetUniformLocation':(I,[U,C.c_char_p]),'glUniformMatrix4fv':(None,[I,I,U,P]),'glUniform1i':(None,[I,I]),'glGenBuffers':(None,[I,C.POINTER(U)]),'glBindBuffer':(None,[U,U]),'glBufferData':(None,[U,C.c_ssize_t,P,U]),'glEnableVertexAttribArray':(None,[U]),'glVertexAttribPointer':(None,[U,I,U,U,I,P]),'glGenTextures':(None,[I,C.POINTER(U)]),'glActiveTexture':(None,[U]),'glBindTexture':(None,[U,U]),'glTexImage2D':(None,[U,I,I,I,I,I,U,U,P]),'glCompressedTexImage2D':(None,[U,I,U,I,I,I,I,P]),'glGenerateMipmap':(None,[U]),'glGenFramebuffers':(None,[I,C.POINTER(U)]),'glBindFramebuffer':(None,[U,U]),'glFramebufferTexture2D':(None,[U,U,U,U,I]),'glCheckFramebufferStatus':(U,[U]),'glViewport':(None,[I,I,I,I]),'glDisable':(None,[U]),'glClearColor':(None,[F,F,F,F]),'glClear':(None,[U]),'glUseProgram':(None,[U]),'glDrawArrays':(None,[U,I,I]),'glFinish':(None,[]),'glReadPixels':(None,[I,I,I,I,U,U,P]),'glGetError':(U,[]),'glDeleteFramebuffers':(None,[I,C.POINTER(U)]),'glDeleteTextures':(None,[I,C.POINTER(U)]),'glDeleteBuffers':(None,[I,C.POINTER(U)])}
  for n,(r,a)in defs.items():self.g[n]=self.c.fn(n,r,a)
 def call(self,n,*a):return self.g[n](*a)
 def tex(self):t=U();self.call('glGenTextures',1,C.byref(t));self.ts.append(t);self.call('glBindTexture',0xde1,t.value);return t.value
 def configure(self,mip=True):
  for name,value in [(0x2801,0x2703 if mip else 0x2600),(0x2800,0x2601),(0x2802,0x2901),(0x2803,0x2901)]:self.policy.pi(0xde1,name,value)
 def record(self):
  assert sha(RECORD)==RECORD_SHA;p=m.parse_record(RECORD.read_bytes());assert p['format']==0x83f0 and p['width']==p['height']==512 and len(p['sizes'])==10;self.nativeBC1='GL_EXT_texture_compression_dxt1'in self.c.extensions.split()or'GL_EXT_texture_compression_s3tc'in self.c.extensions.split();t=self.tex();offset=0;uploads=[]
  for level,size in enumerate(p['sizes']):
   w=max(1,p['width']>>level);h=max(1,p['height']>>level);encoded=p['raw'][offset:offset+size];offset+=size
   if self.nativeBC1:
    b=C.create_string_buffer(encoded);self.call('glCompressedTexImage2D',0xde1,level,0x83f0,w,h,0,len(encoded),C.cast(b,P))
   else:
    rgba=np.ascontiguousarray(m.decode(p['format'],w,h,encoded));self.call('glTexImage2D',0xde1,level,0x8058,w,h,0,0x1908,0x1401,P(rgba.ctypes.data))
   uploads.append({'level':level,'width':w,'height':h,'encodedBytes':size,'encodedSHA256':hashlib.sha256(encoded).hexdigest()})
  self.configure();assert self.call('glGetError')==0;return t,uploads
 def rgba(self,a):
  a=np.ascontiguousarray(a,dtype=np.uint8);t=self.tex();self.call('glTexImage2D',0xde1,0,0x8058,a.shape[1],a.shape[0],0,0x1908,0x1401,P(a.ctypes.data));self.call('glGenerateMipmap',0xde1);self.configure();return t
 def target(self,size):
  self.tex();self.call('glTexImage2D',0xde1,0,0x8058,size,size,0,0x1908,0x1401,None);self.configure(False);f=U();self.call('glGenFramebuffers',1,C.byref(f));self.fs.append(f);self.call('glBindFramebuffer',0x8d40,f.value);self.call('glFramebufferTexture2D',0x8d40,0x8ce0,0xde1,self.ts[-1].value,0);assert self.call('glCheckFramebufferStatus',0x8d40)==0x8cd5;return f.value
 def program(self):
  self.vertex=b'attribute highp vec3 Position;attribute highp vec2 TexCoord;uniform highp mat4 Projection;varying highp vec2 uv;void main(){gl_Position=Projection*vec4(Position,1.);uv=TexCoord;}'
  self.fragment=b'precision highp float;uniform sampler2D Diffuse;varying highp vec2 uv;void main(){gl_FragColor=texture2D(Diffuse,uv);}'
  shaders=[]
  for kind,data in [(0x8b31,self.vertex),(0x8b30,self.fragment)]:
   sid=self.call('glCreateShader',kind);s=C.c_char_p(data);n=I(len(data));self.call('glShaderSource',sid,1,C.byref(s),C.byref(n));self.call('glCompileShader',sid);ok=I();self.call('glGetShaderiv',sid,0x8b81,C.byref(ok));log=C.create_string_buffer(8192);self.call('glGetShaderInfoLog',sid,len(log),None,log);assert ok.value==1,log.value.decode();shaders.append(sid)
  p=self.call('glCreateProgram');self.ps.append(p)
  for sid in shaders:self.call('glAttachShader',p,sid)
  self.call('glBindAttribLocation',p,0,b'Position');self.call('glBindAttribLocation',p,1,b'TexCoord');self.call('glLinkProgram',p);ok=I();self.call('glGetProgramiv',p,0x8b82,C.byref(ok));assert ok.value==1
  for sid in shaders:self.call('glDeleteShader',sid)
  b=U();self.call('glGenBuffers',1,C.byref(b));self.bs.append(b);self.buffer=b.value;return p
 def draw(self,p,t,fbo,size,vertices,projection,aniso):
  self.call('glBindFramebuffer',0x8d40,fbo);self.call('glViewport',0,0,size,size)
  for cap in [0xbe2,0xb71,0xbd0,0xb44,0xc11]:self.call('glDisable',cap)
  self.call('glClearColor',0,0,0,0);self.call('glClear',0x4000);self.call('glUseProgram',p);self.call('glActiveTexture',0x84c0);self.call('glBindTexture',0xde1,t);self.policy.pf(0xde1,0x84fe,1)
  if aniso>1:
   r=self.policy.run();assert r.reason==0 and r.requested==4 and r.binding==t and sum(e[0]=='augment'for e in self.policy.events)==1
  data=np.ascontiguousarray(vertices,dtype='<f4');proj=np.asarray(projection,dtype='<f4').flatten(order='F');self.call('glBindBuffer',0x8892,self.buffer);self.call('glBufferData',0x8892,data.nbytes,P(data.ctypes.data),0x88e4);self.call('glEnableVertexAttribArray',0);self.call('glEnableVertexAttribArray',1);self.call('glVertexAttribPointer',0,3,0x1406,0,20,None);self.call('glVertexAttribPointer',1,2,0x1406,0,20,P(12));self.call('glUniformMatrix4fv',self.call('glGetUniformLocation',p,b'Projection'),1,0,P(proj.ctypes.data));self.call('glUniform1i',self.call('glGetUniformLocation',p,b'Diffuse'),0);self.call('glDrawArrays',4,0,6);self.call('glFinish');pixels=np.empty((size,size,4),dtype=np.uint8);self.call('glReadPixels',0,0,size,size,0x1908,0x1401,P(pixels.ctypes.data));assert self.call('glGetError')==0;return pixels
 def close(self):
  self.call('glUseProgram',0);self.call('glBindFramebuffer',0x8d40,0)
  for p in self.ps:self.call('glDeleteProgram',p)
  for x in self.fs:self.call('glDeleteFramebuffers',1,C.byref(x))
  for x in self.bs:self.call('glDeleteBuffers',1,C.byref(x))
  for x in self.ts:self.call('glDeleteTextures',1,C.byref(x))
  self.c.close()
def plane(height,near,far,repeat,rotation):
 points=[[-3,-height,-near,0,0],[3,-height,-near,repeat,0],[3,-height,-far,repeat,repeat*2],[-3,-height,-near,0,0],[3,-height,-far,repeat,repeat*2],[-3,-height,-far,0,repeat*2]];v=np.array(points);c,s=math.cos(rotation),math.sin(rotation);v[:,:3]=v[:,:3]@np.array([[c,0,s],[0,1,0],[-s,0,c]]).T;return v
def projection():
 n,f=.2,64.;v=1/math.tan(math.pi/6);return [[v,0,0,0],[0,v,0,0],[0,0,(f+n)/(n-f),2*f*n/(n-f)],[0,0,-1,0]]
def down(a,factor):return a.reshape(128,factor,128,factor,4).mean(axis=(1,3))
def rms(a,b,mask):return float(np.sqrt(np.mean((a[:,:,:3][mask].astype(float)-b[:,:,:3][mask])**2)))
def main():
 r=GPU();failure=None;views=[];controls=[]
 try:
  assert 'GL_EXT_texture_filter_anisotropic'in r.c.extensions.split();texture,uploads=r.record();program=r.program();low=r.target(128);ref4=r.target(512);ref8=r.target(1024)
  for label,args in [('near',(1.,1.5,12.,3.,0.)),('oblique',(.7,1.7,14.,2.,.18)),('distance',(1.3,2.,18.,4.,-.12))]:
   v=plane(*args);a=r.draw(program,texture,low,128,v,projection(),1);b=r.draw(program,texture,low,128,v,projection(),4);hi4=r.draw(program,texture,ref4,512,v,projection(),1);hi8=r.draw(program,texture,ref8,1024,v,projection(),1);d4=down(hi4,4);d8=down(hi8,8);mask=(d4[:,:,3]>=254.999)&(d8[:,:,3]>=254.999)&(a[:,:,3]==255)&(b[:,:,3]==255);mask[:2]=False;mask[-2:]=False;mask[:,:2]=False;mask[:,-2:]=False;assert mask.sum()>500;before=rms(a,d8,mask);after=rms(b,d8,mask);convergence=rms(d4,d8,mask);files={}
   for variant,pixels in [('isotropic',a),('core4x',b),('reference8x',np.rint(d8).astype(np.uint8))]:
    out=ROOT/(label+'-'+variant+'.png');Image.fromarray(np.flipud(pixels),'RGBA').save(out);files[variant]={'file':out.name,'sha256':sha(out),'rawRGBA_SHA256':hashlib.sha256(pixels.tobytes()).hexdigest()}
   views.append({'name':label,'planeParametersHeightNearFarRepeatYaw':args,'ROI_pixels':int(mask.sum()),'isotropicRMSEByte':before,'core4xRMSEByte':after,'reference4xVs8xRMSEByte':convergence,'improvementGreaterThanReferenceDifference':before-after>convergence,'files':files});assert np.array_equal(a[:,:,3],b[:,:,3]);assert after<before,(label,before,after,convergence)
  # Independent constant-RGBA alpha control and pixel-center UI-like RGBA icon.
  flat=np.zeros((32,32,4),np.uint8);flat[:]=[35,80,120,127];constant=r.rgba(flat);q=np.array([[-1,-1,0,0,0],[1,-1,0,1,0],[1,1,0,1,1],[-1,-1,0,0,0],[1,1,0,1,1],[-1,1,0,0,1]],dtype=float);identity=np.eye(4);a=r.draw(program,constant,low,128,q,identity,1);b=r.draw(program,constant,low,128,q,identity,4);assert np.array_equal(a,b);controls.append('constant RGBA including alpha127 byte-exact')
  yy,xx=np.mgrid[:128,:128];icon=np.empty((128,128,4),np.uint8);icon[:,:,:3]=[220,150,60];icon[:,:,3]=np.where((xx//8+yy//8)%2,0,255);t=r.rgba(icon);a=r.draw(program,t,low,128,q,identity,1);b=r.draw(program,t,low,128,q,identity,4);assert np.array_equal(a,b);controls.append('pixel-center1to1 RGBA alpha-checker icon byte-exact; not allUI claim')
 except BaseException as e:failure=repr(e)
 finally:r.close()
 r.policy.unchanged();report={'schema':'rrp-late-independent-realtexture-anisotropy-quality-v1','status':'passed'if failure is None else'failed','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'failure':failure,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'nativeCompressedBC1Uploaded':r.nativeBC1,'productionTextureRecord':{'path':str(RECORD.relative_to(WS)),'sha256':RECORD_SHA},'productionMipUploads':uploads,'lowResolution':[128,128],'referenceResolutions':[[512,512],[1024,1024]],'reference':'Independently implemented real3D perspective-correct plane; same hardware texture/shader at1x anisotropy,4x and8x linear resolution box resolved; common fully coveredROI only. No shader approximation of anisotropy.','hardwareAnisotropyActivation':'Compiled core resets from1 and invokes actualEXT TexParameterf through nativeAPI; no direct4x setter in fixture.','views':views,'controls':controls,'shaderSources':{'vertex':r.vertex.decode(),'fragment':r.fragment.decode()},'coreDLL_SHA256':sha(CORE/'sampler_test.dll'),'coreSourcePins':r.policy.pins,'sourceSHA256':sha(pathlib.Path(__file__)),'nativeFFISHA256':sha(ROOT/'native_policy.py'),'assetLoaderSHA256':sha(TEXHELPER),'limits':['Actual host Intel ANGLE GLES3 only; no physicalAndroid/ARMGPU,Game orFPS qualification.','Supersampled GPU box reference approximates the pixel footprint and is not an implementation-independent ideal EWA oracle;4x/8x convergence is reported.','Quality varies by texture,footprint anddriver; not a guarantee of sharper output in every scene or no UI changes.','Alpha byte equality is tested for this opaque production plane and two controlled flat/pixel-center cases only.'],'AVDStarted':False,'GameStarted':False,'physicalPhoneFPSMeasured':False,'hostReserveAfterBytes':shutil.disk_usage(ROOT).free};out=ROOT/'quality-verification.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'failure':failure,'nativeBC1':r.nativeBC1,'views':views,'controls':controls}));return 0 if failure is None else 1
if __name__=='__main__':raise SystemExit(main())
