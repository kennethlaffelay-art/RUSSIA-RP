"""Independent64-entry hardware-residency model; no GL/context/ADB."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C, hashlib,json,random,subprocess,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1]
A=N/'uniform-cache-v1';BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
class Ticket(C.Structure):_fields_=[('object',C.c_uint64),('generation',C.c_uint64),('epoch',C.c_uint64),('slot',C.c_uint32)]
class Binding(C.Structure):_fields_=[('ticket',Ticket),('source',C.c_uint32),('program',C.c_uint32)]
class Key(C.Structure):_fields_=[('binding',Binding),('context',C.c_uint64),('locations',C.c_int32*14)]
CALL=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint32,C.c_int32,C.c_uint32,C.c_uint32,C.POINTER(C.c_float))
def key(program,index=0,generation=1,context=1):return Key(Binding(Ticket(1000+index,generation,context,index%64),1,program),context,(C.c_int32*14)(*range(20,34)))
def clone(k):return Key.from_buffer_copy(bytes(k))
def main():
 header=A/'uniform_cache.h';assert sha(header.read_bytes())=='3d4f78b1e9a00fc1baf969e8627c6b8a4d03c6e12030cbb0dc31f08d8d1700e1'
 old=(A/'gpu/cache_bridge.cpp').read_text();assert old.count('#include "../uniform_cache.h"')==1 and old.count('Cache<2>')==5
 source=old.replace('#include "../uniform_cache.h"','#include "../../uniform-cache-v1/uniform_cache.h"').replace('Cache<2>','Cache<64>')
 cpp=R/'model_bridge.cpp';cpp.write_text(source);obj=R/'model_bridge.obj';dll=R/'model_bridge.dll'
 commands=[[BIN/'clang++.exe','--target=x86_64-pc-windows-msvc','-mno-stack-arg-probe','-std=c++17','-O2','-fno-fast-math','-ffreestanding','-fno-builtin','-fno-exceptions','-fno-rtti','-fno-stack-protector','-Wall','-Wextra','-Werror','-c',cpp,'-o',obj],[BIN/'ld.lld.exe','-flavor','link','/dll','/noentry','/nodefaultlib','/out:'+str(dll),obj]]
 for i,args in enumerate(commands):p=subprocess.run(list(map(str,args)),capture_output=True,timeout=60);(R/f'compile-{i}.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode()
 lib=C.CDLL(str(dll));lib.Apply.argtypes=[C.POINTER(Key),C.POINTER(C.c_float),CALL,C.c_void_p,C.POINTER(C.c_uint32)];lib.InvalidateProgram.argtypes=lib.ForgetProgram.argtypes=[C.c_uint64,C.c_uint32];lib.Stat.argtypes=[C.c_uint32];lib.Stat.restype=C.c_uint64;lib.KeySize.restype=lib.CacheBytes.restype=C.c_uint64
 assert lib.KeySize()==C.sizeof(Key)==104 and lib.CacheBytes()==19568
 hardware={};events=[];current=[None];calls=[0];fail=[0];action=[None];checks=0
 def check(ok):
  nonlocal checks
  checks+=1;assert ok,checks
 @CALL
 def writer(user,program,location,offset,count,values):
  calls[0]+=1;bits=C.string_at(values,4*count);hardware[(current[0].context,program,location)]=bits;events.append((program,location,offset,count))
  if action[0]:f=action[0];action[0]=None;f()
  return int(calls[0]!=fail[0])
 def packet(seed):
  rng=random.Random(seed);return (C.c_float*48)(*[rng.uniform(-5,5)for _ in range(48)])
 def apply(k,p,expectedWrites=None):
  current[0]=k;calls[0]=0;out=(C.c_uint32*4)();lib.Apply(C.byref(k),p,writer,None,out);check(out[1]==calls[0]);
  if expectedWrites is not None:check(out[1]==expectedWrites)
  if out[3]:
   # This model stores only actual callback writes by physical location, not
   # cache entries/dirty comparisons. Every draw-ready packet must be resident.
   spans=((0,4),(4,4),(8,3),(11,3),(14,3),(17,3),(20,3),(23,3),(26,4),(30,4),(34,4),(38,4),(42,3),(45,3))
   for location,(offset,count) in zip(k.locations,spans):check(hardware[(k.context,k.binding.program,location)]==C.string_at(C.addressof(p)+offset*4,count*4))
  return tuple(out)
 lib.Reset();p=packet(123);keys=[key(100+i,i)for i in range(64)]
 for k in keys:check(apply(k,p,14)[3]==1)
 for k in keys:check(apply(k,p,0)[3]==1)
 full=key(200,64);check(apply(full,p,14)==(1,14,0,1));check(apply(full,p,14)==(1,14,0,1))
 for k in keys:check(apply(k,p,0)[3]==1)
 lib.ForgetProgram(1,110);check(apply(full,p,14)==(0,14,1,1));check(apply(full,p,0)[3]==1)
 # Actual physical handle reused under a fresh ticket has no old valid alias.
 newer=clone(keys[5]);newer.binding.ticket.generation=2;check(apply(newer,p,14)[3]==1);check(apply(keys[5],p,14)[3]==1)
 # A previously full table still supports failure/retirement/reentrant reset.
 changed=packet(124);fail[0]=7;check(apply(full,changed)==(2,7,0,0));fail[0]=0;check(apply(full,changed,14)[3]==1)
 action[0]=lambda:lib.ForgetProgram(1,200);check(apply(full,p)==(3,1,0,0));check(apply(full,p,14)[3]==1)
 action[0]=lib.InvalidateAll;check(apply(full,changed)==(3,1,0,0));check(apply(full,changed,14)[3]==1)
 # Contract witness: outside writes are not observed. Invalidating explicitly
 # restores all physical objects; a new backend must also construct a fresh
 # cache when numeric ticket/context/GLuint values can restart.
 loc=full.locations[0];hardware[(1,200,loc)]=b'bad!bad!bad!bad!';current[0]=full;calls[0]=0;out=(C.c_uint32*4)();lib.Apply(C.byref(full),changed,writer,None,out);check(tuple(out)==(0,0,1,1));check(hardware[(1,200,loc)]!=C.string_at(changed,16));lib.InvalidateAll();check(apply(full,changed,14)[3]==1)
 lib.Reset();check(apply(full,changed,14)[3]==1)
 # Many interleaved physical programs, signed zeros and invalidations. Only
 # hardware-residency invariants are checked; no cache algorithm is mirrored.
 rng=random.Random(92046);selected=[key(300+i,i)for i in range(66)];lib.Reset()
 for step in range(400):
  k=selected[rng.randrange(len(selected))];q=packet(step%11)
  if step%13==0:lib.InvalidateProgram(k.context,k.binding.program)
  if step%31==0:lib.ForgetProgram(k.context,k.binding.program)
  if step%47==0:lib.InvalidateAll()
  check(apply(k,q)[3]==1)
 result={'schema':'rrp-uniform-cache64-independent-model-probe-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','checks':checks,'cacheCapacity':64,'cacheBytes':19568,'keyBytes':104,'independentPhysicalResidencyChecks':True,'interleavedDrawReadyCalls':400,'outsideWriteWithoutInvalidationFailureWitnessPreserved':True,'freshCacheForBackendRestartForces14Writes':True,'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in(header,A/'gpu/cache_bridge.cpp',cpp,Path(__file__))},'artifact':{'path':dll.relative_to(W).as_posix(),'bytes':dll.stat().st_size,'sha256':sha(dll.read_bytes())},'commands':[[str(x)for x in args]for args in commands],'GLExecuted':False,'ADBUsed':False,'actualGame':False,'limits':['CPU callback hardware model only. Callbacks always refer to the current synthetic owner; no GL binding/context validation occurs.','Numeric ticket/context/handle identity may repeat across an owner restart, so an old cache must never carry residency into a fresh backend. Reset/fresh construction is required.','External writes without invalidation deliberately produce a misleading hit, confirming the documented exclusive-owner/invalidation contract rather than universal mutation detection.']}
 target=R/'model-probe.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'checks':checks,'callbacks':len(events)}))
if __name__=='__main__':main()
