"""Finite native RQ initialization; all driver/OS queries are synthetic stubs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;CHAIN=OUT.parent/'native-upload-chain/probe_chain.py'
s=importlib.util.spec_from_file_location('rrp_caps_chain',CHAIN);chain=importlib.util.module_from_spec(s);s.loader.exec_module(chain)
from unicorn import UC_HOOK_MEM_WRITE
INIT='_Z17RQ_Command_rqInitRPc';TEXINIT='_Z15ES2InitTexturesv';DXT='_Z17CanVideoCardDoDXTv'
def sha(b):return hashlib.sha256(b).hexdigest()

class CapsProbe(chain.Probe):
 def __init__(self,data,e,u):
  super().__init__(data,e,u)
  for n in(INIT,TEXINIT,DXT):
   s=e.by_name[n];self.allowed.append((s['address']&~1,(s['address']&~1)+s['size']))
  self.caps=e.by_name['RQCaps']['address'];self.log=[];self.writes=[];self.heap=0x5000000;self.chip=3;self.uniforms=128;self.low=False
  self.write_handle=u.hook_add(UC_HOOK_MEM_WRITE,self.write)
 def cstring(self,p):
  assert 0<=p<0x8000000;out=bytearray()
  for off in range(16384):
   b=self.u.mem_read(p+off,1)[0]
   if not b:return bytes(out)
   out.append(b)
  raise RuntimeError('Unterminated/out-of-budget string')
 def alloc(self,b):
  p=self.heap;self.heap+=((len(b)+16)//16)*16;assert self.heap<0x5100000;self.u.mem_write(p,b+b'\0');return p
 def write(self,u,access,address,size,value,user):
  if self.caps<=address<self.caps+16:self.writes.append({'pc':hex(u.reg_read(self.pc)),'byteOffset':address-self.caps,'bytes':size,'value':value})
 def hook(self,u,pc,size,user):
  name=self.symbols.get(pc&~1)or self.external.get(pc&~1)
  if name=='glGetString':
   q=self.arg(0);assert q in self.driver_strings;self.log.append({'API':name,'enum':hex(q),'fixture':self.driver_strings[q].decode('ascii')});self.ret(self.driver_pointers[q]);return
  if name=='glGetError':self.log.append({'API':name,'returned':0});self.ret(0);return
  if name=='strdup':
   b=self.cstring(self.arg(0));self.log.append({'API':name,'bytes':len(b)});self.ret(self.alloc(b));return
  if name in('strcmp','strstr'):
   a,b=self.cstring(self.arg(0)),self.cstring(self.arg(1))
   if name=='strcmp':value=0 if a==b else(1 if a>b else 0xffffffff);matched=a==b
   else:at=a.find(b);value=0 if at<0 else self.arg(0)+at;matched=at>=0
   self.log.append({'API':name,'needle':b.decode('ascii'),'matched':matched,'callReturnPC':hex(u.reg_read(self.lr)&~1)});self.ret(value);return
  if name=='glGetIntegerv':
   q,dest=self.arg(0),self.arg(1);assert q==0x8dfb;u.mem_write(dest,struct.pack('<i',self.uniforms));self.log.append({'API':name,'enum':hex(q),'returned':self.uniforms});self.ret();return
  if name=='_Z13OS_SystemChipv':self.log.append({'stub':name,'returned':self.chip});self.ret(self.chip);return
  if name=='_Z15IsLowSpecDevicev':self.log.append({'stub':name,'returned':int(self.low)});self.ret(int(self.low));return
  if name in('glFrontFace','glHint','glPolygonOffset'):
   self.log.append({'API':name,'args':[self.arg(i)for i in range(2)]if name!='glPolygonOffset'else'float-register state outside capability-byte scope'});self.ret();return
  super().hook(u,pc,size,user)
 def run(self,label,extensions='',renderer='Synthetic Renderer',vendor='Synthetic Vendor',chip=3,uniforms=128,initial=0,low=False):
  assert len(extensions)<12000
  self.log,self.writes,self.heap=[],[],0x5000000;self.chip,self.uniforms,self.low=chip,uniforms,low
  self.driver_strings={0x1f00:vendor.encode('ascii'),0x1f01:renderer.encode('ascii'),0x1f03:extensions.encode('ascii')}
  self.driver_pointers={q:self.alloc(b)for q,b in self.driver_strings.items()}
  self.u.mem_write(self.caps,bytes([initial])*16);self.call(INIT,[0x2300000],limit=100000)
  final=bytes(self.u.mem_read(self.caps,16));bones=struct.unpack('<i',bytes(self.u.mem_read(self.e.by_name['RQMaxBones']['address'],4)))[0]
  return {'label':label,'fixture':{'extensions':extensions,'renderer':renderer,'vendor':vendor,'chipReturn':chip,'maxVertexUniformVectors':uniforms,'initialCapsByte':initial,'lowSpecReturn':low},'finalRQCapsHex':final.hex(),'setOffsets':[i for i,v in enumerate(final)if v],'RQMaxBones':bones,'capabilityWrites':self.writes,'calls':self.log,'GLVersionQueried':any(r.get('API')=='glGetString'and r.get('enum')=='0x1f02'for r in self.log)}

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 result={'schema':'rrp-native-capability-discovery-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','APK':'outputs/RUSSIA-RP-2.4.3.apk','GLDriverOrAndroidGameExecuted':False,'capabilityCallsAreSyntheticStubs':True,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/result['APK'])as apk:
  for abi,expected in chain.capture.PINS.items():
   data=apk.read('lib/'+abi+'/libGame.so');assert sha(data)==expected
   u,e=chain.capture.machine(data);chain.finish_absolute_relocations(u,e,data);p=CapsProbe(data,e,u)
   empty=p.run('empty-extension-list');needles=[r['needle']for r in empty['calls']if r.get('API')=='strstr'];exact_render=[r['needle']for r in empty['calls']if r.get('API')=='strcmp']
   unique=list(dict.fromkeys(needles));all_ext=' '.join(unique);cases=[empty,p.run('all-observed-extension-tokens',all_ext)]
   for needle in unique:cases.append(p.run('single-token:'+needle,needle))
   for renderer in exact_render:cases.append(p.run('exact-renderer:'+renderer,renderer=renderer))
   for chip in(0,1,2):cases.append(p.run('chip:'+str(chip),chip=chip))
   for uniforms in(128,256,512,1024):cases.append(p.run('uniforms:'+str(uniforms),uniforms=uniforms))
   cases.append(p.run('prefilled-capabilities-not-fresh-BSS',initial=0xaa))
   for needle in unique:
    if 's3tc'in needle.lower()or'atc'in needle.lower():cases.append(p.run('substring-not-token:'+needle,'NOT_'+needle+'_SUFFIX'))
   hard=p.call(DXT,[]);assert hard==1;assert all(not c['GLVersionQueried']for c in cases)
   u.hook_del(p.handle);u.hook_del(p.write_handle);_,inv=chain.base.inventory(data,[INIT,TEXINIT,DXT,'_Z11RQGetVendorv','_Z13RQGetRendererv'])
   result['ABIs'][abi]={'GameSHA256':expected,'RQCapsSymbol':e.by_name['RQCaps'],'observedExtensionSubstrings':unique,'observedExactRendererStrings':exact_render,'cases':cases,'CanVideoCardDoDXTActualReturn':hard,'staticInventory':inv}
   print(json.dumps({'abi':abi,'cases':len(cases),'extensionChecks':unique,'exactRendererChecks':exact_render,'emptyCaps':empty['finalRQCapsHex'],'allCaps':cases[1]['finalRQCapsHex'],'hardcodedDXT':hard}),flush=True)
 result['limits']=['Actual RQ init, ES2InitTextures and hardcoded DXT helper execute unchanged instructions; no real GL capability query is made.','Driver strings, OS chipset/low-spec answers, uniform-vector limit, C string helpers and state GL calls are explicit transparent finite stubs.','Only observed initializer behavior is qualified here; all possible external RQCaps writers, installed hooks and context-loss orchestration remain separate questions.','Synthetic substring cases show matching behavior, not real advertised driver extensions or a current device defect.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),CHAIN,chain.ASSETS/'capture_native_mips.py')]
 dest=OUT/'proof-v1.json';dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes())}),flush=True)
if __name__=='__main__':main()
