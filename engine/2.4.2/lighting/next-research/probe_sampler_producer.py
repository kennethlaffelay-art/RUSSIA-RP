"""Finite native SetAniso packet/gate proof; OS mutex/allocator fixture stubs.
Uses historical read-only queue fixture definitions; writes only this folder.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
spec=importlib.util.spec_from_file_location('rrp_sampler_producer_base',OLD/'world/capture_immediate_queue.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
spec2=importlib.util.spec_from_file_location('rrp_sampler_producer_disasm',OLD/'lighting/world-boundary-research/audit_boundary.py');asm=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(asm)
NAME='_ZN9RQTexture8SetAnisoE11RQAnisoMode'
class VM(base.VM):
 def __init__(self,data,abi):
  super().__init__(data,abi);self.allowed.append(self.e.by_name[NAME]);self.cold=[]
  # ARM64 has a real direct out-of-line two-instruction RQCaps-byte read.
  if self.is64:
   body=asm.asm(self.e,self.e.by_name[NAME]);jump=next(i for i in body if i['address']=='0x269000')
   assert jump['op']=='b'and jump['args']=='#0x26a2c4'
   sym={'address':int(jump['args'][1:],16),'size':8};self.cold=asm.asm(self.e,sym)
   assert [(i['op'],i['args'])for i in self.cold]==[('ldrb','w8, [x8, #7]'),('b','#0x269004')]
   self.allowed.append(sym)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-evening-native-aniso-producer-vm-v1','installedHooks':0,'physicalGameFrameVerified':False,'GLDriverExecuted':False,'realThreadSynchronizationProven':False,'ABIs':{}}
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.1.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   data=z.read('lib/'+abi+'/libGame.so');assert sha(data)==base.arm.PINS[abi];cases=[]
   for caps,initial,requested in((0,0xffffffff,0),(1,0,0),(1,0xffffffff,0),(1,0xffffffff,1),(1,0xffffffff,2)):
    vm=VM(data,abi);defaults=vm.setup();assert defaults==[1,1]
    dispatch=vm.pointer(vm.queue+23*(8 if vm.is64 else 4))
    assert dispatch==vm.e.by_name['_Z25RQ_Command_rqTextureAnisoRPc']['address']
    vm.u.mem_write(vm.e.by_name['RQCaps']['address']+7,bytes((caps,)))
    texture=0x2200000;cacheOffset=0x24 if vm.is64 else 0x20;vm.u.mem_write(texture,bytes(128));vm.u.mem_write(texture+cacheOffset,struct.pack('<I',initial))
    before=vm.pointer(vm.queue+vm.layout['write']);vm.call(NAME,[texture,requested]);after=vm.pointer(vm.queue+vm.layout['write']);head=vm.pointer(vm.queue+vm.layout['head'])
    cached=struct.unpack('<I',vm.u.mem_read(texture+cacheOffset,4))[0];assert cached==requested
    queued=bool(caps and initial!=requested);assert after==before+((16 if vm.is64 else 12)if queued else 0)and head==after
    payload=None
    if queued:
     raw=bytes(vm.u.mem_read(before,after-before));opcode=struct.unpack_from('<I',raw)[0];ptr=struct.unpack_from('<Q'if vm.is64 else'<I',raw,4)[0];mode=struct.unpack_from('<I',raw,4+(8 if vm.is64 else 4))[0]
     assert opcode==23 and ptr==texture and mode==requested;payload={'opcode':opcode,'texture':hex(ptr),'mode':mode}
    cases.append({'controlledRQCapsByte7':caps,'cachedBefore':initial,'requestedMode':requested,'cachedAfter':cached,'nativeBytesEnqueued':after-before,'payload':payload,'nativeConstructorOpcode23Consumer':hex(dispatch),'passed':True})
   # Failed/disabled capability still changes the cache; a later cap transition
   # plus the same mode will not enqueue. This is native behavior, not a bugfix.
   vm=VM(data,abi);vm.setup();texture=0x2200000;co=0x24 if vm.is64 else 0x20;capsaddr=vm.e.by_name['RQCaps']['address']+7
   vm.u.mem_write(texture,bytes(128));vm.u.mem_write(texture+co,struct.pack('<I',0xffffffff));before=vm.pointer(vm.queue+vm.layout['write'])
   vm.u.mem_write(capsaddr,b'\0');vm.call(NAME,[texture,0]);vm.u.mem_write(capsaddr,b'\1');vm.call(NAME,[texture,0]);after=vm.pointer(vm.queue+vm.layout['write']);assert after==before
   cases.append({'controlledCapTransition':[0,1],'sameRequestedMode':0,'cacheUpdatedWhileDisabled':True,'secondCallEmitsNothing':True,'nativeBytesEnqueued':0,'passed':True})
   out['ABIs'][abi]={'GameSHA256':sha(data),'cases':cases,'ARM64OutOfLineNativeCapsRead':vm.cold,'passed':True}
   print(json.dumps({'abi':abi,'cases':len(cases),'passed':True}),flush=True)
 out['passed']=True;out['cases']=12;out['sourceSHA256']=sha(Path(__file__).read_bytes());out['limits']=['RQCaps byte7 and cache/queue memory are synthetic; no claim about live capabilities, player texture classification, GPU extension or startup state.','Constructor allocation and native OS mutex boundaries are existing finite stubs; no real queue concurrency/lifetime or thread ownership is proven.','This models native threaded mode1 only with ample ring space, not internal flush or native worker execution.']
 (ROOT/'sampler-producer-vm.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
