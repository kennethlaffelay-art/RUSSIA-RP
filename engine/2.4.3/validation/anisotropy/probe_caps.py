import pathlib,json,ctypes as C,math,hashlib,datetime,shutil
from host_egl import Context,ROOT,WS
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
c=Context(16,16,3)
try:
 tokens=c.extensions.split();supported='GL_EXT_texture_filter_anisotropic'in tokens;getfloat=c.fn('glGetFloatv',None,[C.c_uint,C.POINTER(C.c_float)]);getint=c.fn('glGetIntegerv',None,[C.c_uint,C.POINTER(C.c_int)]);geterror=c.fn('glGetError',C.c_uint,[]);maximum=C.c_float();texture=C.c_int();sampler=C.c_int()
 if supported:getfloat(0x84ff,C.byref(maximum))
 getint(0x8069,C.byref(texture));getint(0x8919,C.byref(sampler));error=geterror();assert error==0
 report={'schema':'rrp-late-independent-host-anisotropy-capability-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'capability-observed','actualGLVersion':c.version,'renderer':c.renderer,'vendor':c.vendor,'exactEXTAnisotropyAdvertised':supported,'MAX_TEXTURE_MAX_ANISOTROPY_EXT':maximum.value if supported else None,'validMaximum':supported and math.isfinite(maximum.value)and maximum.value>=2,'initialTexture2DBinding':texture.value,'initialSamplerBinding':sampler.value,'GLerrorAfterHarnessCapabilityQueries':error,'featureQualified':False,'GLcontextOwnedByThisProbe':True,'AVDStarted':False,'GameStarted':False,'networkUsed':False,'sourceSHA256':sha(pathlib.Path(__file__)),'helperSHA256':sha(ROOT/'host_egl.py'),'hostReserveAfterBytes':shutil.disk_usage(WS).free}
finally:c.close()
p=ROOT/'capability-readiness.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
