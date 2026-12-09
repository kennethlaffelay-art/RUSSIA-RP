"""Actual C++ range admission plus explicitly rounded/FTZ float32 properties."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,json,math,struct,subprocess,sys,uuid
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;P=R.parent;W=R.parents[5]
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
class Ops:
 def __init__(self,ftz):self.ftz=ftz;self.count=0;self.maximum=0.
 def f(self,x):
  v=np.float32(x);self.count+=1;assert np.isfinite(v),(x,'nonfinite accepted arithmetic')
  if self.ftz and 0<abs(v)<np.finfo(np.float32).tiny:v=np.copysign(np.float32(0),v)
  self.maximum=max(self.maximum,abs(float(v)));return v
 def add(self,a,b):return self.f(float(a)+float(b))
 def sub(self,a,b):return self.f(float(a)-float(b))
 def mul(self,a,b):return self.f(float(a)*float(b))
 def div(self,a,b):assert b!=0;return self.f(float(a)/float(b))
 def sqrt(self,a):assert a>0;return self.f(math.sqrt(float(a)))
 def dot(self,a,b):return self.add(self.add(self.mul(a[0],b[0]),self.mul(a[1],b[1])),self.mul(a[2],b[2]))
 def cross(self,a,b):return np.array([self.sub(self.mul(a[1],b[2]),self.mul(a[2],b[1])),self.sub(self.mul(a[2],b[0]),self.mul(a[0],b[2])),self.sub(self.mul(a[0],b[1]),self.mul(a[1],b[0]))],np.float32)
 def normalize(self,a,rsqrt=False):
  scale=max(abs(x)for x in a)
  if scale<=1e-20:return None
  n=np.array([self.div(x,scale)for x in a],np.float32);root=self.sqrt(self.dot(n,n));return np.array([self.mul(x,self.div(1.,root))if rsqrt else self.div(x,root)for x in n],np.float32)
 def interpolate(self,vertices,lambdas,w):
  inverse=np.array([self.div(1.,x)for x in w],np.float32);weights=np.array([self.mul(lambdas[i],inverse[i])for i in range(3)],np.float32);denom=self.add(self.add(weights[0],weights[1]),weights[2]);assert abs(denom)>=2**-16
  return np.array([self.div(self.dot(weights,vertices[:,i]),denom)for i in range(vertices.shape[1])],np.float32)
def emulate(matrix,positions,lambdas,w,packet,proof,base,ftz):
 o=Ops(ftz);local=np.array([[o.dot(matrix[y,:3],p)for y in range(3)]for p in positions],np.float32);world=np.array([[o.add(v[y],matrix[y,3])for y in range(3)]for v in local],np.float32);relative=np.array([[o.add(v[y],packet[45+y])for y in range(3)]for v in local],np.float32);det=o.dot(o.cross(matrix[:3,0],matrix[:3,1]),matrix[:3,2]);assert abs(det)<2**21
 for y in range(3):assert max(abs(float(x))for x in world[:,y])<=proof[4+y]and max(abs(float(x))for x in relative[:,y])<=proof[7+y]
 a=np.array([o.interpolate(world,lam,w)for lam in lambdas]);b=np.array([o.interpolate(relative,lam,w)for lam in lambdas]);bb=np.array([o.interpolate(base,lam,w)for lam in lambdas]);assert np.max(np.abs(a))<=proof[1]and np.max(np.abs(b))<=proof[2]and np.max(np.abs(bb))<=proof[3]
 na=o.cross(np.array([o.sub(x,y)for x,y in zip(a[1],a[0])]),np.array([o.sub(x,y)for x,y in zip(a[2],a[0])]));nb=o.cross(np.array([o.sub(x,y)for x,y in zip(b[1],b[0])]),np.array([o.sub(x,y)for x,y in zip(b[2],b[0])]));assert max(np.max(np.abs(na)),np.max(np.abs(nb)))<2**48;assert o.dot(na,na)<2**98 and o.dot(nb,nb)<2**98;old=o.normalize(na,True);rel=o.normalize(nb);normalFallbacks=int(old is None)+int(rel is None);slotChecks=0
 code=round(-128*float(packet[3]));dynamic=(code-1)%8 if code>=1 else 0;spotmask=round(float(packet[41]));delta=np.zeros(3,np.float32)
 if dynamic and det>1e-12:
  for i in range(3):
   if not dynamic&(1<<i):continue
   spot=bool(spotmask&(1<<i));normal=rel if spot else old
   if normal is None:continue
   light=packet[8+i*6:11+i*6];to=np.array([o.sub(o.sub(light[k],packet[42+k]),b[0,k])if spot else o.sub(light[k],a[0,k])for k in range(3)],np.float32);assert np.max(np.abs(to))<2**23;d2=o.dot(to,to);assert d2<2**48;r2=o.mul(packet[i],packet[i]);slotChecks+=1
   if d2<=1e-8 or d2>=r2:continue
   ray=np.array([o.div(x,o.sqrt(d2))if spot else o.mul(x,o.div(1.,o.sqrt(d2)))for x in to]);radial=o.sub(1.,o.div(d2,r2));attenuation=o.mul(radial,radial)
   if spot:
    axis=o.normalize(packet[26+i*4:29+i*4]);assert axis is not None;cosine=o.dot(-ray,axis);inner=packet[38+i];outer=packet[29+i*4];t=o.div(o.sub(cosine,outer),o.sub(inner,outer));t=o.f(np.clip(t,0,1));cone=o.mul(o.mul(t,t),o.sub(3.,o.mul(2.,t)));attenuation=o.mul(attenuation,cone)
   lambert=max(o.dot(normal,ray),0.)
   for k in range(3):delta[k]=o.add(delta[k],o.mul(o.mul(lambert,packet[11+i*6+k]),attenuation))
 for k in range(3):
  delta[k]=o.mul(delta[k],packet[4+k]);assert abs(delta[k])<2**50;c=o.add(bb[0,k],delta[k]);assert abs(c)<2**51;high=max(o.sub(c,.75),0.);denom=o.add(1.,o.mul(1.6,high));assert denom>=1.;curve=o.add(min(c,.75),o.div(high,denom));o.f(np.clip(curve,0,1))
 return {'operations':o.count,'maximum':o.maximum,'normalFallbacks':normalFallbacks,'slotChecks':slotChecks,'maxWorldVarying':float(np.max(np.abs(a))),'maxRelativeVarying':float(np.max(np.abs(b))),'maxCross':float(max(np.max(np.abs(na)),np.max(np.abs(nb))))}
def main():
 out=R/('build-'+uuid.uuid4().hex[:12]);out.mkdir();pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(R/'range_snapshot.h',R/'range_tests.cpp',Path(__file__),P/'relative_snapshot.h',P/'spot-prototype-v6-manifest.json',P/'HOST-HANDOFF.json',W/'work/engine-night-20261210/light-transport/light_transport.h',W/'work/engine-night-20261210/light-transport/bounded_storage.h')};commands=[]
 def run(args,name):
  commands.append(list(map(str,args)));p=subprocess.run(list(map(str,args)),capture_output=True,timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(out/name).write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.returncode,(p.stdout+p.stderr).decode(errors='replace'));return p.stdout
 obj=out/'range-tests.obj';dll=out/'range-tests.dll';common=['-std=c++17','-O2','-fno-fast-math','-ffp-contract=off','-ffreestanding','-fno-builtin','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fvisibility=hidden','-Wall','-Wextra','-Werror'];run([BIN/'clang++.exe','--target=x86_64-pc-windows-msvc','-mno-stack-arg-probe',*common,'-c',R/'range_tests.cpp','-o',obj],'compile.log');run([BIN/'ld.lld.exe','-flavor','link','/dll','/noentry','/nodefaultlib','/out:'+str(dll),obj],'link.log');raw=dll.read_bytes();pe=struct.unpack_from('<I',raw,0x3c)[0];assert struct.unpack_from('<II',raw,pe+24+112+8)==(0,0);lib=C.CDLL(str(dll))
 for name in('RunRangeDeterministic','GetRangeChecks','GetRangeFirstFailure'):getattr(lib,name).restype=C.c_uint64
 failures=lib.RunRangeDeterministic();deterministic={'checks':lib.GetRangeChecks(),'failures':failures,'firstFailure':lib.GetRangeFirstFailure()};assert not failures,deterministic;fn=lib.EvaluateRange;F=C.POINTER(C.c_float);D=C.POINTER(C.c_double);fn.argtypes=[F,F,D,F,F,F,C.c_uint32,C.c_uint32,C.c_uint32,F,D];fn.restype=C.c_uint32
 rng=np.random.default_rng(2026121005);accepted=rejected=0;reasonCounts={};totals={False:{'operations':0,'normalFallbacks':0,'slotChecks':0,'maximum':0.},True:{'operations':0,'normalFallbacks':0,'slotChecks':0,'maximum':0.}};examples=[];samples=[]
 with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
  for index in range(2500):
   local=(2.**rng.integers(-80,13,size=3)).astype(np.float32);positions=(rng.uniform(-1,1,(3,3))*local).astype(np.float32);matrix=np.eye(4,dtype=np.float32);matrix[:3,:3]=(rng.uniform(-1,1,(3,3))*(2.**rng.integers(-25,7))).astype(np.float32);matrix[:3,3]=rng.uniform(-2**19,2**19,3).astype(np.float32);camera=rng.uniform(-2**20,2**20,3).astype(np.float32);center=rng.dirichlet([2,2,2]);step=.8 if index%5==0 else .05;xx=rng.uniform(-step,step,2);yy=rng.uniform(-step,step,2);lam=np.array([center,center+[xx[0],xx[1],-sum(xx)],center+[yy[0],yy[1],-sum(yy)],center+[xx[0]+yy[0],xx[1]+yy[1],-sum(xx)-sum(yy)]],np.float32);w=rng.uniform(.75,1.25,3).astype(np.float32)
   weights=(lam/w).astype(np.float32);denom=np.array([np.float32(np.float32(x[0]+x[1])+x[2])for x in weights]);denomMin=float(min(abs(denom)))*(1-2**-16);cert=np.array([max(1.,float(np.max(np.sum(abs(lam.astype(float)),axis=1))))*(1+2**-16),float(min(w))*(1-2**-16),float(max(w))*(1+2**-16),denomMin,17.,1.],np.float64)
   lightpos=(matrix[:3,3]+rng.uniform(-16,16,(3,3))).astype(np.float32);radii=(2.**rng.integers(-9,13,size=3)).astype(np.float32);dynamic=int(rng.integers(0,8));spots=int(rng.integers(0,8))&dynamic;role=0 if index%23==0 else 1
   if index%97==0:matrix[0,0]=np.finfo(np.float32).max
   if index%89==0:cert[3]=0
   if index%83==0:local[1]=8192
   packet=np.empty(48,np.float32);proof=np.empty(15,np.float64);code=fn(matrix.ctypes.data_as(F),local.ctypes.data_as(F),cert.ctypes.data_as(D),camera.ctypes.data_as(F),lightpos.ctypes.data_as(F),radii.ctypes.data_as(F),dynamic,spots,role,packet.ctypes.data_as(F),proof.ctypes.data_as(D));assert code!=0xffffffff
   if not code&1:
    rejected+=1;reason=code>>8;reasonCounts[str(reason)]=reasonCounts.get(str(reason),0)+1;assert np.all(packet.view(np.uint32)==0)
    continue
   accepted+=1;assert np.all(np.isfinite(packet))and proof[1]<=2**22 and proof[2]<=2**22 and proof[3]<=2**16;base=rng.uniform(-17,17,(3,3)).astype(np.float32)
   for ftz in(False,True):
    result=emulate(matrix,positions,lam,w,packet,proof,base,ftz);total=totals[ftz]
    for k in('operations','normalFallbacks','slotChecks'):total[k]+=result[k]
    total['maximum']=max(total['maximum'],result['maximum'])
   if len(samples)<20:samples.append({'index':index,'matrix':matrix.tolist(),'localAbs':local.tolist(),'camera':camera.tolist(),'certificate':cert.tolist(),'positions':positions.tolist(),'lambdas':lam.tolist(),'clipW':w.tolist(),'packet':packet.tolist(),'proofBounds':proof.tolist()})
  assert accepted>=1000 and rejected>=100
 assert all(sha((W/path).read_bytes())==pin for path,pin in pins.items());report={'schema':'rrp-v6-range-contract-host-properties-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','sourceBinding':pins,'artifact':bind(dll),'commands':commands,'WindowsNoCRTImports':True,'deterministic':deterministic,'propertyCases':2500,'acceptedPropertyCases':accepted,'rejectedPropertyCases':rejected,'rejectionReasons':reasonCounts,'gradualUnderflowModel':totals[False],'flushToZeroModel':totals[True],'recordedAcceptedExamples':samples,'actualCXXFirst42AcceptedCanonicalBytesExact':True,'invalidPacketsAll48PositiveZero':True,'finiteFLTMAXCounterexampleObserved':True,'rangeSafeOffHUDValidatedBeforeZeroLighting':True,'providedCertificateTruthNotEstablished':True,'runtimeEnabled':False,'actualGame':False,'GLExecuted':False,'ADBUsed':False,'limitations':['Validation is conditional on truthful immutable geometry/raster/material certificates. A deliberate forged AABB passes the API because no renderer mesh scanner/certificate generator is implemented.','Property samples cover synthetic complete helper quads and exact float32 upload/operation sequences under gradual underflow and FTZ, not every possible real GPU interpolation/optimizer implementation.','Native view/projection/fog/texture setup and arbitrary original renderer math remain outside this new-light contract. A real consumer must separately qualify those baseline operations and certificate generation.','Range rejection returns all48zero lanes but requires routing original BEFORE V6 bind. Zero uniforms alone do not prevent unconditional V6 vertex overflow.','Existing V4 artistic canonicalization is preserved only for accepted fields; this contract adds rejection, never magnitude clamps.']};p=R/'host-property-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'deterministic':deterministic,'accepted':accepted,'rejected':rejected,'operations':totals}))
if __name__=='__main__':main()
