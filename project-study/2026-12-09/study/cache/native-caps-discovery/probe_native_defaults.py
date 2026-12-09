"""Finite real helper defaults plus CFG review of a conservative scan candidate."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_caps_defaults_base',OUT/'probe_caps.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base);chain=base.chain
t=importlib.util.spec_from_file_location('rrp_caps_defaults_queue',OUT.parent/'native-upload-chain/probe_queue_invariant.py');queue=importlib.util.module_from_spec(t);t.loader.exec_module(queue)
def sha(b):return hashlib.sha256(b).hexdigest()

class RealLowSpecQueue(queue.QueueProbe):
 def __init__(self,data,e,u):
  super().__init__(data,e,u);s=e.by_name['_Z15IsLowSpecDevicev'];self.allowed.append((s['address']&~1,(s['address']&~1)+s['size']));self.actualLowSpecCalls=0
 def hook(self,u,pc,size,user):
  if(pc&~1)==(self.e.by_name['_Z15IsLowSpecDevicev']['address']&~1):self.actualLowSpecCalls+=1;return
  super().hook(u,pc,size,user)

def cfg_reachable(instructions,start):
 bypc={int(i['address'],16):i for i in instructions};todo=[start];seen=set()
 while todo:
  pc=todo.pop()
  if pc in seen:continue
  seen.add(pc);i=bypc[pc];op,args=i['op'],i['args']
  if op=='ret':continue
  if op=='b':todo.append(int(args[1:],16));continue
  if op.startswith('b.')or op in('cbz','cbnz','tbz','tbnz'):todo.append(int(args.rsplit('#',1)[1],16))
  assert op not in('br','blr'),'Unexpected indirect branch in reviewed local case'
  todo.append(pc+4)
 return seen

def main():
 result={'schema':'rrp-native-capability-defaults-and-candidate-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','GLDriverOrAndroidGameExecuted':False,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,pin in chain.capture.PINS.items():
   data=apk.read('lib/'+abi+'/libGame.so');assert sha(data)==pin
   u,e=chain.capture.machine(data);chain.finish_absolute_relocations(u,e,data)
   is64=e.bits==64;regs=(chain.UC_ARM64_REG_X0,chain.UC_ARM64_REG_X30,chain.UC_ARM64_REG_PC)if is64 else(chain.UC_ARM_REG_R0,chain.UC_ARM_REG_LR,chain.UC_ARM_REG_PC)
   def actual(name):
    u.reg_write(regs[1],0x7000000);u.emu_start(e.by_name[name]['address'],0x7000000,count=1000);assert u.reg_read(regs[2])==0x7000000;return u.reg_read(regs[0])
   low=actual('_Z15IsLowSpecDevicev');assert low==0;dxt=actual(base.DXT);assert dxt==1;chips=[]
   for value in(0,1,2,3):
    u.mem_write(e.by_name['deviceChip']['address'],struct.pack('<I',value));got=actual('_Z13OS_SystemChipv');assert got==value;chips.append({'cachedDeviceChip':value,'returned':got})
   actual(base.TEXINIT);pool=e.by_name['es2TexPool'];offset=24 if is64 else 16;poolvalue=struct.unpack('<I',bytes(u.mem_read(pool['address']+offset,4)))[0];assert poolvalue==0x400000
   qu,qe=chain.capture.machine(data);chain.finish_absolute_relocations(qu,qe,data);q=RealLowSpecQueue(data,qe,qu);ctor=q.ctor(False);assert ctor['state']['capacity']==0x100000 and q.actualLowSpecCalls==2;qu.hook_del(q.handle)
   _,inv=chain.base.inventory(data,['_Z15IsLowSpecDevicev',base.DXT,'_Z13OS_SystemChipv',base.TEXINIT,'_Z15_rwOpenGLSystemiPvS_i'])
   row={'GameSHA256':pin,'actualIsLowSpecDeviceReturn':low,'actualCanVideoCardDoDXTReturn':dxt,'OS_SystemChipReadsCachedField':chips,'ES2TexPoolField':{'symbol':pool,'offset':offset,'value':poolvalue,'semanticLimit':'Pool field value; not asserted total VRAM, total texture budget or maximum texture size.'},'realHelperQueueCtor':ctor,'nativeLowSpecCallsInCtor':q.actualLowSpecCalls,'staticInventory':inv}
   if is64:
    fn=inv['functions']['_Z15_rwOpenGLSystemiPvS_i'];reachable=cfg_reachable(fn['disassembly'],0x242fcc);candidates=[0x243048,0x243070,0x24307c,0x243088,0x243098,0x24309c];assert not reachable.intersection(candidates)
    row['conservativeWriterCandidateReview']={'candidateFunction':fn['name'],'capsReadCaseStart':'0x242fcc','capsReadCaseReachablePCs':[hex(v)for v in sorted(reachable)],'candidateStorePCs':[hex(v)for v in candidates],'capsReadCaseReachesCandidateStores':False,'classification':'False positive in linear scan: x19 is formal output arg1 in other jump-table cases; only read case changes x19 to RQCaps and returns before those stores.','scope':'Local CFG assumes ordinary ABI preservation of callee-saved x19; indirect external mutations remain outside this review.'}
   result['ABIs'][abi]=row;print(json.dumps({'abi':abi,'realIsLowSpec':low,'realDXTHelper':dxt,'actualQueueCapacity':ctor['state']['capacity'],'es2PoolField':poolvalue}),flush=True)
 result['limits']=['No synthetic low-spec return is used for these native-default queue constructor cases; allocation and mutex creation remain finite stubs.','Cached deviceChip values are synthetic guest data and do not identify the actual physical GPU.','Conservative direct-reference scan is not a complete alias/control-flow proof; reviewed local false positive is explicitly recorded.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT/'probe_caps.py',OUT.parent/'native-upload-chain/probe_queue_invariant.py')]
 p=OUT/'native-defaults-proof-v1.json';p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}),flush=True)
if __name__=='__main__':main()
