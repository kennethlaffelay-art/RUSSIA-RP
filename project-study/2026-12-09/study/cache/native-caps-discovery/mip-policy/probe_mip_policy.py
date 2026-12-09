"""Finite SDK mip flag/default and original-Game size proxy boundary study.
No Game process, GL or file loading. Cross-VM pure result bridge is explicit.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_mip_caps',OUT.parent/'probe_caps.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base);chain=base.chain
from unicorn import UC_HOOK_CODE
GET='_ZNK14TextureListing11GetMipCountEv';TOTAL='_ZNK14TextureListing12GetTotalSizeEv';FLAG='_ZN14TextureListing20disableMipChainForceE';END=0x7000000;HEADER=0x2000000;BRIDGE=0x5001000
MPPINS={'arm64-v8a':'2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd','armeabi-v7a':'ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907'}
def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 OUT.mkdir(parents=True,exist_ok=True);samples_path=OUT.parent.parent/'native-format-samples.json';samples=json.loads(samples_path.read_text('utf8'))
 result={'schema':'rrp-native-MP-mip-policy-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','GLDriverOrAndroidGameExecuted':False,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,pin in chain.capture.PINS.items():
   gd=apk.read('lib/'+abi+'/libGame.so');md=apk.read('lib/'+abi+'/libmultiplayer.so');assert sha(gd)==pin and sha(md)==MPPINS[abi]
   gu,ge=chain.capture.machine(gd);chain.finish_absolute_relocations(gu,ge,gd);u,e=chain.capture.machine(md);chain.finish_absolute_relocations(u,e,md);is64=e.bits==64
   regs=(chain.UC_ARM64_REG_X0,chain.UC_ARM64_REG_X1)if is64 else(chain.UC_ARM_REG_R0,chain.UC_ARM_REG_R1);lr=chain.UC_ARM64_REG_X30 if is64 else chain.UC_ARM_REG_LR;pc_reg=chain.UC_ARM64_REG_PC if is64 else chain.UC_ARM_REG_PC;sp_reg=chain.UC_ARM64_REG_SP if is64 else chain.UC_ARM_REG_SP
   flag=e.by_name[FLAG];section=e.sections[flag['section']];initial=bytes(u.mem_read(flag['address'],1))[0];assert section['type']==8 and initial==0
   external={0x1000000+16*i:r['name']for i,r in enumerate(e.symbols)if not r['section']and r['name']};events=[];native_total=[0];expected_header=[b'']
   def cstring(addr):
    out=bytearray()
    for off in range(512):
     v=u.mem_read(addr+off,1)[0]
     if not v:return out.decode('ascii')
     out.append(v)
    raise RuntimeError('String budget')
   def ret(v):u.reg_write(regs[0],v);u.reg_write(pc_reg,u.reg_read(lr))
   def hook(uc,pc,size,user):
    if(pc&~1)==BRIDGE:
     header=bytes(u.mem_read(u.reg_read(regs[0]),8));assert header==expected_header[0];events.append({'boundary':'original-Game-GetTotalSize','inputHeader8Hex':header.hex(),'resultFromSeparateActualGameVM':native_total[0]});ret(native_total[0]);return
    name=external.get(pc&~1)
    if name=='dlsym':
     n=cstring(u.reg_read(regs[1]));assert n==TOTAL;events.append({'boundary':'dlsym','symbol':n});ret(BRIDGE|(0 if is64 else 1));return
    if name:raise RuntimeError('Unexpected external '+name)
   handle=u.hook_add(UC_HOOK_CODE,hook)
   def call(name):
    u.reg_write(sp_reg,0x4000000);u.reg_write(regs[0],HEADER);u.reg_write(lr,END|(0 if is64 else 1));u.emu_start(e.by_name[name]['address'],END,count=100000);assert u.reg_read(pc_reg)==END;return u.reg_read(regs[0])
   rows=[]
   for label in('new-0x83f0','baseline-0x83f3','new-0x8363'):
    p=samples['samples'][label]
    with(chain.WS/p['path']).open('rb')as f:f.seek(p['recordOffset']);record=f.read(p['recordBytes'])
    assert sha(record)==p['recordSHA256'];header=record[:8];u.mem_write(HEADER,header);expected_header[0]=header
    gc=chain.capture.pure(gu,ge,GET,header);gt=chain.capture.pure(gu,ge,TOTAL,header);assert gc==10;native_total[0]=gt;checks=[]
    for forced in(0,1):
     u.mem_write(flag['address'],bytes([forced]));count=call(GET);assert count==(1 if forced else gc);events.clear();total=call(TOTAL);assert total==gt
     checks.append({'SDKDisableMipFlag':forced,'actualMPGetMipCount':count,'actualGameGetMipCount':gc,'MPGetTotalSizeViaExplicitGameBoundary':total,'headerUnchanged':bytes(u.mem_read(HEADER,8))==header,'proxyEvents':list(events)})
    rows.append({'sample':label,'recordSHA256':p['recordSHA256'],'nativeGameOriginalTotal':gt,'checks':checks})
   u.hook_del(handle)
   names=[GET,TOTAL,'_ZN14TextureListing11InjectHooksEv','_ZN20TextureDatabaseEntry11InjectHooksEv','_ZN20TextureDatabaseEntry16LoadInstanceHookEPS_P23TextureListingContainer','_ZN23TextureListingContainer12CreateRasterEPK20TextureDatabaseEntry','_ZN22TextureDatabaseRuntime15LoadFullTextureEj','_ZN5CHook12CallFunctionIP9RwTextureJP20TextureDatabaseEntryP23TextureListingContainerEEET_PKcDpT0_']
   _,inv=chain.base.inventory(md,names);f=inv['functions']['_ZN22TextureDatabaseRuntime15LoadFullTextureEj'];meta={k:v for k,v in f.items()if k not in('calls','disassembly')};meta['codeSHA256']=sha(e.bytes(f['address'],f['size']));meta['calls']=f['calls'];inv['functions'][f['name']]=meta
   result['ABIs'][abi]={'GameSHA256':pin,'MPSHA256':MPPINS[abi],'SDKFlagSymbol':flag,'ELFSection':section,'initialMappedFlag':initial,'actualGetterAndProxyCases':rows,'staticInventory':inv}
   print(json.dumps({'abi':abi,'initialSDKFlag':initial,'flagStorage':'SHT_NOBITS','getterCases':6,'proxyCases':6,'allHeadersPreserved':True}),flush=True)
 result['limits']=['MP getter and proxy execute unchanged instructions. The dlsym-resolved Game total-size call is an explicit bridge returning the pure result computed by separately executed original Game instructions.','This models original-Game self bindings; actual Android symbol resolution/interposition, hooks, caller policy and all possible writers remain unproved.','Zero mapped default matches the NOBITS storage image, not evidence that no runtime actor ever sets the flag.','No complete LoadFullTexture I/O, RLE decode, raster object or GPU queue execution is added by this policy probe.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT.parent/'probe_caps.py',samples_path)]
 p=OUT/'proof-v1.json';p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}),flush=True)
if __name__=='__main__':main()
