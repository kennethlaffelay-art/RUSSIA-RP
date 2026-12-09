"""Own Windows EGL pbuffer, existing SDK ANGLE only; no AVD/network/startup."""
from pathlib import Path
import ctypes as C,hashlib,json,os,shutil,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];SDK=WS/'work/unified-launch-20261206/toolchain/sdk/emulator';ANGLE=SDK/'lib64/gles_angle'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
class Context:
 def __init__(self,width=256,height=256,major=3):
  assert shutil.disk_usage(WS).free>=600*1024*1024,'Host reserve below800MiB'
  self.dllDirs=[os.add_dll_directory(str(p))for p in(ANGLE,SDK/'lib64',SDK)]
  self.egl=C.WinDLL(str(ANGLE/'libEGL.dll'));self.gl=C.WinDLL(str(ANGLE/'libGLESv2.dll'));self.w=width;self.h=height
  def fn(lib,name,restype,args):
   p=getattr(lib,name);p.restype=restype;p.argtypes=args;return p
  self.fn=lambda name,restype,args:fn(self.gl,name,restype,args)
  self.getError=fn(self.egl,'eglGetError',C.c_uint,[])
  self.getDisplay=fn(self.egl,'eglGetDisplay',C.c_void_p,[C.c_void_p])
  self.initialize=fn(self.egl,'eglInitialize',C.c_uint,[C.c_void_p,C.POINTER(C.c_int),C.POINTER(C.c_int)])
  self.choose=fn(self.egl,'eglChooseConfig',C.c_uint,[C.c_void_p,C.POINTER(C.c_int),C.POINTER(C.c_void_p),C.c_int,C.POINTER(C.c_int)])
  self.surfaceFn=fn(self.egl,'eglCreatePbufferSurface',C.c_void_p,[C.c_void_p,C.c_void_p,C.POINTER(C.c_int)])
  self.contextFn=fn(self.egl,'eglCreateContext',C.c_void_p,[C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(C.c_int)])
  self.make=fn(self.egl,'eglMakeCurrent',C.c_uint,[C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p])
  self.bind=fn(self.egl,'eglBindAPI',C.c_uint,[C.c_uint]);self.terminate=fn(self.egl,'eglTerminate',C.c_uint,[C.c_void_p])
  self.destroyContext=fn(self.egl,'eglDestroyContext',C.c_uint,[C.c_void_p,C.c_void_p]);self.destroySurface=fn(self.egl,'eglDestroySurface',C.c_uint,[C.c_void_p,C.c_void_p])
  self.d=self.getDisplay(None);ma=C.c_int();mi=C.c_int();assert self.d and self.initialize(self.d,C.byref(ma),C.byref(mi)),hex(self.getError())
  self.eglVersion=[ma.value,mi.value];assert self.bind(0x30a0)
  attrs=(C.c_int*15)(0x3033,1,0x3040,0x40 if major>=3 else 4,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3025,24,0x3038)
  cfg=C.c_void_p();count=C.c_int();assert self.choose(self.d,attrs,C.byref(cfg),1,C.byref(count))and count.value==1,hex(self.getError())
  sa=(C.c_int*5)(0x3057,width,0x3056,height,0x3038);ca=(C.c_int*3)(0x3098,major,0x3038)
  self.surface=self.surfaceFn(self.d,cfg,sa);self.context=self.contextFn(self.d,cfg,None,ca);assert self.surface and self.context,hex(self.getError());assert self.make(self.d,self.surface,self.surface,self.context),hex(self.getError())
  gs=self.fn('glGetString',C.c_char_p,[C.c_uint]);self.version=gs(0x1f02).decode();self.renderer=gs(0x1f01).decode();self.vendor=gs(0x1f00).decode();self.extensions=gs(0x1f03).decode();self.requested=major
 def close(self):
  self.make(self.d,None,None,None);self.destroyContext(self.d,self.context);self.destroySurface(self.d,self.surface);self.terminate(self.d)
def main():
 out={'schema':'rrp-evening-host-egl-readiness-v1','AVDStarted':False,'networkUsed':False,'physicalGameFrame':False,'outputsLimitBytes':10*1024*1024,'reserveBeforeBytes':shutil.disk_usage(WS).free}
 try:
  c=Context();out.update(passed=True,actualGLVersion=c.version,renderer=c.renderer,vendor=c.vendor,requestedGLES=c.requested,EGLVersion=c.eglVersion);c.close()
 except Exception as e:out.update(passed=False,error=repr(e))
 out['libraries']={n:{'path':str(ANGLE/n),'sha256':sha(ANGLE/n)}for n in('libEGL.dll','libGLESv2.dll')};out['sourceSHA256']=sha(Path(__file__));out['reserveAfterBytes']=shutil.disk_usage(WS).free
 (ROOT/'egl-readiness.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
if __name__=='__main__':main()
