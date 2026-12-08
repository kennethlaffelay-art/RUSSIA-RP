"""Optional real host image witness of the exact source-bound capability fix."""
from pathlib import Path
import ctypes as C,hashlib,json,shutil,sys
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent;LATE=ROOT.parents[1];sys.path.insert(0,str(LATE/'sampler'))
from host_egl import Context,sha
U=C.c_uint;I=C.c_int;P=C.c_void_p;F=C.c_float
def main():
 vm=json.loads((ROOT/'parser-verification.json').read_text());c=Context(256,256,3);sourceCase=next(x for x in vm['cases']if x['versionSHA256']==hashlib.sha256(c.version.encode()).hexdigest());assert not sourceCase['before242']and sourceCase['afterLate']
 defs={'glCreateShader':(U,[U]),'glShaderSource':(None,[U,I,C.POINTER(C.c_char_p),C.POINTER(I)]),'glCompileShader':(None,[U]),'glGetShaderiv':(None,[U,U,C.POINTER(I)]),'glGetShaderInfoLog':(None,[U,I,C.POINTER(I),C.c_char_p]),'glCreateProgram':(U,[]),'glAttachShader':(None,[U,U]),'glBindAttribLocation':(None,[U,U,C.c_char_p]),'glLinkProgram':(None,[U]),'glGetProgramiv':(None,[U,U,C.POINTER(I)]),'glGetUniformLocation':(I,[U,C.c_char_p]),'glUniformMatrix4fv':(None,[I,I,U,P]),'glUseProgram':(None,[U]),'glGenBuffers':(None,[I,C.POINTER(U)]),'glBindBuffer':(None,[U,U]),'glBufferData':(None,[U,C.c_ssize_t,P,U]),'glEnableVertexAttribArray':(None,[U]),'glVertexAttribPointer':(None,[U,I,U,U,I,P]),'glDrawArrays':(None,[U,I,I]),'glViewport':(None,[I,I,I,I]),'glDisable':(None,[U]),'glFinish':(None,[]),'glReadPixels':(None,[I,I,I,I,U,U,P]),'glGetError':(U,[]),'glDeleteShader':(None,[U]),'glDeleteProgram':(None,[U]),'glDeleteBuffers':(None,[I,C.POINTER(U)])}
 g={n:c.fn(n,r,a)for n,(r,a)in defs.items()};checks=[]
 def check(n,v):checks.append({'name':n,'passed':bool(v)});assert v,n
 def program(prefix):
  ss=[]
  for kind,stage in((0x8b31,'vertex'),(0x8b30,'fragment')):
   filename=prefix+'.'+stage+'.glsl';data=(ROOT/filename).read_bytes();assert hashlib.sha256(data).hexdigest()==vm['stages'][prefix+'.'+stage]['sha256'];s=g['glCreateShader'](kind);b=C.c_char_p(data);length=I(len(data));g['glShaderSource'](s,1,C.byref(b),C.byref(length));g['glCompileShader'](s);ok=I();g['glGetShaderiv'](s,0x8b81,C.byref(ok));log=C.create_string_buffer(8192);g['glGetShaderInfoLog'](s,len(log),None,log);check(prefix+stage+' actual compile',ok.value==1);ss.append(s)
  p=g['glCreateProgram']()
  for s in ss:g['glAttachShader'](p,s)
  g['glBindAttribLocation'](p,0,b'Position');g['glBindAttribLocation'](p,1,b'GlobalColor');g['glLinkProgram'](p);ok=I();g['glGetProgramiv'](p,0x8b82,C.byref(ok));check(prefix+' actual link',ok.value==1)
  for s in ss:g['glDeleteShader'](s)
  return p
 before=program('before');after=program('after');buffer=U();g['glGenBuffers'](1,C.byref(buffer));g['glBindBuffer'](0x8892,buffer.value)
 for index,size,offset in((0,3,0),(1,4,12)):g['glEnableVertexAttribArray'](index);g['glVertexAttribPointer'](index,size,0x1406,0,28,P(offset))
 def render(p,left,right):
  rows=[]
  for x,y in((-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)):rows.append([x,y,0,*(left if x<0 else right)])
  data=np.ascontiguousarray(rows,dtype='<f4');g['glBufferData'](0x8892,data.nbytes,P(data.ctypes.data),0x88e4);g['glUseProgram'](p);identity=np.eye(4,dtype='<f4')
  for name in(b'ProjMatrix',b'ViewMatrix',b'ObjMatrix'):
   loc=g['glGetUniformLocation'](p,name);g['glUniformMatrix4fv'](loc,1,0,P(identity.ctypes.data))
  g['glViewport'](0,0,256,256)
  for token in(0xbe2,0xb71,0xbd0,0xb44,0xc11):g['glDisable'](token)
  g['glDrawArrays'](4,0,6);g['glFinish']();a=np.empty((256,256,4),dtype=np.uint8);g['glReadPixels'](0,0,256,256,0x1908,0x1401,P(a.ctypes.data));check('draw no GL error',g['glGetError']()==0);return a
 left=np.array([128.05,64.12,192.05,255.])/255;right=np.array([128.80,64.75,192.85,255.])/255;a=render(before,left,right);b=render(after,left,right);check('alpha exact',np.array_equal(a[:,:,3],b[:,:,3]));check('nonzero actual image change',np.any(a[:,:,:3]!=b[:,:,:3]))
 x=(np.arange(256)+.5)/256;ideal=(left[None,:3]*(1-x[:,None])+right[None,:3]*x[:,None])*255;ideal=np.repeat(ideal[None,:,:],256,axis=0)
 def blockmean(p):return p.reshape(64,4,64,4,3).mean(axis=(1,3))
 idealBlocks=blockmean(ideal);errorBefore=float(np.abs(blockmean(a[:,:,:3].astype(float))-idealBlocks).mean());errorAfter=float(np.abs(blockmean(b[:,:,:3].astype(float))-idealBlocks).mean());check('4x4 mean error improves',errorAfter<errorBefore)
 flat=np.array([.25,.5,.75,.5]);fa=render(before,flat,flat);fb=render(after,flat,flat);check('flat RGBA byteexact',np.array_equal(fa,fb));files={}
 for n,pixels in(('gradient-before242',a),('gradient-afterLate',b)):
  path=ROOT/(n+'.png');Image.fromarray(np.flipud(pixels),'RGBA').save(path);files[n]={'path':path.name,'sha256':sha(path),'rgbaSHA256':hashlib.sha256(pixels.tobytes()).hexdigest()}
 g['glUseProgram'](0);g['glDeleteProgram'](before);g['glDeleteProgram'](after);g['glDeleteBuffers'](1,C.byref(buffer));c.close()
 out={'schema':'rrp-late-gradient-version-host-witness-v1','passed':True,'checks':len(checks),'assertions':checks,'actualGLVersion':c.version,'renderer':c.renderer,'measuredVersionSHA256':hashlib.sha256(c.version.encode()).hexdigest(),'actualCompiledCppDecisionCase':sourceCase['name'],'beforeCap':False,'afterCap':True,'parserReceiptSHA256':sha(ROOT/'parser-verification.json'),'sourceSHA256':sha(Path(__file__)),'hostEGLSourceSHA256':sha(LATE/'sampler/host_egl.py'),'meanRGB4x4BlockErrorBeforeByte':errorBefore,'meanRGB4x4BlockErrorAfterByte':errorAfter,'alphaByteExact':True,'flatRGBAByteExact':True,'files':files,'physicalGameFrame':False,'AVDStarted':False,'outputFolderBytes':sum(p.stat().st_size for p in ROOT.rglob('*')if p.is_file()),'hostReserveBytes':shutil.disk_usage(ROOT).free}
 assert out['outputFolderBytes']<10*1024*1024;(ROOT/'host-gradient-verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items()if k not in('assertions','files')}))
if __name__=='__main__':main()
