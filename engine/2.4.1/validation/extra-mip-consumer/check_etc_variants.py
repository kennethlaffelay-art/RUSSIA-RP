"""Additional ETC-bank variants only: exact packaged ARM consumer instructions.
Frozen helper imported read-only. No Android/GL process, no cache/APK mutation.
"""
import collections,datetime,hashlib,json,mmap,pathlib,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=pathlib.Path(__file__).resolve().parent;V=OUT.parent;E=V.parent;WS=E.parents[1];A=E/'assets';sys.path.insert(0,str(A))
import capture_native_mips as native
from unicorn import UC_HOOK_CODE
m=native.m
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pin(p):return {'path':str(p.relative_to(WS)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':sha(p)}
def write(n,obj):(OUT/n).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf8')
def require(b,why):
 if not b:raise ValueError(why)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
helper=A/'capture_native_mips.py';core=A/'texture_mips.py';candidate_file=A/'candidate-report.json';old_consumer=A/'native-mip-consumer-report.json'
require(sha(helper)=='075a9bc35a79d7ceaf025e7ff4fda085634a733b5c13e92c9b42415a3cce5e5b','Frozen native helper changed')
require(sha(core)=='0945ff49edd0f5bb5e44f3f792b6ade622aae983cdbaf8a617eeb068a71402cb','Frozen record parser changed')
require(sha(candidate_file)=='682ee72bd273f32d04b84effdd96f4d9d1dac3db5f7957db1bcbe8be70d972b8','Frozen candidate changed')
seals=sorted(V.glob('*-independent-qualification.json'));require(len(seals)==11,'Eleven frozen qualification inventory changed');guard_files=[helper,core,candidate_file,old_consumer,E/'qa.json',*seals];guard={str(p.relative_to(WS)):sha(p)for p in guard_files}
candidate=json.loads(candidate_file.read_text('utf8'));rows=[r for r in candidate['opaqueRecords']if r['variant']=='etc'];require(len(rows)==74,'Exact74 ETC-bank records required');require(len({r['name']for r in rows})==74,'Unique ETC-record names required');require(collections.Counter(r['format']for r in rows)=={'0x83f0':71,'0x8363':3},'ETC bank actual GL formats changed')
bank=next(b for b in candidate['banks']if b['bank']=='loader_skin'and b['variant']=='etc');dat=WS/bank['outputDAT']['path'];toc=WS/bank['outputTOC']['path'];text=m.SOURCE/'texdb/loader_skin/loader_skin.txt'
for path,key in[(dat,'outputDAT'),(toc,'outputTOC')]:require(sha(path)==bank[key]['sha256']and path.stat().st_size==bank[key]['size'],'Frozen ETC bank differs: '+key)
metadata=m.metadata(text);toc_bytes=toc.read_bytes();require(len(toc_bytes)==4*(len(metadata)+1),'ETC table count');offsets=struct.unpack('<'+'I'*(len(metadata)+1),toc_bytes);require(offsets[0]==dat.stat().st_size,'ETC TOC total extent');selected={r['name']:r for r in rows};located={};end=0;aliases=0
with dat.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as view:
 for item,off in zip(metadata,offsets[1:]):
  if off==0xffffffff:aliases+=1;continue
  require(off==end and off+16<=len(view),'ETC bank nonsequential/invalid DAT offset');length=struct.unpack_from('<I',view,off+8)[0];end=off+12+length;require(length<=m.MAX_RECORD and end<=len(view),'ETC container record extent outside DAT')
  if item['name']in selected:
   row=selected[item['name']];raw=bytes(view[off:end]);path=WS/row['file']['path'];require(len(raw)==row['file']['size']and hashlib.sha256(raw).hexdigest()==row['afterRecordSHA256']==row['file']['sha256']==sha(path),'Actual ETC DAT record differs from frozen selected record')
   require(path.read_bytes()==raw,'ETC source record byte comparison');located[item['name']]={'offset':off,'end':end,'encodedBytes':len(raw),'rawRecord':raw}
 require(end==len(view)and len(located)==74,'ETC DAT complete coverage')
all_source_pins=[pin(p)for p in(helper,core,candidate_file,old_consumer,dat,toc,text)]
byte_identical_dxt=[]
for row in rows:
 matches=[r for r in candidate['opaqueRecords']if r['variant']=='dxt'and r['name']==row['name']and r['afterRecordSHA256']==row['afterRecordSHA256']];require(len(matches)==1,'ETC/DXT identity relation changed');byte_identical_dxt.append(row['name'])
result={'schema':'rrp-extra-etc-bank-native-consumer-v1','startedUTC':now(),'sourcePins':all_source_pins,'scope':'ONLY74 ETC-named skin-bank record variants, actual packaged Game ARM32/ARM64 GetMipCount/GetMipSize/GetRQFormat/CreateRaster execution with finite allocation and virtual-API stubs.','variantIsBankNameNotCompressionFormat':True,'actualFormats':{'BC1_RGB_0x83f0':71,'RGB565_0x8363':3},'all74PayloadsByteIdenticalToSameNamedDXTRecords':True,'DXTRecordNames':byte_identical_dxt,'containerCoverage':{'records':len(metadata),'aliases':aliases,'selectedRecords':len(located),'DATBytes':dat.stat().st_size,'TOCBytes':toc.stat().st_size,'allRecordOffsetsSequentialAndBounded':True},'ABIs':[],'physicalARMGameTested':False,'nativeGLDriverTested':False,'AndroidAVDStarted':False,'productionModified':False}
current=None
try:
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.0.apk')as apk:
  for abi,expected in native.PINS.items():
   data=apk.read('lib/'+abi+'/libGame.so');require(hashlib.sha256(data).hexdigest()==expected,'Current production Game differs');u,e=native.machine(data);is64=e.bits==64
   regs=(native.UC_ARM64_REG_X0,native.UC_ARM64_REG_X1,native.UC_ARM64_REG_X2,native.UC_ARM64_REG_X3)if is64 else(native.UC_ARM_REG_R0,native.UC_ARM_REG_R1,native.UC_ARM_REG_R2,native.UC_ARM_REG_R3)
   symbols={n:{'address':e.by_name[n]['address'],'bytes':e.by_name[n]['size']}for n in('_ZNK14TextureListing11GetMipCountEv','_ZNK14TextureListing10GetMipSizeEj','_ZNK14TextureListing11GetRQFormatEv','_ZNK23TextureListingContainer12CreateRasterERK20TextureDatabaseEntry')}
   doc={'ABI':abi,'GameAPKMember':'lib/'+abi+'/libGame.so','GameSHA256':expected,'symbols':symbols,'records':[]};total=0;max_decoded=0
   for row in rows:
    current={'ABI':abi,'name':row['name']};raw=located[row['name']]['rawRecord'];p=m.parse_record(raw);require(p['hasMips']and p['width']==row['width']and p['height']==row['height']and p['format']==int(row['format'],16),'Candidate header interpretation differs')
    count=native.pure(u,e,'_ZNK14TextureListing11GetMipCountEv',raw[:8]);sizes=[native.pure(u,e,'_ZNK14TextureListing10GetMipSizeEj',raw[:8],level)for level in range(count)];fmt=native.pure(u,e,'_ZNK14TextureListing11GetRQFormatEv',raw[:8]);expected_fmt={0x83f0:7,0x8363:2}[p['format']]
    require(count==len(p['sizes'])==len(row['levels'])and sizes==p['sizes'],'Exact native count/size mismatch');require(fmt==expected_fmt,'Exact native RQ format mismatch');require(sum(sizes)==len(p['raw'])and len(p['raw'])<=m.MAX_RECORD,'Decoded allocation budget mismatch');require(len(p['raw'])<0x100000,'Decoded input exceeds explicitly reserved1MiB payload window')
    payload=0x2400000;canary=bytes([0xa5])*64;u.mem_write(payload-64,canary);u.mem_write(payload+len(p['raw']),canary);rw_calls=[];create_calls=[]
    rw_pc=e.by_name['_Z14RwRasterCreateiiii']['address']&~1;create_pc=e.by_name['_ZN9RQTexture6CreateE15RQTextureFormatjjb']['address']&~1
    def observe(uc,pc,size,user):
     if pc==rw_pc:rw_calls.append([uc.reg_read(reg)for reg in regs])
     elif pc==create_pc:create_calls.append([uc.reg_read(reg)for reg in regs])
    hook=u.hook_add(UC_HOOK_CODE,observe)
    try:calls=native.raster_capture(u,e,raw)
    finally:u.hook_del(hook)
    require(rw_calls==[[p['width'],p['height'],32,1540]],'Raster allocation stub arguments differ');require(create_calls==[[fmt,p['width'],p['height'],1]],'Texture allocation stub arguments differ');require(bytes(u.mem_read(payload-64,64))==canary and bytes(u.mem_read(payload+len(p['raw']),64))==canary,'Payload guard corrupted');require(bytes(u.mem_read(payload,len(p['raw'])))==p['raw'],'Native consumer mutated decoded input')
    uploads=[c for c in calls if c['api']=='SetMip'];create=[c for c in calls if c['api']=='RQTexture::Create'];modes=[c for c in calls if c['api']=='SetMipMode'];require(create==[{'api':'RQTexture::Create','RQFormat':fmt,'width':p['width'],'height':p['height'],'hasMips':True}],'Native RQ create mismatch');require(len(uploads)==count and modes==[{'api':'SetMipMode','mode':2}]and calls[-1]==modes[0],'Native upload count/mip mode mismatch')
    logical_offset=0;details=[]
    for level,(n,upload,declared)in enumerate(zip(sizes,uploads,row['levels'])):
     w,h=max(1,p['width']>>level),max(1,p['height']>>level);expected_hash=hashlib.sha256(p['raw'][logical_offset:logical_offset+n]).hexdigest();actual_offset=upload['payloadOffset']
     require(upload['level']==level and upload['bytes']==upload['nativeComputedSize']==n==declared['bytes'],'Native level/size mismatch');require(upload['width']==w==declared['width']and upload['height']==h==declared['height'],'Native mip dimensions mismatch');require(0<=actual_offset<=len(p['raw'])-n,'Native upload OOB');require(upload['sha256']==expected_hash==declared['sha256'],'Native uploaded bytes do not equal declared level')
     reused=actual_offset!=logical_offset
     if reused:require(p['format']==0x83f0 and w<=4 and h<=4 and n==8,'Unexpected native pointer reuse')
     details.append(dict(upload,declaredLogicalOffset=logical_offset,nativeMinimumBlockReused=reused,withinDecodedAllocation=True,declaredSHA256=declared['sha256']));logical_offset+=n
    require(logical_offset==len(p['raw']),'Full chain extent mismatch');max_decoded=max(max_decoded,len(p['raw']));total+=count;position=located[row['name']]
    doc['records'].append({'name':row['name'],'variant':'etc','format':row['format'],'recordSHA256':row['afterRecordSHA256'],'ETCDATRange':{'begin':position['offset'],'end':position['end']},'decodedAllocationBytes':len(p['raw']),'nativeGetMipCount':count,'nativeGetMipSizes':sizes,'nativeGetRQFormat':fmt,'RwRasterCreateStubArguments':rw_calls[0],'RQTextureCreateHasMips':True,'SetMipModeArgument':2,'guardCanariesAndInputBytesUnmodified':True,'uploads':details})
   doc.update(passed=True,recordCount=len(doc['records']),totalMipUploads=total,maximumDecodedAllocationBytes=max_decoded,explicitPayloadWindowBytes=0x100000,emulatedAddressSpaceBytes=0x8000000,allocationAPIsStubbed=True);require(doc['recordCount']==74 and total==726,'Final ETC variant coverage differs');result['ABIs'].append(doc);write('progress.json',{'completedABI':abi,'records':74,'uploads':total});print(json.dumps({'ABI':abi,'records':74,'uploads':total,'maxDecodedBytes':max_decoded,'passed':True}),flush=True)
 require(guard=={str(p.relative_to(WS)):sha(p)for p in guard_files},'Frozen helper/source/seal/QA changed during audit')
 for row in rows:require(sha(WS/row['file']['path'])==row['afterRecordSHA256'],'Record source changed during audit')
 for path,key in[(dat,'outputDAT'),(toc,'outputTOC')]:require(sha(path)==bank[key]['sha256'],'ETC bank changed during audit')
 result.update(status='passed',passed=True,completedUTC=now(),sourceLocksBeforeAndAfterVerified=True,frozenQualificationCount=11,guardedFrozenFileSHA256=guard,reviewerScript=pin(pathlib.Path(__file__)),totalRecordsAcrossABIs=148,totalUploadsAcrossABIs=1452,limits=['Exact packaged ARM instructions executed under Unicorn; allocation/RwRaster/RQTexture object and virtual-upload APIs are finite stubs, not real GPU driver objects.','Frozen Python bounded RLE parser supplies decoded DAT payload. Native decompression/allocation implementation is not executed or certified by this audit.','The ETC suffix identifies a bank variant; selected payloads actually encode BC1 RGB/RGB565, identical to corresponding DXT-bank records. This does not prove native ETC compression support.','No actual GL driver upload/sampling, runtime multiplayer force-no-mips/interposition state, Android Game scene, physical ARM phone, or crash-free gameplay is proven.','Allocation bound is decoded input/window extent plus observed allocation-call dimensions; real native allocator behavior and device memory budget are not exercised.'])
 write('etc-bank-native-consumer-independent-review.json',result);print(json.dumps({'passed':True,'report':str(OUT/'etc-bank-native-consumer-independent-review.json'),'sha256':sha(OUT/'etc-bank-native-consumer-independent-review.json')}),flush=True)
except BaseException as ex:
 write('failure.json',{'createdUTC':now(),'currentRecord':current,'error':str(ex),'type':type(ex).__name__,'productionModified':False});raise
