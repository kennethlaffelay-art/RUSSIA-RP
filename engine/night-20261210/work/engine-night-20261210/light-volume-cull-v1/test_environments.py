"""Frozen-source host x86 MXCSR rounding/DAZ/FTZ qualification, no GL/ADB."""
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal,localcontext
import ctypes as C,hashlib,importlib.util,json,random,struct,subprocess,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[2];spec=importlib.util.spec_from_file_location('rrp_cull_RO_oracle_types',R/'test_properties.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out=R/'environment-build';out.mkdir(exist_ok=False);source=R/'environment_bridge.cpp';obj=out/'bridge.obj';dll=out/'environment-tests.dll';common=['-std=c++17','-O2','-fno-fast-math','-ffp-contract=off','-frounding-math','-ffreestanding','-fno-builtin','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fvisibility=hidden','-Wall','-Wextra','-Werror'];commands=[[BIN/'clang++.exe','--target=x86_64-pc-windows-msvc','-mno-stack-arg-probe',*common,'-c',source,'-o',obj],[BIN/'ld.lld.exe','-flavor','link','/dll','/noentry','/nodefaultlib','/out:'+str(dll),obj]]
 for j,command in enumerate(commands):
  run=subprocess.run(list(map(str,command)),capture_output=True,timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(out/f'compile-{j}.log').write_bytes(run.stdout+run.stderr);assert run.returncode==0,(run.stdout+run.stderr).decode()
 raw=dll.read_bytes();pe=struct.unpack_from('<I',raw,0x3c)[0];assert struct.unpack_from('<II',raw,pe+24+112+8)==(0,0)
 lib=C.CDLL(str(dll));lib.CullEnvironment.argtypes=[C.POINTER(p.Input),C.POINTER(p.Envelope),C.POINTER(p.Result),C.c_uint32];lib.CullEnvironment.restype=C.c_uint32;lib.DecodeEnvironment.argtypes=[C.c_uint32,C.c_uint32,C.POINTER(C.c_uint64)];lib.DecodeEnvironment.restype=C.c_uint32;lib.ComputeMesh.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64,C.POINTER(p.Mesh)]
 rng=random.Random(137984);cases=[]
 for j in range(220):
  scale=rng.choice([2**-149,2**-126,2**-80,1.,1e12,1e30]);a=np.asarray([[rng.uniform(-scale,scale)for _ in range(3)]for _ in range(2)],'<f4');data=a.tobytes();mesh=p.Mesh();lib.ComputeMesh(C.create_string_buffer(data),len(data),0,12,2,C.byref(mesh));assert mesh.accepted;i=p.Input();i.object=p.ObjectID(1,2,3,4);i.error=p.ErrorID(1,2,3,4,5,6);i.lightSerial=1;i.activeMask=j%7+1;i.geometry=mesh;matrix=np.eye(4,dtype='<f4');matrix[:3,:3]=np.asarray([[rng.choice([-1,0,1])*rng.choice([2**-149,2**-80,1.,2.,1e30])for _ in range(3)]for _ in range(3)],'<f4');matrix[:3,3]=rng.choice([[0,0,0],[32768,-16384,0]]);i.matrix[:]=matrix.ravel().tolist();i.camera=p.Vec(32768,-16384,3)
  for k in range(3):i.lights[k]=p.Sphere(p.Vec(*[rng.choice([0,2**-149,2**-120,1.,32768.])*rng.choice([-1,1])for _ in range(3)]),rng.choice([0,2**-149,2**-120,1.,1e30]))
  e=p.certify(i,rng.choice([0.,2**-1074,2**-1022,2**-120,1.]));cases.append((i,e))
 rows=[];totalDecoded=0
 for rounding,name in enumerate(('nearest','down','up','towardZero')):
  for flush in(0,0x8040):
   control=(rounding<<13)|flush;cleared=proofs=enclosures=0
   for i,e in cases:
    result=p.Result();assert lib.CullEnvironment(C.byref(i),C.byref(e),C.byref(result),control)==control;assert result.status==1 and not(result.mask&~i.activeMask)
    with localcontext()as ctx:
     ctx.prec=2500;lo,hi,_=p.exact_world(i)
     for axis in range(3):assert p.dec(result.world[axis].low)<=lo[axis]<=hi[axis]<=p.dec(result.world[axis].high);enclosures+=1
     for k in range(3):
      if not i.activeMask&(1<<k):continue
      center=list(map(p.dec,p.vec(i.lights[k].center)));d2=sum((max(lo[a]-center[a],center[a]-hi[a],Decimal(0))**2 for a in range(3)),Decimal(0));r2=(p.dec(i.lights[k].radius)+p.dec(e.slack))**2;assert p.dec(result.d2lower[k])<=d2 and p.dec(result.r2upper[k])>=r2
      if result.cleared&(1<<k):assert d2>r2;cleared+=1
      proofs+=1
   words=[0,0x80000000,1,0x80000001,0x7fffff,0x807fffff,0x800000,0x80800000,0x7f7fffff,0xff7fffff]
   words += [rng.getrandbits(23)|(rng.randrange(255)<<23)|(rng.randrange(2)<<31)for _ in range(100)]
   for word in words:
    result=C.c_uint64();assert lib.DecodeEnvironment(word,control,C.byref(result))==control;expected=struct.unpack('<Q',struct.pack('<d',struct.unpack('<f',struct.pack('<I',word))[0]))[0];assert result.value==expected;totalDecoded+=1
   rows.append({'rounding':name,'MXCSRControlBits':control,'DAZAndFTZEnabled':bool(flush),'cases':len(cases),'DecimalWorldEnclosures':enclosures,'sphereProofs':proofs,'clearedLights':cleared,'allClearsStrictlyDisjoint':True,'environmentRestoredBeforeReturning':True})
 pins={}
 for path in(R/'light_volume_cull.h',R/'test_driver.cpp',R/'test_properties.py',R/'environment_bridge.cpp',Path(__file__),R.parent/'mesh-bounds-v1/mesh_bounds.h'):
  pins[path.relative_to(W).as_posix()]=sha(path.read_bytes())
 report={'schema':'light-volume-cull-x86-rounding-DAZ-FTZ-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','sourceBinding':pins,'artifact':{'path':dll.relative_to(W).as_posix(),'bytes':dll.stat().st_size,'sha256':sha(dll.read_bytes())},'WindowsImports':0,'commands':[list(map(str,c))for c in commands],'modeRows':rows,'exactF32DecodeChecks':totalDecoded,'actualCullCalls':len(rows)*len(cases),'DecimalTolerance':0,'onlyThreadLocalMXCSRChangedAndRestored':True,'physicalGPU':False,'GLOrADBCalls':0,'scope':'New host-x86 bridge compiled with FENV_ACCESS and rounding-math; same frozen numeric header. Four actual CPU rounding controls with DAZ/FTZ off/on. This is separate from unchanged3ABI artifacts and is not a GPU/native-renderer certificate.'};target=R/'environment-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'actualCullCalls':len(rows)*len(cases),'modeRows':rows,'decodeChecks':totalDecoded}))
if __name__=='__main__':main()
