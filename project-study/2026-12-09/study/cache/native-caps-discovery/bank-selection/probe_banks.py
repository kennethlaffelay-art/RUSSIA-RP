"""Finite actual capability-dependent TEXDB bank selection and path construction.
Metadata parsing and file I/O stop at explicit recorded boundaries; no game/GPU.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,itertools,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_bank_caps',OUT.parent/'probe_caps.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base);chain=base.chain
LOAD='_ZN22TextureDatabaseRuntime4LoadEPKcb21TextureDatabaseFormat';ENTRIES='_ZN15TextureDatabase11LoadEntriesEbb';THUMBS='_ZN15TextureDatabase10LoadThumbsE21TextureDatabaseFormatb';OFFSETS='_ZN15TextureDatabase15LoadDataOffsetsE21TextureDatabaseFormatR8TDBArrayIjERPvb'
LOADED='_ZN22TextureDatabaseRuntime6loadedE';DATAFILE='_ZN15TextureDatabase12LoadDataFileEPKcR8TDBArrayI23TextureListingContainerE'
def sha(b):return hashlib.sha256(b).hexdigest()

class BankProbe(base.CapsProbe):
 def __init__(self,data,e,u):
  super().__init__(data,e,u)
  for n in(LOAD,THUMBS,OFFSETS):
   s=e.by_name[n];self.allowed.append((s['address']&~1,(s['address']&~1)+s['size']))
  self.database=0x6000000;self.events=[];self.format_off=0xa0 if self.is64 else 0x74;self.name_off=8 if self.is64 else 4
 def call(self,name,args,limit=500000):
  self.u.reg_write(self.sp,0x4000000)
  for i,a in enumerate(args):
   if i<len(self.regs):self.u.reg_write(self.regs[i],a)
   else:self.u.mem_write(0x4000000+(i-len(self.regs))*self.ptr,struct.pack(self.pfmt,a))
  self.u.reg_write(self.lr,0x7000000|(0 if self.is64 else 1));self.u.emu_start(self.e.by_name[name]['address'],0x7000000,count=limit)
  if not self.stop_at_atc:assert self.u.reg_read(self.pc)==0x7000000,'Instruction budget reached'
  return self.u.reg_read(self.regs[0])
 def hook(self,u,pc,size,user):
  name=self.symbols.get(pc&~1)or self.external.get(pc&~1)
  if not self.is64 and(pc&~1)==0x5e68ac:name='local-format-wrapper-0x5e68ac'
  if name in('_Znwm','_Znwj'):
   n=self.arg(0);assert n<=0x1000;u.mem_write(self.database,b'\0'*0x1000);self.events.append({'stub':name,'bytes':n});self.ret(self.database);return
  if name=='memset':
   dst,value,n=[self.arg(i)for i in range(3)];assert n<=0x1000;u.mem_write(dst,bytes([value&255])*n);self.ret(dst);return
  if name==ENTRIES:
   db=self.arg(0);fmt=struct.unpack('<I',bytes(u.mem_read(db+self.format_off,4)))[0]
   self.events.append({'boundary':name,'bank':self.cstring(self.pget(db+self.name_off)).decode('ascii'),'selectedFormat':fmt,'returnsFalseMetadataNotLoaded':True});self.ret(0);return
  if name in('snprintf','local-format-wrapper-0x5e68ac'):
   dest,n,fp=[self.arg(i)for i in range(3)];fmt=self.cstring(fp).decode('ascii');assert n<=4096 and fmt.count('%')==fmt.count('%s')
   values=[self.cstring(self.arg(3+i)).decode('ascii')for i in range(fmt.count('%s'))];value=fmt%tuple(values);raw=value.encode('ascii')
   u.mem_write(dest,raw[:n-1]+b'\0');self.events.append({'stub':name,'format':fmt,'values':values,'result':value});self.ret(len(raw));return
  if name==DATAFILE:
   self.events.append({'boundary':name,'path':self.cstring(self.arg(1)).decode('ascii'),'returnsFalseNotParsed':True});self.ret(0);return
  if name=='_Z11OS_FileOpen14OSFileDataAreaPPvPKc16OSFileAccessType':
   self.events.append({'boundary':name,'area':self.arg(0),'path':self.cstring(self.arg(2)).decode('ascii'),'access':self.arg(3),'fileNotOpened':True});self.stop_at_atc=True;u.emu_stop();return
  super().hook(u,pc,size,user)
 def bank(self,name,fmt=6,loaded=False):
  self.events=[];self.stop_at_atc=False
  if not loaded:self.u.mem_write(self.e.by_name[LOADED]['address'],b'\0'*self.e.by_name[LOADED]['size'])
  pointer=self.alloc(name.encode('ascii'));returned=self.call(LOAD,[pointer,0,fmt])
  return {'requestedName':name,'requestedFormat':fmt,'nativeCapsHex':bytes(self.u.mem_read(self.caps,16)).hex(),'returnedPointer':hex(returned),'events':list(self.events)}

def main():
 OUT.mkdir(parents=True,exist_ok=True);result={'schema':'rrp-native-bank-selection-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','GLDriverOrAndroidGameExecuted':False,'nativeMetadataOrFilesLoaded':False,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,pin in chain.capture.PINS.items():
   data=apk.read('lib/'+abi+'/libGame.so');assert sha(data)==pin
   u,e=chain.capture.machine(data);chain.finish_absolute_relocations(u,e,data);p=BankProbe(data,e,u);auto=[]
   tokens=('GL_EXT_texture_compression_s3tc','GL_AMD_compressed_ATC_texture','GL_IMG_texture_compression_pvrtc')
   for bits in itertools.product((0,1),repeat=3):
    ext=' '.join(t for bit,t in zip(bits,tokens)if bit);init=p.run('caps:'+str(bits),ext);row=p.bank('loader_skin');fmt=next(r['selectedFormat']for r in row['events']if r.get('boundary')==ENTRIES)
    expected=4 if bits[2]else 1 if bits[0]or bits[1]else 5;assert fmt==expected;row.update(fixtureDXT_ATC_PVR=list(bits),expectedFormat=expected);auto.append(row)
   p.run('all-three-codec-extensions',' '.join(tokens));explicit=[]
   for fmt in range(6):
    row=p.bank('loader_skin',fmt);assert next(r['selectedFormat']for r in row['events']if r.get('boundary')==ENTRIES)==fmt;explicit.append(row)
   suffixes=[]
   for fmt in range(6):
    u.mem_write(p.database,b'\0'*0x1000);name=p.alloc(b'loader_skin');p.pput(p.database+p.name_off,name)
    for fn,args in((THUMBS,[p.database,fmt,1]),(OFFSETS,[p.database,fmt,0x6200000,0x6210000,0])):
     p.events=[];p.stop_at_atc=False;p.call(fn,args);suffixes.append({'formatEnum':fmt,'nativeFunction':fn,'events':list(p.events)})
   existing=0x6100000;array=0x6110000;u.mem_write(existing,b'\0'*0x200);p.pput(existing+p.name_off,p.alloc(b'loader_skin'));u.mem_write(existing+p.format_off,struct.pack('<I',4));p.pput(array,existing)
   loaded=e.by_name[LOADED]['address'];u.mem_write(loaded,struct.pack('<II',1,1));p.pput(loaded+8,array)
   exact=p.bank('loader_skin',1,True);assert int(exact['returnedPointer'],16)==existing and not exact['events']
   upper=p.bank('LOADER_SKIN',1,True);assert int(upper['returnedPointer'],16)==0 and any(r.get('boundary')==ENTRIES for r in upper['events'])
   u.hook_del(p.handle);u.hook_del(p.write_handle);_,inv=chain.base.inventory(data,[LOAD,THUMBS,OFFSETS])
   result['ABIs'][abi]={'GameSHA256':pin,'autoSelectionFixtures':auto,'explicitFormatFixtures':explicit,'suffixConstructionFixtures':suffixes,'existingNameExactMatch':exact,'existingNameDifferentCase':upper,'existingStoredFormat':4,'staticInventory':inv,'localFormatBoundary':None if p.is64 else{'address':'0x5e68ac','header48SHA256':sha(e.bytes(0x5e68ac,48)),'semantics':'Explicit modeled %s-only format-output boundary; actual caller selects format string and C varargs. Local formatting wrapper body is not executed.'}}
   print(json.dumps({'abi':abi,'autoCases':len(auto),'explicitCases':len(explicit),'suffixCases':len(suffixes),'exactExistingBankReturnedWithoutReload':True,'logicalBankNamesCaseSensitive':True}),flush=True)
 result['limits']=['Actual RQ init, TextureDatabaseRuntime::Load format decision and path-builder callers execute unchanged instructions. Formatting is an explicit %s-only modeled output boundary; ARM32 local helper0x5e68ac is recorded separately from exported snprintf.','LoadEntries/LoadDataFile return false at recorded metadata boundaries; first OS_FileOpen is stopped before I/O. No cache payload is parsed, activated, or copied.','Already-loaded registry fixture is controlled guest data and does not establish actual current phone bank state.','This proves auto/explicit format selection and path spelling, not complete native bootstrap, current cache path redirection, texture lookup precedence or GPU support.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT.parent/'probe_caps.py',chain.OUT/'probe_chain.py')]
 dest=OUT/'proof-v1.json';dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes())}),flush=True)
if __name__=='__main__':main()
