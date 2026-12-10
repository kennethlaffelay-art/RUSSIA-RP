"""Execute the compiled deterministic component in bounded ARM instruction VMs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
LOADER=W/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py'
s=importlib.util.spec_from_file_location('rrp_light_transport_elf_loader',LOADER);loader=importlib.util.module_from_spec(s);s.loader.exec_module(loader)
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
END=0x3f00000;STACK=0x3800000
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 assert len(sys.argv)==2
 build=Path(sys.argv[1]).resolve();assert build.is_relative_to((R/'build').resolve())and build.name=='report.json'
 m=json.loads(build.read_bytes());assert m['status']=='passed'
 for name,pin in m['sourceBinding'].items():assert sha((W/name).read_bytes())==pin
 rows={}
 for abi in('armeabi-v7a','arm64-v8a'):
  b=m['artifacts'][abi];binary=W/b['path'];data=binary.read_bytes();assert len(data)==b['bytes']and sha(data)==b['sha256'];bits=64 if abi=='arm64-v8a'else 32
  u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if bits==64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0,0x4000000);elf=loader.load(u,data,0)
  if bits==32:u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000)
  def call(name):
   if bits==64:u.reg_write(a64.UC_ARM64_REG_SP,STACK);u.reg_write(a64.UC_ARM64_REG_X30,END)
   else:u.reg_write(a32.UC_ARM_REG_CPSR,0x30);u.reg_write(a32.UC_ARM_REG_SP,STACK);u.reg_write(a32.UC_ARM_REG_LR,END|1)
   try:u.emu_start(elf.by_name[name]['address'],END,count=20000000)
   except Exception as error:raise RuntimeError((abi,name,hex(u.reg_read(a64.UC_ARM64_REG_PC if bits==64 else a32.UC_ARM_REG_PC)),str(error)))from error
   pc=u.reg_read(a64.UC_ARM64_REG_PC if bits==64 else a32.UC_ARM_REG_PC);assert pc==END,(abi,name,'instruction bound exhausted',hex(pc))
   return u.reg_read(a64.UC_ARM64_REG_X0)if bits==64 else u.reg_read(a32.UC_ARM_REG_R0)|(u.reg_read(a32.UC_ARM_REG_R1)<<32)
  code=call('RunDeterministic')&0xffffffff;checks=call('GetChecks');failures=call('GetFailures');first=call('GetFirstFailure');state_size=call('GetSizeState');command_size=call('GetSizeCommand')
  assert code==0 and checks==m['deterministic']['checks']and checks>=200 and failures==0 and first==0
  rows[abi]={'status':'passed','actualReturnCode':code,'checks':checks,'failures':failures,'firstFailureCheck':first,'fixtureStateBytes':state_size,'commandBytes':command_size,'artifact':b,'executedEntry':elf.by_name['RunDeterministic'],'syntheticMemoryBytes':0x4000000,'instructionBoundPerCall':20000000,'externalCallStubs':[],'actualAndroidProcess':False,'actualGame':False,'threadConcurrencyExecutedInVM':False}
 report={'schema':'rrp-V7-policy-frozen-core-private-cache-backend-native-VM-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','buildReceiptSHA256':sha(build.read_bytes()),'sourceBinding':m['sourceBinding'],'loader':{'path':LOADER.relative_to(W).as_posix(),'sha256':sha(LOADER.read_bytes())},'runnerSHA256':sha(Path(__file__).read_bytes()),'ABIs':rows,'GameBinaryRead':False,'hooksInstalled':0,'physicalDevice':False,'scope':'Same compiled C++ context-thread cache tests execute ARM32/ARM64 instructions in bounded synthetic memory. No Game code, GPU or Android process executes; host two-thread proof is separate.'}
 p=build.parent/'native-vm.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'checks':{k:v['checks']for k,v in rows.items()}}))
if __name__=='__main__':main()
