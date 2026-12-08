"""Actual host ANGLE readbacks, one authored mesh/diffuse, exact extracted shaders."""
from pathlib import Path
import ctypes as C,hashlib,json,math,shutil,sys
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
from probe_egl import Context,ROOT,WS
import skin_asset
def sha(b):return hashlib.sha256(b).hexdigest()
def unit(v):return v/np.linalg.norm(v)
def look(eye,target):
 # Actual authored atomic world frame places this neutral-palette skin's
 # head/feet axis along X. Adjust only shared laboratory camera, not resource.
 f=unit(target-eye);s=unit(np.cross(f,np.array([1.,0.,0.])));u=np.cross(s,f);m=np.eye(4);m[0,:3]=s;m[1,:3]=u;m[2,:3]=-f;m[:3,3]=-m[:3,:3]@eye;return m
def perspective(aspect):
 f=1/math.tan(math.radians(42)/2);near=.01;far=100.;m=np.zeros((4,4));m[0,0]=f/aspect;m[1,1]=f;m[2,2]=(far+near)/(near-far);m[2,3]=2*far*near/(near-far);m[3,2]=-1;return m
class Renderer:
 def __init__(self):
  self.c=Context(384,512,3);self.w=self.c.w;self.h=self.c.h;U=C.c_uint;I=C.c_int;P=C.c_void_p;F=C.c_float
  defs={'glCreateShader':(U,[U]),'glShaderSource':(None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)]),'glCompileShader':(None,[U]),'glGetShaderiv':(None,[U,U,C.POINTER(I)]),'glGetShaderInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glCreateProgram':(U,[]),'glAttachShader':(None,[U,U]),'glBindAttribLocation':(None,[U,U,C.c_char_p]),'glLinkProgram':(None,[U]),'glGetProgramiv':(None,[U,U,C.POINTER(I)]),'glGetProgramInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glGetUniformLocation':(I,[U,C.c_char_p]),'glUniformMatrix4fv':(None,[I,I,U,P]),'glUniform4fv':(None,[I,I,P]),'glUniform3fv':(None,[I,I,P]),'glUniform1f':(None,[I,F]),'glUniform1i':(None,[I,I]),'glGenBuffers':(None,[I,C.POINTER(U)]),'glBindBuffer':(None,[U,U]),'glBufferData':(None,[U,C.c_ssize_t,P,U]),'glEnableVertexAttribArray':(None,[U]),'glVertexAttribPointer':(None,[U,I,U,U,I,P]),'glGenTextures':(None,[I,C.POINTER(U)]),'glActiveTexture':(None,[U]),'glBindTexture':(None,[U,U]),'glTexImage2D':(None,[U,I,I,I,I,I,U,U,P]),'glTexParameteri':(None,[U,U,I]),'glViewport':(None,[I,I,I,I]),'glEnable':(None,[U]),'glDisable':(None,[U]),'glClearColor':(None,[F,F,F,F]),'glClear':(None,[U]),'glUseProgram':(None,[U]),'glDrawElements':(None,[U,I,U,P]),'glFinish':(None,[]),'glReadPixels':(None,[I,I,I,I,U,U,P]),'glGetError':(U,[]),'glGetIntegerv':(None,[U,C.POINTER(I)]),'glDeleteShader':(None,[U]),'glDeleteProgram':(None,[U]),'glDeleteBuffers':(None,[I,C.POINTER(U)]),'glDeleteTextures':(None,[I,C.POINTER(U)])}
  self.g={n:self.c.fn(n,r,a)for n,(r,a)in defs.items()};self.programs=[];self.buffers=[];self.textures=[];self.compileResults=[];self.linkResults=[];self.framebufferBits={}
  for name,token in(('red',0xd52),('green',0xd53),('blue',0xd54),('alpha',0xd55),('depth',0xd56)):
   value=I();self.call('glGetIntegerv',token,C.byref(value));self.framebufferBits[name]=value.value
  assert all(self.framebufferBits[n]==8 for n in('red','green','blue','alpha'))and self.framebufferBits['depth']>=16
 def call(self,n,*a):return self.g[n](*a)
 def shader(self,kind,data):
  s=self.call('glCreateShader',kind);p=C.c_char_p(data);length=C.c_int(len(data));self.call('glShaderSource',s,1,C.byref(p),C.byref(length));self.call('glCompileShader',s);ok=C.c_int();self.call('glGetShaderiv',s,0x8b81,C.byref(ok));log=C.create_string_buffer(8192);self.call('glGetShaderInfoLog',s,len(log),None,log);assert ok.value==1,log.value.decode();self.compileResults.append({'type':kind,'sourceSHA256':sha(data),'compiled':True,'log':log.value.decode()});return s
 def program(self,prefix):
  v=self.shader(0x8b31,(ROOT/(prefix+'.vertex.glsl')).read_bytes());f=self.shader(0x8b30,(ROOT/(prefix+'.fragment.glsl')).read_bytes());p=self.call('glCreateProgram');self.call('glAttachShader',p,v);self.call('glAttachShader',p,f)
  for index,name in enumerate(('Position','Normal','GlobalColor','TexCoord0','BoneWeight','BoneIndices')):self.call('glBindAttribLocation',p,index,name.encode())
  self.call('glLinkProgram',p);ok=C.c_int();self.call('glGetProgramiv',p,0x8b82,C.byref(ok));log=C.create_string_buffer(8192);self.call('glGetProgramInfoLog',p,len(log),None,log);assert ok.value==1,log.value.decode();self.linkResults.append({'variant':prefix,'linked':True,'log':log.value.decode()});self.call('glDeleteShader',v);self.call('glDeleteShader',f);self.programs.append(p);return p
 def buffer(self,target,array):
  b=C.c_uint();self.call('glGenBuffers',1,C.byref(b));self.call('glBindBuffer',target,b.value);self.call('glBufferData',target,array.nbytes,C.c_void_p(array.ctypes.data),0x88e4);self.buffers.append(b);return b.value
 def texture(self,rgba):
  rgba=np.ascontiguousarray(rgba,dtype=np.uint8);t=C.c_uint();self.call('glGenTextures',1,C.byref(t));self.call('glActiveTexture',0x84c0);self.call('glBindTexture',0xde1,t.value);self.call('glTexImage2D',0xde1,0,0x1908,rgba.shape[1],rgba.shape[0],0,0x1908,0x1401,C.c_void_p(rgba.ctypes.data));self.call('glTexParameteri',0xde1,0x2801,0x2601);self.call('glTexParameteri',0xde1,0x2800,0x2601);self.textures.append(t);return t.value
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
 def render(self,p,geos,atoms,textures,view,eye):
  self.call('glViewport',0,0,self.w,self.h);self.call('glDisable',0xbe2);self.call('glDisable',0xbd0);self.call('glDisable',0xb44);self.call('glEnable',0xb71);self.call('glClearColor',.045,.055,.075,0);self.call('glClear',0x4000|0x100);self.call('glUseProgram',p)
  self.matrix(p,'ProjMatrix',perspective(self.w/self.h));self.matrix(p,'ViewMatrix',view);self.vec(p,'CameraPosition',eye);self.vec(p,'AmbientLightColor',(.18,.20,.24));self.vec(p,'MaterialEmissive',(0,0,0,1));self.vec(p,'DirLightDirection',unit(np.array([.2,-.4,.85])));self.vec(p,'DirLightDiffuseColor',(.55,.50,.45));self.vec(p,'DirBackLightDirection',(.2,.3,.4));self.vec(p,'DirLight2Direction',unit(np.array([-.7,-.7,.3])));self.vec(p,'DirLight2DiffuseColor',(.25,.32,.5));self.vec(p,'DirLight3Direction',unit(np.array([.6,.1,.7])));self.vec(p,'DirLight3DiffuseColor',(.4,.25,.15));self.scalar(p,'EnvMapCoefficient',0);self.sampler(p,'EnvMap',0);self.sampler(p,'Diffuse',1)
  bones=np.zeros((32,3,4),dtype='<f4');bones[:,0,0]=1;bones[:,1,1]=1;bones[:,2,2]=1;l=self.loc(p,'Bones[0]');assert l>=0;self.call('glUniform4fv',l,96,C.c_void_p(bones.ctypes.data))
  self.call('glActiveTexture',0x84c0);self.call('glBindTexture',0xde1,self.env)
  for atom in atoms:
   geo=geos[atom['geometry']];self.matrix(p,'ObjMatrix',atom['world']);self.call('glBindBuffer',0x8892,geo['vbo'])
   for index,size,offset in((0,3,0),(1,3,12),(2,4,32),(3,2,24),(4,4,48),(5,4,64)):
    self.call('glEnableVertexAttribArray',index);self.call('glVertexAttribPointer',index,size,0x1406,0,80,C.c_void_p(offset))
   for batch in geo['batches']:
    mat=batch['material'];assert mat['RGBA'][3]==255;rgb=np.array(mat['RGBA'][:3])/255.;self.vec(p,'MaterialAmbient',(*tuple(rgb*mat['ambient']),1));self.vec(p,'MaterialDiffuse',(*tuple(rgb*mat['diffuse']),1));self.call('glActiveTexture',0x84c1);self.call('glBindTexture',0xde1,textures[mat['texture']]);modes={0:0x2901,1:0x2901,2:0x8370,3:0x812f};u=(mat['sampler']>>8)&15;v=(mat['sampler']>>12)&15;assert u in modes and v in modes;self.call('glTexParameteri',0xde1,0x2802,modes[u]);self.call('glTexParameteri',0xde1,0x2803,modes[v]);self.call('glBindBuffer',0x8893,batch['ibo']);self.call('glDrawElements',4,len(batch['indices']),0x1403,None)
  self.call('glFinish');pixels=np.empty((self.h,self.w,4),dtype=np.uint8);self.call('glReadPixels',0,0,self.w,self.h,0x1908,0x1401,C.c_void_p(pixels.ctypes.data));assert self.call('glGetError')==0;return pixels
 def close(self):
  self.call('glUseProgram',0)
  for p in self.programs:self.call('glDeleteProgram',p)
  for p in self.buffers:self.call('glDeleteBuffers',1,C.byref(p))
  for p in self.textures:self.call('glDeleteTextures',1,C.byref(p))
  self.c.close()
def main():
 assert shutil.disk_usage(WS).free>=800*1024*1024;geos,atoms,sourceTextures,bounds,asset=skin_asset.load();selection=json.loads((ROOT/'shader-extraction.json').read_text('utf8'));r=Renderer();before=r.program('before');after=r.program('after');r.env=r.texture(np.array([[[0,0,0,255]]],dtype=np.uint8));textures={n:r.texture(a)for n,a in sourceTextures.items()}
 for geo in geos:
  geo['vbo']=r.buffer(0x8892,geo['vertex'])
  for b in geo['batches']:b['ibo']=r.buffer(0x8893,b['indices'])
 center=(bounds[0]+bounds[1])*.5;radius=float(np.linalg.norm(bounds[1]-bounds[0])*.5);views=[]
 for name,yaw,detail in(('front',0,False),('three-quarter',.55,False),('upper-detail',.3,True)):
  target=center.copy();distance=radius*3.;
  if detail:target[0]=bounds[0][0]+.78*(bounds[1][0]-bounds[0][0]);distance=radius*1.35
  eye=target+np.array([distance*.15,math.cos(yaw)*distance,math.sin(yaw)*distance]);view=look(eye,target);a=r.render(before,geos,atoms,textures,view,eye);b=r.render(after,geos,atoms,textures,view,eye);alphaEqual=bool(np.array_equal(a[:,:,3],b[:,:,3]));assert alphaEqual
  visible=a[:,:,3]>0;assert int(visible.sum())>500 and np.array_equal(visible,b[:,:,3]>0);delta=np.abs(a[:,:,:3].astype(np.int16)-b[:,:,:3].astype(np.int16));files={}
  for label,pixels in(('before',a),('after',b)):
   f=ROOT/f'{name}-{label}.png';Image.fromarray(np.flipud(pixels),'RGBA').save(f);files[label]={'file':f.name,'PNG_SHA256':sha(f.read_bytes()),'RGBA_SHA256':sha(pixels.tobytes())}
  views.append({'name':name,'eye':eye.tolist(),'target':target.tolist(),'detailCrop':detail,'visiblePixels':int(visible.sum()),'meanAbsoluteRGBByteDifferenceAllPixels':float(delta.mean()),'meanAbsoluteRGBByteDifferenceVisible':float(delta[visible].mean()),'maxRGBByteDifference':int(delta.max()),'changedPixels':int(np.any(delta>0,axis=2).sum()),'alphaByteIdentical':alphaEqual,'coverageByteIdentical':True,'files':files})
 outputBytes=sum(p.stat().st_size for p in ROOT.rglob('*')if p.is_file());assert outputBytes<=10*1024*1024 and shutil.disk_usage(WS).free>=800*1024*1024
 report={'schema':'rrp-host-one-production-skin-comparison-v1','passed':True,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'width':r.w,'height':r.h,'cameraUpAxis':[1,0,0],'frontCameraSide':'positiveY of authored atomic world frame','framebufferBits':r.framebufferBits,'compileResults':r.compileResults,'linkResults':r.linkResults,'shaderExtractionSHA256':sha((ROOT/'shader-extraction.json').read_bytes()),'assetManifestSHA256':sha((ROOT/'asset-manifest.json').read_bytes()),'views':views,'controlledLighting':{'AmbientLightColor':[.18,.2,.24],'Dir1RGB':[.55,.5,.45],'Dir2RGB':[.25,.32,.5],'Dir3RGB':[.4,.25,.15],'EnvMapCoefficient':0},'samplerAddressingNA0':'Controlled GL default REPEAT, not a claim about Game NA resolution','neutralBonePalette':True,'actualGameFrameOrAnimation':False,'AVDStarted':False,'outputBytes':outputBytes,'hostReserveAfterBytes':shutil.disk_usage(WS).free,'sourceSHA256':sha(Path(__file__).read_bytes())};r.close();(ROOT/'comparison-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
