"""Finite real native thread entry -> TLS -> all three draw dispatch sites.
No OS thread, EGL context or GL driver is created. pthread TLS and GL are
explicit stubs; producer/worker run deterministic separate VM CPU contexts.
"""
from pathlib import Path
import hashlib,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
sys.path.insert(0,str(R))
import probe_lifecycle as life
arm=life.arm

class VM(life.VM):
 def __init__(self,raw,abi):
  super().__init__(raw,abi)
  self.actual_tls=[self.e.by_name[n]for n in('_Z12ANDRunThreadPv','_Z17OS_ThreadSetValuePv','_Z17OS_ThreadGetValuev')]
  self.allowed.extend(self.actual_tls);self.tls={};self.tls_events=[];self.gl_draws=[]
  self.launch_args=0x2704000;self.worker_context=None;self.inject=False
 def hook(self,u,pc,size,user):
  if self.inject and pc==(0x267bfc if self.is64 else 0x1d228a):
   self.inject=False;self.worker_context=u.context_save();u.emu_stop();return
  if any((s['address']&~1)<=pc<(s['address']&~1)+s['size']for s in self.actual_tls):return
  name=self.stubs.get(pc)
  if name=='pthread_setspecific':
   key,value=[u.reg_read(r)for r in self.regs[:2]];self.tls[key]=value;self.tls_events.append({'api':name,'key':key,'value':hex(value)});self.ret()
  elif name=='pthread_getspecific':
   key=u.reg_read(self.regs[0]);value=self.tls.get(key,0);self.tls_events.append({'api':name,'key':key,'value':hex(value)});self.ret(value)
  elif name=='glDrawArrays':
   cell=self.launch_args+(0x10 if self.is64 else 8)
   self.gl_draws.append({'args':[u.reg_read(r)for r in self.regs[:3]],'nativeDispatchLR':hex(u.reg_read(self.lr)),'nativeTLSQueueValueDuringCallback':hex(self.pointer(cell))});self.ret()
  else:super().hook(u,pc,size,user)
 def prepare(self):
  self.call('_ZN11RenderQueue10InitializeEv',[])
  handle=self.pointer(self.e.by_name['GraphicsThreadHandle']['address'])
  self.pointer(handle+0x20,self.launch_args)
  self.pointer(self.launch_args,self.e.by_name['_Z14GraphicsThreadPv']['address'])
  self.pointer(self.launch_args+(8 if self.is64 else 4),0)
  self.pointer(self.launch_args+(0x10 if self.is64 else 8),0)
  self.u.mem_write(self.e.by_name['KillGraphicsThread']['address'],b'\0')
  self.u.mem_write(self.e.by_name['IsAndroidPaused']['address'],b'\0\0\0\0')
  return handle
 def start(self,handle,inject=False):
  self.inject=inject;sp=arm.UC_ARM64_REG_SP if self.is64 else arm.UC_ARM_REG_SP
  self.u.reg_write(sp,0x4200000);self.call('_Z12ANDRunThreadPv',[handle])
 def produce_while_paused(self):
  assert self.worker_context is not None
  sp=arm.UC_ARM64_REG_SP if self.is64 else arm.UC_ARM_REG_SP
  self.u.reg_write(sp,0x4000000);self.draw()
  self.u.context_restore(self.worker_context);self.worker_context=None
  at=self.u.reg_read(self.pc);self.u.emu_start(at if self.is64 else at|1,0x7000000,count=100000)
  assert self.u.reg_read(self.pc)==0x7000000

def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-world-next-worker-tls-dispatch-vm-v1','installedHooks':0,'actualPthreadThread':False,'actualEGLOrGLDriver':False,'nativeLifetimeLeaseProven':False,'ABIs':[]}
 expected={'arm64-v8a':{'main':0x267ba4,'flushDrain':0x2679d4,'finishDrain':0x267ae8},'armeabi-v7a':{'main':0x1d2241,'flushDrain':0x1d22a7,'finishDrain':0x1d23b1}}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in expected:
   raw=z.read('lib/'+abi+'/libGame.so');cases=[]
   for route,lr in expected[abi].items():
    vm=VM(raw,abi);handle=vm.prepare();vm.events.clear();vm.tls_events.clear()
    if route=='main':vm.draw()
    else:
     field='flush'if route=='flushDrain'else'finish';vm.u.mem_write(vm.queue+vm.layout[field],b'\1');vm.exit_on_post=True
    vm.start(handle,inject=route!='main')
    if route!='main':vm.produce_while_paused()
    assert len(vm.gl_draws)==1 and int(vm.gl_draws[0]['nativeDispatchLR'],16)==lr and int(vm.gl_draws[0]['nativeTLSQueueValueDuringCallback'],16)==vm.queue
    assert vm.gl_draws[0]['args']==[5,0,4]
    vm.u.reg_write(arm.UC_ARM64_REG_SP if vm.is64 else arm.UC_ARM_REG_SP,0x4000000)
    vm.call('_Z17OS_ThreadGetValuev',[]);assert vm.u.reg_read(vm.regs[0])==vm.queue
    cases.append({'route':route,'expectedRawNativeDispatchLR':hex(lr),'GLBoundaryDraw':vm.gl_draws[0],'pthreadTLSCalls':vm.tls_events,'existingNativeEvents':vm.events,'passed':True})
   out['ABIs'].append({'abi':abi,'GameSHA256':sha(raw),'cases':cases});print(json.dumps({'abi':abi,'dispatchRoutes':len(cases),'passed':True}),flush=True)
 out['passed']=True;out['cases']=6;out['limits']=['pthread TLS is a finite per-VM dictionary; no actual scheduler, pthread_join or worker lifetime is verified.','EGL make-current and GL calls are recorded API stubs; actual current-context/FBO/viewport remains the renderer API gate.','Raw LR values include the Thumb bit on ARM32. A future hook must preserve the exact typed char*& cursor and original dispatcher return.','Native CPU call-chain/TLS consistency is necessary evidence, not an end-to-end before-HUD lease or runtime feature.'];out['sourceSHA256']=sha(Path(__file__).read_bytes())
 (R/'worker-tls-dispatch-vm.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
