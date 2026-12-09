"""Finite MP LoadFullTexture entry-to-original-Game boundary using exact record bytes.
This is a synthetic file adapter, not Android filesystem, hook installation or GL.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_full_fixture_base',OUT/'probe_registration.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base);chain=base.chain
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
from unicorn.arm_const import *
ORIGINAL='_ZN20TextureDatabaseEntry12LoadInstanceERK23TextureListingContainer'
SET='_Z18OS_FileSetPositionPvi';READ='_Z11OS_FileReadPvS_i';PURES=('_ZNK14TextureListing12GetTotalSizeEv','_ZNK14TextureListing13GetRLESegSizeEv')
def sha(b):return hashlib.sha256(b).hexdigest()
class FullFixture(base.Fixture):
 def __init__(self,gd,md):
  super().__init__(md);self.gu,self.ge=chain.capture.machine(gd);chain.finish_absolute_relocations(self.gu,self.ge,gd);self.resolverTargets={};self.resolverNames={};self.filebytes=b'';self.cursor=0;self.allocator=0x6400000;self.allocs=[];self.actualRasterBoundary=None
 def hook(self,u,pc,size,user):
  n=self.syms.get(pc&~1)or self.ext.get(pc&~1)
  if n=='dlsym':
   name=self.string(self.arg(1));assert name in(SET,READ,ORIGINAL)+PURES,name
   target=self.resolverTargets.setdefault(name,0x7100000+len(self.resolverTargets)*0x100);self.resolverNames[target]=name;self.events.append({'boundary':'dlsym-recording-adapter','name':name,'targetGuestOnly':hex(target)});self.ret(target|(0 if self.is64 else 1));return
  name=self.resolverNames.get(pc&~1)
  if name==SET:
   assert self.arg(0)==0x1234;self.cursor=self.arg(1);assert self.cursor<=len(self.filebytes);self.events.append({'boundary':'synthetic-file-seek','offset':self.cursor});self.ret(0);return
  if name==READ:
   h,dest,size=self.arg(0),self.arg(1),self.arg(2);assert h==0x1234 and 0<=size<=1024**2
   if self.read_failure:
    self.events.append({'boundary':'synthetic-file-read','offset':self.cursor,'bytesRequested':size,'injectedStatus':1});self.ret(1);return
   chunk=self.filebytes[self.cursor:self.cursor+size];assert len(chunk)==size,(size,self.cursor,len(self.filebytes));u.mem_write(dest,chunk);self.events.append({'boundary':'synthetic-file-read','offset':self.cursor,'bytes':size,'sha256':sha(chunk),'returnStatus':0});self.cursor+=size;self.ret(0);return
  if name in PURES:
   header=bytes(u.mem_read(self.arg(0),8));value=chain.capture.pure(self.gu,self.ge,name,header);self.events.append({'boundary':'separate-original-Game-pure-oracle','name':name,'header8Hex':header.hex(),'result':value});self.ret(value);return
  if name==ORIGINAL:
   entry,container=self.arg(0),self.arg(1);header=bytes(u.mem_read(container,8));ptr=struct.unpack(self.pf,bytes(u.mem_read(container+8,self.ps)))[0];total=chain.capture.pure(self.gu,self.ge,PURES[0],header);count=chain.capture.pure(self.gu,self.ge,'_ZNK14TextureListing11GetMipCountEv',header)
   self.events.append({'boundary':'original-Game-LoadInstance-not-executed','entry':entry,'container':container,'header8Hex':header.hex(),'payloadPointer':ptr,'payloadSHA256':sha(bytes(u.mem_read(ptr,total))),'totalEncodedBytes':total,'mipCount':count,'payloadOffsetFromAllocation':ptr-self.allocs[-1]['pointer']});self.stopreason='Captured original Game instance boundary';u.emu_stop();return
  if n=='malloc':
   size=self.arg(0);assert 0<size<=2*1024**2;ptr=self.allocator;self.allocator=(ptr+size+0xfff)&~0xfff;assert self.allocator<0x7000000;self.allocs.append({'pointer':ptr,'bytes':size});self.events.append({'boundary':'bounded-guest-allocator','pointer':ptr,'bytes':size});self.ret(ptr);return
  if n=='free':self.events.append({'boundary':'guest-free-recording-stub','pointer':self.arg(0)});self.ret();return
  if n in('memset','__aeabi_memclr4','__aeabi_memclr8','__aeabi_memclr'):
   dest=self.arg(0);size=self.arg(2)if n=='memset'else self.arg(1);val=self.arg(1)&255 if n=='memset'else 0;assert 0<=size<=2*1024**2;u.mem_write(dest,bytes([val])*size);self.ret(dest);return
  if n in('memcpy','__aeabi_memcpy','__aeabi_memcpy4','__aeabi_memcpy8'):
   dest,src,size=self.arg(0),self.arg(1),self.arg(2);assert 0<=size<=2*1024**2;u.mem_write(dest,bytes(u.mem_read(src,size)));self.ret(dest);return
  if n in('_Z3LogPKcz','exit','__stack_chk_fail'):raise AssertionError('Unexpected error branch '+n)
  if n in self.ext.values():raise AssertionError('Unexpected external '+str(n))
 def run(self,record,cap8,condition):
  self.filebytes=record;self.cursor=0;self.allocator=0x6400000;self.allocs=[];self.read_failure=condition=='file-read-failure';db=0x6000000;entry=0x6010000;cats=0x6020000;offsets=0x6030000
  u=self.u;u.mem_write(db,b'\0'*0x200);u.mem_write(entry,b'\0'*0x80);u.mem_write(cats,b'\0'*0x80);u.mem_write(offsets,b'\0'*8)
  def ptr(off,val):u.mem_write(db+off,struct.pack(self.pf,val))
  def word(off,val):u.mem_write(db+off,struct.pack('<I',val))
  ptr(8 if self.is64 else 4,entry);ptr(0x28 if self.is64 else 0x1c,entry if condition!='null-entries'else 0);word(0x24 if self.is64 else 0x18,1 if condition!='empty-entries'else 0);word(0xa0 if self.is64 else 0x74,1);ptr(0xe8 if self.is64 else 0xa8,0x1234 if condition!='null-file-handle'else 0);word(0xf4 if self.is64 else 0xb0,1);ptr(0xf8 if self.is64 else 0xb4,offsets)
  word(0x14 if self.is64 else 0xc,1);ptr(0x18 if self.is64 else 0x10,cats);u.mem_write(entry+(0xc if self.is64 else 8),struct.pack('<H',2));caps=self.gamebase+(0x896130 if self.is64 else 0x6b8b9c);u.mem_write(caps,b'\0'*16);u.mem_write(caps+8,bytes([cap8]))
  result=self.call(self.e.by_name[base.FULL]['address'],[db,0],'full-method',limit=200000);result['fixture']=condition;result['GameCapsByte8']=cap8;result['recordSHA256']=sha(record);result['recordBytes']=len(record);result['syntheticFileBytesConsumed']=self.cursor;result['allocations']=list(self.allocs)
  events=[e for e in result['events']if e['boundary']=='original-Game-LoadInstance-not-executed'];parsed=chain.capture.m.parse_record(record)
  if condition=='valid':
   assert len(events)==1;got=events[0];skip=bool(cap8 and parsed['hasMips']);offset=parsed['sizes'][0]if skip else 0;assert got['payloadOffsetFromAllocation']==offset;assert got['payloadSHA256']==sha(parsed['raw'][offset:]);assert self.cursor==len(record)
   w,h=struct.unpack_from('<HH',bytes.fromhex(got['header8Hex']),4);assert(w,h&0x7fff)==((parsed['width']//2,parsed['height']//2)if skip else(parsed['width'],parsed['height']));result['topMipSkipped']=skip
  else:assert not events and result['returnValue']==0
  return result

def main():
 pair=json.loads((OUT.parent/'native-caps-discovery/mip-policy/before-after-proof-v1.json').read_text('utf8'));records={}
 for version,pin in pair['recordSources'].items():
  with(chain.WS/pin['path']).open('rb')as f:f.seek(pin['recordOffset']);r=f.read(pin['recordBytes'])
  assert sha(r)==pin['recordSHA256'];records[version]=r
 result={'schema':'rrp-native-MP-full-texture-method-finite-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','GLDriverOrAndroidGameExecuted':False,'ActualPhoneFilesystemOrHookExecuted':False,'CompleteMPMethodExecutedUntilOriginalGameBoundary':True,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,pin in chain.capture.PINS.items():
   gd=apk.read('lib/'+abi+'/libGame.so');md=apk.read('lib/'+abi+'/libmultiplayer.so');assert sha(gd)==pin and sha(md)==base.base.base.MPPINS[abi];p=FullFixture(gd,md);rows=[]
   for version,record in records.items():
    for cap8 in(0,1):r=p.run(record,cap8,'valid');r['version']=version;rows.append(r)
   for condition in('null-entries','empty-entries','null-file-handle','file-read-failure'):rows.append(p.run(records['after'],1,condition))
   result['ABIs'][abi]={'GameSHA256':pin,'MPSHA256':base.base.base.MPPINS[abi],'cases':rows};print(json.dumps({'abi':abi,'cases':len(rows),'validPathsReachedOriginalGameBoundary':4,'earlyReturns':4}),flush=True)
 result['limits']=['Exact MP LoadFullTexture instructions execute from real function entry to captured original Game LoadInstance, with controlled metadata and a bounded in-memory file adapter. Real filesystem, actual bank metadata, installed hook and physical device state are not proved.','The pinned pair has RLE flag0; the native compressed-RLE decoding branch is not exercised by these fixtures. BC1 remains GPU-compressed encoded data.','Dlsym resolves to named recording adapters. Pure Game total/RLE-segment queries run in a separate actual Game VM, preserving the explicit self-binding model limit.','Original Game instance creation is stopped before execution; no raster, queue, GL, synchronization or rendering occurs in this probe.','A file read failure is explicitly injected as status1; the success adapter returns0 after exact bounded copies, matching the native checks. This is not a real OS read test.']
 result['recordSources']=pair['recordSources'];result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT/'probe_registration.py',OUT.parent/'native-caps-discovery/mip-policy/before-after-proof-v1.json')]
 dest=OUT/'full-method-proof-v1.json';assert not dest.exists();dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'path':str(dest),'bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes())}),flush=True)
if __name__=='__main__':main()
