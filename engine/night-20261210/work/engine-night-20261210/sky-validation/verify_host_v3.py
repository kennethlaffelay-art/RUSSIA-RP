"""Independent host ANGLE sky/cloud pixels; no Android/Game or source changes."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,sys
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parent;W=R.parents[2]
OLD=W/'work/engine-sky-lab-20261209'
HELPER=W/'work/engine-late-20261208/sampler/host_egl.py'
spec=importlib.util.spec_from_file_location('rrp_owned_night_context',HELPER);egl=importlib.util.module_from_spec(spec);spec.loader.exec_module(egl)
def sha(b):return hashlib.sha256(b).hexdigest()
def f32(x):return np.asarray(x,np.float32).astype(np.float64)
def clamp(x):return np.clip(x,0.,1.)
def smooth(a,b,x):
 t=clamp((x-a)/(b-a));return t*t*(3.-2.*t)
def unit(v):
 a=np.asarray(v,np.float64);scale=np.max(np.abs(a),axis=-1,keepdims=True)
 scaled=a/scale;return scaled/np.sqrt(np.sum(scaled*scaled,axis=-1,keepdims=True))
class Renderer:
 def __init__(self):
  self.c=egl.Context(64,64,3);self.w=self.h=64;U=C.c_uint;I=C.c_int;P=C.c_void_p;F=C.c_float
  defs={'glCreateShader':(U,[U]),'glShaderSource':(None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)]),'glCompileShader':(None,[U]),'glGetShaderiv':(None,[U,U,C.POINTER(I)]),'glGetShaderInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glCreateProgram':(U,[]),'glAttachShader':(None,[U,U]),'glBindAttribLocation':(None,[U,U,C.c_char_p]),'glLinkProgram':(None,[U]),'glGetProgramiv':(None,[U,U,C.POINTER(I)]),'glGetProgramInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glGetActiveUniform':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetActiveAttrib':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetUniformLocation':(I,[U,C.c_char_p]),'glUniformMatrix4fv':(None,[I,I,U,P]),'glUniform4fv':(None,[I,I,P]),'glUniform1i':(None,[I,I]),'glGenBuffers':(None,[I,C.POINTER(U)]),'glBindBuffer':(None,[U,U]),'glBufferData':(None,[U,C.c_ssize_t,P,U]),'glEnableVertexAttribArray':(None,[U]),'glDisableVertexAttribArray':(None,[U]),'glVertexAttribPointer':(None,[U,I,U,U,I,P]),'glGenTextures':(None,[I,C.POINTER(U)]),'glActiveTexture':(None,[U]),'glBindTexture':(None,[U,U]),'glTexImage2D':(None,[U,I,I,I,I,I,U,U,P]),'glTexParameteri':(None,[U,U,I]),'glViewport':(None,[I,I,I,I]),'glEnable':(None,[U]),'glDisable':(None,[U]),'glClearColor':(None,[F,F,F,F]),'glClear':(None,[U]),'glBlendEquation':(None,[U]),'glBlendFuncSeparate':(None,[U,U,U,U]),'glUseProgram':(None,[U]),'glDrawArrays':(None,[U,I,I]),'glFinish':(None,[]),'glReadPixels':(None,[I,I,I,I,U,U,P]),'glGetError':(U,[]),'glGetIntegerv':(None,[U,C.POINTER(I)]),'glGetShaderPrecisionFormat':(None,[U,U,C.POINTER(I),C.POINTER(I)]),'glDeleteShader':(None,[U]),'glDeleteProgram':(None,[U]),'glDeleteBuffers':(None,[I,C.POINTER(U)]),'glDeleteTextures':(None,[I,C.POINTER(U)])}
  self.g={n:self.c.fn(n,t,args)for n,(t,args)in defs.items()};self.programs=[];self.buffers=[];self.textures=[];self.compiles=[];self.links=[]
  self.bits={}
  for n,t in(('red',0xd52),('green',0xd53),('blue',0xd54),('alpha',0xd55)):
   v=I();self.call('glGetIntegerv',t,C.byref(v));self.bits[n]=v.value
  assert set(self.bits.values())=={8}
  self.precision={}
  for n,t in(('lowp',0x8df0),('mediump',0x8df1),('highp',0x8df2)):
   q=(I*2)();v=I();self.call('glGetShaderPrecisionFormat',0x8b30,t,q,C.byref(v));self.precision[n]={'range':list(q),'bits':v.value}
  self.vbo=self.buffer(np.zeros((4,4),np.float32))
 def call(self,n,*args):return self.g[n](*args)
 def shader(self,t,raw):
  s=self.call('glCreateShader',t);p=C.c_char_p(raw);n=C.c_int(len(raw));self.call('glShaderSource',s,1,C.byref(p),C.byref(n));self.call('glCompileShader',s);ok=C.c_int();self.call('glGetShaderiv',s,0x8b81,C.byref(ok));log=C.create_string_buffer(8192);self.call('glGetShaderInfoLog',s,len(log),None,log);assert ok.value==1,log.value.decode();self.compiles.append({'sourceSHA256':sha(raw),'kind':t,'passed':True,'log':log.value.decode()});return s
 def program(self,v,f):
  vs=self.shader(0x8b31,v);fs=self.shader(0x8b30,f);p=self.call('glCreateProgram');self.call('glAttachShader',p,vs);self.call('glAttachShader',p,fs)
  for i,n in((0,'Position'),(2,'TexCoord0')):self.call('glBindAttribLocation',p,i,n.encode())
  self.call('glLinkProgram',p);ok=C.c_int();self.call('glGetProgramiv',p,0x8b82,C.byref(ok));log=C.create_string_buffer(8192);self.call('glGetProgramInfoLog',p,len(log),None,log);assert ok.value==1,log.value.decode();self.programs.append(p);self.links.append({'passed':True,'log':log.value.decode()});self.call('glDeleteShader',vs);self.call('glDeleteShader',fs);return p
 def meta(self,p,uniform=True):
  count=C.c_int();self.call('glGetProgramiv',p,0x8b86 if uniform else 0x8b89,C.byref(count));r={}
  for i in range(count.value):
   n=C.create_string_buffer(256);size=C.c_int();length=C.c_int();typ=C.c_uint();self.call('glGetActiveUniform'if uniform else'glGetActiveAttrib',p,i,len(n),C.byref(length),C.byref(size),C.byref(typ),n);r[n.value.decode()]=[typ.value,size.value]
  return r
 def buffer(self,a):
  a=np.ascontiguousarray(a,np.float32);b=C.c_uint();self.call('glGenBuffers',1,C.byref(b));self.call('glBindBuffer',0x8892,b.value);self.call('glBufferData',0x8892,a.nbytes,C.c_void_p(a.ctypes.data),0x88e8);self.buffers.append(b);return b.value
 def data(self,a):
  a=np.ascontiguousarray(a,np.float32);self.call('glBindBuffer',0x8892,self.vbo);self.call('glBufferData',0x8892,a.nbytes,C.c_void_p(a.ctypes.data),0x88e8)
 def loc(self,p,n):return self.call('glGetUniformLocation',p,n.encode())
 def vec(self,p,n,a):
  a=np.ascontiguousarray(a,np.float32);l=self.loc(p,n)
  if l>=0:self.call('glUniform4fv',l,1,C.c_void_p(a.ctypes.data))
 def matrix(self,p,n,a):
  a=np.asarray(a,np.float32).flatten(order='F');l=self.loc(p,n)
  if l>=0:self.call('glUniformMatrix4fv',l,1,0,C.c_void_p(a.ctypes.data))
 def texture(self,a):
  a=np.ascontiguousarray(a,np.uint8);t=C.c_uint();self.call('glGenTextures',1,C.byref(t));self.call('glActiveTexture',0x84c0);self.call('glBindTexture',0xde1,t.value);self.call('glTexImage2D',0xde1,0,0x1908,a.shape[1],a.shape[0],0,0x1908,0x1401,C.c_void_p(a.ctypes.data))
  for n,v in((0x2801,0x2600),(0x2800,0x2600),(0x2802,0x812f),(0x2803,0x812f)):self.call('glTexParameteri',0xde1,n,v)
  self.textures.append(t);return t.value
 def setup(self,p,quad,clear,blend=False):
  self.call('glUseProgram',p);self.data(quad);self.call('glViewport',0,0,64,64)
  for cap in(0xb71,0xb44,0xbd0,0xc11):self.call('glDisable',cap)
  if blend:self.call('glEnable',0xbe2);self.call('glBlendEquation',0x8006);self.call('glBlendFuncSeparate',1,0x303,1,0x303)
  else:self.call('glDisable',0xbe2)
  self.call('glEnableVertexAttribArray',0);self.call('glVertexAttribPointer',0,2,0x1406,0,16,None);self.call('glClearColor',*clear);self.call('glClear',0x4000)
 def finish(self):
  self.call('glDrawArrays',5,0,4);self.call('glFinish');pixels=np.empty((64,64,4),np.uint8);self.call('glReadPixels',0,0,64,64,0x1908,0x1401,C.c_void_p(pixels.ctypes.data));assert self.call('glGetError')==0;return pixels
 def close(self):
  self.call('glUseProgram',0)
  for p in self.programs:self.call('glDeleteProgram',p)
  for b in self.buffers:self.call('glDeleteBuffers',1,C.byref(b))
  for t in self.textures:self.call('glDeleteTextures',1,C.byref(t))
  self.c.close()
def rays():
 yy,xx=np.mgrid[:64,:64];sx=(xx+.5)/32-1;sy=(yy+.5)/32-1
 # Quantize the matrix before its linear interpolation; columns are explicit.
 return unit(np.stack((f32(1.4)*sx,np.ones_like(sx),f32(.8)*sy+f32(.25)),axis=-1))
def oracle_sky(c,enhanced):
 ray=rays();h=clamp(ray[:,:,2]);top=f32(c['top']);bottom=f32(c['bottom']);base=bottom+(top-bottom)*h[:,:,None]
 strength,cloud,water,_=f32(c['atmosphere'])
 if not enhanced or strength<=0 or water>0:return np.dstack((base,np.ones((64,64))))*255
 strength,cloud=float(clamp(strength)),float(clamp(cloud));u=h*(2-h);color=base+(bottom+(top-bottom)*u[:,:,None]-base)*strength*.65
 sun=f32(c['sun']);core=f32(c['core']);corona=f32(c['corona']);maximum=np.max(np.abs(sun[:3]))
 if 1.e-12<maximum<=1.e12:
  sunv=unit(sun[:3]);day=smooth(-.025,.08,sunv[2]);transmission=1-cloud*.92;mu=np.clip(np.sum(ray*sunv,axis=-1),-1,1)
  broad=.25*(1+mu*mu)*(1-h)**2;g=(.12*np.maximum(mu,0.)**16+.025*broad)*day*transmission*strength;color+=corona*g[:,:,None]
  if core[3]>=-1 and sun[3]<=1 and sun[3]-core[3]>=1.e-5:
   fraction=clamp(smooth(core[3],sun[3],mu)*day*transmission*strength);color+=(core[:3]-color)*fraction[:,:,None]
 return np.dstack((clamp(color),np.ones((64,64))))*255
def draw_sky(r,p,c):
 r.setup(p,[[-1,-1,0,0],[1,-1,1,0],[-1,1,0,1],[1,1,1,1]],[.02,.03,.04,0]);r.call('glDisableVertexAttribArray',2)
 r.matrix(p,'RayMatrix',[[1.4,0,0,0],[0,0,1,0],[0,.8,.25,0],[0,0,0,1]])
 for name,key,alpha in(('SkyTop','top',1),('SkyBottom','bottom',1),('SunCore','core',None),('SunCorona','corona',1),('SunDirection','sun',None),('Atmosphere','atmosphere',None)):
  a=c[key];r.vec(p,name,[*a,alpha]if alpha is not None else a)
 return r.finish()
def oracle_cloud(c,rgba,premult):
 yy,xx=np.mgrid[:64,:64];scale,bias,tint,clear=(f32(c[k])for k in('scale','bias','tint','clear'));uv=np.stack(((xx+.5)/64,(yy+.5)/64),axis=-1)*scale+bias;p=uv*64-.5;idx=np.floor(p).astype(int);t=p-idx;out=np.zeros((64,64,4))
 for dx,dy,weight in((0,0,(1-t[:,:,0])*(1-t[:,:,1])),(1,0,t[:,:,0]*(1-t[:,:,1])),(0,1,(1-t[:,:,0])*t[:,:,1]),(1,1,t[:,:,0]*t[:,:,1])):
  a=rgba[np.clip(idx[:,:,1]+dy,0,63),np.clip(idx[:,:,0]+dx,0,63)].astype(float)/255
  if premult:a[:,:,:3]*=a[:,:,3,None]
  out+=a*weight[:,:,None]
 if not premult:out[:,:,:3]*=out[:,:,3,None]
 out[:,:,:3]*=tint[:3]*tint[3];out[:,:,3]*=tint[3]
 if c['blend']:out+=clear*(1-out[:,:,3,None])
 return clamp(out)*255
def draw_cloud(r,p,c,tex,premult):
 scale,bias=(np.asarray(c[k],np.float32)for k in('scale','bias'));x,y=scale;u,v=bias;r.setup(p,[[-1,-1,u,v],[1,-1,u+x,v],[-1,1,u,v+y],[1,1,u+x,v+y]],c['clear'],c['blend']);r.call('glEnableVertexAttribArray',2);r.call('glVertexAttribPointer',2,2,0x1406,0,16,C.c_void_p(8));r.vec(p,'TextureSize',[64,64,0,0]);r.vec(p,'CloudTint',c['tint']);r.call('glActiveTexture',0x84c0);r.call('glBindTexture',0xde1,tex)
 for key in(0x2801,0x2800):r.call('glTexParameteri',0xde1,key,0x2600 if premult else 0x2601)
 r.call('glUniform1i',r.loc(p,'CloudTexture'),0);return r.finish()
def save_png(out,name,a):
 p=out/name;assert not p.exists();Image.fromarray(np.flipud(a)).save(p);return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=('granted',),required=True);ap.add_argument('--variant',choices=('v2','v3'),required=True);ap.add_argument('--candidate-manifest',type=Path);a=ap.parse_args()
 out=R/a.variant;out.mkdir(exist_ok=False);source=OLD/'android/source-receipt.json';original=json.loads(source.read_bytes());manifest=OLD/'sky-cloud-shader-manifest-v2.json';assert sha(manifest.read_bytes())=='7fb2922c7088ba4a8d7bae296c976400c63ead1635c37a53188c19e7eb030eb6';m=json.loads(manifest.read_bytes());pins={manifest.relative_to(W).as_posix():sha(manifest.read_bytes()),source.relative_to(W).as_posix():sha(source.read_bytes()),HELPER.relative_to(W).as_posix():sha(HELPER.read_bytes())}
 shaders={}
 for name,b in m['shaders'].items():
  p=W/b['path'];data=p.read_bytes();assert len(data)==b['bytes']and sha(data)==b['sha256'];pins[b['path']]=b['sha256'];shaders[name]=data
 # V3 may replace the whole declared pair; derive no shader changes in this validator.
 if a.variant=='v3':
  assert a.candidate_manifest is not None
  candidate=a.candidate_manifest.resolve();assert candidate.is_relative_to((W/'work/engine-night-20261210/sky').resolve());cm=json.loads(candidate.read_bytes());pins[candidate.relative_to(W).as_posix()]=sha(candidate.read_bytes());assert sha(candidate.read_bytes())=='665d6f15e69d9da0c49fd977eff4fe2d5b7e2ad2776a9d4edc534e81555df9f0'
  for key,b in cm['shaders'].items():
   p=W/b['path'];data=p.read_bytes();assert sha(data)==b['sha256']and len(data)==b['bytes'];pins[b['path']]=b['sha256'];shaders[key]=data
  # Root manifest must use the logical source keys below; new paths are allowed.
 if a.variant=='v3':shaders['sky-atmosphere-v2.fragment.glsl']=shaders['sky-atmosphere-v3.fragment.glsl']
 sky_vertex=shaders['sky.vertex.glsl'];base=shaders['sky-baseline.fragment.glsl'];enhanced=shaders['sky-atmosphere-v2.fragment.glsl'];cloud_vertex=shaders['cloud.vertex.glsl'];cloud_fragment=shaders['cloud-premult.fragment.glsl']
 straight=b'#version 100\nprecision highp float;varying highp vec2 CloudUV;uniform sampler2D CloudTexture;uniform lowp vec4 CloudTint;void main(){highp vec4 c=texture2D(CloudTexture,CloudUV);gl_FragColor=vec4(c.rgb*c.a*CloudTint.rgb*CloudTint.a,c.a*CloudTint.a);}'
 r=Renderer();failures=[];skyrows=[];cloudrows=[];comparisons=0;worst=0.;cloudworst=0.;exact=0;halos=0;previews=[]
 try:
  sky=[r.program(sky_vertex,base),r.program(sky_vertex,enhanced)];cloud=[r.program(cloud_vertex,straight),r.program(cloud_vertex,cloud_fragment)];metadata={'skyBase':r.meta(sky[0]),'skyEnhanced':r.meta(sky[1]),'cloud':r.meta(cloud[1])};assert set(metadata['skyEnhanced'])=={'RayMatrix','SkyTop','SkyBottom','SunCore','SunCorona','SunDirection','Atmosphere'};assert r.meta(sky[0],False)==r.meta(sky[1],False)
  for c in original['skyCases']:
   actual=[draw_sky(r,p,c)for p in sky];errors=[]
   for which in range(2):
    expected=oracle_sky(c,which==1);delta=np.abs(actual[which].astype(float)-expected);maximum=float(delta.max());worst=max(worst,maximum);comparisons+=delta.size;bad=np.argwhere(delta>2.5)
    if len(bad):failures.append({'domain':'sky','case':c['name'],'variant':which,'badChannels':len(bad),'maxByte':maximum,'firstBad':[[int(y),int(x),int(ch),int(actual[which][y,x,ch]),float(expected[y,x,ch])]for y,x,ch in bad[:8]]})
    errors.append(maximum);assert np.all(actual[which][:,:,3]==255)
   disabled=c['atmosphere'][0]<=0 or c['atmosphere'][2]>0
   if disabled:assert np.array_equal(*actual);exact+=1
   if c['name']=='enabled-day':
    previews.extend(save_png(out,'day-'+label+'.png',pixels)for label,pixels in zip(('own-baseline','atmosphere'),actual))
   skyrows.append({'name':c['name'],'maxByte':errors,'disabledOwnBaselineRGBAByteExact':disabled,'alpha255Exact':True})
  assets=OLD/'authored-cloud-pixels.json';assert sha(assets.read_bytes())=='6239a7ade27cea2efeaf45763232bfd33c47817f41c81a32bd5733d3d549d1c1';pins[assets.relative_to(W).as_posix()]=sha(assets.read_bytes());am=json.loads(assets.read_bytes())
  for texture in('cloudmasked','cloudhigh'):
   row=next(x for x in am['records']if x['name']==texture);b=row['outputs']['rgba'];raw=(W/b['path']).read_bytes();assert sha(raw)==b['sha256'];pins[b['path']]=b['sha256'];rgba=np.frombuffer(raw,np.uint8).reshape(64,64,4);tex=r.texture(rgba)
   for c in original['cloudCases']:
    actual=[draw_cloud(r,p,c,tex,which==1)for which,p in enumerate(cloud)];errors=[]
    for which in range(2):
     expected=oracle_cloud(c,rgba,which==1);delta=np.abs(actual[which].astype(float)-expected);maximum=float(delta.max());cloudworst=max(cloudworst,maximum);comparisons+=delta.size
     if maximum>2.5:failures.append({'domain':'cloud','texture':texture,'case':c['name'],'variant':which,'maxByte':maximum})
     errors.append(maximum)
    alphaerr=int(np.abs(actual[0][:,:,3].astype(int)-actual[1][:,:,3].astype(int)).max());assert alphaerr<=1
    if c['tint'][3]==0:assert not np.any(actual[1]);exact+=1
    if c['name']=='authored-centres':assert np.array_equal(actual[1][:,:,3],rgba[:,:,3])
    rgbdiff=actual[1][:,:,:3].astype(int)-actual[0][:,:,:3].astype(int);edge=(actual[1][:,:,3]>4)&(actual[1][:,:,3]<250);halo=int(np.count_nonzero(np.any(rgbdiff>=2,axis=2)&edge));halos+=halo>0
    if c['name']=='dark-background':previews.extend(save_png(out,texture+'-'+label+'.png',pixels)for label,pixels in zip(('straight-control','premult-filter'),actual))
    cloudrows.append({'texture':texture,'name':c['name'],'maxByte':errors,'alphaDifferenceByte':alphaerr,'haloWitnessPixels':halo})
  assert halos>0
  report={'schema':'rrp-independent-night-sky-cloud-host-GPU-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'variant':a.variant,'passed':not failures,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'framebufferBits':r.bits,'fragmentPrecision':r.precision,'metadata':metadata,'skyCases':skyrows,'cloudCases':cloudrows,'scalarComparisons':comparisons,'maxSkyChannelErrorByte':worst,'maxCloudChannelErrorByte':cloudworst,'acceptanceToleranceByte':2.5,'disabledExactChecks':exact,'cloudHaloWitnessCases':halos,'sources':pins,'oracleSourceSHA256':sha(Path(__file__).read_bytes()),'compiles':r.compiles,'links':r.links,'previews':previews,'actualGame':False,'nativeGameSkyComparison':False,'AndroidExecuted':False,'physicalPhone':False,'runtimeEnabled':False,'ownedContextClosed':True,'failures':failures,'limits':['Explicit linear-palette sky control only; no native sky/horizon or current time/weather comparison.','Current host ANGLE GLES3 only; this does not qualify software Android GLES2 or physical ARM driver behavior.','Independent double formula rounds uniform and matrix inputs to float32, but does not emulate GLSL precision, interpolation, FMA or native texture-filter precision.','Authored top-level cloud RGBA is sampled with exact clamp/nearest contract for candidate; straight-filter control uses ordinary GL_LINEAR.','No Game, APK, cache bank, hook, live uniform transport or queue ownership is changed.']}
 finally:r.close()
 assert all(sha((W/n).read_bytes())==h for n,h in pins.items());p=out/'host-gpu-report.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'passed':report['passed'],'maxSkyByte':worst,'maxCloudByte':cloudworst,'comparisons':comparisons,'failures':failures[:3]}))
 if failures:raise SystemExit(1)
if __name__=='__main__':main()
