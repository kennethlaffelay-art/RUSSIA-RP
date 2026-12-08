"""Finite exact native sampler consumer/CheckAniso instructions, GL imports stubs.
No Game process, GL driver, context, hooks, live texture handles or GPU claims.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
spec=importlib.util.spec_from_file_location('rrp_sampler_vm_base',OLD/'lighting/headlights/verify_native_abi.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from unicorn import UC_HOOK_CODE
CHECK='_Z10CheckAnisov'; CONSUMER='_Z25RQ_Command_rqTextureAnisoRPc'
PINS={'arm64-v8a':'89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942','armeabi-v7a':'f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17'}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 report={'schema':'rrp-evening-native-aniso-consumer-vm-v1','installedHooks':0,'physicalGameFrameVerified':False,'GLDriverExecuted':False,'GLCallsAreExplicitStubs':True,'ABIs':{}}
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.1.apk')as z:
  for abi,pin in PINS.items():
   data=z.read('lib/'+abi+'/libGame.so');assert sha(data)==pin
   u=base.Uc(base.UC_ARCH_ARM64,base.UC_MODE_ARM)if abi=='arm64-v8a'else base.Uc(base.UC_ARCH_ARM,base.UC_MODE_THUMB)
   u.mem_map(0,0x4000000);e=base.load(u,data,0);is64=e.bits==64;ptr=8 if is64 else 4;fmt='<Q'if is64 else'<I';events=[];stubs={};relocations={}
   regs=[getattr(base.a64,'UC_ARM64_REG_X'+str(i))for i in range(4)]if is64 else[getattr(base.a32,'UC_ARM_REG_R'+str(i))for i in range(4)]
   sp=base.a64.UC_ARM64_REG_SP if is64 else base.a32.UC_ARM_REG_SP;lr=base.a64.UC_ARM64_REG_X30 if is64 else base.a32.UC_ARM_REG_LR;pcReg=base.a64.UC_ARM64_REG_PC if is64 else base.a32.UC_ARM_REG_PC
   if not is64:u.reg_write(base.a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(base.a32.UC_ARM_REG_FPEXC,0x40000000)
   for section in e.sections:
    if section['type']not in(4,9):continue
    for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
     slot,info=struct.unpack_from('<QQ'if is64 else'<II',data,off);index=info>>(32 if is64 else 8)
     if index>=len(e.symbols):continue
     symbol=e.symbols[index];relocations[slot]=symbol['name']
     if not symbol['section']and symbol['name'].startswith('gl'):
      target=0x3f10000+index*16;stubs[target]=symbol['name'];u.mem_write(slot,struct.pack(fmt,target))
   def hook(uc,pc,size,user):
    if pc==base.END:uc.emu_stop();return
    if pc==0x3f01000:raise RuntimeError('Unexpected unresolved native import')
    name=stubs.get(pc)
    if name:
     args=[uc.reg_read(r)for r in regs[:3]]
     if name=='glTexParameterf':args[2]=struct.unpack('<f',struct.pack('<I',uc.reg_read(base.a64.UC_ARM64_REG_S0)if is64 else args[2]))[0]
     assert name in('glActiveTexture','glBindTexture','glTexParameterf'),name
     events.append({'name':name,'args':args[:1]if name=='glActiveTexture'else args[:2]if name=='glBindTexture'else args})
     uc.reg_write(pcReg,uc.reg_read(lr))
   u.hook_add(UC_HOOK_CODE,hook)
   def call(name,arg):
    u.reg_write(sp,0x3800000);u.reg_write(lr,base.END|(0 if is64 else 1));u.reg_write(regs[0],arg)
    u.emu_start(e.by_name[name]['address'],base.END,count=10000)
    assert u.reg_read(pcReg)&~1==base.END
   available=e.by_name['AnisoAvailable']['address'];checks=[]
   for before in(0,1,255):
    u.mem_write(available,bytes((before,)));events.clear();call(CHECK,0);after=bytes(u.mem_read(available,1))[0]
    assert after==0 and not events
    checks.append({'before':before,'after':after,'GLCalls':list(events),'passed':True})
   cases=[];holder=0x2000000;payload=0x2001000;texture=0x2002000;handleOffset=0x30 if is64 else 0x28
   for mode in(0,1,2,0xffffffff):
    events.clear();u.mem_write(texture,bytes(128));u.mem_write(texture+handleOffset,struct.pack('<I',12345))
    u.mem_write(payload,struct.pack(fmt,texture)+struct.pack('<I',mode));u.mem_write(holder,struct.pack(fmt,payload));call(CONSUMER,holder)
    after=struct.unpack(fmt,bytes(u.mem_read(holder,ptr)))[0];assert after==payload+ptr+4
    params=[event for event in events if event['name']=='glTexParameterf'];binds=[event for event in events if event['name']=='glBindTexture']
    assert binds==[{'name':'glBindTexture','args':[0xde1,12345]}]
    expected=2. if mode==0 else 4. if mode==1 else None
    assert params==([]if expected is None else[{'name':'glTexParameterf','args':[0xde1,0x84fe,expected]}]),(abi,mode,params)
    cases.append({'modeUnsigned':mode,'nativePayloadBytesConsumed':after-payload,'textureHandleIsSynthetic':True,'GLCalls':list(events),'expectedAnisoValue':expected,'passed':True})
   report['ABIs'][abi]={'GameSHA256':pin,'checkAniso':checks,'consumerCases':cases,'relevantGOTSymbols':{hex(slot):name for slot,name in relocations.items()if name in('AnisoAvailable','RQCaps','_ZN9RQTexture8selectedE')},'functions':{name:e.by_name[name]for name in(CHECK,CONSUMER)},'passed':True}
   print(json.dumps({'abi':abi,'CheckAnisoCases':len(checks),'consumerCases':len(cases),'passed':True}),flush=True)
 report['passed']=True;report['cases']=14;report['sourceSHA256']=sha(Path(__file__).read_bytes());report['limits']=['GL functions are finite record-only stubs; no actual extension availability, GL errors, sampling, output quality or GPU owner verification.','Only the documented synthetic texture object fields read by this consumer are initialized; no lifetime, classification, allocation or concurrent queue proof.','CheckAniso stores false, but full startup/write closure and RQCaps derivation remain separate static research.']
 (ROOT/'sampler-consumer-vm.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
