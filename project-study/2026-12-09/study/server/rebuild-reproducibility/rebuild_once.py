"""One bounded compiler-only replay; source/output/raw logs stay in designated private root.
Never executes AMX/plugins, donor builders, SQL or a server. No network.
Run once normally; --analyze may re-read the same private run without another compiler call.
"""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import hashlib,json,os,re,shutil,struct,subprocess,sys,time,uuid
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
SRC=W/'work/resource-import-20261207/shop-restore/purchase-review/final-services-server'
LOCK=W/'work/resource-import-20261207/shop-restore/purchase-review/final-service-handoff-lock.json'
BIN=W/'work/compiler/pawnc-3.10.10-windows/bin'
PRIVATE_BASE=Path.home()/'.codex/private/russia-rp-unified/project-study-20261209'
EXPECTED_AMX='07d9974528dd02aefed5482340b5df504631f38c975dd5affd2ff11f69a98dc4'
EXPECTED_EXE='8f5445733fca6047bcda4c761528ca85a6ed44822f775a27cf699f1124292569'
LOCATOR=OUT/'private-run-locator.json'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(1024**2):h.update(b)
 return h.hexdigest()
def bind(p,label=None):return {'path':label or p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
def inside(p,root):
 p=p.resolve();assert p.is_relative_to(root.resolve());return p
def parse_tables(p):
 with p.open('rb')as f:
  h=f.read(56);size,magic,version,vm,flags,stride=struct.unpack_from('<IHBBHH',h)
  assert magic==0xf1e0 and stride==8 and 56<=size<=p.stat().st_size
  cod,dat,hea,stp,cip=struct.unpack_from('<5I',h,12);off=struct.unpack_from('<6I',h,32)
  def table(a,b):
   assert 0<=a<=b<=cod and (b-a)%stride==0;rows=[]
   for pos in range(a,b,stride):
    f.seek(pos);address,name=struct.unpack('<II',f.read(8));assert 0<name<cod
    f.seek(name);raw=f.read(min(256,cod-name));end=raw.find(b'\0');assert end>=0
    text=raw[:end].decode('ascii');assert re.fullmatch(r'[A-Za-z0-9_@.$:]+',text)
    rows.append({'name':text,'address':address})
   return rows
  f.seek(0);digest=hashlib.sha256();remaining=size
  while remaining:
   block=f.read(min(1024**2,remaining));assert block;remaining-=len(block);digest.update(block)
  return {'fileVersion':version,'AMXVersion':vm,'flags':flags,'definitionBytes':stride,'imageBytes':size,
   'physicalBytes':p.stat().st_size,'trailingDebugBytes':p.stat().st_size-size,'compactImageSHA256':digest.hexdigest(),
   'codeOffset':cod,'dataOffset':dat,'heapOffset':hea,'stackOffset':stp,'initialCIP':cip,
   'publics':table(off[0],off[1]),'natives':table(off[1],off[2]),'libraries':table(off[2],off[3]),'pubvars':table(off[3],off[4])}
def prepare_and_build():
 assert not LOCATOR.exists(),'An existing run is recorded; --analyze only, no second compiler invocation.'
 assert sha(LOCK)=='2ff573802e6bc9c16ef33b70fb241a9c55fbc1c1de5a243a6d7031a158925f01'
 assert sha(BIN/'pawncc.exe')==EXPECTED_EXE
 lock=json.loads(LOCK.read_text('utf8'));assert len(lock['sourcePins'])==195
 run=PRIVATE_BASE/('rebuild-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
 inside(run,PRIVATE_BASE);run.mkdir(parents=True,exist_ok=False)
 source=run/'source';tool=run/'toolchain/bin';tool.mkdir(parents=True)
 copied=[]
 for row in lock['sourcePins']:
  rel=PurePosixPath(row['path']);assert not rel.is_absolute()and '..'not in rel.parts
  origin=inside(SRC/str(rel),SRC);dest=inside(source/str(rel),run)
  assert sha(origin)==row['sha256'];dest.parent.mkdir(parents=True,exist_ok=True)
  shutil.copyfile(origin,dest);assert sha(dest)==row['sha256'];copied.append({'path':row['path'],'sha256':row['sha256']})
 compiler=[]
 for name in ('pawncc.exe','pawnc.dll'):
  origin=BIN/name;expected=sha(origin);dest=tool/name
  shutil.copyfile(origin,dest);assert sha(dest)==expected
  compiler.append({'basename':name,'sha256':expected,'bytes':dest.stat().st_size})
 assert compiler[0]['sha256']==EXPECTED_EXE
 args=['reBR.pwn','-i../pawno/include','-S4096','-O1','-v2','-d2','-orrp-purchase-services-final.amx']
 optional=[]
 for rel in ('gamemodes/pawn.cfg','gamemodes/pawncc.cfg','gamemodes/default.inc','pawno/include/default.inc'):
  original=SRC/rel;private=source/rel
  optional.append({'relativePath':rel,'originalExists':original.is_file(),'privateExists':private.is_file(),
   'originalSHA256':sha(original)if original.is_file()else None,'privateSHA256':sha(private)if private.is_file()else None})
  assert original.is_file()==private.is_file(),'Unpinned possible compiler prefix/config requires review before one allowed invocation.'
 plan={'schema':'rrp-private-bounded-rebuild-plan-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'privateRun':str(run),'sourceRoot':str(source),'toolchain':compiler,'cwd':'source/gamemodes','args':args,
  'sourceFiles':copied,'sourceCount':len(copied),'optionalCompilerInputs':optional,'timeoutSeconds':45,'rawLogLimitBytes':16*1024**2,
  'originalCompilerDefaultIncludeDirExists':(BIN/'include').is_dir()or(BIN.parent/'include').is_dir(),
  'privateCompilerDefaultIncludeDirExists':(tool/'include').is_dir()or(tool.parent/'include').is_dir()}
 assert plan['originalCompilerDefaultIncludeDirExists']==plan['privateCompilerDefaultIncludeDirExists']
 write(run/'PLAN.json',plan)
 write(LOCATOR,{'schema':'rrp-private-rebuild-locator-v1','privateRun':str(run),'containsSourceOrLogBody':False,
  'purpose':'Locator only; 195source copies, AMX and raw compiler log remain in this private directory.'})
 state={'schema':'rrp-private-one-compiler-invocation-v1','compilerInvocations':1,'startedUTC':datetime.now(timezone.utc).isoformat(),'status':'started'}
 write(run/'STATE.json',state)
 start=time.monotonic();reason=None
 with (run/'compile.log').open('wb')as log:
  p=subprocess.Popen([str(tool/'pawncc.exe'),*args],cwd=source/'gamemodes',stdin=subprocess.DEVNULL,
   stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
  while p.poll()is None:
   if time.monotonic()-start>plan['timeoutSeconds']:reason='timeout';p.kill();break
   if (run/'compile.log').stat().st_size>plan['rawLogLimitBytes']:reason='raw_log_size_bound';p.kill();break
   time.sleep(0.1)
  code=p.wait(timeout=5)
 state.update({'status':'finished'if reason is None else'bounded_stop','exitCode':code,'stopReason':reason,
  'seconds':round(time.monotonic()-start,3),'finishedUTC':datetime.now(timezone.utc).isoformat()});write(run/'STATE.json',state)
 return run
def analyze(run):
 run=inside(run,PRIVATE_BASE);plan=json.loads((run/'PLAN.json').read_text('utf8'));state=json.loads((run/'STATE.json').read_text('utf8'))
 assert state['compilerInvocations']==1
 log=run/'compile.log';assert log.stat().st_size<=17*1024**2
 raw=log.read_bytes();text=raw.decode('cp1251',errors='replace')
 def counts(pattern):
  r={}
  for code in re.findall(pattern,text):r[code]=r.get(code,0)+1
  return r
 warnings=counts(r'\bwarning (\d+)');errors=counts(r'\b(?:fatal )?error (\d+)')
 original=SRC/'gamemodes/rrp-purchase-services-final.amx';assert sha(original)==EXPECTED_AMX
 output=run/'source/gamemodes/rrp-purchase-services-final.amx'
 result={'schema':'rrp-relocated-private-offline-rebuild-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'scope':'One trusted compiler invocation; no AMX/plugin/server execution and no network/SQL/FTP.',
  'privateRunLocator':'private-run-locator.json','sourceLock':bind(LOCK),'sourceFilesCopied':plan['sourceCount'],
  'everyCopiedSourceHashVerified':True,'compilerCopies':plan['toolchain'],'compilerCWD':'source/gamemodes',
  'arguments':plan['args'],'commandLineDefinesPassed':[],'implicitPreprocessorMacroSetEnumerated':False,
  'optionalCompilerInputs':plan['optionalCompilerInputs'],'compilerDefaultIncludeDirsExist':{
   'original':plan['originalCompilerDefaultIncludeDirExists'],'private':plan['privateCompilerDefaultIncludeDirExists']},
  'invocations':state['compilerInvocations'],'exitCode':state['exitCode'],'seconds':state['seconds'],'stopReason':state['stopReason'],
  'warningCount':sum(warnings.values()),'warningCodes':warnings,'errorCount':sum(errors.values()),'errorCodes':errors,
  'rawLog':bind(log,'PRIVATE/compile.log'),'baselineAMX':bind(original),'outputExists':output.is_file(),
  'sourceBodiesPublished':False,'rawCompilerOutputPublished':False,'compilerOriginalFilesModified':False}
 if output.is_file():
  result['rebuiltAMX']=bind(output,'PRIVATE/source/gamemodes/rrp-purchase-services-final.amx')
  result['wholeAMXByteExact']=sha(output)==EXPECTED_AMX
  before=parse_tables(original);after=parse_tables(output)
  result['AMXHeaderAndTableComparisons']={k:{'equal':before[k]==after[k],'baseline':before[k]if k not in ('publics','natives','libraries','pubvars')else len(before[k]),
    'rebuilt':after[k]if k not in ('publics','natives','libraries','pubvars')else len(after[k])}for k in before}
  result['nativeTableNamesAndAddressesEqual']=before['natives']==after['natives']
  result['publicTableNamesAndAddressesEqual']=before['publics']==after['publics']
  result['pubvarTableNamesAndAddressesEqual']=before['pubvars']==after['pubvars']
  if result['wholeAMXByteExact']:
   result['versionPubvarsInheritedByByteIdentity']={'_pawncmd_version':333,'_pawncmd_is_gamemode':1,'_pawnraknet_version':140,'Streamer_IncludeFileVersion':0x294}
  result['status']='passed_single_relocated_byte_exact_rebuild'if result['wholeAMXByteExact']and state['exitCode']==0 and not errors else'compiled_with_structural_parity_but_different_bytes'if state['exitCode']==0 and not errors else'rebuild_completed_with_errors'
 else:result['status']='bounded_rebuild_did_not_produce_AMX'
 result['limits']=['One relocated Windows replay, not all OS/CPU/compiler/environment combinations.',
  'Source lock195covers compiler input tree, not every runtime scriptfile/SQL/map/cache dependency.',
  'Byte identity does not prove gameplay, native plugin loading, server core ABI, DB schema or RPC/UI behavior.',
  'No inherited private configuration or existing private source repository opened; only the newly designated private run is used.',
  'Raw compiler output, source copies and rebuilt AMX stay private. Public report retains hashes/options/counts only.']
 write(OUT/'rebuild-result.json',result)
 print(json.dumps({'status':result['status'],'compilerInvocations':result['invocations'],'exitCode':result['exitCode'],
  'warnings':result['warningCount'],'errors':result['errorCount'],'wholeAMXByteExact':result.get('wholeAMXByteExact'),
  'publicReport':bind(OUT/'rebuild-result.json')},ensure_ascii=True))
def main():
 if sys.argv[1:]==['--analyze']:
  run=Path(json.loads(LOCATOR.read_text('utf8'))['privateRun'])
 else:
  assert not sys.argv[1:];run=prepare_and_build()
 analyze(run)
if __name__=='__main__':main()
