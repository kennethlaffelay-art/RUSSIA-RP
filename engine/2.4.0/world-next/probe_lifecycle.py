"""Finite real ARM instruction traces for queue reset, worker flush and ABA.

No live Game, native hooks, network, EGL or GL driver. Thread launch, allocator,
mutex, semaphore, GL and shader-vtable boundaries are recorded stubs. Worker
and producer run as deterministic serial VM contexts with separate stacks.
That proves instruction/cursor ordering only, not a live synchronization lease.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
sys.path.insert(0,str(W/'work/engine-upgrade-20261208/world'))
import capture_immediate_queue as immediate
import capture_native_mips as arm
from unicorn import UC_HOOK_MEM_WRITE

LAYOUT={
 'arm64-v8a':dict(mode=0x3e8,mutex=0x3e9,base=0x3f8,end=0x400,read=0x408,flush=0x410,finish=0x411,head=0x418,write=0x420,last=0x428,size=0x430),
 'armeabi-v7a':dict(mode=0x258,mutex=0x259,base=0x260,end=0x264,read=0x268,flush=0x26c,finish=0x26d,head=0x270,write=0x274,last=0x278,size=0x27c)}

class VM(immediate.VM):
 def __init__(self,data,abi):
  super().__init__(data,abi)
  self.layout=LAYOUT[abi];self.events=[];self.writes=[];self.semas=0
  self.wait_context=None;self.pause_wait=False;self.exit_on_post=False
  self.allowed.extend(self.e.by_name[n]for n in('_ZN11RenderQueue5ResetEv','_ZN11RenderQueue5FlushEv','_ZN11RenderQueue10InitializeEv','_ZN11RenderQueue4KillEv','_ZN11RenderQueueD1Ev','_Z14GraphicsThreadPv','_Z16RQDrawNonIndexedP8RQShader10RQDrawModejj','_ZN13RQIndexBuffer7SetSafeEv','_ZN14RQVertexBuffer7SetSafeEv'))
  self.shader,self.vtable,self.apply_stub=0x2100000,0x2110000,0x2701000
  self.pointer(self.shader,self.vtable);self.pointer(self.vtable+(0x30 if self.is64 else 0x18),self.apply_stub if self.is64 else self.apply_stub|1)
  self.stubs[self.apply_stub]='fixture_shader_apply'
  self.u.hook_add(UC_HOOK_MEM_WRITE,self.on_write)
 def on_write(self,u,access,address,size,value,user):
  if self.queue<=address<self.queue+self.layout['size']:
   self.writes.append({'pc':hex(u.reg_read(self.pc)),'offset':hex(address-self.queue),'bytes':size,'value':hex(value)})
 def event(self,name,args):
  if len(self.events)>1000:raise ValueError('Bounded native fixture exceeded external-call budget')
  self.events.append({'name':name,'args':list(args),'nativeLR':hex(self.u.reg_read(self.lr))})
 def hook(self,u,pc,size,user):
  name=self.stubs.get(pc);args=[u.reg_read(r)for r in self.regs]
  if name in('_Znwm','_Znwj'):
   assert args[0]==self.layout['size'];self.event(name,args[:1]);self.ret(self.queue)
  elif name in('_Z22OS_ThreadUnmakeCurrentv','_Z20OS_ThreadMakeCurrentv','_Z17OS_ThreadSetValuePv','_Z13OS_ThreadWaitPv','_Z14OS_ThreadClosePv','free','_ZdlPv','fixture_shader_apply'):
   self.event(name,args[:1]);self.ret()
  elif name=='_Z18OS_SemaphoreCreatev':
   self.semas+=1;self.event(name,[]);self.ret(0x2702000+16*self.semas)
  elif name=='_Z15OS_ThreadLaunchPFjPvES_jPKci16OSThreadPriority':
   self.event(name,args);self.ret(0x2703000)
  elif name=='_Z16OS_SemaphorePostPv':
   self.event(name,args[:1])
   if self.exit_on_post:self.u.mem_write(self.e.by_name['KillGraphicsThread']['address'],b'\1')
   self.ret()
  elif name=='_Z16OS_SemaphoreWaitPv':
   self.event(name,args[:1])
   if self.pause_wait:self.wait_context=u.context_save();u.emu_stop()
   else:raise ValueError('Unmodeled semaphore wait cannot be acknowledged')
  elif name=='_Z14OS_ThreadSleepi':
   self.event(name,args[:1]);self.u.mem_write(self.e.by_name['KillGraphicsThread']['address'],b'\1');self.ret()
  elif name in('_Z16SetupVertexArrayv','_Z21ES2BindActiveTexturesv'):
   self.event(name,[]);self.ret()
  elif name=='glDrawArrays':
   self.event(name,args[:3]);self.ret()
  else:return super().hook(u,pc,size,user)
 def state(self):
  v={}
  for k,o in self.layout.items():
   if k=='size':continue
   v[k]=int(self.u.mem_read(self.queue+o,1)[0])if k in('mode','mutex','flush','finish')else self.pointer(self.queue+o)if k!='last'else struct.unpack('<I',self.u.mem_read(self.queue+o,4))[0]
  return v
 def set_positions(self,offset):
  for f in('read','head','write'):self.pointer(self.queue+self.layout[f],self.ring+offset)
 def draw(self):self.call('_Z16RQDrawNonIndexedP8RQShader10RQDrawModejj',[self.shader,1,0,4])
 def worker(self):
  self.u.mem_write(self.e.by_name['KillGraphicsThread']['address'],b'\0')
  self.u.mem_write(self.e.by_name['IsAndroidPaused']['address'],b'\0\0\0\0')
  self.exit_on_post=True
  sp=arm.UC_ARM64_REG_SP if self.is64 else arm.UC_ARM_REG_SP
  old=self.u.reg_read(sp);self.u.reg_write(sp,0x4200000)
  self.call('_Z14GraphicsThreadPv',[0])
  self.u.reg_write(sp,old)
 def resume_wait(self):
  assert self.wait_context is not None
  self.u.context_restore(self.wait_context);self.wait_context=None;self.pause_wait=False
  self.ret();start=self.u.reg_read(self.pc)
  self.u.emu_start(start if self.is64 else start|1,0x7000000,count=100000)

def sha(b):return hashlib.sha256(b).hexdigest()
def make(raw,abi):
 vm=VM(raw,abi);vm.setup();return vm
def main():
 out={'schema':'rrp-world-next-native-lifecycle-vm-v1','installedHooks':0,'actualGameProcess':False,'actualGLDriver':False,'realThreadSynchronizationProven':False,'ABIs':[]}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in LAYOUT:
   raw=z.read('lib/'+abi+'/libGame.so');assert sha(raw)==arm.PINS[abi];cases=[]
   for action in('Reset','ImmediateFlush'):
    vm=make(raw,abi);vm.set_positions(256);vm.u.mem_write(vm.queue+vm.layout['mode'],b'\0');before=vm.state();vm.writes.clear()
    vm.call('_ZN11RenderQueue5'+('Reset'if action=='Reset'else'Flush')+'Ev',[vm.queue]);after=vm.state()
    assert all(after[f]==vm.ring for f in('read','head','write'))
    cases.append({'name':action,'before':before,'after':after,'queueWrites':vm.writes,'externalEvents':vm.events,'passed':True})
   for flags in((1,0),(0,1),(1,1)):
    vm=make(raw,abi);vm.draw();before=vm.state();vm.writes.clear();vm.events.clear()
    vm.u.mem_write(vm.queue+vm.layout['flush'],bytes([flags[0]]));vm.u.mem_write(vm.queue+vm.layout['finish'],bytes([flags[1]]));vm.worker();after=vm.state()
    assert len([e for e in vm.events if e['name']=='glDrawArrays'])==1,(abi,flags,before,after,vm.events[:20])
    assert after['flush']==after['finish']==0
    assert all(after[f]==vm.ring+(0 if flags[0] else 16)for f in('read','head','write'))
    cases.append({'name':'NativeWorkerFlushFinish'+str(flags),'before':before,'after':after,'queueWrites':vm.writes,'externalEvents':vm.events,'passed':True})
   # The native draw has an internal flush once head+1024 exceeds end. Pause
   # exactly at its existing OS wait, run actual worker reset on separate VM
   # stack, then acknowledge that modeled semaphore and resume producer.
   vm=make(raw,abi);vm.set_positions(1024*1024-1024);vm.pause_wait=True;vm.writes.clear();vm.events.clear();vm.draw();waiting=vm.state()
   assert vm.wait_context is not None and waiting['flush']==1
   oldpayload=waiting['write']-12;vm.worker();drained=vm.state();vm.resume_wait();returned=vm.state()
   assert all(returned[f]==vm.ring for f in('read','head','write'))
   vm.u.mem_write(vm.e.by_name['KillGraphicsThread']['address'],b'\0');vm.draw();reused=vm.state()
   assert reused['write']==vm.ring+16
   cases.append({'name':'InternalProducerFlushAndAddressReuse','beforeWorker':waiting,'afterWorkerBeforeResume':drained,'afterProducerReturn':returned,'nextProducer':reused,'oldPayload':hex(oldpayload),'newPayload':hex(reused['write']-12),'queueWrites':vm.writes,'externalEvents':vm.events,'passed':True,'semaphoreContractIsModeled':True})
   vm=VM(raw,abi);vm.events.clear();vm.writes.clear();vm.call('_ZN11RenderQueue10InitializeEv',[]);initial=vm.state();vm.call('_ZN11RenderQueue4KillEv',[])
   names=[e['name']for e in vm.events];assert '_Z13OS_ThreadWaitPv'in names and names.index('_Z13OS_ThreadWaitPv')<names.index('free')<names.index('_ZdlPv')
   cases.append({'name':'StaticInitializeThenKillExternalOrdering','initialized':initial,'externalEvents':vm.events,'queueWrites':vm.writes,'renderQueueGlobalAfterKill':hex(vm.pointer(vm.e.by_name['renderQueue']['address'])),'passed':True,'externalWaitIsStub':True})
   # Allocators may legally reuse the exact freed addresses. The unchanged
   # native Initialize/ctor produce an indistinguishable address fingerprint.
   # This scenario owns a fresh initialized VM; the preceding case ended in
   # Kill, so reusing its live-memory stub would fabricate use-after-free.
   vm=VM(raw,abi);vm.call('_ZN11RenderQueue10InitializeEv',[])
   vm.draw();old=vm.state();oldbytes=bytes(vm.u.mem_read(old['write']-12,12));vm.call('_ZN11RenderQueue4KillEv',[])
   dangling=vm.pointer(vm.e.by_name['renderQueue']['address']);vm.call('_ZN11RenderQueue10InitializeEv',[]);vm.draw();new=vm.state();newbytes=bytes(vm.u.mem_read(new['write']-12,12))
   assert dangling==vm.queue and all(old[f]==new[f]for f in('base','end','read','head','write'))and oldbytes==newbytes
   cases.append({'name':'LegalAllocatorReuseABA','sameObjectAddress':hex(vm.queue),'sameRingAddress':hex(vm.ring),'oldState':old,'newState':new,'oldAndNewDrawPayloadEqual':True,'KillLeavesGlobalDangling':dangling==vm.queue,'passed':True,'allocatorReuseIsControlledFiniteScenario':True,'conclusion':'Identity/begin/end/payload fingerprint cannot distinguish lifetime without before-Kill/Initialize generation invalidation.'})
   out['ABIs'].append({'abi':abi,'GameSHA256':sha(raw),'layout':LAYOUT[abi],'cases':cases})
   print(json.dumps({'abi':abi,'cases':len(cases),'passed':True}),flush=True)
 out['passed']=True;out['cases']=sum(len(a['cases'])for a in out['ABIs']);out['sourceSHA256']=sha(Path(__file__).read_bytes())
 (R/'native-lifecycle-vm.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
