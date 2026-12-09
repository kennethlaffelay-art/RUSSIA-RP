"""Finite exact MP post-filesystem selector slice, not whole MP loading or a hook.
Guest registers represent recorded availability bits at the post-probe boundary.
The original Game loader function call is captured, never executed by this slice.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,itertools,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_mp_bank_parent',OUT/'probe_banks.py');banks=importlib.util.module_from_spec(s);s.loader.exec_module(banks);chain=banks.chain
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
from unicorn.arm_const import *
LOAD=banks.LOAD;PINS={'arm64-v8a':'2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd','armeabi-v7a':'ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907'}
def sha(b):return hashlib.sha256(b).hexdigest()

def run_abi(data,abi):
 u,e=chain.capture.machine(data);chain.finish_absolute_relocations(u,e,data);is64=e.bits==64;ps=8 if is64 else 4;pf='<Q'if is64 else'<I'
 regs=[getattr(chain,'UC_ARM64_REG_X'+str(i))for i in range(8)]if is64 else[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
 pc_reg,sp_reg,lr_reg=(UC_ARM64_REG_PC,UC_ARM64_REG_SP,UC_ARM64_REG_X30)if is64 else(UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR)
 start=0x1cbdac if is64 else 0x13872a;gamebase=0x2000000;caps=gamebase+(0x896130 if is64 else 0x6b8b9c);sp=0x4000000;bankname=0x5000000;handleptr=0x5010000;stop=0x5020000
 u.mem_write(bankname,b'loader_car\0');u.mem_write(handleptr,struct.pack(pf,0x12345000))
 externals={0x1000000+16*i:r['name']for i,r in enumerate(e.symbols)if not r['section']and r['name']}
 events=[];seen=[]
 def arg(i):return u.reg_read(regs[i])if i<len(regs)else struct.unpack(pf,bytes(u.mem_read(u.reg_read(sp_reg)+(i-len(regs))*ps,ps)))[0]
 def hook(uc,pc,size,user):
  if(pc&~1)==stop:
   events.append({'boundary':'original-Game-Load','bankPointer':arg(0),'fullLoadBool':arg(1),'selectedFormat':arg(2),'callPC':hex(u.reg_read(lr_reg)&~1)});u.emu_stop();return
  if externals.get(pc&~1)=='dlsym':
   addr=arg(1);ss=bytearray()
   for off in range(512):
    value=u.mem_read(addr+off,1)[0]
    if not value:break
    ss.append(value)
   name=ss.decode('ascii');assert name==LOAD;seen.append(name);u.reg_write(regs[0],stop|(0 if is64 else 1));u.reg_write(pc_reg,u.reg_read(lr_reg))
 h=u.hook_add(UC_HOOK_CODE,hook);rows=[]
 for capbits in itertools.product((0,1),repeat=3):
  for available in itertools.product((0,1),repeat=3):
   if not any(available):continue
   for requested in(1,4,5,6):
    events.clear();seen.clear();u.mem_write(caps,b'\0'*16);u.mem_write(caps+3,bytes(capbits));u.reg_write(sp_reg,sp);u.mem_write(sp,b'\0'*256)
    if is64:
     for r,v in((UC_ARM64_REG_X19,bankname),(UC_ARM64_REG_W20,requested),(UC_ARM64_REG_W21,available[0]),(UC_ARM64_REG_W22,available[1]),(UC_ARM64_REG_W23,available[2]),(UC_ARM64_REG_X26,handleptr)):u.reg_write(r,v)
     u.mem_write(sp+0x10,struct.pack('<Q',gamebase));u.mem_write(sp+0x1c,struct.pack('<I',0))
    else:
     for r,v in((UC_ARM_REG_R10,bankname),(UC_ARM_REG_R11,requested),(UC_ARM_REG_R8,available[0]),(UC_ARM_REG_R6,available[2]),(UC_ARM_REG_R9,handleptr)):u.reg_write(r,v)
     u.mem_write(sp+0x1c,struct.pack('<I',gamebase));u.mem_write(sp+0x20,struct.pack('<I',available[1]));u.mem_write(sp+0x24,struct.pack('<I',0))
    u.emu_start(start|(0 if is64 else 1),0x7000000,count=10000);assert len(events)==len(seen)==1,'Did not reach captured original Game loader boundary'
    selected=events[0]['selectedFormat'];assert selected in(1,4,5)and available[{1:0,5:1,4:2}[selected]],(abi,capbits,available,requested,selected)
    rows.append({'capsDXT_ATC_PVR':list(capbits),'availableDXT_ETC_PVR':list(available),'requestedFormat':requested,'selectedFormat':selected,'originalGameCallPC':events[0]['callPC']})
 u.hook_del(h);return e,rows

def main():
 result={'schema':'rrp-native-MP-bank-selector-slice-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','GLDriverOrAndroidGameExecuted':False,'MPFilesystemProbeExecuted':False,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,pin in PINS.items():
   data=apk.read('lib/'+abi+'/libmultiplayer.so');assert sha(data)==pin;e,rows=run_abi(data,abi)
   _,inv=chain.base.inventory(data,[LOAD,'_ZN5CGame20InitialiseRenderWareEv','_ZN5CGame11InjectHooksEv','_ZN23TextureListingContainer12CreateRasterEPK20TextureDatabaseEntry'])
   renderer=inv['functions']['_ZN5CGame20InitialiseRenderWareEv'];caller=[c for c in renderer['calls']if c.get('symbol')in(LOAD,'_ZN22TextureDatabaseRuntime25ReadTextureDBNamesFromCFGEPKc')]
   # Keep full selector and small proxy/install bodies; renderer only relevant calls.
   rmeta={k:v for k,v in renderer.items()if k not in('calls','disassembly')};rmeta['relevantCalls']=caller;rmeta['codeSHA256']=sha(e.bytes(renderer['address'],renderer['size']));inv['functions'][renderer['name']]=rmeta
   result['ABIs'][abi]={'MPSHA256':pin,'selectorSliceStart':'0x1cbdac'if e.bits==64 else'0x13872a','syntheticGameBase':'0x2000000','GameCapsRelativeOffset':'0x896130'if e.bits==64 else'0x6b8b9c','cases':rows,'staticInventory':inv}
   print(json.dumps({'abi':abi,'cases':len(rows),'allChosenVariantsAvailable':True,'callerLoadPCs':[c['pc']for c in caller if c.get('symbol')==LOAD]}),flush=True)
 a,b=[r['cases']for r in result['ABIs'].values()];assert[(r['capsDXT_ATC_PVR'],r['availableDXT_ETC_PVR'],r['requestedFormat'],r['selectedFormat'])for r in a]==[(r['capsDXT_ATC_PVR'],r['availableDXT_ETC_PVR'],r['requestedFormat'],r['selectedFormat'])for r in b]
 result['limits']=['Finite native decision slice begins after native filesystem/CSaaArchive availability probing. Registers/stack are explicit controlled inputs, not evidence of actual file presence or parsing.','Actual native selector reads Game-base-relative RQCaps and calls dlsym for the original Game loader; resolved callee is a recorded boundary stub.','No complete MP function, installed CGame hook, runtime loaded bank, current phone directory or driver upload is executed.','Boolean mapping is derived from surrounding native code and file-extension probes; actual bundles must still pass current manifest/hash gates.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT/'probe_banks.py')]
 dest=OUT/'mp-selector-proof-v1.json';dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes())}),flush=True)
if __name__=='__main__':main()
