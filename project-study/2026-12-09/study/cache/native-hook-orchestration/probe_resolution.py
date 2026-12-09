"""Finite resolver failure/registration boundaries and original Game raster connector.
Redirect patch body never executes; dlopen/dlsym/exit/Log are recording stubs.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_resolution_registration_base',OUT/'probe_registration.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base);chain=base.chain
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm64_const import *
from unicorn.arm_const import *
INIT='_ZN5CHook13InitHookStuffEv';REDIRECT='_ZN5CHook8RedirectIPFjP22TextureDatabaseRuntimejEEEvPKcT_';CALL='_ZN5CHook12CallFunctionIP9RwTextureJP20TextureDatabaseEntryP23TextureListingContainerEEET_PKcDpT0_';INSTANCE='_ZN20TextureDatabaseEntry12LoadInstanceERK23TextureListingContainer'
GAME_NAMES=[INSTANCE,chain.CREATE,'_ZN22TextureDatabaseRuntime4LoadEPKcb21TextureDatabaseFormat','_ZN22TextureDatabaseRuntime15LoadFullTextureEj','_ZN22TextureDatabaseRuntime19ProcessTextureQueueEP8TDBArrayIjEPS_ijf','_ZN22TextureDatabaseRuntime15UpdateStreamingEfb','_ZN22TextureDatabaseRuntime12GetRWTextureEi']
def sha(b):return hashlib.sha256(b).hexdigest()
class ResolutionFixture(base.Fixture):
 def __init__(self,data):
  super().__init__(data);self.openResult=0;self.resolveResult=0;self.hiddenWrites=[];self.u.hook_add(UC_HOOK_MEM_WRITE,self.write_hook)
 def write_hook(self,u,access,address,size,value,user):
  if self.phase=='init'and not 0x3fff000<=address<=0x4000000:self.hiddenWrites.append({'address':hex(address),'bytes':size,'value':hex(value)})
 def hook(self,u,pc,size,user):
  n=self.syms.get(pc&~1)or self.ext.get(pc&~1)
  if n=='dlopen':self.events.append({'boundary':'dlopen-recording-stub','filename':self.string(self.arg(0)),'numericFlags':self.arg(1),'result':hex(self.openResult)});self.ret(self.openResult);return
  if n=='dlsym':self.events.append({'boundary':'dlsym-recording-stub','handle':hex(self.arg(0)),'targetSymbol':self.string(self.arg(1)),'result':hex(self.resolveResult)});self.ret(self.resolveResult);return
  if n and n.startswith('_ZN5CHook6UnFuck'):
   self.events.append({'boundary':'Stopped-before-page-permission-and-patch','guestTarget':hex(self.arg(0)),'bytes':self.arg(1)});self.stopreason='No redirect patch body executed';u.emu_stop();return
  if n=='_Z3LogPKcz':self.events.append({'boundary':'error-log-recording-stub','format':self.string(self.arg(0)),'targetSymbolArgument':self.string(self.arg(1))});self.ret();return
  if n=='exit':self.events.append({'boundary':'exit-recording-stub','code':self.arg(0)});self.stopreason='Native error exit boundary, host exit not executed';u.emu_stop();return
  if(pc&~1)==0x7200000:
   self.events.append({'boundary':'resolved-instance-recording-stub','args':[self.arg(i)for i in range(2)]});self.ret(0x1977);return
  if n in self.ext.values():raise AssertionError('Unexpected external '+str(n))
 def run(self):
  rows=[];nameptr=0x6000000;self.u.mem_write(nameptr,(base.FULL+'\0').encode('ascii'))
  for value in(0,0x771100):
   self.openResult=value;self.hiddenWrites=[];r=self.call(self.e.by_name[INIT]['address'],[],'init');r['controlledDlopenResult']=value;r['nonStackStores']=list(self.hiddenWrites);assert len(r['events'])==1 and r['events'][0]['filename']=='libGame.so';assert len(self.hiddenWrites)==1 and int(self.hiddenWrites[0]['value'],16)==value;rows.append(r)
  for value in(0,0x7200000):
   self.resolveResult=value;r=self.call(self.e.by_name[REDIRECT]['address'],[nameptr,0x6001000],'redirect-boundary');r['controlledDlsymResult']=value
   if value:assert r['events'][-1]['boundary']=='Stopped-before-page-permission-and-patch'
   else:assert r['events'][-1]['boundary']=='exit-recording-stub'and r['events'][-1]['code']==0
   assert r['events'][0]['handle']=='0x771100';rows.append(r)
  self.u.mem_write(nameptr,(INSTANCE+'\0').encode('ascii'))
  for value in(0,0x7200000|(0 if self.is64 else 1)):
   self.resolveResult=value;r=self.call(self.e.by_name[CALL]['address'],[nameptr,0x6010000,0x6020000],'original-instance-call');r['controlledDlsymResult']=value
   if value:assert r['returnValue']==0x1977 and r['events'][-1]['args']==[0x6010000,0x6020000]
   else:assert r['events'][-1]['boundary']=='exit-recording-stub'and r['events'][-1]['code']==0
   rows.append(r)
  return rows
class OriginalInstanceFixture(base.Fixture):
 def __init__(self,data):
  from unicorn import UC_HOOK_CODE
  self.u,self.e=chain.capture.machine(data);chain.finish_absolute_relocations(self.u,self.e,data);e=self.e;self.is64=e.bits==64;self.ps=8 if self.is64 else 4;self.pf='<Q'if self.is64 else'<I';self.regs=[getattr(chain,'UC_ARM64_REG_X'+str(i))for i in range(8)]if self.is64 else[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3];self.pc,self.lr,self.sp=(UC_ARM64_REG_PC,UC_ARM64_REG_X30,UC_ARM64_REG_SP)if self.is64 else(UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP)
  self.syms={r['address']&~1:r['name']for r in e.symbols if r['section']and r['type']==2 and r['size']};self.ext={0x1000000+16*i:r['name']for i,r in enumerate(e.symbols)if not r['section']and r['name']};self.events=[];self.phase='';self.stopreason=None;self.u.hook_add(UC_HOOK_CODE,self.hook)
 def hook(self,u,pc,size,user):
  n=self.syms.get(pc&~1)or self.ext.get(pc&~1)
  if n==chain.CREATE:
   self.events.append({'boundary':'Original-Game-CreateRaster-not-executed','symbol':n,'args':[self.arg(i)for i in range(2)]});self.stopreason='Captured Game raster boundary';u.emu_stop();return
  if n in self.ext.values():raise AssertionError('Unexpected external '+str(n))
 def run(self):
  entry,container=0x6000000,0x6010000;self.u.mem_write(entry,b'\0'*128);self.u.mem_write(container,b'\0'*64);r=self.call(self.e.by_name[INSTANCE]['address'],[entry,container],'original-Game-instance');assert len(r['events'])==1 and r['events'][0]['args']==[container,entry];return r

def main():
 result={'schema':'rrp-native-texture-hook-resolution-boundaries-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','GLDriverOrAndroidGameExecuted':False,'RedirectPatchBodyOrHooksInstalled':False,'actualAndroidDlopenDlsymExecuted':False,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,pin in chain.capture.PINS.items():
   gd=apk.read('lib/'+abi+'/libGame.so');md=apk.read('lib/'+abi+'/libmultiplayer.so');assert sha(gd)==pin and sha(md)==base.base.base.MPPINS[abi]
   p=ResolutionFixture(md);rows=p.run();game=OriginalInstanceFixture(gd).run();ge,gi=chain.base.inventory(gd,GAME_NAMES);pe,pi=chain.base.inventory(md,[INIT,REDIRECT,CALL])
   for iv in(gi,pi):
    iv.pop('motionBlurRelocations',None)
    for f in iv['functions'].values():
     f['codeSHA256']=sha((ge if iv is gi else pe).bytes(f['address'],f['size']))
     for c in f['calls']:c.pop('precedingInstructions',None)
   row={'GameSHA256':pin,'MPSHA256':base.base.base.MPPINS[abi],'resolutionCases':rows,'originalGameInstanceConnector':game,'MPResolverStatic':pi,'GameConnectorStatic':gi};dest=OUT/('resolution-'+abi+'-v1.json');assert not dest.exists();dest.write_text(json.dumps(row,indent=2)+'\n',encoding='utf8')
   result['ABIs'][abi]={'GameSHA256':pin,'MPSHA256':base.base.base.MPPINS[abi],'cases':len(rows)+1,'report':{'path':dest.relative_to(chain.WS).as_posix(),'bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes())},'GameFunctions':{n:{'address':hex(f['address']),'bytes':f['size'],'codeSHA256':f['codeSHA256'],'calls':f['calls']}for n,f in gi['functions'].items()}}
   print(json.dumps({'abi':abi,'cases':len(rows)+1,'reportBytes':dest.stat().st_size,'GameOriginalCreateRaster':hex(ge.by_name[chain.CREATE]['address'])}),flush=True)
 result['findings']=['InitHookStuff calls dlopen("libGame.so",1) and stores the result, including zero, without an immediate error branch in that function. Numeric flags are recorded; ABI-specific Android constants must be interpreted from a pinned Bionic header.','Runtime Redirect and CHook CallFunction explicitly test dlsym output. Missing symbols log and reach exit(0), as captured without executing a host exit. This is a finite conditional failure path, not an observed phone failure.','Success Redirect fixture stops at first page-permission boundary before code writes. Successful symbol resolution alone does not prove permissions, cache maintenance, patch installation or later execution.','Actual original Game LoadInstance, with controlled non-null arguments, calls the exact original Game const CreateRaster with (container,entry). That same CreateRaster is the already sealed queue/upload producer.','MP SDK LoadInstance and its non-const CreateRaster proxy have distinct mangled names from original Game methods; they cannot be equated merely by short class/method spelling. Entry InjectHooks is empty.']
 result['limits']=['Finite resolver fixtures use explicit successful/failed dlopen/dlsym recording stubs; no Android linker namespaces, actual modules or function addresses are observed.','No redirect body, OS permission operation or instruction-cache maintenance is executed.','Static direct and PLT edges show possible Game Load/GetRWTexture/streaming calls to LoadFullTexture; actual texture requests and hook success remain phone-only evidence.','Original Game instance connector stops before CreateRaster rather than repeating the previously sealed producer/queue proof.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT/'probe_registration.py')];dest=OUT/'resolution-proof-v1.json';assert not dest.exists();dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'path':str(dest),'bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes())}),flush=True)
if __name__=='__main__':main()
