"""Real host ANGLE sampler state + projective minification, no Game/AVD."""
from pathlib import Path
import ctypes as C,hashlib,json,math,shutil,sys
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
from host_egl import Context,ROOT,WS,ANGLE,sha
from core_ffi import Api,Result,REASONS,load,ptr,apply
U=C.c_uint;I=C.c_int;F=C.c_float;P=C.c_void_p
class GL:
 def __init__(self,major=3):
  self.c=Context(256,256,major);self.major=major
  defs={'glCreateShader':(U,[U]),'glShaderSource':(None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)]),'glCompileShader':(None,[U]),'glGetShaderiv':(None,[U,U,C.POINTER(I)]),'glGetShaderInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glCreateProgram':(U,[]),'glAttachShader':(None,[U,U]),'glBindAttribLocation':(None,[U,U,C.c_char_p]),'glLinkProgram':(None,[U]),'glGetProgramiv':(None,[U,U,C.POINTER(I)]),'glGetProgramInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glGetUniformLocation':(I,[U,C.c_char_p]),'glUniform1i':(None,[I,I]),'glUniform1f':(None,[I,F]),'glGenBuffers':(None,[I,C.POINTER(U)]),'glBindBuffer':(None,[U,U]),'glBufferData':(None,[U,C.c_ssize_t,P,U]),'glEnableVertexAttribArray':(None,[U]),'glVertexAttribPointer':(None,[U,I,U,U,I,P]),'glGenTextures':(None,[I,C.POINTER(U)]),'glActiveTexture':(None,[U]),'glBindTexture':(None,[U,U]),'glTexImage2D':(None,[U,I,I,I,I,I,U,U,P]),'glTexParameteri':(None,[U,U,I]),'glTexParameterf':(None,[U,U,F]),'glGetTexParameterfv':(None,[U,U,C.POINTER(F)]),'glGetTexParameteriv':(None,[U,U,C.POINTER(I)]),'glGenerateMipmap':(None,[U]),'glGetFloatv':(None,[U,C.POINTER(F)]),'glGetIntegerv':(None,[U,C.POINTER(I)]),'glViewport':(None,[I,I,I,I]),'glDisable':(None,[U]),'glClearColor':(None,[F,F,F,F]),'glClear':(None,[U]),'glUseProgram':(None,[U]),'glDrawArrays':(None,[U,I,I]),'glFinish':(None,[]),'glReadPixels':(None,[I,I,I,I,U,U,P]),'glGetError':(U,[]),'glGetString':(P,[U]),'glGenFramebuffers':(None,[I,C.POINTER(U)]),'glBindFramebuffer':(None,[U,U]),'glFramebufferTexture2D':(None,[U,U,U,U,I]),'glCheckFramebufferStatus':(U,[U]),'glDeleteFramebuffers':(None,[I,C.POINTER(U)]),'glGenSamplers':(None,[I,C.POINTER(U)]),'glBindSampler':(None,[U,U]),'glDeleteSamplers':(None,[I,C.POINTER(U)]),'glDeleteShader':(None,[U]),'glDeleteProgram':(None,[U]),'glDeleteBuffers':(None,[I,C.POINTER(U)]),'glDeleteTextures':(None,[I,C.POINTER(U)])}
  self.g={n:self.c.fn(n,r,a)for n,(r,a)in defs.items()};self.textures=[];self.buffers=[];self.programs=[];self.fbos=[];self.checks=[]
  self.dll,self.core=load();eglctx=self.c.egl.eglGetCurrentContext;eglctx.restype=P;eglctx.argtypes=[]
  self.api=Api(*(ptr(x)for x in(self.g['glTexParameteri'],self.g['glTexParameterf'],self.g['glGetString'],self.g['glGetFloatv'],self.g['glGetIntegerv'],eglctx,self.g['glGetTexParameterfv'])))
 def call(self,n,*a):return self.g[n](*a)
 def check(self,name,value,detail=None):
  self.checks.append({'name':name,'passed':bool(value),'detail':detail});assert value,(name,detail)
 def integer(self,token):
  v=I();self.call('glGetIntegerv',token,C.byref(v));return v.value
 def texfloat(self,token=0x84fe):
  v=F();self.call('glGetTexParameterfv',0xde1,token,C.byref(v));return v.value
 def snapshot(self):
  r={n:self.integer(t)for n,t in(('active',0x84e0),('texture',0x8069),('program',0x8b8d),('FBO',0x8ca6),('arraybuffer',0x8894))}
  if self.major>=3:r['sampler']=self.integer(0x8919)
  for n,t in(('min',0x2801),('mag',0x2800),('wrapS',0x2802),('wrapT',0x2803)):
   v=I();self.call('glGetTexParameteriv',0xde1,t,C.byref(v));r[n]=v.value
  return r
 def texture(self,a):
  a=np.ascontiguousarray(a,dtype=np.uint8);v=U();self.call('glGenTextures',1,C.byref(v));self.textures.append(v);self.call('glBindTexture',0xde1,v.value);self.call('glTexImage2D',0xde1,0,0x1908,a.shape[1],a.shape[0],0,0x1908,0x1401,P(a.ctypes.data));self.call('glTexParameteri',0xde1,0x2800,0x2601);self.call('glTexParameteri',0xde1,0x2802,0x2901);self.call('glTexParameteri',0xde1,0x2803,0x2901);self.call('glGenerateMipmap',0xde1);self.call('glTexParameteri',0xde1,0x2801,0x2703);return v.value
 def target(self,w,h):
  t=U();f=U();self.call('glGenTextures',1,C.byref(t));self.textures.append(t);self.call('glBindTexture',0xde1,t.value);self.call('glTexImage2D',0xde1,0,0x1908,w,h,0,0x1908,0x1401,None);self.call('glTexParameteri',0xde1,0x2801,0x2600);self.call('glTexParameteri',0xde1,0x2800,0x2600);self.call('glGenFramebuffers',1,C.byref(f));self.fbos.append(f);self.call('glBindFramebuffer',0x8d40,f.value);self.call('glFramebufferTexture2D',0x8d40,0x8ce0,0xde1,t.value,0);self.check('FBO complete '+str(w),self.call('glCheckFramebufferStatus',0x8d40)==0x8cd5);return f.value
 def program(self):
  vs=b'attribute highp vec2 Position; varying highp vec2 screen; void main(){screen=Position;gl_Position=vec4(Position,0.,1.);}'
  fs=b'precision highp float; varying highp vec2 screen;uniform sampler2D Diffuse;uniform float tilt;uniform float repeatCount;void main(){float q=1.0+tilt*screen.y; vec2 uv=(screen*.5+.5)*repeatCount/q;gl_FragColor=texture2D(Diffuse,uv);}'
  shaders=[]
  for kind,src in((0x8b31,vs),(0x8b30,fs)):
   s=self.call('glCreateShader',kind);b=C.c_char_p(src);length=I(len(src));self.call('glShaderSource',s,1,C.byref(b),C.byref(length));self.call('glCompileShader',s);ok=I();self.call('glGetShaderiv',s,0x8b81,C.byref(ok));log=C.create_string_buffer(8192);self.call('glGetShaderInfoLog',s,len(log),None,log);self.check('shader compiled '+str(kind),ok.value==1,log.value.decode());shaders.append(s)
  p=self.call('glCreateProgram')
  for s in shaders:self.call('glAttachShader',p,s)
  self.call('glBindAttribLocation',p,0,b'Position');self.call('glLinkProgram',p);ok=I();self.call('glGetProgramiv',p,0x8b82,C.byref(ok));self.check('program linked',ok.value==1)
  for s in shaders:self.call('glDeleteShader',s)
  self.programs.append(p);return p,{'vertexSHA256':hashlib.sha256(vs).hexdigest(),'fragmentSHA256':hashlib.sha256(fs).hexdigest()}
 def draw(self,program,texture,fbo,size,tilt,repeat,aniso):
  self.call('glBindFramebuffer',0x8d40,fbo);self.call('glViewport',0,0,size,size)
  for token in(0xbe2,0xb71,0xbd0,0xb44,0xc11):self.call('glDisable',token)
  self.call('glUseProgram',program);self.call('glActiveTexture',0x84c0);self.call('glBindTexture',0xde1,texture);self.call('glTexParameterf',0xde1,0x84fe,1)
  if aniso>1:
   out=apply(self.core,self.api);self.check('quality draw activated through compiled core',out.reason==0 and self.texfloat()==aniso,REASONS[out.reason])
  self.call('glUniform1i',self.call('glGetUniformLocation',program,b'Diffuse'),0);self.call('glUniform1f',self.call('glGetUniformLocation',program,b'tilt'),tilt);self.call('glUniform1f',self.call('glGetUniformLocation',program,b'repeatCount'),repeat)
  self.call('glDrawArrays',4,0,6);self.call('glFinish');pixels=np.empty((size,size,4),dtype=np.uint8);self.call('glReadPixels',0,0,size,size,0x1908,0x1401,P(pixels.ctypes.data));self.check('draw no GL error',self.call('glGetError')==0);return pixels
 def close(self):
  self.call('glUseProgram',0);self.call('glBindFramebuffer',0x8d40,0)
  for p in self.programs:self.call('glDeleteProgram',p)
  for p in self.buffers:self.call('glDeleteBuffers',1,C.byref(p))
  for p in self.fbos:self.call('glDeleteFramebuffers',1,C.byref(p))
  for p in self.textures:self.call('glDeleteTextures',1,C.byref(p))
  self.c.close()
def main():
 major=int(sys.argv[1])if len(sys.argv)>1 else 3
 reserveBefore=shutil.disk_usage(WS).free;r=GL(major);r.check('actual requested ESmajor',r.c.version.startswith('OpenGL ES '+str(major)+'.'));r.check('actual EXT exact token','GL_EXT_texture_filter_anisotropic'in r.c.extensions.split());maximum=F();r.call('glGetFloatv',0x84ff,C.byref(maximum));r.check('driver MAX >= 2',maximum.value>=2)
 yy,xx=np.mgrid[0:512,0:512];pattern=np.empty((512,512,4),dtype=np.uint8)
 # Three independent authored analytic frequency bands, no replacement shader.
 pattern[:,:,0]=np.where((xx//4)%2,230,25);pattern[:,:,1]=np.where((yy//8)%2,220,35);pattern[:,:,2]=np.where(((xx+yy)//16)%2,210,45);pattern[:,:,3]=255
 tex=r.texture(pattern);p,sources=r.program();r.call('glUseProgram',p)
 v=np.array([-1,-1,1,-1,1,1,-1,-1,1,1,-1,1],dtype='<f4');buffer=U();r.call('glGenBuffers',1,C.byref(buffer));r.buffers.append(buffer);r.call('glBindBuffer',0x8892,buffer.value);r.call('glBufferData',0x8892,v.nbytes,P(v.ctypes.data),0x88e4);r.call('glEnableVertexAttribArray',0);r.call('glVertexAttribPointer',0,2,0x1406,0,8,None)
 low=r.target(256,256);high=r.target(1024,1024);r.call('glActiveTexture',0x84c5);r.call('glBindTexture',0xde1,tex);r.call('glTexParameterf',0xde1,0x84fe,1);before=r.snapshot();out=apply(r.core,r.api);after=r.snapshot();r.check('compiled core applied on actual GL',out.reason==0,REASONS[out.reason]);r.check('actual GL anisotropy=4 or cap',r.texfloat()==min(4,maximum.value));r.check('unrelated state unchanged',before==after,{'before':before,'after':after});r.check('query and setter no GL errors',r.call('glGetError')==0)
 out=apply(r.core,r.api);r.check('already4 is no-op',out.reason==11)
 r.call('glTexParameterf',0xde1,0x84fe,8);out=apply(r.core,r.api);r.check('existing8 preserved',out.reason==11 and r.texfloat()==8)
 if major>=3:
  sampler=U();r.call('glGenSamplers',1,C.byref(sampler));r.call('glBindSampler',5,sampler.value);r.call('glTexParameterf',0xde1,0x84fe,1);out=apply(r.core,r.api);r.check('bound ES3 sampler skip actual GL',out.reason==9 and r.texfloat()==1);r.call('glBindSampler',5,0);r.call('glDeleteSamplers',1,C.byref(sampler))
 apply(r.core,r.api);out=apply(r.core,r.api,value=0x2601);r.check('mip-trigger persistent after nonmip',out.reason==2 and r.texfloat()==4);r.call('glTexParameteri',0xde1,0x2801,0x2703)
 # Deliberately pending invalid-enum: the core must neither drain nor add errors.
 r.call('glBindTexture',0xffffffff,0);out=apply(r.core,r.api);r.check('pending error retained',r.call('glGetError')==0x500);r.check('no additional error',r.call('glGetError')==0)
 views=[]
 for name,tilt,repeat in(('oblique-medium',.75,4.),('oblique-steep',.88,2.),('oblique-distance',.6,8.)):
  a=r.draw(p,tex,low,256,tilt,repeat,1);b=r.draw(p,tex,low,256,tilt,repeat,4);hi=r.draw(p,tex,high,1024,tilt,repeat,1)
  ref=hi.astype(np.float64).reshape(256,4,256,4,4).mean(axis=(1,3));mask=np.ones((256,256),dtype=bool);mask[:4]=False;mask[-4:]=False;mask[:,:4]=False;mask[:,-4:]=False
  errorA=float(np.sqrt(np.mean((a[:,:,:3][mask].astype(float)-ref[:,:,:3][mask])**2)));errorB=float(np.sqrt(np.mean((b[:,:,:3][mask].astype(float)-ref[:,:,:3][mask])**2)))
  r.check(name+' error improves vs4x spatial GPU reference',errorB<errorA,{'beforeRMSE':errorA,'afterRMSE':errorB})
  files={}
  for label,pixels in(('isotropic',a),('anisotropic4',b),('supersampled-reference',np.rint(ref).astype(np.uint8))):
   path=ROOT/(name+'-'+label+'-es'+str(major)+'.png');Image.fromarray(np.flipud(pixels),'RGBA').save(path);files[label]={'path':path.name,'sha256':sha(path),'rgbaSHA256':hashlib.sha256(pixels.tobytes()).hexdigest()}
  r.check(name+' alpha byteexact',np.array_equal(a[:,:,3],b[:,:,3]));views.append({'name':name,'projectiveQ':'1+tilt*screenY','tilt':tilt,'repeatCount':repeat,'beforeRMSEByte':errorA,'afterRMSEByte':errorB,'reference':'same GL texture/shader,1x aniso,4x resolution per axis,16sample box downsample; edge4px excluded','files':files})
 # Exact texel-center full-resolution flat image, separately documented UI-like control.
 flat=np.ascontiguousarray(pattern[::2,::2]);flatTex=r.texture(flat);a=r.draw(p,flatTex,low,256,0,1,1);b=r.draw(p,flatTex,low,256,0,1,4);r.check('flat fullres texel-center control byteexact',np.array_equal(a,b))
 bits={n:r.integer(t)for n,t in(('red',0xd52),('green',0xd53),('blue',0xd54),('alpha',0xd55))}
 report={'schema':'rrp-late-sampler-actual-host-gl-v1','passed':True,'checks':len(r.checks),'assertions':r.checks,'requestedGLES':major,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'EGLVersion':r.c.eglVersion,'extensionExactToken':True,'MAX_TEXTURE_MAX_ANISOTROPY_EXT':maximum.value,'requestedOwnLimit':4,'framebufferBits':bits,'samplerStatePersistence':True,'allUIUnchangedClaim':False,'physicalGameFrame':False,'physicalPhoneFPSMeasured':False,'AVDStarted':False,'views':views,'shaderSources':sources,'sourceSHA256':sha(Path(__file__)),'coreDLL_SHA256':sha(ROOT/'sampler_test.dll'),'coreBuildReportSHA256':sha(ROOT/'build-report.json'),'hostEGLSourceSHA256':sha(ROOT/'host_egl.py'),'reserveBeforeBytes':reserveBefore}
 r.close();report['reserveAfterBytes']=shutil.disk_usage(WS).free;report['outputFolderBytes']=sum(x.stat().st_size for x in ROOT.rglob('*')if x.is_file());assert report['outputFolderBytes']<=20*1024*1024 and report['reserveAfterBytes']>=600*1024*1024
 (ROOT/('host-gl-report-es'+str(major)+'.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in('assertions','views')}))
if __name__=='__main__':main()
