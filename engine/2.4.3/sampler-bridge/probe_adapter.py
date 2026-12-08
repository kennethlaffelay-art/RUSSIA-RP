"""Bounded real ARM C++ bridge execution; EGL/GL/TLS/allocator are named stubs."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('adapter_transport',OUT/'probe_transport.py');t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
s=importlib.util.spec_from_file_location('adapter_inventory',OUT/'inventory_native.py');i=importlib.util.module_from_spec(s);s.loader.exec_module(i)
def sha(b):return hashlib.sha256(b).hexdigest()
class VM:
 def __init__(self,raw):
  self.u,self.e=t.small_machine(raw);self.is64=self.e.bits==64;self.mask=(1<<(64 if self.is64 else 32))-1
  a=t.q.arm
  self.regs=[getattr(a,('UC_ARM64_REG_X'if self.is64 else'UC_ARM_REG_R')+str(n))for n in range(4)]
  self.lr=getattr(a,'UC_ARM64_REG_LR'if self.is64 else'UC_ARM_REG_LR');self.pc=getattr(a,'UC_ARM64_REG_PC'if self.is64 else'UC_ARM_REG_PC')
  self.stub={0x1000000+16*n:s['name']for n,s in enumerate(self.e.symbols)if not s['section']}
  self.emutls=self.e.by_name['__emutls_get_address']['address']&~1;self.heap=0x2000000;self.stop=0x3e00000
  self.u.hook_add(t.q.arm.UC_HOOK_CODE,self.hook)
 def ret(self,value=0):self.u.reg_write(self.regs[0],value&self.mask);self.u.reg_write(self.pc,self.u.reg_read(self.lr))
 def hook(self,u,pc,size,user):
  if pc==self.emutls:self.ret(0x3700100);return
  name=self.stub.get(pc)
  if name is None:return
  a=[u.reg_read(r)for r in self.regs]
  if name in('_Znwm','_Znwj'):
   assert a[0]<4096;v=self.heap;self.heap+=(a[0]+15)&~15;assert self.heap<0x2010000;self.ret(v);return
  if name=='_ZdlPv':self.ret();return
  if name in('memcpy','memmove'):
   assert a[2]<4096;u.mem_write(a[0],bytes(u.mem_read(a[1],a[2])));self.ret(a[0]);return
  if name=='memset':assert a[2]<4096;u.mem_write(a[0],bytes([a[1]&255])*a[2]);self.ret(a[0]);return
  if name=='memcmp':
   assert a[2]<4096;x=bytes(u.mem_read(a[0],a[2]));y=bytes(u.mem_read(a[1],a[2]));self.ret((x>y)-(x<y));return
  raise AssertionError('unexpected external import '+name)
 def call(self,name,args):
  for r,v in zip(self.regs,args):self.u.reg_write(r,v&self.mask)
  self.u.reg_write(self.lr,self.stop)
  self.u.emu_start(self.e.by_name[name]['address'],self.stop,count=1000000)
  assert self.u.reg_read(self.pc)==self.stop,'instruction budget exhausted'
  return self.u.reg_read(self.regs[0])
def main():
 report={'schema':'rrp-sampler-bridge-native-callback-v1','installedProductionHooks':0,'actualEGLGLOrOSExecuted':False,'vmMapBytes':0x4000000,'ABIs':{}}
 for abi in('arm64-v8a','armeabi-v7a'):
  raw=(OUT/(abi+'-probe_adapter.so')).read_bytes();vm=VM(raw)
  # The return PC comes from the actual compiled no-tail caller, not an offset
  # inferred from another ABI/version. Production uses its pinned native caller.
  ins=i.m.disassemble(vm.e,vm.e.by_name['RRP_Test_Invoke']);call=[v for v in ins if v['op']=='bl'];assert len(call)==1
  returnpc=int(call[0]['address'],16)+4;rows=[]
  cases=[('eligible',0,True,0xde1,0x2801,0x2703,1,1),('unknown-caller',0,False,0xde1,0x2801,0x2703,1,0),('foreign-hook',1,True,0xde1,0x2801,0x2703,1,0),('foreign-related',2,True,0xde1,0x2801,0x2703,1,0),('mutated-consumer',3,True,0xde1,0x2801,0x2703,1,0),('disabled-during-original',4,True,0xde1,0x2801,0x2703,1,0),('recursive-original',5,True,0xde1,0x2801,0x2703,2,1),('disabled-entry',6,True,0xde1,0x2801,0x2703,1,0),('nonmip',0,True,0xde1,0x2801,0x2601,1,0),('mag',0,True,0xde1,0x2800,0x2703,1,0),('foreign-target',0,True,0x8513,0x2801,0x2703,1,0),('signed-original-argument',0,False,0xde1,0x2801,-123456,1,0)]
  cases.append(('publication-window-inactive-api-unpublished',7,True,0xde1,0x2801,0x2703,1,0))
  for name,mode,exact,target,pname,param,originals,writes in cases:
   vm.call('RRP_Test_Setup',[mode,returnpc if exact else returnpc+4]);vm.call('RRP_Test_Invoke',[target,pname,param]);v=[vm.call('RRP_Test_Observe',[n])for n in range(10)]
   assert v[0]==originals and v[2]==writes and v[4]==0 and v[6:9]==[target,pname,param&0xffffffff]and v[9]==0,(abi,name,v)
   if not writes:assert v[1]==0,(abi,name,v)
   assert v[3]==int(mode==5)
   rows.append({'name':name,'observations':{'originalCalls':v[0],'extraQueries':v[1],'writes':v[2],'recursiveCalls':v[3],'orderingErrors':v[4],'activeAfter':bool(v[5]),'typedArguments':[v[6],v[7],v[8]],'tlsRestored':v[9]==0},'passed':True})
  faults=[]
  for mode,name,expected,slot,protects,cas in[(0,'normal-publish',39,20,2,1),(1,'restore-fails-own-rollback',59,10,3,2),(2,'restore-permanently-fails',27,10,3,2),(3,'foreign-first-CAS-refused',37,30,2,1),(4,'foreign-during-restore-preserved',43,30,3,2),(5,'writable-permission-refused',0,10,1,0),(6,'invalid-page-size',0,10,0,0),(7,'executable-page-refused',0,10,0,0),(8,'foreign-CAS-and-restore-retry',33,30,3,1)]:
   flags=vm.call('RRP_Test_Publish',[mode]);observed=[vm.call('RRP_Test_PublishObserve',[n])for n in range(3)]
   assert flags==expected and observed==[slot,protects,cas],(abi,name,flags,observed)
   faults.append({'name':name,'resultFlags':flags,'slotAfter':observed[0],'protectCalls':observed[1],'compareExchanges':observed[2],'passed':True})
  report['ABIs'][abi]={'fixtureSHA256':sha(raw),'compiledCallerReturnRVA':hex(returnpc),'cases':rows,'publicationFaultCases':faults,'passed':True};print(abi,len(rows),'+',len(faults),'PASS',flush=True)
 report['sourceSHA256']={f:sha((OUT/f).read_bytes())for f in('probe_adapter.py','probe_adapter.cpp','sampler_bridge.cpp','sampler_dispatch.h','sampler_bridge.h','publish_guard.h')};report['passed']=True
 report['limits']=['Actual compiled production hook/dispatch/ownership thunk executes in finite Unicorn CPU VM; only the named test fixture seeds module metadata and callback words.','GL/EGL/TLS allocation are explicit stubs: this does not prove a live Game installation, physical GPU context owner, dynamic linker install, mprotect success, or arbitrary concurrent foreign-code mutation safety.','Production retains one immutable caller/body/GOT-gated forwarding wrapper. Its current driver queries and pixel quality are qualified separately.']
 (OUT/'adapter-vm.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
if __name__=='__main__':main()
