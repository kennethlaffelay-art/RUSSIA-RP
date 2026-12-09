"""Static AMX/include/ELF review. No dlopen, ldd, native/AMX execution or network.
Only writes this directory; never reads source credentials, private/ or player records.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,struct,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
SERVER=W/'work/resource-import-20261207/shop-restore/purchase-review/final-services-server'
PROFILE=W/'work/crmp-mobile-rebase-20261206/server/linux-samp-profile'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(1024**2):h.update(b)
 return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':h.hexdigest()}
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def amx(p):
 with p.open('rb')as f:
  h=f.read(56);size,magic,ver,amxver,flags,defs=struct.unpack_from('<IHBBHH',h)
  assert magic==0xf1e0 and defs==8 and 56<=size<=p.stat().st_size
  cod,dat,hea,stp=struct.unpack_from('<4I',h,12);offsets=struct.unpack_from('<6I',h,32)
  assert cod<=dat<=hea<=128*1024**2 and size<=64*1024**2 and stp>=hea
  def table(start,end):
   assert 0<=start<=end<=cod and (end-start)%defs==0
   rows=[]
   for off in range(start,end,defs):
    f.seek(off);address,name=struct.unpack('<II',f.read(8));assert 0<name<cod
    f.seek(name);raw=f.read(min(256,cod-name));stop=raw.find(b'\0');assert stop>=0
    text=raw[:stop].decode('ascii');assert re.fullmatch(r'[A-Za-z0-9_@.$:]+',text)
    rows.append({'name':text,'address':address})
   return rows
  natives=table(offsets[1],offsets[2]);pubvars=table(offsets[3],offsets[4]);publics=table(offsets[0],offsets[1])
  wanted={dat+r['address']:r['name']for r in pubvars if r['name']in ('_pawncmd_version','_pawnraknet_version','Streamer_IncludeFileVersion','_pawncmd_is_gamemode')}
  assert len(wanted)==4 and all(cod<=v<hea and v%4==0 for v in wanted)
  captured={};cells=0
  if flags&4:
   f.seek(cod);remaining=size-cod;value=0;first=True;groups=0
   while remaining:
    block=f.read(min(1024**2,remaining));assert block;remaining-=len(block)
    for byte in block:
     if first:value=-1 if byte&0x40 else 0;first=False;groups=0
     groups+=1;assert groups<=5
     value=(value<<7)|(byte&0x7f)
     if not byte&0x80:
      offset=cod+cells*4
      if offset in wanted:captured[wanted[offset]]=value&0xffffffff
      cells+=1;first=True
   assert first and cod+cells*4==hea
  else:
   for off,name in wanted.items():f.seek(off);captured[name]=struct.unpack('<I',f.read(4))[0]
  assert len(captured)==len(wanted)
  return {'input':bind(p),'imageBytes':size,'physicalTrailingDebugBytes':p.stat().st_size-size,
   'fileVersion':ver,'AMXVersion':amxver,'flags':flags,'cellBits':32,'expandedCellsScanned':cells,
   'codeOffset':cod,'dataOffset':dat,'heapOffset':hea,'stackOffset':stp,'reservedDynamicBytes':stp-hea,
   'natives':[r['name']for r in natives],'publicCount':len(publics),'commandPublicCount':sum(r['name'].startswith('pc_cmd_')for r in publics),
   'streamerCallbackPublics':[r['name']for r in publics if r['name'].startswith(('Streamer_','OnDynamic'))],
   'protocolPublics':[r['name']for r in publics if r['name'].startswith(('pr_ip_','pr_ir_','pr_rip_','pr_rir_','pr_irp_','pr_rirp_'))],
   'versionPubvars':captured,'scope':'Streams signed compact cells to recover four public initial values; other cell values discarded, no execution.'}
def declarations(text):
 clean=re.sub(r'/\*.*?\*/|//[^\n]*','',text,flags=re.S);out={}
 for m in re.finditer(r'\bnative\s+(?:\w+:)?(\w+)\s*\([^;]*;',clean):
  out[m[1]]=re.sub(r'\s+','',m[0])
 return out
def enum(text,name):
 c=re.sub(r'/\*.*?\*/|//[^\n]*','',text,flags=re.S)
 m=re.search(r'\benum\s+'+re.escape(name)+r'\s*\{(.*?)\}',c,re.S)
 if not m:return None
 value=0;result={}
 for token in m[1].split(','):
  token=token.strip()
  if not token:continue
  key,*assigned=re.split(r'\s*=\s*',token)
  assert re.fullmatch(r'\w+',key)
  if assigned:value=result[assigned[0]]if assigned[0]in result else int(assigned[0],0)
  result[key]=value;value+=1
 return result
def elf_symbols(raw):
 assert raw[:4]==b'\x7fELF'and raw[5]==1
 bits={1:32,2:64}[raw[4]]
 def u(fmt,off):
  assert 0<=off<=len(raw)-struct.calcsize('<'+fmt)
  return struct.unpack_from('<'+fmt,raw,off)
 if bits==32:shoff=u('I',32)[0];shsize,shnum=u('HH',46)
 else:shoff=u('Q',40)[0];shsize,shnum=u('HH',58)
 sections=[]
 for i in range(shnum):
  s=u('IIIIIIIIII'if bits==32 else'IIQQQQIIQQ',shoff+i*shsize)
  sections.append({'type':s[1],'off':s[4],'size':s[5],'link':s[6],'stride':s[9]})
 defined=[];undefined=[];supports_stub=None
 for sec in sections:
  if sec['type']!=11:continue
  assert sec['stride'] in (16,24)and sec['link']<len(sections)
  strings=sections[sec['link']];start=strings['off'];end=start+strings['size'];assert end<=len(raw)
  for at in range(sec['off'],sec['off']+sec['size'],sec['stride']):
   sym=u('IIIBBH'if bits==32 else'IBBHQQ',at)
   name,info,other,section=(sym[0],sym[3],sym[4],sym[5])if bits==32 else(sym[0],sym[1],sym[2],sym[3])
   if not name or info>>4 not in (1,2):continue
   assert name<strings['size'];stop=raw.find(b'\0',start+name,end);assert stop>=0
   name=raw[start+name:stop].decode('ascii');row={'name':name,'binding':info>>4,'type':info&15,'visibility':other&3}
   if not section:undefined.append(row)
   elif other&3 in (0,3):defined.append(row)
   if name=='Supports'and section and bits==32:
    value,size=sym[1:3];phoff=u('I',28)[0];phstride,phnum=u('HH',42)
    for i in range(phnum):
     ph=u('IIIIIIII',phoff+i*phstride)
     if ph[0]==1 and ph[2]<=value and value+size<=ph[2]+ph[4]:
      pos=ph[1]+value-ph[2];code=raw[pos:pos+min(size,64)];constant=None
      # Deliberately only whole, known tiny x86 MOV EAX,imm32 / RET stubs.
      if len(code)==6 and code[0]==0xb8 and code[-1]==0xc3:constant=struct.unpack_from('<I',code,1)[0]
      elif len(code)==10 and code[:2]==b'\x55\xb8'and code[6:]==b'\x89\xe5\x5d\xc3':constant=struct.unpack_from('<I',code,2)[0]
      supports_stub={'symbolBytes':size,'firstAtMost64BytesHex':code.hex(),'recognizedWholeConstantReturn':constant,
       'SDKVersionLow16':constant&0xffff if constant is not None else None,
       'AMXNativesFlag':bool(constant&0x10000)if constant is not None else None,
       'ProcessTickFlag':bool(constant&0x20000)if constant is not None else None,
       'scope':'Static whole-stub recognition only; other functions, calls and unrecognized instruction sequences not interpreted or executed.'}
      break
 return {'exportedGlobalWeakVisibleCount':len(defined),
  'exportedGlobalWeakVisibleNamesSHA256':sha(('\n'.join(sorted(r['name']for r in defined))+'\n').encode('ascii')),
  'undefinedGlobalWeak':undefined,
  'SupportsStub':supports_stub,
  'pluginEntrypoints':[r for r in defined if r['name']in ('Supports','Load','Unload','AmxLoad','AmxUnload','ProcessTick')],
  'scope':'ELF dynamic symbol metadata. Pawn natives are registered runtime strings/function pointers, not necessarily ELF-exported names.'}
def main():
 parser=W/'work/crmp-mobile-rebase-20261206/tools/prepare_linux_profile.py'
 assert bind(parser)['sha256']=='64a405027097e4b10fc813abf37e2a488b21021f0485027a160d88ae544940f1'
 em=load('rrp_review_elf',parser)
 lock_path=PROFILE/'profile-lock.json';profile=json.loads(lock_path.read_text('utf8'))
 current_amx=amx(SERVER/'gamemodes/rrp-purchase-services-final.amx')
 assert current_amx['input']['sha256']=='07d9974528dd02aefed5482340b5df504631f38c975dd5affd2ff11f69a98dc4'
 report={'schema':'rrp-static-plugin-abi-review-v1','status':'static_review_complete_migration_blockers_identified','createdUTC':datetime.now(timezone.utc).isoformat(),
  'script':bind(Path(__file__)),'ELFParser':bind(parser),'profileLock':bind(lock_path),'currentAMX':current_amx,
  'freshPluginBinaryIdentityKnown':False,'profileClassification':'Historical prepared official legacy Linux SA-MP x86 profile; not a current deployment receipt.'}
 roots=[('prepared-profile',PROFILE/'plugins'),('rrp2-profile',W/'work/unified-launch-20261206/server/rrp2-profile/plugins'),
   ('main-donor',W/'work/crmp-mobile-rebase-20261206/incoming/extracted/main_donor/plugins')]
 targets={'crashdetect.so','mysql_static.so','pawnraknet.so','pawncmd.so','profiler.so','sscanf.so','streamer.so','pawnregex.so'}
 known={r['sha256']:{'id':r['id'],'tag':r['tag'],'releaseURL':r['release_url']}for r in profile['plugins']}
 records=[];payloads={};missing=[]
 for label,root in roots:
  for name in sorted(targets):
   p=root/name
   if not p.is_file():missing.append({'root':label,'basename':name});continue
   assert p.stat().st_size<16*1024**2
   pinned=bind(p);digest=pinned['sha256']
   if digest not in payloads:
    raw=p.read_bytes();assert sha(raw)==digest
    meta=em.elf_metadata(raw);sym=elf_symbols(raw)
    payloads[digest]={'ELF':meta,'symbols':sym,'binaryStringsVersionHints':[]}
    # Version-like labels are hints, not an authenticity or deployment claim.
    for m in re.finditer(rb'[\x20-\x7e]{8,180}',raw):
     text=m[0].decode('ascii')
     if re.search(r'(?:Pawn\.RakNet|Pawn\.CMD|Streamer Plugin|MySQL plugin|CrashDetect|crashdetect).*?(?:[0-9]|version)',text,re.I):payloads[digest]['binaryStringsVersionHints'].append(text)
    payloads[digest]['binaryStringsVersionHints']=payloads[digest]['binaryStringsVersionHints'][:20]
   records.append({**pinned,'rootRole':label,'byteIdenticalOfficialProfileRelease':known.get(digest),
    'matchesProfileLock':next((r['sha256']==digest for r in profile['plugins']if r['path']=='plugins/'+name),None)if label=='prepared-profile'else None})
 report['localBinaries']=records;report['distinctBinaryMetadata']=payloads;report['missingInExaminedRoots']=missing
 report['allPreparedPluginPinsMatch']=all(r['matchesProfileLock']for r in records if r['rootRole']=='prepared-profile')
 comparisons=[];owners={}
 headers=[('mysql','include/a_mysql.inc','pawno/include/a_mysql.inc'),('streamer','include/streamer.inc','pawno/include/streamer.inc'),
  ('pawncmd','include/Pawn.CMD.inc','pawno/include/Pawn.CMD.inc'),('pawnraknet','pawno/include/Pawn.RakNet.inc','pawno/include/Pawn.RakNet.inc'),
  ('sscanf','include/sscanf2.inc','pawno/include/sscanf2.inc')]
 for plugin,current_rel,profile_rel in headers:
  p=SERVER/current_rel;q=PROFILE/profile_rel;local=p.read_text('cp1251');other=q.read_text('cp1251');a=declarations(local);b=declarations(other)
  used=sorted(set(current_amx['natives'])&set(a))
  for n in used:owners.setdefault(n,[]).append(plugin)
  comparisons.append({'plugin':plugin,'currentHeader':bind(p),'historicalProfileHeader':bind(q),
   'currentNativeDeclarations':len(a),'profileNativeDeclarations':len(b),'usedAMXNativeNames':used,
   'usedNamesAbsentFromProfileHeader':sorted(set(used)-set(b)),
   'changedCommonSignatureNames':sorted(n for n in a.keys()&b.keys()if a[n]!=b[n]),
   'addedProfileNativeNames':sorted(b.keys()-a.keys()),'removedProfileNativeNames':sorted(a.keys()-b.keys()),
   'changedCommonSignatures':[{'name':n,'usedByAMX':n in used,'current':a[n],'profile':b[n]}for n in sorted(a.keys()&b.keys())if a[n]!=b[n]],
   'signatureScope':'Comments/whitespace removed only; no preprocessing of defaults, aliases, tags or conditional compiler branches. Absence of a lexical declaration is not proof the plugin cannot register a legacy native.',
   'enumComparisons':{name:{'current':enum(local,name),'profile':enum(other,name)}for name in ['PR_EventType','PR_ValueType','PR_PacketPriority','PR_PacketReliability']if plugin=='pawnraknet'}})
 report['headerComparisons']=comparisons
 report['currentPluginNativeOwners']=owners
 report['AMXNativeNamesNotCoveredByTheseFiveHeaders']=sorted(set(current_amx['natives'])-set(owners))
 profiler=SERVER/'include/profiler.inc';prof_native=declarations(profiler.read_text('cp1251'))
 report['profiler']={'header':bind(profiler),'declaredNatives':sorted(prof_native),'usedAMXNatives':sorted(set(prof_native)&set(current_amx['natives'])),
  'binaryInExaminedRoots':any(r['path'].endswith('/profiler.so')for r in records),'runtimeLoadAndHooks':'Not established by native import usage or filename alone.'}
 upstream=json.loads((OUT/'upstream/sources.json').read_text('utf8'));matches=[]
 for key,rel in [('raknet-header','pawno/include/Pawn.RakNet.inc'),('cmd-header','include/Pawn.CMD.inc')]:
  row=next(r for r in upstream['files']if r['path'].endswith('/'+key+'.txt'))
  assert bind(W/row['path'])['sha256']==row['sha256']
  matches.append({'currentHeader':rel,'upstreamSource':row,'byteIdentical':bind(SERVER/rel)['sha256']==row['sha256']})
 report['currentHeadersExactUpstream']=matches
 for rel,git_pin,url in [
  ('include/streamer.inc','f236083df179236d713d2a2cd8a75b801f27cef4','https://github.com/samp-incognito/samp-streamer-plugin/blob/6dad0a121d60613b25bd1ec9aa6ca38701da3270/streamer.inc'),
  ('include/a_mysql.inc','44dda322c7fc28c9e409f79f417df83bbb18fbed','https://github.com/pBlueG/SA-MP-MySQL/blob/b89d115fefb465eaf6d1562ef6fa94596c0050e7/a_mysql.inc')]:
  b=(SERVER/rel).read_bytes();actual=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert actual==git_pin
  report['currentHeadersExactUpstream'].append({'currentHeader':rel,'input':bind(SERVER/rel),'upstreamGitBlobSHA':git_pin,'GitBlobVerified':True,'url':url})
 for row in upstream['files']:
  p=W/row['path'];b=p.read_bytes()
  assert sha(b)==row['sha256']and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['gitBlobSHA']
 report['pinnedUpstreamSources']={'receipt':bind(OUT/'upstream/sources.json'),'files':upstream['files']}
 report['historicalProfileMigrationAssessment']={
  'claim':'Upstream version-gate incompatibility for promoting these prepared release pairs over the exact current AMX; not a diagnosis of unknown live plugin files.',
  'strictVersionGateSource':'upstream/ptl-raknet16.txt:848-863; mismatch test precedes native registration.',
  'samePTLSubmoduleInReleases':{'Pawn.RakNet1.6.0':'06b5e2b9c51879532368dd9e468b5e259ce5d7ce','Pawn.CMD3.4.0':'06b5e2b9c51879532368dd9e468b5e259ce5d7ce'},
  'versionPairs':[{'plugin':'Pawn.RakNet','pubvar':'_pawnraknet_version','AMX':140,'profileHeaderPacked':(1<<16)|(6<<8),'equal':False,'scriptVarSource':'upstream/raknet16-script.txt:34'},
   {'plugin':'Pawn.CMD','pubvar':'_pawncmd_version','AMX':333,'profileHeaderPacked':(3<<16)|(4<<8),'equal':False,'scriptVarSource':'upstream/cmd34-script.txt:38'}],
  'action':'Do not substitute this profile wholesale. Align complete include/binary/core pairs and recompile/qualify in an isolated environment before any deployment.',
  'sscanfLexicalGap':'Profile header lexically lacks native sscanf because its declaration is only a commented editor hint and calls route through SSCANF__. Upstream v2.13.8 sscanf.cpp:2079-2087 retains sscanfSAMPNatives legacy sscanf entry. Do not report missing runtime native from this lexical gap.'}
 report['historicalProfileMigrationAssessment']['streamerVersionMismatchBehavior']={
  'current':0x294,'profileHeader':0x295,'claim':'Upstream v2.9.4 utility/amx.cpp:26-79 registers natives before logging include version mismatch; unlike the strict PTL mismatch gate, this is not uniformly a registration refusal.',
  'callbackArityChange':'Streamer_OnItemStreamIn/Out(type,id) becomes (type,id,forplayerid) in v2.9.5 headers. Neither public is present in the exact current AMX; relevant to imported/future code, not a proven current failure.',
  'sourceURL':'https://github.com/samp-incognito/samp-streamer-plugin/blob/6dad0a121d60613b25bd1ec9aa6ca38701da3270/src/utility/amx.cpp'}
 report['limits']=['No SO/AMX executed, no dlopen/ldd/subprocess, no connection or production operations.',
  'Current deployed .so hashes and server core/loader architecture remain unknown; filename list from FTP config is separate evidence.',
  'ELF NEEDED/import versions are requirements, not proof matching host libraries exist or that hooks support the server core.',
  'Native names/same signatures/version markers do not prove runtime pointer ABI, semantics, callbacks or hook addresses.',
  'No credentials, source PWN bodies or player records included. No files outside this new review directory modified.']
 target=OUT/'abi-evidence.json';target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'report':bind(target),'AMXVersionPubvars':current_amx['versionPubvars'],'localBinaryCopies':len(records),'distinctBinaries':len(payloads),'allPreparedPinsMatch':report['allPreparedPluginPinsMatch'],'headerUsedNamesMissingFromProfile':{r['plugin']:r['usedNamesAbsentFromProfileHeader']for r in comparisons}},ensure_ascii=True))
if __name__=='__main__':main()
