import ctypes as C,pathlib,hashlib,json
ROOT=pathlib.Path(__file__).resolve().parent;CORE=ROOT.parent.parent/'sampler';U=C.c_uint;I=C.c_int;F=C.c_float;P=C.c_void_p
class Api(C.Structure):_fields_=[(n,P)for n in('originalParameteri','parameterf','getString','getFloatv','getIntegerv','getCurrentContext','getTexParameterfv')]
class Result(C.Structure):_fields_=[('reason',U),('requested',F),('binding',I),('major',I),('previous',F)]
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Policy:
 def __init__(self,ctx):
  self.ctx=ctx;self.build=json.loads((CORE/'build-report.json').read_text());self.pins=self.build['sourcePins'];assert all(sha(CORE/p)==d for p,d in self.pins.items());assert sha(CORE/'sampler_test.dll')==self.build['artifacts']['sampler_test.dll']['sha256'];self.dll=C.CDLL(str(CORE/'sampler_test.dll'));self.apply=self.dll.rrp_sampler_apply;self.apply.restype=None;self.apply.argtypes=[C.POINTER(Api),U,U,I,C.POINTER(Result)];self.events=[];self.refs=[];self.forwardOriginal=True
  self.pi=ctx.fn('glTexParameteri',None,[U,U,I]);self.pf=ctx.fn('glTexParameterf',None,[U,U,F]);self.gs=ctx.fn('glGetString',P,[U]);self.gf=ctx.fn('glGetFloatv',None,[U,C.POINTER(F)]);self.gi=ctx.fn('glGetIntegerv',None,[U,C.POINTER(I)]);self.gt=ctx.fn('glGetTexParameterfv',None,[U,U,C.POINTER(F)]);self.gc=ctx.egl.eglGetCurrentContext;self.gc.restype=P;self.gc.argtypes=[]
  def original(t,p,v):
   self.events.append(('original',t,p,v))
   if self.forwardOriginal:self.pi(t,p,v)
  def parameter(t,p,v):self.events.append(('augment',t,p,float(v)));self.pf(t,p,v)
  def string(n):self.events.append(('string',n));return self.gs(n)
  def fl(n,out):self.events.append(('max',n));self.gf(n,out)
  def integer(n,out):self.events.append(('integer',n));self.gi(n,out)
  def context():self.events.append(('context',));return self.gc()
  def old(t,p,out):self.events.append(('existing',t,p));self.gt(t,p,out)
  funcs=[(None,[U,U,I],original),(None,[U,U,F],parameter),(P,[U],string),(None,[U,C.POINTER(F)],fl),(None,[U,C.POINTER(I)],integer),(P,[],context),(None,[U,U,C.POINTER(F)],old)]
  for result,args,fn in funcs:self.refs.append(C.CFUNCTYPE(result,*args)(fn))
  self.api=Api(*(C.cast(f,P).value for f in self.refs));assert C.sizeof(Api)==56 and C.sizeof(Result)==20
 def run(self,target=0xde1,pname=0x2801,value=0x2703):
  self.events=[];r=Result();self.apply(C.byref(self.api),target,pname,value,C.byref(r));assert self.events and self.events[0]==('original',target,pname,value);assert sum(e[0]=='original'for e in self.events)==1;return r
 def unchanged(self):assert all(sha(CORE/p)==d for p,d in self.pins.items())and sha(CORE/'sampler_test.dll')==self.build['artifacts']['sampler_test.dll']['sha256']
