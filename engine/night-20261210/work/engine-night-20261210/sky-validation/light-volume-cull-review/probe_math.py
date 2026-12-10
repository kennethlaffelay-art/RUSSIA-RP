"""Independent exact-rational culling proof with actual x64 FTZ/DAZ controls."""
from pathlib import Path
from datetime import datetime,timezone
from fractions import Fraction as F
import ctypes as C,hashlib,itertools,json,math,struct,subprocess,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'light-volume-cull-v1'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
class Vec(C.Structure):_fields_=[('x',C.c_float),('y',C.c_float),('z',C.c_float)]
class Mesh(C.Structure):_fields_=[('accepted',C.c_uint64),('count',C.c_uint64),('minimum',Vec),('maximum',Vec),('localAbs',Vec),('reserved',C.c_uint32),('digest',C.c_uint8*32)]
class O(C.Structure):_fields_=[(n,C.c_uint64)for n in('entity','geometry','revision','transform')]
class E(C.Structure):_fields_=[(n,C.c_uint64)for n in('frame','context','program','source','driver','camera')]
class Sphere(C.Structure):_fields_=[('center',Vec),('radius',C.c_float)]
class Input(C.Structure):_fields_=[('object',O),('error',E),('serial',C.c_uint64),('mask',C.c_uint32),('mesh',Mesh),('matrix',C.c_float*16),('camera',Vec),('lights',Sphere*3)]
class Envelope(C.Structure):_fields_=[('provided',C.c_uint32),('object',O),('error',E),('serial',C.c_uint64),('mask',C.c_uint32),('digest',C.c_uint8*32),('matrix',C.c_float*16),('camera',Vec),('lights',Sphere*3),('slack',C.c_double)]
class Interval(C.Structure):_fields_=[('low',C.c_double),('high',C.c_double)]
class Stats(C.Structure):_fields_=[(n,C.c_uint32)for n in('active','tested','cleared','kept','touch','zero')]
class Result(C.Structure):_fields_=[('mask',C.c_uint32),('cleared',C.c_uint32),('status',C.c_uint32),('reason',C.c_uint32),('stats',Stats),('world',Interval*3),('d2',C.c_double*3),('r2',C.c_double*3)]
def sha(b):return hashlib.sha256(b).hexdigest()
def clone(v):return type(v).from_buffer_copy(bytes(v))
def components(v):return (v.x,v.y,v.z)
def frac(v):return F.from_float(float(v))
def finite32(word):return struct.unpack('<f',struct.pack('<I',word))[0]
def certificate(i,slack=0.):
 e=Envelope();e.provided=1;e.object=clone(i.object);e.error=clone(i.error);e.serial=i.serial;e.mask=i.mask;e.digest[:]=i.mesh.digest[:];e.matrix[:]=i.matrix[:];e.camera=clone(i.camera);e.lights[:]=i.lights[:];e.slack=slack;return e
def base(scale=1.,translation=0.,mask=7):
 i=Input();i.object=O(1,2,3,4);i.error=E(5,6,7,8,9,10);i.serial=11;i.mask=mask;i.mesh.accepted=1;i.mesh.count=8;i.mesh.minimum=Vec(-scale,-scale,-scale);i.mesh.maximum=Vec(scale,scale,scale);i.mesh.localAbs=Vec(scale,scale,scale);i.mesh.digest[0]=1
 for n in range(4):i.matrix[n*5]=1
 i.matrix[3]=translation;i.camera=Vec(32768,-16384,3);i.lights[0]=Sphere(Vec(translation+10*scale,0,0),scale);i.lights[1]=Sphere(Vec(translation,0,0),scale);i.lights[2]=Sphere(Vec(translation+2*scale,0,0),scale);return i
def main():
 header=A/'light_volume_cull.h';assert sha(header.read_bytes())=='cd67cb99b331e0f729a606c3ae050b8868e6547f42ce10926a9f1bce869068b7'
 cpp=R/'ftz_bridge.cpp';obj=R/'ftz_bridge.obj';dll=R/'ftz_bridge.dll';commands=[[BIN/'clang++.exe','--target=x86_64-pc-windows-msvc','-mno-stack-arg-probe','-std=c++17','-O2','-fno-fast-math','-ffp-contract=off','-ffreestanding','-fno-builtin','-fno-exceptions','-fno-rtti','-fno-stack-protector','-Wall','-Wextra','-Werror','-c',cpp,'-o',obj],[BIN/'ld.lld.exe','-flavor','link','/dll','/noentry','/nodefaultlib','/out:'+str(dll),obj]]
 for n,args in enumerate(commands):p=subprocess.run(list(map(str,args)),capture_output=True,timeout=60);(R/f'compile-{n}.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode()
 buildpath=A/'build/r-35bdfa8a/report.json';build=json.loads(buildpath.read_bytes());entry=build['artifacts']['Windows'];originalpath=W/entry['path'];assert sha(originalpath.read_bytes())==entry['sha256'];original=C.CDLL(str(originalpath));original.Cull.argtypes=[C.POINTER(Input),C.POINTER(Envelope),C.POINTER(Result)];original.Cull.restype=None;original.Exact.argtypes=[C.c_uint32];original.Exact.restype=C.c_double
 bridge=C.CDLL(str(dll));bridge.CullMode.argtypes=[C.POINTER(Input),C.POINTER(Envelope),C.POINTER(Result),C.c_uint32];bridge.CullMode.restype=C.c_uint32;assert(C.sizeof(Input),C.sizeof(Envelope),C.sizeof(Result))==(312,264,136)
 calls=qualified=cleared=kept=0;rows=[]
 def run(i,e,label,status=None):
  nonlocal calls,qualified,cleared,kept
  a=Result();original.Cull(C.byref(i),C.byref(e),C.byref(a));calls+=1
  for mode in(0,1):
   b=Result();assert bridge.CullMode(C.byref(i),C.byref(e),C.byref(b),mode)==(0x8040 if mode else 0);calls+=1;assert bytes(a)==bytes(b),(label,'FTZ/DAZ differs',mode)
  assert not(a.mask&~i.mask)and(a.mask|a.cleared)==i.mask and not(a.mask&a.cleared)
  if status is not None:assert a.status==status,(label,a.status,a.reason)
  if a.status!=1:assert a.mask==i.mask and not a.cleared
  else:
   qualified+=1;corners=[]
   for corner in itertools.product(*zip(components(i.mesh.minimum),components(i.mesh.maximum))):corners.append([sum((frac(i.matrix[r*4+c])*frac(corner[c])for c in range(3)),frac(i.matrix[r*4+3]))for r in range(3)])
   lo=[min(p[n]for p in corners)for n in range(3)];hi=[max(p[n]for p in corners)for n in range(3)]
   for axis in range(3):assert frac(a.world[axis].low)<=lo[axis]<=hi[axis]<=frac(a.world[axis].high)
   for j in range(3):
    if not i.mask&(1<<j):continue
    center=list(map(frac,components(i.lights[j].center)));d2=sum((max(lo[k]-center[k],center[k]-hi[k],F(0))**2 for k in range(3)),F(0));r2=(frac(i.lights[j].radius)+frac(e.slack))**2;assert frac(a.d2[j])<=d2 and frac(a.r2[j])>=r2
    if a.cleared&(1<<j):assert d2>r2;cleared+=1
    else:kept+=1
  rows.append({'label':label,'inputMask':i.mask,'proposedMask':a.mask,'cleared':a.cleared,'status':a.status,'reason':a.reason,'allThreeBuildAndFTZModesByteExact':True});return a
 for scale in(0.,2**-149,2**-126,2**-100,1.,2**20):
  for shift in(0.,32768.,-32768.):
   for mask in(1,7):
    i=base(scale,shift,mask);run(i,certificate(i),'scale-translation-mask',1)
 # Nearby binary32 centers straddle exact tangency. Strict equality must stay.
 for word in(0x3fffffff,0x40000000,0x40000001):
  i=base(mask=1);i.lights[0]=Sphere(Vec(finite32(word),0,0),1);r=run(i,certificate(i),'tangent-neighbor',1)
  if word<=0x40000000:assert r.mask==1
 i=base(mask=1);run(i,certificate(i,8),'inflated-radius-touch',1)
 for slack in(0.,-0.,2**-1074,2**-1022,1.,1e150):i=base(mask=1);run(i,certificate(i,slack),'slack-and-underflow',1)
 for transform in(([1,.5,-.25,32768,0,2,.75,-16384,.1,0,-1,0,0,0,0,1],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1])):
  i=base();i.matrix[:]=transform;run(i,certificate(i),'shear-mirror-or-singular',1)
 for field in ('frame','context','program','source','driver','camera'):
  i=base();e=certificate(i);setattr(e.error,field,getattr(e.error,field)+1);run(i,e,'stale-'+field,0)
 i=base();e=certificate(i);e.camera.x+=1;run(i,e,'stale-camera-position',0)
 e=certificate(i);e.provided=0;run(i,e,'missing-envelope',0)
 for slack in(-2**-1074,float('inf'),float('nan'),float.fromhex('0x1.fffffffffffffp+1023')):run(i,certificate(i,slack),'invalid-or-overflow-envelope',0)
 for label,change in (('mesh',lambda q:setattr(q.mesh,'accepted',0)),('matrix',lambda q:q.matrix.__setitem__(12,2**-149)),('camera',lambda q:setattr(q.camera,'x',float('nan'))),('sphere',lambda q:setattr(q.lights[0],'radius',-1)),('mask',lambda q:setattr(q,'mask',8))):
  q=clone(i);change(q);run(q,certificate(q),'quarantine-'+label,3)
 q=base(mask=0);run(q,Envelope(),'no-active',2)
 # exact() is checked independently by integer dyadic decoding, all exponent
 # classes/signs, rather than host float32 arithmetic that may itself DAZ.
 decode=0
 for exponent in range(255):
  for sign in(0,0x80000000):
   for mantissa in(0,1,0x7fffff):
    word=sign|(exponent<<23)|mantissa;value=original.Exact(word);m=mantissa if not exponent else(1<<23)|mantissa;power=-149 if not exponent else exponent-150;expected=(-1 if sign else 1)*F(m)*F(2)**power;assert frac(value)==expected;decode+=1
 sourcepins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(header,A.parent/'mesh-bounds-v1/mesh_bounds.h',buildpath,originalpath,cpp,Path(__file__))}
 result={'schema':'light-volume-cull-independent-rational-FTZ-probe-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','sourceBinding':sourcepins,'artifact':{'path':dll.relative_to(W).as_posix(),'bytes':dll.stat().st_size,'sha256':sha(dll.read_bytes())},'commands':[[str(x)for x in args]for args in commands],'controlledInputs':len(rows),'actualCullCalls':calls,'qualifiedInputs':qualified,'activeSphereClearancesExactlyProved':cleared,'keptActiveSpheres':kept,'independentExactF32DecodeChecks':decode,'sourceOriginalAndExplicitNoFMAProbeByteExact':True,'actualHostMXCSRFTZ_DAZBothModesByteExact':True,'numericTolerance':0,'rows':rows,'GLExecuted':False,'ADBUsed':False,'actualGame':False,'limits':['Selected actual Windowsx64 frozenDLL calls and new exactsameheader bridge with explicitffp-contractoff under actualMXCSRFTZ/DAZ. No ARMFPCRmode execution or universaldriver proof.','Fraction integer-rational affinecorner/distance/radius proofs use exact uploaded binary32 values and exact binary64 slack. They prove numeric conservativeness only under a truthful error-envelope implication.','All error envelopes are synthetic test promises. No measured actual shader/interpolator/helper error producer or live source/driver/geometry ownership is implemented.']}
 target=R/'math-probe.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'inputs':len(rows),'actualCullCalls':calls,'cleared':cleared,'decode':decode}))
if __name__=='__main__':main()
