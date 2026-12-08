"""Finite actual worker rewind-before-Post traces, mutex-enabled and disabled.
No added native Flush/wait, Game hook, real pthread, EGL or GL call. The native
Post import is a recorded boundary, not a synchronization proof or detour.
"""
from pathlib import Path
import hashlib,json,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
sys.path.insert(0,str(R))
import probe_worker_tls as tls

class VM(tls.VM):
 def __init__(self,raw,abi):super().__init__(raw,abi);self.posts=[]
 def hook(self,u,pc,size,user):
  if self.stubs.get(pc)=='_Z16OS_SemaphorePostPv':
   self.posts.append({'semaphore':hex(u.reg_read(self.regs[0])),'nativeRawReturnPC':hex(u.reg_read(self.lr)),'queueStateBeforeOriginalPost':self.state(),'drawsCompletedBeforePost':len(self.gl_draws)})
  super().hook(u,pc,size,user)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-world-next-rewind-before-native-post-vm-v1','installedHooks':0,'actualOSSemaphore':False,'nativeLeaseProven':False,'ABIs':[]}
 expected={'arm64-v8a':{'flush':0x267ac4,'finish':0x267b4c},'armeabi-v7a':{'flush':0x1d2397,'finish':0x1d2409}}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in expected:
   raw=z.read('lib/'+abi+'/libGame.so');cases=[]
   for mutex in(0,1):
    for route in('flush','finish','both'):
     vm=VM(raw,abi);handle=vm.prepare();vm.u.mem_write(vm.queue+vm.layout['mutex'],bytes([mutex]))
     if route in('flush','both'):vm.u.mem_write(vm.queue+vm.layout['flush'],b'\1')
     if route in('finish','both'):vm.u.mem_write(vm.queue+vm.layout['finish'],b'\1')
     vm.exit_on_post=True;vm.start(handle,inject=True);vm.produce_while_paused()
     types=['flush','finish']if route=='both'else[route];assert len(vm.posts)==len(types)
     for kind,post in zip(types,vm.posts):
      state=post['queueStateBeforeOriginalPost'];assert int(post['nativeRawReturnPC'],16)==expected[abi][kind]and post['drawsCompletedBeforePost']==1
      delta=0 if route in('flush','both') else 16
      assert all(state[field]==vm.ring+delta for field in('read','head','write'))
      assert state[kind]==0
     cases.append({'nativeMutexEnabled':mutex,'requestedFlags':route,'posts':vm.posts,'passed':True})
   out['ABIs'].append({'abi':abi,'GameSHA256':sha(raw),'cases':cases});print(json.dumps({'abi':abi,'cases':len(cases),'passed':True}),flush=True)
 out['passed']=True;out['cases']=12;out['conclusion']='For all finite requested flag/mutex cases, exact flush Post is reached only after original consumer return and all three native pointers rewind; finish Post alone does not rewind. This identifies a potential nonblocking epoch observation point before producer wake, not a proven live delivery lease.'
 out['limits']=['Original semaphore Post remains a stub in this offline VM; real semaphore identity/wakeup races are not modeled.','Future observation must gate exact worker caller and actual GraphicsFlushSemaphore, forward original exactly once, and never hold registry locks across native/GL calls.','A separate draining consumer epoch could preserve normal Flush availability, but must not be enabled without real rewind/serialization/lifetime ownership proof.'];out['sourceSHA256']=sha(Path(__file__).read_bytes())
 (R/'rewind-before-post-vm.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
