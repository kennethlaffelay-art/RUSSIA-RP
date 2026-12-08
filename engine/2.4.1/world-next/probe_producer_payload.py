"""Finite real draw producer with real ES2Shader::Select virtual side effects.
No Game hooks/GL. A synthetic zeroed shader/bindings supplies bounded data.
Existing native semaphore wait is modeled as in probe_lifecycle, never added.
"""
from pathlib import Path
import hashlib,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
sys.path.insert(0,str(R))
import probe_lifecycle as life
class VM(life.VM):
 def __init__(self,raw,abi):
  super().__init__(raw,abi)
  self.allowed.extend(self.e.by_name[n]for n in('_ZN9ES2Shader6SelectEv','_ZN16ES2VectorBinding5ApplyEj'))
  self.pointer(self.vtable+(0x30 if self.is64 else 0x18),self.e.by_name['_ZN9ES2Shader6SelectEv']['address'])
 def hook(self,u,pc,size,user):
  name=self.stubs.get(pc)
  if name=='memcpy':
   dest,source,count=[u.reg_read(r)for r in self.regs[:3]];assert count<=4096
   u.mem_write(dest,bytes(u.mem_read(source,count)));self.event(name,[dest,source,count]);self.ret(dest)
  else:super().hook(u,pc,size,user)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-world-next-draw-producer-payload-vm-v1','installedHooks':0,'actualGameProcess':False,'actualGLDriver':False,'ABIs':[]}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libGame.so');cases=[]
   for preflush in(False,True):
    vm=VM(raw,abi);vm.setup();vm.writes.clear();vm.events.clear()
    if preflush:vm.set_positions(1024*1024-1024);vm.pause_wait=True
    before=vm.state();vm.draw();waiting=None
    if preflush:
     assert vm.wait_context is not None;waiting=vm.state();vm.worker();vm.resume_wait()
    after=vm.state();payload=after['write']-12;words=struct.unpack('<III',vm.u.mem_read(payload,12));opcode=struct.unpack('<I',vm.u.mem_read(payload-4,4))[0]
    assert opcode==15 and words==(1,0,4)and after['write']==after['head']
    assert after['write']-vm.ring>(16 if not preflush else 0)
    cases.append({'nativeShaderSelectExecuted':True,'nativeVectorBindingsAreZeroedFiniteInputs':True,'nativeSelectPreFlushTriggered':preflush,'before':before,'waiting':waiting,'after':after,'drawPayloadAddress':hex(payload),'drawOpcode':opcode,'drawWords':list(words),'payloadIsExactlyWriteMinus12':True,'queueWrites':vm.writes,'externalEvents':vm.events,'passed':True})
   out['ABIs'].append({'abi':abi,'GameSHA256':sha(raw),'cases':cases});print(json.dumps({'abi':abi,'cases':len(cases),'passed':True}),flush=True)
 out['passed']=True;out['cases']=4;out['limits']=['Only these zeroed shader/vector inputs; other shader dirty-state branches remain instruction evidence.','The after-return write pointer is not a producer ownership certificate in the presence of unknown concurrent writes/reuse.','Pre-native epoch token must span virtual Select, including its internal existing Flush; it cannot start only at the final draw packet.','No live thread ownership, native join lease or physical frame/HUD proof.'];out['sourceSHA256']=sha(Path(__file__).read_bytes())
 (R/'producer-payload-vm.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
