"""Independent static ELF/relocation/map closure; no execution/disassembly."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,zipfile
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'source-audit/live-producer-map'
def sha(b):return hashlib.sha256(b).hexdigest()
class ELF:
 def __init__(self,data):
  self.data=data;assert data[:4]==b'\x7fELF'and data[5]==1;self.bits=64 if data[4]==2 else 32;self.machine=struct.unpack_from('<H',data,18)[0]
  if self.bits==64:po,so=struct.unpack_from('<QQ',data,32);pe,pn,se,sn,si=struct.unpack_from('<HHHHH',data,54)
  else:po,so=struct.unpack_from('<II',data,28);pe,pn,se,sn,si=struct.unpack_from('<HHHHH',data,42)
  self.sections=[]
  for j in range(sn):
   x=struct.unpack_from('<IIQQQQIIQQ'if self.bits==64 else'<IIIIIIIIII',data,so+j*se);self.sections.append(dict(zip(('nameOffset','type','flags','address','offset','size','link','info','align','entry'),x)))
  names=self.sections[si];namebytes=data[names['offset']:names['offset']+names['size']]
  for s in self.sections:s['name']=namebytes[s['nameOffset']:].split(b'\0',1)[0].decode()
  self.loads=[]
  for j in range(pn):
   p=struct.unpack_from('<IIQQQQQQ'if self.bits==64 else'<IIIIIIII',data,po+j*pe)
   if p[0]==1:self.loads.append({'offset':p[2]if self.bits==64 else p[1],'address':p[3]if self.bits==64 else p[2],'fileSize':p[5]if self.bits==64 else p[4],'memorySize':p[6]if self.bits==64 else p[5]})
  self.tables={};self.symbols={}
  for tableidx,s in enumerate(self.sections):
   if s['type']not in(2,11):continue
   st=self.sections[s['link']];strings=data[st['offset']:st['offset']+st['size']];entries=[]
   for off in range(s['offset'],s['offset']+s['size'],s['entry']):
    raw=struct.unpack_from('<IBBHQQ'if self.bits==64 else'<IIIBBH',data,off)
    if self.bits==64:no,info,other,section,value,size=raw
    else:no,value,size,info,other,section=raw
    sym={'name':strings[no:].split(b'\0',1)[0].decode(),'address':value,'size':size,'type':info&15,'section':section};entries.append(sym)
    if section and sym['name']:self.symbols[sym['name']]=sym
   self.tables[tableidx]=entries
  self.relocations={}
  for s in self.sections:
   if s['type']not in(4,9):continue
   for off in range(s['offset'],s['offset']+s['size'],s['entry']):
    address,info=struct.unpack_from('<QQ'if self.bits==64 else'<II',data,off);index=info>>(32 if self.bits==64 else 8);self.relocations[address]=self.tables[s['link']][index]
 def file(self,address,size):
  # Never read a NOBITS/global runtime address as though it had file contents.
  for p in self.loads:
   if p['address']<=address and address+size<=p['address']+p['fileSize']:
    off=p['offset']+address-p['address'];assert off+size<=len(self.data);return self.data[off:off+size]
  raise AssertionError(('not file-backed',hex(address),size))
 def word(self,address):return struct.unpack('<I',self.file(address,4))[0]
 def adrpLdrSlot(self,pc):
  a,b=self.word(pc),self.word(pc+4);assert a&0x9f000000==0x90000000 and b&0xffc00000==0xf9400000 and ((b>>5)&31)==(a&31)
  imm=((a>>5)&0x7ffff)*4+((a>>29)&3);imm=imm-(1<<21)if imm&(1<<20)else imm
  return(pc&~4095)+(imm<<12)+(((b>>10)&0xfff)<<3)
def main():
 pins={};external=[]
 def pin(path,expected=None,size=None):
  b=path.read_bytes();actual=sha(b);assert expected is None or actual==expected;assert size is None or len(b)==size;pins[path.relative_to(W).as_posix()]=actual;return b
 def load(path,expected=None):return json.loads(pin(path,expected))
 def bindings(v):
  if isinstance(v,dict):
   # Closed native prerequisites intentionally never enter sourceBinding.
   for k,x in v.items():
    if k=='sourceBinding':
     for name,digest in x.items():assert not name.endswith(('libGame.so','.apk'));pin(W/name,digest)
    elif k in('path','sha256','bytes'):continue
    elif isinstance(x,(dict,list)):bindings(x)
  elif isinstance(v,list):
   for x in v:bindings(x)
 mapping=load(A/'integration-map.json','4489e0f1e8ba3fe1f41789b4357b3a88e10c35a2edc79bf30582d9d0dc5558a6');bindings(mapping);assert len(mapping['sourceBinding'])==26 and len(mapping['nativeExternalPrerequisitesNotSourcePayload'])==2
 inventory=load(A/'native-inventory.json','1a9119da1a8a8159dea6d84a2c9a99d20b52013a4a79831e7c360a59b4a3c45d');bindings(inventory)
 cameras=load(A/'camera-matrix-frame.json','f2fdbc80a25ec54a07c3415dbfaf29b6588a82df5e0b05946ccaa34e6c18c6c9');bindings(cameras)
 joins=load(A/'selected-global-joins.json','e61634d33cff3033b075574b00aaca93d4add2c283fbeaf9fda4878a2bbf18df');bindings(joins)
 counts=load(A/'count-reference-snippets.json','f3f735c603e9e5734cd2f2a88d0069053fdd806fca01267c1e5136e187dfb704');bindings(counts)
 oldABI=load(W/'work/engine-upgrade-20261208/lighting/headlights/actual-native-abi-verification.json','92caaa64919e002e2c9ae511b2016289536f54f882e8340041c2821cb099b613')
 rows=[];callrows=[]
 apk=W/'outputs/RUSSIA-RP-2.4.6.apk';assert apk.stat().st_size==375287357
 with zipfile.ZipFile(apk)as z:
  for prereq in mapping['nativeExternalPrerequisitesNotSourcePayload']:
   path=W/prereq['path'];data=path.read_bytes();assert len(data)==prereq['bytes']and sha(data)==prereq['sha256'];external.append(dict(prereq));abi=path.parent.name;elf=ELF(data);mr=mapping['ABIs'][abi];iv=inventory['ABIs'][abi];cam=cameras['ABIs'][abi];joined=joins['ABIs'][abi]
   assert iv['nativeExternalPrerequisite']==prereq and joined['GameSHA256']==cam['GameSHA256']==prereq['sha256']==oldABI['abis'][abi]['gameSHA256']
   member=z.getinfo('lib/'+abi+'/libGame.so');h=hashlib.sha256()
   with z.open(member)as stream:
    for block in iter(lambda:stream.read(1024**2),b''):h.update(block)
   assert h.hexdigest()==prereq['sha256']and member.file_size==prereq['bytes']and format(member.CRC,'08x')==iv['packaged246GameMember']['CRC32']
   symbols=elf.symbols;counter=symbols['_ZN12CPointLights9NumLightsE'];array=symbols['_ZN12CPointLights7aLightsE'];camera=symbols['emu_cameraPosition'];theCamera=symbols['TheCamera'];frame=symbols['_ZN6CTimer14m_FrameCounterE'];time=symbols['_ZN6CTimer22m_snTimeInMillisecondsE'];identity=symbols['_ZN8RQMatrix8IdentityE'];active=symbols['_ZN9ES2Shader12activeShaderE']
   stride=56 if elf.bits==64 else 48;assert counter['size']==4 and array['size']==32*stride and camera['size']==12 and theCamera['size']==(3504 if elf.bits==64 else 3328)and frame['size']==time['size']==4 and identity['size']==68 and active['size']==elf.bits//8
   for key,name in(('TheCamera','TheCamera'),('cameraStorage','emu_cameraPosition'),('frameCounter','_ZN6CTimer14m_FrameCounterE')):
    assert all(mr[key][f]==symbols[name][f]for f in('address','size','type','section'))
   for name,f in mr['fileObservedSymbols'].items():
    sym=symbols[name];assert sym['type']==2 and f['size']==sym['size']and f['address']in(sym['address'],sym['address']&~1)
   stub=symbols['_Z14RQ_CheckThreadv'];pc=stub['address']&~1;assert elf.file(pc,stub['size'])==(b'\xc0\x03\x5f\xd6'if elf.bits==64 else b'\x70\x47')
   getter=symbols['_Z21emu_GetCameraPositionv'];start=getter['address']&~1
   if elf.bits==64:slot=elf.adrpLdrSlot(start);assert elf.word(start+8)==0xd65f03c0
   else:
    first,second,third,fourth=struct.unpack('<4H',elf.file(start,8));assert first&0xf800==0x4800 and(second>>3)&15==15 and third&0xf800==0x6800 and fourth==0x4770;literalAddress=((start+4)&~3)+(first&255)*4;literal=elf.word(literalAddress);slot=(start+6+literal)&0xffffffff
   assert slot==int(joined['cameraGetterGOTSlot'],16)and elf.relocations[slot]['name']=='emu_cameraPosition'and camera['address']!=theCamera['address']
   direct=indirect=tail=0
   if elf.bits==64:
    for name in mr['fileObservedSymbols']:
     for call in iv['selectedFreshStaticFunctions'][name]['calls']:
      pc=int(call['pc'],16);instruction=elf.word(pc)
      if call.get('PLT'):
       assert instruction&0xfc000000 in(0x94000000,0x14000000),(name,hex(pc),hex(instruction));tail+=int(not(instruction&0x80000000));imm=instruction&0x3ffffff;imm=imm-(1<<26)if imm&(1<<25)else imm;target=pc+4*imm;assert target==int(call['PLT'],16)
       got=elf.adrpLdrSlot(target);assert got==int(call['slot'],16)and elf.relocations[got]['name']==call['symbol'];direct+=1
      elif call.get('indirectRegister'):
       assert instruction&0xfffffc1f==0xd63f0000 and call['indirectRegister']=='x'+str((instruction>>5)&31);indirect+=1
    # Cached-read Init references are checked as static relocations only. Its
    # absence of a NumLights reference is not a universal reset-writer proof.
    init=symbols['_ZN12CPointLights4InitEv'];refs=[]
    for off in range(0,init['size']-4,4):
     pc=init['address']+off;a,b=elf.word(pc),elf.word(pc+4)
     if a&0x9f000000==0x90000000 and b&0xffc00000==0xf9400000 and((b>>5)&31)==(a&31):
      got=elf.adrpLdrSlot(pc)
      if got in elf.relocations:refs.append(elf.relocations[got]['name'])
    assert refs==joined['InitA64CacheOnlyRelocations']and set(refs)=={'_ZN12CPointLights15aCachedMapReadsE','_ZN12CPointLights21aCachedMapReadResultsE','_ZN12CPointLights15NextCachedValueE'}
   assert mr['lightRecord']['capacity']==32 and mr['lightRecord']['bytes']==stride==oldABI['abis'][abi]['recordBytes']and mr['lightRecord']['entityPointerOffset']==40 and mr['lightRecord']['kindFogShadowBytesOffset']==40+elf.bits//8
   assert oldABI['abis'][abi]['nativeCapacity']==32 and not mr['nativeCountResetBoundaryProven']and not mr['nativeCameraFrameContextCoherenceProven']and not mr['nativeBufferLeaseProven']
   callrows.append({'abi':abi,'independentA64DirectBranchOrBL_PLT_RelocationJoins':direct,'ofWhichTailBranches':tail,'independentA64UnresolvedBLRRegisterChecks':indirect,'ARM32CallGraphSourceMetadataBoundNotRedisasembled':elf.bits==32})
   rows.append({'abi':abi,'NumLightsExportBytes':4,'aLightsExportBytes':array['size'],'recordBytesFromPinnedPriorSyntheticABI':stride,'capacity':32,'TheCameraBytes':theCamera['size'],'emuCameraPositionBytes':12,'cameraGetterFileRelocationResolvesDistinctExport':True,'RQCheckThreadExactReturnStubChecked':True,'RQMatrixIdentityBytes':68,'activeShaderPointerBytes':active['size'],'frameAndTimeCounterBytes':4,'globalsMayBeNOBITSNoRuntimeValuesRead':True,'workspaceAPKGameMemberSHA256IndependentlyStreamed':h.hexdigest()})
 reference=pin(W/'work/crmp-mobile-rebase-20261206/client/revc-android/native/src/renderer/PointLights.h').decode();assert 'static int16 NumLights;'in reference and 'VALIDATE_SIZE(CRegisteredPointLight, 0x2C)'in reference
 signature=reference.split('static void AddLight(',1)[1].split(');',1)[0];assert 'CEntity'not in signature
 assert mapping['revcReferenceNotDropIn']=={'declaredCounterBytes':2,'declaredRecordBytes':44,'entityParameterAbsent':True,'nativeObservedCounterBytes':4,'nativeObservedRecordBytes':[48,56]}
 assert 40+4+3<=48 and 40+8+3<=56 and 40+3<=44
 for abi,mr in mapping['ABIs'].items():
  edges=mr['fileObservedCallEdges'];select={x['symbol']for x in edges['_Z25RQ_Command_rqSelectShaderRPc']};assert 'glUseProgram'in select and any(s and s.startswith('glUniformMatrix')for s in select)
  draws={x['symbol']for x in edges['_Z24RQ_Command_rqDrawIndexedRPc']};assert 'glDrawElements'in draws
 readme=pin(A/'README.md').decode();assert 'NO actual thread/context validation'in readme and 'UNPROVEN'in readme and 'not a globally'in readme and 'avoid counting the same native dynamic contribution twice'in readme
 for flag in('nativeFunctionsExecuted','unknownLiveMemoryReads','GLOrADBCalls','hooksOrPatchesInstalled'):assert mapping[flag]==0
 for flag in('GameOrAPKBodyCopied','rawGameBodiesInSourceBinding','runtimeActivated','actualGameFrameObserved','physicalGPUQualified','FPSMeasured'):assert not mapping[flag]
 pin(Path(__file__));result={'schema':'current-native-producer-map-independent-static-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-static-file-map-no-activation','blockersForStatedScope':[],'sourceBinding':pins,'closedNativeExternalPrerequisitesNotSourcePayload':external,'priorSealedWorkspaceAPKExternalBinding':{'path':apk.relative_to(W).as_posix(),'bytes':apk.stat().st_size,'priorSHA256':'0c3285bace6df8aaea4c70332acbb220e7942658b0aa5cabb59bbc39c31919c7','wholeAPKRehashedByPeer':False,'twoGameMembersIndependentlyStreamHashed':True,'APKCopied':False},'ABIs':rows,'callJoins':callrows,'independentELFParserUsesActualSymbolTablesRelocationsAndFileBackedPT_LOAD':True,'SourceBindingExcludesClosedGameAndAPK':True,'runtimeActivated':False,'nativeFunctionsExecuted':0,'VM_GL_ADB_HooksOrPatches':0,'actualGameFrameObserved':False,'physicalGPUQualified':False,'limits':['Independent staticELF/symbol/relocation/boundedinstruction-word verification and savedmetadata/source review. TwoGameZIPmembers are independently streamhashed without copying/extractingAPK/Gamefiles. No wholeAPK rehash or runtimeaddress probe.','NumLights4bytes establishes exportedstoragewidth,not signedness/livevalue/resetboundary. Recordoffsets/capacity reuse pinned prior exactnative syntheticABIproof; no nativecode is executed again.','A64 selected directBL target/PLT/GOTrelocation joins and indirectregistercall encodings are checked independently. ARM32 selectedsymbol/getter/returnstub bytes are checked; its larger callgraph remains source/metadata-bound without a second disassembly.','All symbol addresses are fileELFvirtualaddresses,not ASLRloadbases or instructions for hooks. NOBITSglobals have symbolmetadata but no asserted initializedfile/livecontents. Staticcallpaths do not prove allbranches run/order/concurrency.','Getter relocation targets separate12byteemu_cameraPosition,not TheCamera3328/3504. Its relationship to actualcurrentcamera/pass/updateownership remains unproved. Frame/timecounters and activeShaderpointer do not establish renderer/program/context generation leases.','RQ_CheckThread onlyreturns,so provides no thread/contextvalidation. Native queue Process/Flush paths,indirectcalls,configuration,lifetimes and actualGLthread remain missing integration gates.','RQMatrixIdentity68bytes/nativeCMatrixextra state must not be blindly copied as64byteLABmat4. Native constantenumID/ObjMatrixsemantic/order remains unproved; fourteenLABobjects/48lanes do not map themselves to nativeRQIDs.','Nativeacceptedlight semantics/effectiveRGB,perframe reset/snapshotboundary,selection/legacyenergy/doublecounting prevention and immutable mesh/skin/resource/camera/source generation ownership must precede Gameactivation.','Sourcehash,staticmap and previousCPU/ARMVM/GPUlabs do not produce truthful actualraster/material/shaderdriver-error envelopes. Unknown keepscullOFF/keepall. No physicalphone,FPS,timing,thermal,battery orimagequality claim.','ClosedGamebodies remain external and absent fromsourceBinding/recoverypayload. Large deriveddisassemblymetadata remains source-bound private/encrypted research,not a publicrawGamebody artifact.']}
 for name,digestValue in pins.items():assert sha((W/name).read_bytes())==digestValue
 target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'sourcePins':len(pins),'externalLibraries':2,'callJoins':callrows}))
if __name__=='__main__':main()
