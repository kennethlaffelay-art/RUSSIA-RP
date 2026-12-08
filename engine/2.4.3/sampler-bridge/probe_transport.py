"""Finite native2.4.2 mip producer/dispatcher/GL-call traces, explicit OS/GL stubs."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[2]
spec=importlib.util.spec_from_file_location('late_sampler_queue',ROOT/'work/engine-upgrade-20261208/world/capture_immediate_queue.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
spec=importlib.util.spec_from_file_location('late_sampler_loader',ROOT/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
SET='_ZN9RQTexture10SetMipModeE9RQMipMode';CONSUMER='_Z27RQ_Command_rqTextureMipModeRPc';CREATE='_ZN9RQTexture6CreateE15RQTextureFormatjjb'
def small_machine(raw):
 is64=raw[4]==2;u=b.Uc(b.UC_ARCH_ARM64,b.UC_MODE_ARM)if is64 else b.Uc(b.UC_ARCH_ARM,b.UC_MODE_THUMB);u.mem_map(0,0x4000000);e=b.load(u,raw,0)
 for sec in e.sections:
  if sec['type']not in(4,9):continue
  for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
   slot,info=struct.unpack_from('<QQ'if is64 else'<II',raw,off);index=info>>(32 if is64 else 8);typ=info&((1<<32)-1 if is64 else 255)
   if index>=len(e.symbols)or e.symbols[index]['section']or typ not in((1025,1026)if is64 else(21,22)):continue
   u.mem_write(slot,struct.pack('<Q'if is64 else'<I',0x1000000+16*index))
 if is64:u.reg_write(q.arm.UC_ARM64_REG_SP,0x3800000);u.reg_write(q.arm.UC_ARM64_REG_TPIDR_EL0,0x3700000)
 else:u.reg_write(q.arm.UC_ARM_REG_SP,0x3800000);u.reg_write(q.arm.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(q.arm.UC_ARM_REG_FPEXC,0x40000000)
 return u,e
class VM(q.VM):
 def __init__(self,raw,abi):
  previous=q.arm.machine;q.arm.machine=small_machine
  try:super().__init__(raw,abi)
  finally:q.arm.machine=previous
  self.allowed.extend(self.e.by_name[n]for n in(SET,CREATE));self.active=0;self.bindings={};self.events=[];self.new_texture=0x2200000
 def hook(self,u,pc,size,user):
  name=self.stubs.get(pc);args=[u.reg_read(r)for r in self.regs]
  if name in('_Znwm','_Znwj'):
   assert args[0]==(56 if self.is64 else 44),args[0];u.mem_write(self.new_texture,bytes(128));self.ret(self.new_texture);return
  if name=='glActiveTexture':self.active=args[0]-0x84c0;self.events.append({'call':name,'args':args[:1],'nativeLR':hex(u.reg_read(self.lr))});self.ret();return
  if name=='glBindTexture':
   assert args[0]==0xde1;self.bindings[self.active]=args[1];self.events.append({'call':name,'args':args[:2],'activeUnit':self.active,'nativeLR':hex(u.reg_read(self.lr))});self.ret();return
  if name=='glTexParameteri':
   self.events.append({'call':name,'args':args[:3],'activeUnit':self.active,'actualBound2D':self.bindings.get(self.active,0),'nativeLR':hex(u.reg_read(self.lr))});self.ret();return
  return super().hook(u,pc,size,user)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 report={'schema':'rrp-late-native-mip-transport-v1','installedHooks':0,'actualGLDriverExecuted':False,'GLAndOSAreExplicitStubs':True,'boundedVMMapBytes':0x4000000,'ABIs':{}}
 with zipfile.ZipFile(ROOT/'outputs/RUSSIA-RP-2.4.2.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libGame.so');assert sha(raw)==q.arm.PINS[abi]
   is64=abi=='arm64-v8a';flag=0x10 if is64 else 0xc;cache=0x20 if is64 else 0x1c;handle=0x30 if is64 else 0x28;rows=[]
   for force,initial,requested,texid in((0,0xffffffff,0,12345),(0,0xffffffff,1,12345),(0,0xffffffff,2,12345),(0,2,2,12345),(1,0xffffffff,0,12345),(1,0xffffffff,1,12345),(1,0xffffffff,0xffffffff,12345),(0,0xffffffff,3,12345),(0,0xffffffff,2,0)):
    vm=VM(raw,abi);vm.setup();texture=0x2200000;vm.u.mem_write(texture,bytes(128));vm.u.mem_write(texture+flag,bytes((force,)));vm.u.mem_write(texture+cache,struct.pack('<I',initial));vm.u.mem_write(texture+handle,struct.pack('<I',texid))
    dispatch=vm.pointer(vm.queue+20*(8 if is64 else 4));assert dispatch==vm.e.by_name[CONSUMER]['address']
    before=vm.pointer(vm.queue+vm.layout['write']);vm.call(SET,[texture,requested]);after=vm.pointer(vm.queue+vm.layout['write']);actual=struct.unpack('<I',vm.u.mem_read(texture+cache,4))[0];mode=2 if force else requested
    queued=mode!=initial;assert actual==mode and after-before==((16 if is64 else 12)if queued else 0)
    vm.call('_ZN11RenderQueue7ProcessEv',[vm.queue]);parameters=[e for e in vm.events if e['call']=='glTexParameteri'];minimum=[e for e in parameters if e['args'][1]==0x2801]
    expected={0:0x2601,1:0x2701,2:0x2703}.get(mode)
    assert len(minimum)==int(queued and expected is not None)
    if minimum:
     e=minimum[0];assert e['args']==[0xde1,0x2801,expected]and e['actualBound2D']==texid
     assert int(e['nativeLR'],16)&~1==(0x265910 if is64 else 0x1d03d0)
    if parameters:assert parameters[-1]['args']==[0xde1,0x2800,0x2601]
    rows.append({'mipFlag':force,'cachedBefore':initial,'requestedMode':requested,'effectiveMode':mode,'nativeBytesEnqueued':after-before,'GLCalls':vm.events,'passed':True})
   frequency=[]
   for force in(0,1):
    vm=VM(raw,abi);vm.setup();texture=0x2200000;vm.u.mem_write(texture,bytes(128));vm.u.mem_write(texture+flag,bytes((force,)));vm.u.mem_write(texture+cache,struct.pack('<I',0xffffffff));before=vm.pointer(vm.queue+vm.layout['write'])
    for i in range(1000):vm.call(SET,[texture,(i%3)if force else 2])
    delta=vm.pointer(vm.queue+vm.layout['write'])-before;assert delta==(16 if is64 else 12)
    frequency.append({'mipFlag':force,'producerCalls':1000,'requestedModes':'0,1,2 cycling'if force else'constant2','commandsEnqueued':1,'bytesEnqueued':delta,'passed':True})
   creation=[]
   for mip in(0,1):
    vm=VM(raw,abi);vm.setup();vm.call(CREATE,[0,64,64,mip]);v=bytes(vm.u.mem_read(vm.new_texture+flag,1))[0];cv=struct.unpack('<I',vm.u.mem_read(vm.new_texture+cache,4))[0]
    assert v==mip and cv==0,(abi,mip,v,hex(cv))
    creation.append({'nativeBoolArgument':mip,'storedMipFlag':v,'initialModeCache':cv,'passed':True})
   report['ABIs'][abi]={'GameSHA256':sha(raw),'nativeProducer':SET,'nativeConsumer':CONSUMER,'nativeDispatchOpcode':20,'consumerRVA':hex(vm.e.by_name[CONSUMER]['address']),'minimumCallReturnRVA':hex(0x265910 if is64 else 0x1d03d0),'cases':rows,'frequency':frequency,'nativeCreation':creation,'passed':True}
   print(json.dumps({'abi':abi,'cases':len(rows),'frequency':2,'creation':2,'passed':True}),flush=True)
 report['passed']=True;report['sourceSHA256']=sha(Path(__file__).read_bytes());report['limits']=['Finite native CPU instruction/queue traces with synthetic objects and recorded GL calls; no live Game/context/physical GPU owner or concurrency proof.','Current EGL/driver state, bound texture and sampler guards belong to the separate actual-GL core qualification.','Frequency cases prove native cache suppression for controlled same-object requests, not measured game FPS or live material/texture distributions.','Native anisotropy has its own existing requested-state cache; the new policy is opportunistic and may be overwritten by later native commands.']
 (OUT/'transport-vm.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
if __name__=='__main__':main()
