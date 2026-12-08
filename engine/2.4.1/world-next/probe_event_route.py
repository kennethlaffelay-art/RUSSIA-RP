"""Read-only CPU call-chain plus finite rsIDLE event dispatch.
Only original Game event-handler instructions execute; Idle itself is a stub.
This establishes a native path, not exclusive live thread ownership after MP.
"""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
sys.path.insert(0,str(R))
import probe_lifecycle as life
from unicorn import UC_HOOK_MEM_READ
spec=importlib.util.spec_from_file_location('rrp_event_reader',R/'audit_reuse.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)

class VM(life.VM):
 def __init__(self,raw,abi):
  super().__init__(raw,abi)
  self.allowed.extend(self.e.by_name[n]for n in('_Z14RsEventHandler7RsEventPv','_Z15AppEventHandler7RsEventPv'))
  self.flag_address=None;self.idles=[];self.u.hook_add(UC_HOOK_MEM_READ,self.read)
 def read(self,u,access,address,size,value,user):
  if u.reg_read(self.pc)==(0x4d9458 if self.is64 else 0x3f6f40):self.flag_address=address
 def hook(self,u,pc,size,user):
  if self.stubs.get(pc)=='_Z4IdlePvb':
   self.idles.append({'args':[u.reg_read(r)for r in self.regs[:2]],'nativeCallerLR':hex(u.reg_read(self.lr))});self.ret()
  else:super().hook(u,pc,size,user)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 names=['_Z12MainGameFuncPv','_Z11DoGameStatev','_Z14RsEventHandler7RsEventPv','_Z15AppEventHandler7RsEventPv']
 links=[('_Z12MainGameFuncPv','_Z11DoGameStatev'),('_Z11DoGameStatev','_Z14RsEventHandler7RsEventPv'),('_Z14RsEventHandler7RsEventPv','_Z15AppEventHandler7RsEventPv'),('_Z15AppEventHandler7RsEventPv','_Z4IdlePvb')]
 out={'schema':'rrp-world-next-cpu-event-route-v1','installedHooks':0,'actualIdleOrGLExecuted':False,'exclusiveNativeThreadOwnershipProven':False,'ABIs':{}}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libGame.so');e,inventory=base.b.inventory(raw,names);chain=[]
   for caller,callee in links:
    calls=[c for c in inventory['functions'][caller]['calls']if c.get('symbol')==callee];assert calls
    chain.append({'caller':caller,'callee':callee,'exactCallsites':calls})
   vm=VM(raw,abi);vm.call('_Z14RsEventHandler7RsEventPv',[26,1]);assert vm.flag_address is not None
   address=vm.flag_address;cases=[]
   for flag in(0,1):
    vm=VM(raw,abi);vm.u.mem_write(address,bytes([flag]));vm.call('_Z14RsEventHandler7RsEventPv',[26,1])
    assert len(vm.idles)==1 and vm.idles[0]['args']==[1,1-flag]
    cases.append({'event':26,'parameter':1,'controlledPrivateFlag':flag,'actualIdleStubCall':vm.idles[0],'passed':True})
   out['ABIs'][abi]={'GameSHA256':sha(raw),'functions':inventory['functions'],'callChain':chain,'rsIDLEEventNumberFromCallerAndPredicate':26,'cases':cases}
   print(json.dumps({'abi':abi,'chainLinks':len(chain),'nativeDispatchCases':len(cases),'passed':True}),flush=True)
 out['limits']=['A direct CPU path MainGameFunc -> DoGameState -> RsEventHandler -> AppEventHandler -> Idle exists. This does not exclude other direct/indirect event callers or post-load MP patches.','The same MainGameFunc contains the known Flush -> Kill shutdown path; full live producer/worker thread identity and successful join remain separate requirements.','Idle/renderer/scene/Game process were not started; this VM ends at a recorded Idle API stub.'];out['sourceSHA256']=sha(Path(__file__).read_bytes())
 (R/'cpu-event-route-proof.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
