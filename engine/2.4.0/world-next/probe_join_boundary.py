"""Exact native thread-wait/join boundary: positive and failed-join controls.
Only a finite synthetic pthread handle and stub pthread_join/attr_destroy are
used. Does NOT establish that the real live handle is valid or join succeeds.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
sys.path.insert(0,str(R))
import probe_lifecycle as life
spec=importlib.util.spec_from_file_location('rrp_join_reader',R/'audit_reuse.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)

class VM(life.VM):
 def __init__(self,raw,abi,result):
  super().__init__(raw,abi);self.join_result=result
  self.join_bodies=[self.e.by_name[n]for n in('_Z13OS_ThreadWaitPv','_Z14OS_ThreadClosePv')]
  self.allowed.extend(self.join_bodies)
 def hook(self,u,pc,size,user):
  if any((s['address']&~1)<=pc<(s['address']&~1)+s['size']for s in self.join_bodies):return
  name=self.stubs.get(pc)
  if name=='pthread_join':
   self.event(name,[u.reg_read(self.regs[0]),u.reg_read(self.regs[1]),self.join_result]);self.ret(self.join_result)
  elif name=='pthread_attr_destroy':self.event(name,[u.reg_read(self.regs[0])]);self.ret()
  else:super().hook(u,pc,size,user)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-world-next-native-join-boundary-v1','installedHooks':0,'actualPthreadJoin':False,'actualWorkerLifetimeLeaseProven':False,'ABIs':{}}
 names=['_Z13OS_ThreadWaitPv','_Z14OS_ThreadClosePv','_Z15OS_ThreadLaunchPFjPvES_jPKci16OSThreadPriority','_Z20OS_ThreadMakeCurrentv','_Z22OS_ThreadUnmakeCurrentv']
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libGame.so');e,static=base.b.inventory(raw,names);cases=[]
   for result in(0,3,35):
    vm=VM(raw,abi,result);vm.call('_ZN11RenderQueue10InitializeEv',[])
    handle=vm.pointer(e.by_name['GraphicsThreadHandle']['address']);thread_offset=0x28 if vm.is64 else 0x24
    vm.pointer(handle+thread_offset,0x11223344);vm.events.clear();vm.call('_ZN11RenderQueue4KillEv',[])
    joins=[x for x in vm.events if x['name']=='pthread_join'];assert len(joins)==1 and joins[0]['args']==[0x11223344,0,result]
    close=[x for x in vm.events if x['name']=='pthread_attr_destroy'];assert len(close)==1
    frees=[x for x in vm.events if x['name']=='free'];assert [x['args'][0]for x in frees]==[handle,vm.ring]
    kinds=[x['name']for x in vm.events];assert kinds.index('pthread_join')<kinds.index('pthread_attr_destroy')<kinds.index('free')<kinds.index('_ZdlPv')
    cases.append({'stubPthreadJoinReturn':result,'derivedPthreadFieldOffset':hex(thread_offset),'events':vm.events,'queueFreedEvenWhenJoinFailed':result!=0,'passed':True})
   out['ABIs'][abi]={'GameSHA256':sha(raw),'functions':static['functions'],'cases':cases,'nativeKillIgnoresJoinResult':True,'conditionalConclusion':'A successful join of the actual graphics pthread would fence worker callback completion before native frees; this fixture does not establish those runtime preconditions.'}
   print(json.dumps({'abi':abi,'cases':len(cases),'nativeKillChecksJoinResult':False}),flush=True)
 out['documentation']=[{'url':'https://man7.org/linux/man-pages/man3/pthread_join.3p.html','claim':'Successful pthread_join waits for the target thread to terminate; invalid, nonjoinable, self-join or multiple concurrent joins do not establish that guarantee.'},{'url':'https://registry.khronos.org/EGL/specs/eglspec.1.5.pdf','claim':'eglMakeCurrent establishes calling-thread context/surface ownership. Native API success and real current EGL state must be verified, not inferred from a CPU function name.'}]
 out['remainingLeaseRequirements']=['Exact dispatch caller is one of three GraphicsThread loop sites, rather than immediate RenderQueue::Process or a foreign direct call.','Actual pthread handle is valid/joinable and is this real worker; no self-join, detach, concurrent close/kill or failed native join.','No physical world/FBO/HUD advancement or context teardown before callback completes; logical epoch rechecks alone do not prove this.','No registry mutex may span native/GL calls and no new waits/Flush may be introduced.']
 out['sourceSHA256']=sha(Path(__file__).read_bytes());(R/'native-join-boundary.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
