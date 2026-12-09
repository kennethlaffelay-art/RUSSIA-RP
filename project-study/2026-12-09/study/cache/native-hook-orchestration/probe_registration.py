"""Finite read-only orchestration fixtures with recording boundary stubs.
No redirect body, mprotect, cacheflush, ShadowHook or Android callback is executed.
All memory and code dispatch is Unicorn guest state, never a loaded native process.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_hook_static_base',OUT/'inspect_hooks.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base);chain=base.chain
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
from unicorn.arm_const import *
INJECT='_Z11InjectHooksv';TEXINJECT='_ZN22TextureDatabaseRuntime11InjectHooksEv';FULL='_ZN22TextureDatabaseRuntime15LoadFullTextureEj';GAMEINJECT='_ZN5CGame11InjectHooksEv';LOADHOOK='_ZN20TextureDatabaseEntry16LoadInstanceHookEPS_P23TextureListingContainer';LOADCOPY='_ZN20TextureDatabaseEntry12LoadInstanceEP23TextureListingContainer';RASTER='_ZN23TextureListingContainer12CreateRasterEPK20TextureDatabaseEntry'
def sha(b):return hashlib.sha256(b).hexdigest()
class Fixture:
 def __init__(self,data):
  self.u,self.e=chain.capture.machine(data);chain.finish_absolute_relocations(self.u,self.e,data);e=self.e;self.is64=e.bits==64;self.ps=8 if self.is64 else 4;self.pf='<Q'if self.is64 else'<I';self.regs=[getattr(chain,'UC_ARM64_REG_X'+str(i))for i in range(8)]if self.is64 else[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3];self.pc,self.lr,self.sp=(UC_ARM64_REG_PC,UC_ARM64_REG_X30,UC_ARM64_REG_SP)if self.is64 else(UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP)
  self.syms={r['address']&~1:r['name']for r in e.symbols if r['section']and r['type']==2 and r['size']};self.ext={0x1000000+16*i:r['name']for i,r in enumerate(e.symbols)if not r['section']and r['name']};self.events=[];self.phase='';self.gamebase=0x2000000;self.resolved={};self.stopreason=None
  self.u.mem_write(e.by_name['g_libGTASA']['address'],struct.pack(self.pf,self.gamebase));self.u.hook_add(UC_HOOK_CODE,self.hook)
 def arg(self,i):return self.u.reg_read(self.regs[i])
 def ret(self,v=0):self.u.reg_write(self.regs[0],v);self.u.reg_write(self.pc,self.u.reg_read(self.lr))
 def string(self,p):
  a=bytearray()
  for i in range(1024):
   x=self.u.mem_read(p+i,1)[0]
   if not x:return a.decode('ascii')
   a.append(x)
  raise AssertionError('Unbounded C string')
 def hook(self,u,pc,size,user):
  n=self.syms.get(pc&~1)or self.ext.get(pc&~1)
  if n and n.startswith('_ZN5CHook8Redirect'):
   self.events.append({'boundary':'Redirect-registration-not-executed','callerReturnPC':hex(u.reg_read(self.lr)&~1),'targetSymbol':self.string(self.arg(0)),'replacementCodePointer':hex(self.arg(1)),'replacementDefinedSymbol':self.syms.get(self.arg(1)&~1)});self.ret();return
  if self.phase=='root'and n and n.endswith('InjectHooksEv')and n!=TEXINJECT:
   self.events.append({'boundary':'SDK-child-injector-not-executed','symbol':n,'returnPC':hex(u.reg_read(self.lr)&~1)});self.ret();return
  if self.phase=='root'and n and 'injectHooks' in n:
   self.events.append({'boundary':'SDK-child-injector-not-executed','symbol':n});self.ret();return
  if self.phase=='game-inject'and n and n.startswith('_ZN5CHook6UnFuck'):
   self.stopreason='Stopped before first page-permission/table-write phase';u.emu_stop();return
  if n in(FULL,LOADCOPY)and self.phase in('full-lambda','entry-lambda'):
   self.events.append({'boundary':'MP-method-body-not-executed','symbol':n,'args':[self.arg(i)for i in range(2)]});self.stopreason='Captured method boundary';u.emu_stop();return
  target=self.gamebase+(0x2851dc if self.is64 else 0x1e8cf8)
  if self.phase=='raster-proxy'and(pc&~1)==target:
   self.events.append({'boundary':'Game-CreateRaster-not-executed','relativeTarget':hex(target-self.gamebase),'args':[self.arg(i)for i in range(2)]});self.stopreason='Captured Game raster boundary';u.emu_stop();return
  if n=='dlsym':
   name=self.string(self.arg(1));addr=self.resolved.setdefault(name,0x5000000+len(self.resolved)*0x100);self.events.append({'boundary':'dlsym-recording-stub','name':name,'resolvedGuestScratchAddress':hex(addr)});self.ret(addr);return
  if n and n.startswith('_ZN5CHook6UnFuck'):
   self.events.append({'boundary':'page-permission-stub-not-executed','targetGuestOnly':hex(self.arg(0)),'bytes':self.arg(1)});self.ret();return
  if n in('cacheflush','__clear_cache'):
   self.events.append({'boundary':'guest-cache-operation-stub-not-executed','symbol':n});self.ret();return
  if n in('_Z3LogPKcz','exit'):
   raise AssertionError('Unexpected error branch '+n)
  if n in self.ext.values():raise AssertionError('Unexpected external '+str(n))
 def call(self,address,args,phase,limit=50000):
  self.events=[];self.phase=phase;self.stopreason=None;self.u.reg_write(self.sp,0x4000000);self.u.reg_write(self.lr,0x7000000)
  for i,v in enumerate(args):self.u.reg_write(self.regs[i],v)
  self.u.emu_start(address,0x7000000,count=limit);pc=self.u.reg_read(self.pc);assert pc==0x7000000 or self.stopreason,(phase,hex(pc));return {'phase':phase,'events':list(self.events),'returnValue':self.u.reg_read(self.regs[0]),'stopped':self.stopreason or'Sentinel return'}
def run(data):
 p=Fixture(data);e=p.e;u=p.u;rows=[]
 root=p.call(e.by_name[INJECT]['address'],[],'root');regs=[r for r in root['events']if r['boundary']=='Redirect-registration-not-executed'];assert len(regs)==1 and regs[0]['targetSymbol']==FULL;rows.append(root)
 direct=p.call(e.by_name[TEXINJECT]['address'],[],'texture-inject');reg=[r for r in direct['events']if r['boundary']=='Redirect-registration-not-executed'];assert len(reg)==1 and reg[0]['targetSymbol']==FULL;rows.append(direct);repl=int(reg[0]['replacementCodePointer'],16)
 game=p.call(e.by_name[GAMEINJECT]['address'],[],'game-inject');assert len(game['events'])==4 and all(x['boundary']=='Redirect-registration-not-executed'for x in game['events']);rows.append(game)
 db=0x6000000;entries=0x6010000
 for label,this,ep in(('null-database',0,0),('null-entry-array',db,0),('valid-container',db,entries)):
  u.mem_write(db,b'\0'*128);u.mem_write(db+(8 if p.is64 else 4),struct.pack(p.pf,ep));r=p.call(repl,[this,23],'full-lambda');r['fixture']=label
  if label=='valid-container':assert len(r['events'])==1 and r['events'][0]['symbol']==FULL and r['events'][0]['args']==[db,23]
  else:assert not r['events']and r['returnValue']==0
  rows.append(r)
 for label,entry,container in(('null-entry',0,entries),('null-container',entries,0),('valid-pair',entries,db)):
  r=p.call(e.by_name[LOADHOOK]['address'],[entry,container],'entry-lambda');r['fixture']=label
  if label=='valid-pair':assert len(r['events'])==1 and r['events'][0]['symbol']==LOADCOPY and r['events'][0]['args']==[entry,container]
  else:assert not r['events']and r['returnValue']==0
  rows.append(r)
 r=p.call(e.by_name[RASTER]['address'],[db,entries],'raster-proxy');assert len(r['events'])==1 and r['events'][0]['args']==[db,entries];rows.append(r)
 replacementSlice={'address':hex(repl),'bytes':24 if p.is64 else 16,'codeSHA256':sha(e.bytes(repl,24 if p.is64 else 16)),'instructions':chain.base.asm(e,{'address':repl,'size':24 if p.is64 else 16})}
 return rows,replacementSlice

def main():
 result={'schema':'rrp-native-texture-hook-registration-fixtures-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','GLDriverOrAndroidGameExecuted':False,'RedirectBodiesOrHooksInstalled':False,'OSPagePermissionsOrInstructionCacheChanged':False,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,pin in base.base.MPPINS.items():
   data=apk.read('lib/'+abi+'/libmultiplayer.so');assert sha(data)==pin;rows,repl=run(data);result['ABIs'][abi]={'MPSHA256':pin,'cases':rows,'LoadFullTextureReplacementLambda':repl};print(json.dumps({'abi':abi,'cases':len(rows),'fullTextureReplacement':repl['address'],'CGameRedirectTargets':[x['targetSymbol']for x in rows[2]['events']]}),flush=True)
 result['limits']=['Global InjectHooks executes its own bounded control flow but other SDK injectors and platform operations are recording stubs. Inline writes affect only fresh Unicorn guest scratch memory; no loaded native library or real process exists.','Redirect is stopped at its entry, before dlsym/page permission/patch body. This proves registration arguments and control reachability under controlled resolution success, not installed hooks.','CGame::InjectHooks is stopped at its first UnFuck boundary after four redirect requests; later data-table writes are static evidence only.','Replacement lambda and null-guard fixtures stop at MP method-body entry; complete file/decode/render flow is not executed.','The entry LoadInstanceHook fixture only proves that SDK wrapper logic when called. Its separate InjectHooks is empty, so this is not evidence that the SDK entry wrapper is installed.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT/'inspect_hooks.py')]
 dest=OUT/'registration-proof-v1.json';assert not dest.exists();dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'path':str(dest),'bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes())}),flush=True)
if __name__=='__main__':main()
