"""Exact before/after record comparison through finite MP post-decode quality-policy slice.
Stops before original Game LoadInstance; size queries use separate real Game VM.
No filesystem/RLE/GL/thread execution is performed by this slice.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_mip_policy_base',OUT/'probe_mip_policy.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base);chain=base.chain
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
from unicorn.arm_const import *
CALL='_ZN5CHook12CallFunctionIP9RwTextureJP20TextureDatabaseEntryP23TextureListingContainerEEET_PKcDpT0_'
def sha(b):return hashlib.sha256(b).hexdigest()

def run_abi(gd,md,abi,records):
 gu,ge=chain.capture.machine(gd);chain.finish_absolute_relocations(gu,ge,gd);u,e=chain.capture.machine(md);chain.finish_absolute_relocations(u,e,md);is64=e.bits==64;ps=8 if is64 else 4;pf='<Q'if is64 else'<I'
 regs=[getattr(chain,'UC_ARM64_REG_X'+str(i))for i in range(8)]if is64 else[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
 pc_reg,sp_reg,lr_reg=(UC_ARM64_REG_PC,UC_ARM64_REG_SP,UC_ARM64_REG_X30)if is64 else(UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR)
 start=0x1ccbc0 if is64 else 0x139100;sp=0x4000000;db=0x6000000;entry=0x6100000;cats=0x6200000;payload=0x6300000;gamebase=0x2000000;caps=gamebase+(0x896130 if is64 else 0x6b8b9c)
 u.mem_write(e.by_name['g_libGTASA']['address'],struct.pack(pf,gamebase));events=[];oracles=[]
 def arg(i):return u.reg_read(regs[i])
 def ret(v):u.reg_write(regs[0],v);u.reg_write(pc_reg,u.reg_read(lr_reg))
 def hook(uc,pc,size,user):
  if(pc&~1)==(e.by_name[base.TOTAL]['address']&~1):
   header=bytes(u.mem_read(arg(0),8));value=chain.capture.pure(gu,ge,base.TOTAL,header);oracles.append({'header8Hex':header.hex(),'result':value,'boundary':'Separate actual original-Game pure size VM; MP proxy qualified separately'});ret(value);return
  if(pc&~1)==(e.by_name[CALL]['address']&~1):
   nameptr=arg(0);name=bytearray()
   for off in range(256):
    b=u.mem_read(nameptr+off,1)[0]
    if not b:break
    name.append(b)
   assert name.decode('ascii')=='_ZN20TextureDatabaseEntry12LoadInstanceERK23TextureListingContainer'
   container=arg(2);header=bytes(u.mem_read(container,8));ptr=struct.unpack(pf,bytes(u.mem_read(container+8,ps)))[0]
   total=chain.capture.pure(gu,ge,base.TOTAL,header);count=chain.capture.pure(gu,ge,base.GET,header)
   events.append({'boundary':'Original-Game-LoadInstance-not-executed','entryPointer':arg(1),'containerPointer':container,'header8Hex':header.hex(),'payloadPointer':ptr,'totalEncodedBytes':total,'mipCount':count,'payloadSHA256':sha(bytes(u.mem_read(ptr,total)))});u.emu_stop()
 handle=u.hook_add(UC_HOOK_CODE,hook);rows=[]
 conditions=[('eligible',1,0,2,True,True),('cap8-off',0,0,2,True,True)]
 for label,record in records.items():
  parsed=chain.capture.m.parse_record(record);header=record[:8];raw=parsed['raw'];orig_total=chain.capture.pure(gu,ge,base.TOTAL,header);top_size=chain.capture.pure(gu,ge,'_ZNK14TextureListing10GetMipSizeEj',header,0);assert orig_total==len(raw)
  for case,cap8,category_value,flags,hascats,validindex in conditions:
   events.clear();oracles.clear();u.reg_write(sp_reg,sp);u.mem_write(sp,b'\0'*512);u.mem_write(db,b'\0'*0x200);u.mem_write(entry,b'\0'*0x80);u.mem_write(cats,b'\0'*0x80);u.mem_write(payload,raw)
   u.mem_write(caps,b'\0'*16);u.mem_write(caps+8,bytes([cap8]));u.mem_write(sp+0x30,header);u.mem_write(sp+0x38,struct.pack(pf,payload));u.mem_write(sp+(0x40 if is64 else 0x3c),struct.pack('<I',orig_total))
   u.mem_write(db+(0x14 if is64 else 0xc),struct.pack('<I',1 if validindex else 0));u.mem_write(db+(0x18 if is64 else 0x10),struct.pack(pf,cats if hascats else 0));u.mem_write(cats+(8 if is64 else 4),struct.pack('<I',category_value));u.mem_write(entry+(0xc if is64 else 8),struct.pack('<H',flags));u.mem_write(entry+(0x10 if is64 else 0xc),b'\0')
   if is64:u.reg_write(UC_ARM64_REG_X19,entry);u.reg_write(UC_ARM64_REG_X21,db)
   else:u.reg_write(UC_ARM_REG_R11,entry);u.reg_write(UC_ARM_REG_R4,db)
   u.emu_start(start|(0 if is64 else 1),0x7000000,count=100000);assert len(events)==1,'Original Game boundary not reached'
   got=events[0];key,fmt,w,h=struct.unpack('<HHHH',bytes.fromhex(got['header8Hex']));reduced=case=='eligible'and parsed['hasMips'];offset=got['payloadPointer']-payload
   assert(w,h&0x7fff)==((parsed['width']//2,parsed['height']//2)if reduced else(parsed['width'],parsed['height']))
   assert bool(h&0x8000)==parsed['hasMips'] and got['mipCount']==len(parsed['sizes'])-int(reduced);assert offset==(top_size if reduced else 0);assert got['payloadSHA256']==sha(raw[offset:offset+got['totalEncodedBytes']]);assert bytes(u.mem_read(payload,len(raw)))==raw
   rows.append({'sample':label,'recordSHA256':sha(record),'fixture':case,'GameCapsByte8':cap8,'categoryValue':category_value,'entryLowFlags':flags,'categoriesPointerValid':hascats,'categoryIndexInRange':validindex,'topMipSkipped':reduced,'originalHeader8Hex':header.hex(),'originalTotalBytes':orig_total,'originalTopMipBytes':top_size,'sourcePayloadBytesUnchanged':True,'actualForwardedContainer':got,'sizeOracleBoundaries':list(oracles)})
 u.hook_del(handle);return e,rows


def main():
 name='r7s_3b56d8b06ccb5d370001';index=2532
 report_path=chain.WS/'work/engine-upgrade-20261208/assets/candidate-report.json'
 metadata=json.loads(report_path.read_text('utf8'))
 matches=[r for r in metadata['opaqueRecords']if r['name']==name and r['variant']=='etc'];assert len(matches)==1;pin=matches[0]
 before_dir=chain.WS/'work/resource-import-20261207/models-audit/candidate-production-overlay/texdb/loader_skin'
 after_dir=chain.WS/'work/engine-upgrade-20261208/assets/candidate-opaque/texdb/loader_skin'
 records={};sources={}
 for version,folder,expected in(('before',before_dir,pin['beforeRecordSHA256']),('after',after_dir,pin['afterRecordSHA256'])):
  tp=folder/'loader_skin.etc.toc';dp=folder/'loader_skin.etc.dat';toc=tp.read_bytes();off=struct.unpack_from('<I',toc,4*(index+1))[0]
  assert struct.unpack_from('<I',toc,0)[0]==dp.stat().st_size
  with dp.open('rb')as f:f.seek(off);header=f.read(12);size=struct.unpack_from('<I',header,8)[0];record=header+f.read(size)
  assert len(record)==12+size and sha(record)==expected
  records[version]=record;p=chain.capture.m.parse_record(record)
  sources[version]={'path':dp.relative_to(chain.WS).as_posix(),'index':index,'recordOffset':off,'recordBytes':len(record),'recordSHA256':sha(record),'header12Hex':record[:12].hex(),'width':p['width'],'height':p['height'],'hasMips':p['hasMips'],'mipCount':len(p['sizes']),'topEncodedSHA256':sha(p['raw'][:p['sizes'][0]]),'tocPath':tp.relative_to(chain.WS).as_posix(),'tocSHA256':sha(toc),'recordBoundByCandidateReport':True}
 assert not sources['before']['hasMips'] and sources['after']['hasMips']
 assert sources['before']['topEncodedSHA256']==sources['after']['topEncodedSHA256']==pin['topEncodedSHA256']
 result={'schema':'rrp-native-MP-exact-before-after-mip-policy-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','GLDriverOrAndroidGameExecuted':False,'completeMPFileIOOrLoadFullTextureExecuted':False,'textureName':name,'variant':'etc','candidateReport':{'path':report_path.relative_to(chain.WS).as_posix(),'sha256':sha(report_path.read_bytes())},'recordSources':sources,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,pin in chain.capture.PINS.items():
   gd=apk.read('lib/'+abi+'/libGame.so');md=apk.read('lib/'+abi+'/libmultiplayer.so');assert sha(gd)==pin and sha(md)==base.MPPINS[abi]
   e,rows=run_abi(gd,md,abi,records)
   assert[(r['sample'],r['fixture'],r['topMipSkipped'])for r in rows]==[('before','eligible',False),('before','cap8-off',False),('after','eligible',True),('after','cap8-off',False)]
   result['ABIs'][abi]={'GameSHA256':pin,'MPSHA256':base.MPPINS[abi],'sliceStart':hex(0x1ccbc0 if e.bits==64 else 0x139100),'cases':rows}
   print(json.dumps({'abi':abi,'cases':len(rows),'beforeWidth':512,'afterEligibleForwardWidth':256,'afterCap8OffForwardWidth':512}),flush=True)
 result['findings']=['The exact pre-generation23 record is single-level512x512 BC1; its candidate-report beforeRecordSHA256 is verified against the old overlay DAT record. The current generation23 record adds a mip-chain and preserves all encoded top-level bytes.','With identical explicit valid category and entry guards and Game RQCaps[8]=1, the actual MP slice forwards the original512x512 before record but a256x256 level1-start container from the after record. With byte8=0, both forward512x512.','This proves a conditional quality-policy interaction for this pinned real record pair, independent of top-level byte preservation. It does not show the current phone executes that capability/metadata/hook state.']
 result['limits']=['Finite slice starts after decode with explicit valid category0 value0/entry lowflags2. Native metadata parsing, actual deviceChip, active hook, Android dynamic symbol resolution, filesystem and GL are not executed.','The original Game LoadInstance boundary is captured and stopped; the actual Game rendering output is not measured.','Only this exact record pair is compared. It is not a blanket claim that all317records or all devices lose detail. Global capability byte8 must not be changed without accounting for its other native users.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT/'probe_mip_policy.py',OUT/'probe_top_mip_policy.py')]
 dest=OUT/'before-after-proof-v1.json';dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','bytes':dest.stat().st_size,'sha256':sha(dest.read_bytes())}),flush=True)
if __name__=='__main__':main()
