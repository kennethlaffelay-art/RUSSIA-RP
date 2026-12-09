"""Actual host ANGLE A/B using authored DFF dataset and exact extracted GLSL."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,shutil,sys
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
import asset_loader
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
EGL_HELPER=WS/'work/engine-late-20261208/sampler/host_egl.py'
spec=importlib.util.spec_from_file_location('rrp_car_owned_egl',EGL_HELPER);egl=importlib.util.module_from_spec(spec);spec.loader.exec_module(egl)
def sha(b):return hashlib.sha256(b).hexdigest()
def unit(v):
 v=np.asarray(v,dtype=np.float64);length=np.linalg.norm(v);assert length>1e-8;return v/length
def look(eye,target):
 f=unit(target-eye);s=unit(np.cross(f,[0.,0.,1.]));u=np.cross(s,f);m=np.eye(4);m[0,:3]=s;m[1,:3]=u;m[2,:3]=-f;m[:3,3]=-m[:3,:3]@eye;return m
def perspective(aspect):
 f=1/math.tan(math.radians(40)/2);near=.1;far=100.;m=np.zeros((4,4));m[0,0]=f/aspect;m[1,1]=f;m[2,2]=(far+near)/(near-far);m[2,3]=2*far*near/(near-far);m[3,2]=-1;return m
LIGHTS={'ambient':[.16,.18,.22],'primaryDirection':unit([-.30,-.60,.74]).tolist(),'primaryRGB':[.90,.84,.72],
 'secondaryDirection':unit([.7,.3,.5]).tolist(),'secondaryRGB':[.12,.15,.22],
 'tertiaryDirection':unit([-.8,.2,.4]).tolist(),'tertiaryRGB':[.12,.09,.06],'EnvMapCoefficient':.448}
class Renderer:
 def __init__(self):
  self.c=egl.Context(512,384,3);self.w=self.c.w;self.h=self.c.h;U=C.c_uint;I=C.c_int;P=C.c_void_p;F=C.c_float
  defs={'glCreateShader':(U,[U]),'glShaderSource':(None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)]),'glCompileShader':(None,[U]),'glGetShaderiv':(None,[U,U,C.POINTER(I)]),'glGetShaderInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glCreateProgram':(U,[]),'glAttachShader':(None,[U,U]),'glBindAttribLocation':(None,[U,U,C.c_char_p]),'glLinkProgram':(None,[U]),'glGetProgramiv':(None,[U,U,C.POINTER(I)]),'glGetProgramInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glGetUniformLocation':(I,[U,C.c_char_p]),'glUniformMatrix4fv':(None,[I,I,U,P]),'glUniform4fv':(None,[I,I,P]),'glUniform3fv':(None,[I,I,P]),'glUniform1f':(None,[I,F]),'glUniform1i':(None,[I,I]),'glGenBuffers':(None,[I,C.POINTER(U)]),'glBindBuffer':(None,[U,U]),'glBufferData':(None,[U,C.c_ssize_t,P,U]),'glEnableVertexAttribArray':(None,[U]),'glDisableVertexAttribArray':(None,[U]),'glVertexAttrib4f':(None,[U,F,F,F,F]),'glVertexAttribPointer':(None,[U,I,U,U,I,P]),'glGenTextures':(None,[I,C.POINTER(U)]),'glActiveTexture':(None,[U]),'glBindTexture':(None,[U,U]),'glTexImage2D':(None,[U,I,I,I,I,I,U,U,P]),'glTexParameteri':(None,[U,U,I]),'glViewport':(None,[I,I,I,I]),'glEnable':(None,[U]),'glDisable':(None,[U]),'glClearColor':(None,[F,F,F,F]),'glClear':(None,[U]),'glDepthFunc':(None,[U]),'glDepthMask':(None,[U]),'glBlendEquation':(None,[U]),'glBlendFuncSeparate':(None,[U,U,U,U]),'glUseProgram':(None,[U]),'glDrawElements':(None,[U,I,U,P]),'glFinish':(None,[]),'glReadPixels':(None,[I,I,I,I,U,U,P]),'glGetError':(U,[]),'glGetIntegerv':(None,[U,C.POINTER(I)]),'glDeleteShader':(None,[U]),'glDeleteProgram':(None,[U]),'glDeleteBuffers':(None,[I,C.POINTER(U)]),'glDeleteTextures':(None,[I,C.POINTER(U)])}
  self.g={n:self.c.fn(n,r,a)for n,(r,a)in defs.items()};self.programs=[];self.buffers=[];self.textures=[];self.compiles=[];self.links=[];self.bits={}
  for name,token in(('red',0xd52),('green',0xd53),('blue',0xd54),('alpha',0xd55),('depth',0xd56)):
   value=I();self.call('glGetIntegerv',token,C.byref(value));self.bits[name]=value.value
  assert all(self.bits[n]==8 for n in('red','green','blue','alpha'))and self.bits['depth']>=16
 def call(self,n,*a):return self.g[n](*a)
 def shader(self,kind,data):
  shader=self.call('glCreateShader',kind);text=C.c_char_p(data);length=C.c_int(len(data));self.call('glShaderSource',shader,1,C.byref(text),C.byref(length));self.call('glCompileShader',shader);ok=C.c_int();self.call('glGetShaderiv',shader,0x8b81,C.byref(ok));log=C.create_string_buffer(8192);self.call('glGetShaderInfoLog',shader,len(log),None,log);assert ok.value==1,log.value.decode();self.compiles.append({'kind':kind,'sourceSHA256':sha(data),'passed':True,'log':log.value.decode()});return shader
 def program(self,prefix):
  v=self.shader(0x8b31,(OUT/(prefix+'.vertex.glsl')).read_bytes());f=self.shader(0x8b30,(OUT/(prefix+'.fragment.glsl')).read_bytes());p=self.call('glCreateProgram');self.call('glAttachShader',p,v);self.call('glAttachShader',p,f)
  for i,name in enumerate(('Position','Normal','GlobalColor','TexCoord0')):self.call('glBindAttribLocation',p,i,name.encode())
  self.call('glLinkProgram',p);ok=C.c_int();self.call('glGetProgramiv',p,0x8b82,C.byref(ok));log=C.create_string_buffer(8192);self.call('glGetProgramInfoLog',p,len(log),None,log);assert ok.value==1,log.value.decode();self.links.append({'variant':prefix,'passed':True,'log':log.value.decode()});self.call('glDeleteShader',v);self.call('glDeleteShader',f);self.programs.append(p);return p
 def buffer(self,target,array):
  array=np.ascontiguousarray(array);b=C.c_uint();self.call('glGenBuffers',1,C.byref(b));self.call('glBindBuffer',target,b.value);self.call('glBufferData',target,array.nbytes,C.c_void_p(array.ctypes.data),0x88e4);self.buffers.append(b);return b.value
 def texture(self,rgba):
  rgba=np.ascontiguousarray(rgba,dtype=np.uint8);t=C.c_uint();self.call('glGenTextures',1,C.byref(t));self.call('glActiveTexture',0x84c0);self.call('glBindTexture',0xde1,t.value);self.call('glTexImage2D',0xde1,0,0x1908,rgba.shape[1],rgba.shape[0],0,0x1908,0x1401,C.c_void_p(rgba.ctypes.data))
  for token,value in((0x2801,0x2601),(0x2800,0x2601),(0x2802,0x2901),(0x2803,0x2901)):self.call('glTexParameteri',0xde1,token,value)
  self.textures.append(t);return t.value
 def loc(self,p,n):return self.call('glGetUniformLocation',p,n.encode())
 def vec(self,p,n,v):
  a=np.asarray(v,dtype='<f4');l=self.loc(p,n)
  if l>=0:self.call('glUniform'+str(len(v))+'fv',l,1,C.c_void_p(a.ctypes.data))
 def matrix(self,p,n,m):
  a=np.asarray(m,dtype='<f4').flatten(order='F');l=self.loc(p,n)
  if l>=0:self.call('glUniformMatrix4fv',l,1,0,C.c_void_p(a.ctypes.data))
 def scalar(self,p,n,v):
  l=self.loc(p,n)
  if l>=0:self.call('glUniform1f',l,v)
 def sampler(self,p,n,v):
  l=self.loc(p,n)
  if l>=0:self.call('glUniform1i',l,v)
 def render(self,p,geos,draws,textures,scene):
  eye=np.asarray(scene['eye']);target=np.asarray(scene['target']);instance=np.asarray(scene['instance']);self.call('glViewport',0,0,self.w,self.h);self.call('glDisable',0xbd0);self.call('glDisable',0xb44);self.call('glDisable',0xc11);self.call('glEnable',0xb71);self.call('glDepthFunc',0x203);self.call('glDepthMask',1);self.call('glClearColor',.055,.065,.085,0);self.call('glClear',0x4000|0x100);self.call('glUseProgram',p)
  self.matrix(p,'ProjMatrix',perspective(self.w/self.h));self.matrix(p,'ViewMatrix',look(eye,target));self.vec(p,'CameraPosition',eye);self.vec(p,'AmbientLightColor',LIGHTS['ambient']);self.vec(p,'MaterialEmissive',[0,0,0,1]);self.vec(p,'DirLightDirection',LIGHTS['primaryDirection']);self.vec(p,'DirLightDiffuseColor',LIGHTS['primaryRGB']);self.vec(p,'DirLight2Direction',LIGHTS['secondaryDirection']);self.vec(p,'DirLight2DiffuseColor',LIGHTS['secondaryRGB']);self.vec(p,'DirLight3Direction',LIGHTS['tertiaryDirection']);self.vec(p,'DirLight3DiffuseColor',LIGHTS['tertiaryRGB']);self.scalar(p,'EnvMapCoefficient',LIGHTS['EnvMapCoefficient']);self.sampler(p,'EnvMap',0);self.sampler(p,'Diffuse',1)
  self.call('glActiveTexture',0x84c0);self.call('glBindTexture',0xde1,self.env);self.call('glDisableVertexAttribArray',2);self.call('glVertexAttrib4f',2,1,1,1,1)
  opaque=[d for d in draws if not d['blend']];transparent=[d for d in draws if d['blend']]
  transparent.sort(key=lambda d:float(np.sum(((instance@np.append(d['center'],1))[:3]-eye)**2)),reverse=True)
  for d in opaque+transparent:
   obj=d['object']if np.array_equal(instance,np.eye(4))else instance@d['object'];self.matrix(p,'ObjMatrix',obj);m=d['material'];self.vec(p,'MaterialAmbient',[*(m[:3]*m[4]),m[3]]);self.vec(p,'MaterialDiffuse',[*(m[:3]*m[5]),1])
   if d['blend']:self.call('glEnable',0xbe2);self.call('glBlendEquation',0x8006);self.call('glBlendFuncSeparate',0x302,0x303,1,0x303);self.call('glDepthMask',0)
   else:self.call('glDisable',0xbe2);self.call('glDepthMask',1)
   self.call('glActiveTexture',0x84c1);self.call('glBindTexture',0xde1,self.white if d['texture']==0xffffffff else textures[d['texture']]);modes={0:0x2901,1:0x2901,2:0x8370,3:0x812f,4:0x812f};u=(d['sampler']>>8)&15;v=(d['sampler']>>12)&15;assert u in modes and v in modes;self.call('glTexParameteri',0xde1,0x2802,modes[u]);self.call('glTexParameteri',0xde1,0x2803,modes[v]);self.call('glBindBuffer',0x8892,geos[d['geometry']]['vbo']);self.call('glBindBuffer',0x8893,d['ibo'])
   for index,size,offset in((0,3,0),(1,3,12),(3,2,24)):self.call('glEnableVertexAttribArray',index);self.call('glVertexAttribPointer',index,size,0x1406,0,32,C.c_void_p(offset))
   self.call('glDrawElements',4,len(d['indices']),0x1403,None)
  self.call('glDepthMask',1);self.call('glDisable',0xbe2);self.call('glFinish');pixels=np.empty((self.h,self.w,4),dtype=np.uint8);self.call('glReadPixels',0,0,self.w,self.h,0x1908,0x1401,C.c_void_p(pixels.ctypes.data));assert self.call('glGetError')==0;return pixels
 def close(self):
  self.call('glUseProgram',0)
  for p in self.programs:self.call('glDeleteProgram',p)
  for p in self.buffers:self.call('glDeleteBuffers',1,C.byref(p))
  for p in self.textures:self.call('glDeleteTextures',1,C.byref(p))
  self.c.close()
def environment():
 y,x=np.mgrid[:128,:128];h=y/127.;window=np.exp(-((x-84)/8.)**2-((y-55)/25.)**2);a=np.empty((128,128,4),dtype=np.uint8)
 for c,(b,s,w)in enumerate(((35,80,105),(42,88,100),(54,98,90))):a[:,:,c]=np.clip(b+s*h+w*window,0,255)
 a[:,:,3]=255;return a
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--gpu-lease',choices=('granted',),required=True);parser.parse_args();assert shutil.disk_usage(WS).free>=800*1024*1024
 extraction=json.loads((OUT/'shader-extraction.json').read_text());assert extraction['selectionBits']==6
 for item in extraction['stages'].values():assert sha((OUT/item['file']).read_bytes())==item['sha256']
 geos,draws,tex,bounds,asset=asset_loader.load();assert json.loads((OUT/'asset-manifest.json').read_text('utf8'))==asset
 r=Renderer()
 try:
  before=r.program('before');after=r.program('after');r.env=r.texture(environment());r.white=r.texture(np.array([[[255,255,255,255]]],dtype=np.uint8));textures=[r.texture(t['pixels'])for t in tex]
  for g in geos:g['vbo']=r.buffer(0x8892,g['vertices'])
  for d in draws:d['ibo']=r.buffer(0x8893,d['indices'])
  identity=np.eye(4);stress=np.array([[1.25,.25,0,0],[0,.8,0,0],[.1,0,1.15,0],[0,0,0,1]])
  scenes=[{'name':'front-three-quarter','eye':[6.,8.,3.8],'target':[0.,0.,.54],'instance':identity.tolist(),'syntheticNonuniformStress':False},
   {'name':'bonnet-detail','eye':[1.7,3.0,1.8],'target':[0.,1.1,.85],'instance':identity.tolist(),'syntheticNonuniformStress':False},
   {'name':'nonuniform-normal-stress','eye':[6.,8.,3.8],'target':[0.,0.,.60],'instance':stress.tolist(),'syntheticNonuniformStress':True}]
  views=[]
  for scene in scenes:
   a=r.render(before,geos,draws,textures,scene);b=r.render(after,geos,draws,textures,scene);visible=a[:,:,3]>0;assert int(visible.sum())>2000;assert np.array_equal(a[:,:,3],b[:,:,3])and np.array_equal(visible,b[:,:,3]>0)
   delta=np.abs(a[:,:,:3].astype(np.int16)-b[:,:,:3].astype(np.int16));files={}
   for label,pixels in(('before',a),('after',b)):
    raw=OUT/(scene['name']+'-'+label+'.rgba');png=OUT/(scene['name']+'-'+label+'.png');raw.write_bytes(pixels.tobytes());Image.fromarray(np.flipud(pixels),'RGBA').save(png);files[label]={'rawFile':raw.name,'RGBA_SHA256':sha(raw.read_bytes()),'PNG':png.name,'PNG_SHA256':sha(png.read_bytes()),'PNGBytes':png.stat().st_size}
   views.append({**scene,'visiblePixels':int(visible.sum()),'meanAbsoluteRGBByteDifference':float(delta.mean()),'visibleMeanAbsoluteRGBByteDifference':float(delta[visible].mean()),'maxRGBByteDifference':int(delta.max()),'changedPixels':int(np.any(delta>0,axis=2).sum()),'alphaByteExact':True,'coverageByteExact':True,'files':files})
  total=sum(p.stat().st_size for p in OUT.rglob('*')if p.is_file());assert total<=10*1024*1024 and shutil.disk_usage(WS).free>=800*1024*1024
  report={'schema':'rrp-real-authored-car-native243-vs244-component-preview-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'width':r.w,'height':r.h,'framebufferBits':r.bits,'compileResults':r.compiles,'linkResults':r.links,'shaderExtractionSHA256':sha((OUT/'shader-extraction.json').read_bytes()),'assetManifestSHA256':sha((OUT/'asset-manifest.json').read_bytes()),'environmentRGBA_SHA256':sha(environment().tobytes()),'environmentKind':'same neutral procedural studio fallback, not Game capture','controls':LIGHTS,'views':views,'sourceSHA256':{p.name:sha(p.read_bytes())for p in(Path(__file__),OUT/'asset_loader.py',EGL_HELPER)},'actualGameFrame':False,'actualNativePartShaderSelection':False,'controlledOneCapturedFamilyForEveryBatch':True,'originalAuthoredMaterialsAndGeometry':True,'levelZeroOnlyGL_LINEAR':True,'mipQualityCompared':False,'phoneOrFPS':False,'artworkOrPixelsRetouched':False,'AVDStarted':False,'rawAssetsCopied':False,'outputBytes':total,'reserveAfterBytes':shutil.disk_usage(WS).free}
 finally:r.close()
 target=OUT/'comparison-report.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':True,'reportSHA256':sha(target.read_bytes()),'driver':report['actualGLVersion'],'views':[{k:v[k]for k in('name','visiblePixels','visibleMeanAbsoluteRGBByteDifference','maxRGBByteDifference','changedPixels')}for v in views]}))
if __name__=='__main__':main()
