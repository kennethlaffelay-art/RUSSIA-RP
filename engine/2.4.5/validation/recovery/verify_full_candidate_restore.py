"""Verify a pinned owner source ZIP, then exercise only its reviewed restorer.

No credentials/keys, SDK, signing, network, Game, build or APK duplication.
All extracted/restored files live in a new private restore-proof-UUID folder.
The small stage report is deliberately post-archive, avoiding a self-cycle.
"""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import argparse,hashlib,json,os,re,shutil,stat,subprocess,sys,time,uuid,zipfile,zlib
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
PREFIX='work/engine-perf-20261209/'
MANIFEST='RECOVERY-MANIFEST.json'
RESTORER=PREFIX+'recovery-dependencies/restore_workspace.py'
PINNED_RESTORER='a62db8e781af2cb8c5f346543558bab13f23ce0dcad3f72e15e0ceacd1058878'
PINNED_NATIVE_REPORT='1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479'
EXPECTED_BASE='3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d'
EXPECTED_APKS={'full':'f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31','compat':'2e849236a6847a33ff3afba368ee5878062f232850404954781e0e41702e3b55'}
MAX_MEMBERS=4096;MAX_FILE=16*1024**2;MAX_TOTAL=128*1024**2;MAX_NEW_DISK=300*1024**2;CHUNK=1024**2
def now():return datetime.now(timezone.utc).isoformat()
def fs(p):
 p=Path(p);s=str(p.absolute())
 if os.name!='nt' or s.startswith('\\\\?\\'):return p
 return Path('\\\\?\\UNC\\'+s[2:] if s.startswith('\\\\') else '\\\\?\\'+s)
def stamp(p):
 s=fs(p).stat();return [s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def digest(p):
 before=stamp(p);h=hashlib.sha256()
 with fs(p).open('rb') as f:
  for chunk in iter(lambda:f.read(CHUNK),b''):h.update(chunk)
 assert stamp(p)==before,'File changed while hashing'
 return h.hexdigest()
def bind(p):return {'path':str(p),'sha256':digest(p),'bytes':fs(p).stat().st_size}
def unique_json(raw):
 def pairs(values):
  result={}
  for key,val in values:
   assert key not in result,'Duplicate JSON key';result[key]=val
  return result
 return json.loads(raw.decode('utf8'),object_pairs_hook=pairs)
def safe(value):
 assert isinstance(value,str) and 0<len(value)<=1024
 p=PurePosixPath(value);assert not p.is_absolute() and p.as_posix()==value
 assert '\\' not in value and ':' not in value and '\0' not in value
 for part in p.parts:
  assert part not in ('','.','..') and not part.endswith(('.', ' '))
  assert not any(c in part for c in '<>"|?*') and not any(ord(c)<32 or ord(c)==127 for c in part)
  stem=part.split('.')[0].upper();assert stem not in ('CON','PRN','AUX','NUL')
  assert not re.fullmatch(r'(?:COM|LPT)[1-9¹²³]',stem),'Windows device path'
 assert p.suffix.lower() not in ('.p12','.pfx','.jks','.keystore','.key')
 return p
def no_collisions(names):
 folded={}
 for name in names:
  safe(name);key=name.casefold();assert key not in folded,'Case-insensitive path alias';folded[key]=name
 for name in names:
  parts=PurePosixPath(name).parts
  for n in range(1,len(parts)):assert '/'.join(parts[:n]).casefold() not in folded,'File/parent-directory collision'
def read_member(z,info,write=None):
 h=hashlib.sha256();crc=0;count=0
 with z.open(info) as source:
  for chunk in iter(lambda:source.read(CHUNK),b''):
   count+=len(chunk);assert count<=MAX_FILE;h.update(chunk);crc=zlib.crc32(chunk,crc)
   if write is not None:write.write(chunk)
 assert count==info.file_size and (crc&0xffffffff)==info.CRC,'ZIP CRC/length mismatch'
 return {'bytes':count,'sha256':h.hexdigest(),'crc32':f'{crc&0xffffffff:08x}'}
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--zip',type=Path,required=True);ap.add_argument('--sha256',required=True);ap.add_argument('--bytes',type=int,required=True);ap.add_argument('--members',type=int,required=True);args=ap.parse_args()
 assert re.fullmatch('[0-9a-f]{64}',args.sha256) and 0<args.members<=MAX_MEMBERS
 archive=args.zip.resolve();assert fs(archive).is_file() and not fs(archive).is_symlink()
 assert fs(archive).stat().st_size==args.bytes and digest(archive)==args.sha256,'Owner ZIP pin mismatch'
 original_stamp=stamp(archive);start=now();audit=[];planned={};native_rows={};expected_rows={};dep_targets=[]
 with zipfile.ZipFile(fs(archive)) as z:
  infos=z.infolist();assert len(infos)==args.members and len(infos)<=MAX_MEMBERS
  no_collisions([i.filename for i in infos]);byname={i.filename:i for i in infos};assert MANIFEST in byname and RESTORER in byname
  total=0
  for info in infos:
   safe(info.filename);assert info.filename==MANIFEST or info.filename.startswith(PREFIX),'Noncanonical archive prefix'
   mode=(info.external_attr>>16)&0o170000
   assert mode in (0,stat.S_IFREG) and not info.is_dir(),'Nonregular ZIP member'
   assert not info.flag_bits&1 and info.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
   assert 0<=info.file_size<=MAX_FILE;total+=info.file_size;assert total<=MAX_TOTAL
  raw=z.read(MANIFEST);assert len(raw)<=MAX_FILE;manifest=unique_json(raw)
  assert manifest['noSigningKeyOrMasterAESKeyIncluded'] is True and manifest['secretCanaryPassed'] is True
  assert manifest['baseAPK_SHA256']==EXPECTED_BASE and set(manifest['candidateAPKs'])==set(EXPECTED_APKS)
  for key,pin in EXPECTED_APKS.items():assert manifest['candidateAPKs'][key]['sha256']==pin
  rows=manifest['members'];assert isinstance(rows,list) and len(rows)+1==len(infos)
  for row in rows:
   path=safe(row['path']).as_posix();name=PREFIX+path;assert name not in expected_rows
   assert type(row['bytes']) is int and 0<=row['bytes']<=MAX_FILE and re.fullmatch('[0-9a-f]{64}',row['sha256'])
   expected_rows[name]=row
  assert set(byname)==set(expected_rows)|{MANIFEST},'ZIP/manifest member set mismatch'
  # Every member SHA/CRC is checked before any directory/extraction writes.
  for info in infos:
   observed=read_member(z,info)
   if info.filename!=MANIFEST:assert observed['bytes']==expected_rows[info.filename]['bytes'] and observed['sha256']==expected_rows[info.filename]['sha256']
   audit.append({'path':info.filename,**observed})
  assert expected_rows[RESTORER]['sha256']==PINNED_RESTORER,'Archived executable helper was not the reviewed helper'
  dep_name=PREFIX+'recovery-dependencies/manifest.json';deps=unique_json(z.read(dep_name));assert isinstance(deps['files'],list) and len(deps['files'])==266
  def add_plan(target,source,sha,count):
   target=safe(target).as_posix();assert source in expected_rows
   assert expected_rows[source]['sha256']==sha and expected_rows[source]['bytes']==count
   value={'sha256':sha,'bytes':count,'archiveSource':source}
   if target in planned:assert planned[target]['sha256']==sha and planned[target]['bytes']==count,'Conflicting target'
   else:planned[target]=value
  for name,row in expected_rows.items():add_plan(name,name,row['sha256'],row['bytes'])
  for row in deps['files']:
   target=safe(row.get('originWorkspacePath',row['workspacePath'])).as_posix();assert target.startswith('work/')
   source=PREFIX+safe(row['bundledPath']).as_posix();add_plan(target,source,row['sha256'],row['bytes']);dep_targets.append(target)
  assert len(set(dep_targets))==266
  required_name=PREFIX+'recovery-dependencies/required-stage-files.json';required_raw=z.read(required_name);required=unique_json(required_raw)
  assert required['fileCount']==len(required['files'])==147
  required_targets=set()
  for row in required['files']:
   target=safe(row['path']).as_posix();assert target.startswith(PREFIX)and target in planned and target not in required_targets
   assert planned[target]['sha256']==row['sha256']and planned[target]['bytes']==row['bytes'];required_targets.add(target)
  assert sum(row['bytes']for row in required['files'])==required['totalBytes']
  no_collisions(list(planned));assert len(planned)<=4352
  planned_bytes=sum(v['bytes'] for v in planned.values());assert planned_bytes<=MAX_TOTAL
  native_name=PREFIX+'build/scene-build-report.json';native_raw=z.read(native_name);assert hashlib.sha256(native_raw).hexdigest()==PINNED_NATIVE_REPORT
  native=unique_json(native_raw);assert len(native['sourceSHA256'])==56
  for path,pin in native['sourceSHA256'].items():
   target=PREFIX+safe(path).as_posix();assert target in planned and planned[target]['sha256']==pin;native_rows[target]=pin
  assert set(native_rows).issubset(required_targets)
  new_disk_bound=total+planned_bytes+32*1024**2;assert new_disk_bound<=MAX_NEW_DISK,'Bounded restore would exceed300MiB new files/metadata reserve'
  private=(Path.home()/'.codex/private/russia-rp-unified/engine-perf-20261209').resolve();assert fs(private).is_dir()
  assert shutil.disk_usage(private).free>=new_disk_bound+128*1024**2,'Insufficient independent disk reserve'
  token=uuid.uuid4().hex;proof_root=private/('restore-proof-'+token);assert proof_root.resolve().is_relative_to(private) and not fs(proof_root).exists()
  fs(proof_root).mkdir();extracted=proof_root/'extracted';restored=proof_root/'restored-workspace';assert not fs(extracted).exists() and not fs(restored).exists();fs(extracted).mkdir()
  ownership={'schema':'rrp-private-source-restore-ownership-v1','createdUTC':now(),'token':token,'proofRoot':str(proof_root),'extracted':str(extracted),'restored':str(restored),'archiveSHA256':args.sha256,'ownerValidatorSHA256':digest(Path(__file__)),'existingFilesOverwritten':0,'filesDeleted':0}
  fs(proof_root/'ownership.json').write_text(json.dumps(ownership,indent=2)+'\n','utf8')
  audit_by_name={a['path']:a for a in audit}
  for info in infos:
   target=extracted/Path(*safe(info.filename).parts);assert target.resolve().is_relative_to(extracted.resolve()) and not fs(target).exists()
   fs(target.parent).mkdir(parents=True,exist_ok=True);assert target.parent.resolve().is_relative_to(extracted.resolve())
   with fs(target).open('xb') as f:actual=read_member(z,info,f)
   assert actual=={k:audit_by_name[info.filename][k] for k in ('bytes','sha256','crc32')}
 assert stamp(archive)==original_stamp,'ZIP changed during independent extraction'
 helper=extracted/Path(*PurePosixPath(RESTORER).parts);assert digest(helper)==PINNED_RESTORER
 # Exactly one reviewed, isolated stdlib helper executes; no archive build entrypoints run.
 result=subprocess.run([sys.executable,'-I','-B',str(fs(helper)),'--destination',str(restored)],cwd=str(proof_root),capture_output=True,timeout=120,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 assert len(result.stdout)<=65536 and len(result.stderr)<=65536
 fs(proof_root/'restorer.stdout.txt').write_bytes(result.stdout);fs(proof_root/'restorer.stderr.txt').write_bytes(result.stderr)
 assert result.returncode==0,('Pinned restorer failed',result.returncode,result.stderr[-2048:].decode('utf8','replace'))
 child=unique_json(result.stdout);assert child['files']==len(planned) and child['bytes']==planned_bytes and child['existingFilesOverwritten']==child['filesDeleted']==0
 assert Path(child['destination']).resolve()==restored.resolve()
 actual_files=set();native_verified=0
 for parent,dirs,names in os.walk(fs(restored)):
  parent=Path(parent)
  for directory in dirs:assert not(parent/directory).is_symlink()
  for name in names:
   target=parent/name;assert not target.is_symlink();relative=target.relative_to(fs(restored)).as_posix();actual_files.add(relative)
 assert actual_files==set(planned),'Actual restored file set differs from planned file set'
 verified=[]
 for path,value in sorted(planned.items()):
  file=restored/Path(*PurePosixPath(path).parts);assert fs(file).stat().st_size==value['bytes'] and digest(file)==value['sha256'],('Restored content mismatch',path)
  verified.append({'path':path,'bytes':value['bytes'],'sha256':value['sha256']})
  if path in native_rows:assert digest(file)==native_rows[path];native_verified+=1
 assert native_verified==56 and digest(archive)==args.sha256 and stamp(archive)==original_stamp
 detailed={'schema':'rrp-private-full-candidate-restore-proof-v1','status':'passed','startedUTC':start,'completedUTC':now(),'archive':bind(archive),'archiveMembers':len(audit),'archiveUncompressedBytes':total,'manifestSHA256':hashlib.sha256(raw).hexdigest(),'allMembersSHA256AndCRCVerifiedBeforeExtraction':True,'allMembersReverifiedWhileExtracting':True,'memberAudit':audit,'restorer':{'archivedHelperSHA256':PINNED_RESTORER,'returnCode':0,'result':child},'plannedRestoreTargets':len(planned),'restoredBytes':planned_bytes,'dependencyRows':266,'uniqueDependencyTargets':len(set(dep_targets)),'requiredStageFilesVerified':len(required_targets),'requiredStageManifestSHA256':hashlib.sha256(required_raw).hexdigest(),'activeNativeInputsVerified':native_verified,'nativeBuildReportSHA256':PINNED_NATIVE_REPORT,'verifiedRestoredFiles':verified,'newDiskBoundIncluding32MiBOverhead':new_disk_bound,'memoryBudgetMiB':512,'parentFileReadChunkBytes':CHUNK,'childMaximumPlanBytes':MAX_TOTAL,'scope':'Full actual source-copy restore only. No native build, SDK, credentials, signing, Game or network execution.','keysRead':False,'credentialsRead':False,'SDKExecuted':False,'GameExecuted':False,'nativeRebuildExecuted':False,'mainAPKsCopied':False,'oldWorkspaceModified':False,'existingFilesOverwritten':0,'filesDeleted':0,'ownerArchiveCanaryAttestationChecked':True,'AESGCMAuthenticatedByThisValidator':False,'ownership':ownership}
 private_report=proof_root/'full-restore-proof.json';fs(private_report).write_text(json.dumps(detailed,indent=2)+'\n','utf8')
 small={'schema':'rrp-full-candidate-source-restore-verification-v1','status':'passed','createdUTC':now(),'archiveSHA256':args.sha256,'archiveBytes':args.bytes,'archiveMembers':len(audit),'allMemberSHA256AndCRCVerifiedBeforeExtraction':True,'allPlannedFilesRestoredAndSHA256Verified':True,'plannedAndRestoredFiles':len(planned),'restoredBytes':planned_bytes,'dependencyRows':266,'uniqueDependencyTargets':len(set(dep_targets)),'requiredStageFilesVerified':len(required_targets),'requiredStageManifestSHA256':hashlib.sha256(required_raw).hexdigest(),'nativeInputsVerified':native_verified,'nativeBuildReportSHA256':PINNED_NATIVE_REPORT,'archivedRestorerSHA256':PINNED_RESTORER,'privateProofDirectoryName':proof_root.name,'privateDetailedProofSHA256':digest(private_report),'privateDetailedProofBytes':fs(private_report).stat().st_size,'sourceBinding':{Path(__file__).resolve().relative_to(W).as_posix():digest(Path(__file__))},'postArchiveSupplementalReceipt':True,'canonicalReleaseSealsChanged':False,'existingFilesOverwritten':0,'filesDeleted':0,'keysRead':False,'credentialsRead':False,'SDKExecuted':False,'nativeRebuildExecuted':False,'GameExecuted':False,'mainAPKsCopied':False,'limits':['Owner ZIP SHA256 pin is independently verified. AES-GCM authentication/decryption and secret-canary generation remain root-owned; no keys or credentials are opened here.','Only the reviewed archived restore_workspace.py executes in isolated Python; copied source/build/Game files are never executed.','Full archive and dependency copy/56native-source hashes are verified; no SDK installation, native rebuild, APK creation/installation, Game frame or runtime readiness is claimed.','The full private proof and restored tree stay outside the source stage. This small report is a post-archive supplement, avoiding a source-archive self-cycle.']}
 target=OUT/('full-candidate-restore-'+token+'.json');assert not target.exists();target.write_text(json.dumps(small,indent=2)+'\n','utf8');print(json.dumps({'report':bind(target),'privateProofDirectory':str(proof_root),'restoredFiles':len(planned),'nativeInputs':native_verified,'restoredBytes':planned_bytes}),flush=True)
if __name__=='__main__':main()
