"""Preserve and reproduce draft factory geometry-binding issue; CPU only."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,json,re,subprocess
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'cull-mesh-backend-lab'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=(A/'controlled_plan.h').read_bytes();assert 'x.geometry.minimum'not in raw.decode(),'Draft changed: do not infer old witness from new header'
 out=R/'draft-v1';out.mkdir(exist_ok=False);(out/'controlled_plan-original.h').write_bytes(raw)
 text=re.sub(r'#include "([^"]+)"',lambda m:'#include "'+(A/m[1]).resolve().as_posix()+'"',raw.decode());(out/'controlled_plan.h').write_text(text)
 cpp=out/'witness.cpp';cpp.write_text('''#include "controlled_plan.h"
using namespace rrp::night;namespace lab=controlled_cull_lab;namespace c=light_volume_cull_v1;namespace mesh=mesh_backend_lab;using usize=__SIZE_TYPE__;
extern "C" void*memset(void*p,int v,usize n){auto*q=(unsigned char*)p;for(usize i=0;i<n;i++)q[i]=(unsigned char)v;return p;}
extern "C" void*memcpy(void*p,const void*s,usize n){auto*q=(unsigned char*)p;auto*r=(const unsigned char*)s;for(usize i=0;i<n;i++)q[i]=r[i];return p;}
extern "C" int _fltused=0;
extern "C" __declspec(dllexport) void Witness(unsigned*out){const auto&f=meshFixtures[0];auto p=mesh::PreparedMesh::prepare({f.vertex,f.vertexBytes,f.positionOffset,f.stride,3},{},{mesh_bounds_v1::DrawMode::Arrays,0,3},1);lab::Authority a{};a.source=1;a.candidate=lights::v7_backend::QualifiedSources[0].candidate;c::Input x{};x.object={1,1,1,1};x.error={1,1,1,lab::sourceID(1),lab::CPUModelID,1};x.lightSnapshotSerial=1;x.activeMask=1;x.geometry=p.computed();for(unsigned n=0;n<4;n++)x.matrix[n*5]=1;x.camera={0,0,3};x.lights[0]={{0,0,.45f},.85f};auto e=lab::certifyCPU(x,p,a,lab::Domain::CPUBinary32NearestHelperL1Two);auto good=c::cull(x,e);out[0]=e.provided;out[1]=good.proposedMask;x.geometry.minimum={1000,-.7f,0};x.geometry.maximum={1001,.8f,0};x.geometry.localAbs={1001,.8f,0};e=lab::certifyCPU(x,p,a,lab::Domain::CPUBinary32NearestHelperL1Two);auto bad=c::cull(x,e);out[2]=e.provided;out[3]=bad.proposedMask;}
''')
 obj=out/'witness.obj';dll=out/'witness.dll';commands=[[BIN/'clang++.exe','--target=x86_64-pc-windows-msvc','-mno-stack-arg-probe','-std=c++17','-O2','-fno-fast-math','-ffreestanding','-fno-builtin','-fno-exceptions','-fno-rtti','-fno-stack-protector','-c',cpp,'-o',obj],[BIN/'ld.lld.exe','-flavor','link','/dll','/noentry','/nodefaultlib','/out:'+str(dll),obj]]
 for n,args in enumerate(commands):p=subprocess.run(list(map(str,args)),capture_output=True,timeout=60);(out/f'compile-{n}.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode()
 lib=C.CDLL(str(dll));values=(C.c_uint32*4)();lib.Witness.argtypes=[C.POINTER(C.c_uint32)];lib.Witness(values);assert list(values)==[1,1,1,0],list(values)
 result={'schema':'cpu-envelope-draft-geometry-binding-counterexample-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'reproduced-draft-bug','originalDraftSHA256':sha(raw),'actualValues':list(values),'interpretation':['Known prepared triangle plus correct computedbounds gets provided1 and keeps near light.','Sameknownpointer/revision/digest but forgedAABB x1000..1001 still gets provided1 and incorrectlyclears thatnear light under its claimedCPUdomain.','evaluate constructs computedbounds safely; publiccertifyCPU must bind every computedgeometry field or be private/internal.'],'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in(out/'controlled_plan-original.h',out/'controlled_plan.h',cpp,Path(__file__))},'artifact':{'path':dll.relative_to(W).as_posix(),'bytes':dll.stat().st_size,'sha256':sha(dll.read_bytes())},'GLExecuted':False,'ADBUsed':False,'actualGame':False};target=out/'witness.json';target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'draftSHA256':sha(raw),'actualValues':list(values)}))
if __name__=='__main__':main()
