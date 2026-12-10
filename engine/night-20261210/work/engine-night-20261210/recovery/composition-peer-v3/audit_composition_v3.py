"""Independent read-only verification of the exact Parent246+Night3 composition.

No imported restorer/helper functions, restored payload, SDK/Game code, keys or
production APK bodies are executed/read. Existing tiny LAB fixture APK members
are hashed as ordinary authenticated data. No new source workspace is copied.
"""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import ast,difflib,hashlib,json,os,re,stat,zipfile
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1]
COMPOSE=N/'recovery/composition-restore-edf189a2.json'
MEMBERS=N/'recovery/composed-members-edf189a2.json'
SCRIPT=N/'recovery/combine_checkpoint.py'
OLD_REVIEW=W/'work/engine-skin-20261210/validation/recovery/postarchive/full-restore-review.json'
GUARD=N/'lights/translation-research/proposal-v6/android/result-f5fe3c8bafd8/canonical246-inputs-before-after.json'
PARENT_SHA='4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45'
NIGHT_SHA='3b2360a43a55da4ef907155eb44718366f98c39b713417ed5502f68ebe677007'
MEMBERS_SHA='fddbe5d568ce0475de0ab5181e2769a5112223880e11e3b8b80be6d403fb0e12'
PREFIX='work/engine-skin-20261210/'
CHANGE='work/engine-skin-20261210/export_publication_chunk.py'
OLD_CHANGE='5bd61745ca0c27dfebca0296159a688e6d81d6a156a3902aa17c967adcda357b'
NEW_CHANGE='ce209732b6ae5eae2f87bc05826364eac60fee6d22877faedc714f7c185c40fc'
MAX_FILE=16*1024**2
def sha(b):return hashlib.sha256(b).hexdigest()
def fs(p):
 t=str(p.absolute());return p if os.name!='nt'or t.startswith('\\\\?\\')else Path('\\\\?\\UNC\\'+t[2:]if t.startswith('\\\\')else'\\\\?\\'+t)
def logical(p):
 t=str(p)
 if t.startswith('\\\\?\\UNC\\'):t='\\\\'+t[8:]
 elif t.startswith('\\\\?\\'):t=t[4:]
 return Path(t)
def safe(value,work=True):
 assert isinstance(value,str)and 0<len(value)<=1024
 p=PurePosixPath(value);assert not p.is_absolute()and p.as_posix()==value and not any(x in value for x in('\\',':','\0'))
 assert all(x not in('','.','..')for x in p.parts)
 if work:assert p.parts[0]=='work'
 assert not any(x.lower()in('.codex','private','.ssh','.aws','.git')for x in p.parts)
 assert p.suffix.lower()not in('.key','.jks','.keystore','.p12','.pfx')and p.name.casefold()!='.env'
 reserved={'CON','PRN','AUX','NUL'}|{prefix+n for prefix in('COM','LPT')for n in'123456789¹²³'}
 for x in p.parts:assert not x.endswith(('.', ' '))and not any(c in x for c in '<>"|?*')and not any(ord(c)<32 for c in x)and x.split('.')[0].upper()not in reserved
 return value
def namespace(names,work=True):
 folded={}
 for n in names:
  safe(n,work);assert n.casefold()not in folded,'Duplicate/case-insensitive alias';folded[n.casefold()]=n
 for n in names:
  parts=PurePosixPath(n).parts
  for i in range(1,len(parts)):assert '/'.join(parts[:i]).casefold()not in folded,'File/parent collision'
def no_links(p,base):
 p=p.absolute();base=base.absolute();assert p.is_relative_to(base)
 for q in(p,*p.parents):
  s=fs(q).lstat();assert not stat.S_ISLNK(s.st_mode)and not(getattr(s,'st_file_attributes',0)&0x400),'Reparse/symlink rejected'
  if q==base:break
def file_hash(p,base=None):
 if base:no_links(p,base)
 q=fs(p);before=q.lstat();assert stat.S_ISREG(before.st_mode)
 h=hashlib.sha256();count=0
 with q.open('rb')as f:
  opened=os.fstat(f.fileno());assert (opened.st_dev,opened.st_ino,opened.st_size)==(before.st_dev,before.st_ino,before.st_size)
  for block in iter(lambda:f.read(1024**2),b''):count+=len(block);h.update(block)
  closed=os.fstat(f.fileno())
 after=q.lstat();identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
 assert identity(before)==identity(opened)==identity(closed)==identity(after)and count==before.st_size,'Observed source mutation'
 if base:no_links(p,base)
 return h.hexdigest(),count
def descriptor(path,digest,count):return {'path':path,'sha256':digest,'bytes':count}
def zip_inventory(path,digest,control,prefix):
 assert file_hash(path)[0]==digest
 rows={};controls={};total=0;apk_count=0;apk_bytes=0
 with zipfile.ZipFile(path)as z:
  info=z.infolist();assert len(info)<=4096;namespace([x.filename for x in info],False)
  assert sum(x.file_size for x in info)<=128*1024**2
  for item in info:
   assert not item.is_dir()and 0<=item.file_size<=MAX_FILE and stat.S_IFMT(item.external_attr>>16)in(0,stat.S_IFREG)
   h=hashlib.sha256();count=0;keep=item.filename==control or item.filename in(prefix+'recovery-dependencies/manifest.json',prefix+'recovery-dependencies/required-stage-files.json',prefix+'export_publication_chunk.py',CHANGE)
   saved=[]
   with z.open(item)as f:
    for block in iter(lambda:f.read(1024**2),b''):
     count+=len(block);h.update(block)
     if keep:saved.append(block)
   assert count==item.file_size;rows[item.filename]=descriptor(item.filename,h.hexdigest(),count);total+=count
   if keep:controls[item.filename]=b''.join(saved)
   if item.filename.lower().endswith('.apk'):apk_count+=1;apk_bytes+=count
  assert z.testzip()is None
  meta=json.loads(controls[control]);listed=meta['members'];expected={control}
  for row in listed:
   name=prefix+safe(row['path'],False);expected.add(name);got=rows[name];assert got['bytes']==row['bytes']and got['sha256']==row['sha256']
  assert len(expected)==len(listed)+1 and set(rows)==expected
 assert file_hash(path)[0]==digest
 return rows,controls,meta,{'path':str(path),'sha256':digest,'members':len(rows),'uncompressedBytes':total,'CRCPassed':True,'allMemberSHA256Verified':len(listed),'tinyLABAPKMembersHashedAsData':apk_count,'tinyLABAPKBytes':apk_bytes}
def main():
 report={'schema':'rrp-two-layer-composition-independent-peer-v3','startedUTC':datetime.now(timezone.utc).isoformat(),'status':'failed','codeExecutedFromSourcePayload':False,'restorerOrComposerImportedOrExecuted':False,'newWorkspaceCopied':False,'productionAPKBodyRead':False,'privateKeysRead':False,'SDKOrGameBanksRead':False,'ADBUsed':False,'filesOverwritten':0,'filesDeleted':0}
 try:
  expected_sources={SCRIPT:'bcd243e77f5406c8acc8c4a2b27f8d5b3a161b125d20ebedfc0d163921506cbe',W/'work/engine-skin-20261210/restore_sources.py':'1ac55b9f8ab70d3c032c14709783358e9f7d3648fb56805a68824a2bcf2a62b2',OLD_REVIEW:'1c83ccc48eb07802f919396c48f6ac768e7f9c21c80ba3460b6ec105e2795f60',GUARD:'718d5bcde1f60aaa10d8d5dde950e8da1b739a6901917aa658373555e2838ee4',MEMBERS:MEMBERS_SHA}
  for p,pin in expected_sources.items():assert file_hash(p)[0]==pin
  old_script=N/'recovery/combine_sources.py';generator=N/'recovery/prepare_composition_v2.py';derivation=N/'recovery/composition-v2-derivation.json'
  assert file_hash(old_script)[0]=='4a114235f5d728adb69dac98bb3482d7e06a2f71c562f9559fbc689f92effd93'
  tree=ast.parse(generator.read_text());mapping=[x for x in tree.body if isinstance(x,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='replacements'for t in x.targets)];assert len(mapping)==1;substitutions=ast.literal_eval(mapping[0].value);assert len(substitutions)==11
  recreated=old_script.read_text()
  for before,after in substitutions.items():assert recreated.count(before)==1;recreated=recreated.replace(before,after)
  assert recreated.encode()==SCRIPT.read_bytes();derivation_meta=json.loads(derivation.read_bytes());assert derivation_meta['replacements']==11 and derivation_meta['derivedSHA256']==file_hash(SCRIPT)[0]and derivation_meta['singleArchiveLimitsChanged']is False
  for name in('MAX_FILE=16*1024**2','MAX_TOTAL=128*1024**2','MAX_MEMBERS=4096','MAX_TARGETS=4352','MAX_DEPENDENCIES=2048'):assert name in (W/'work/engine-skin-20261210/restore_sources.py').read_text()
  expected_sources.update({old_script:file_hash(old_script)[0],generator:file_hash(generator)[0],derivation:file_hash(derivation)[0]})
  report['composerExact11SubstitutionDerivationIndependentlyRecreated']=True
  report['priorComposerAndSingleArchiveRestorerUnchanged']=True
  composition=json.loads(COMPOSE.read_bytes());member_list=json.loads(MEMBERS.read_bytes())['members'];review=json.loads(OLD_REVIEW.read_bytes())
  for name,pin in composition['sourceBinding'].items():assert file_hash(W/name)[0]==pin
  private=Path.home()/'.codex/private/russia-rp-unified/engine-night-20261210'
  parent_rows,parent_data,parent_meta,parent_info=zip_inventory(Path(review['archive']['path']),PARENT_SHA,'RECOVERY-MANIFEST.json',PREFIX)
  assert len(parent_meta['members'])==1027
  plan={n:{**row}for n,row in parent_rows.items()if n!='RECOVERY-MANIFEST.json'}
  deps=json.loads(parent_data[PREFIX+'recovery-dependencies/manifest.json'])['files']
  for row in deps:
   name=safe(row['originWorkspacePath']);source=parent_rows[PREFIX+row['bundledPath']];assert source['sha256']==row['sha256']and source['bytes']==row['bytes']and name not in plan;plan[name]=descriptor(name,row['sha256'],row['bytes'])
  assert len(plan)==3057 and sum(r['bytes']for r in plan.values())==117784242
  night_zip=private/'engine-night-checkpoint-20261210T003205Z-edf189a2.zip'
  night_rows,night_data,night_meta,night_info=zip_inventory(night_zip,NIGHT_SHA,'NIGHT-CHECKPOINT.json','')
  assert night_meta['collectorRevision']==2 and len(night_meta['members'])==2979 and night_meta['secretCanaryPassed'] and not night_meta['privateKeysIncluded']
  overlaps=[];changes=[]
  roles={r['path']:r['role']for r in night_meta['members']}
  for name,row in night_rows.items():
   if name=='NIGHT-CHECKPOINT.json':continue
   safe(name)
   if name in plan:
    overlaps.append(name)
    if plan[name]['sha256']!=row['sha256']or plan[name]['bytes']!=row['bytes']:changes.append({'path':name,'priorSHA256':plan[name]['sha256'],'nightSHA256':row['sha256'],'role':roles[name]})
   plan[name]=row
  checkpoint='work/engine-night-20261210/recovery/NIGHT-CHECKPOINT-edf189a2.json';plan[checkpoint]=descriptor(checkpoint,night_rows['NIGHT-CHECKPOINT.json']['sha256'],night_rows['NIGHT-CHECKPOINT.json']['bytes'])
  assert len(overlaps)==909 and changes==[{'path':CHANGE,'priorSHA256':OLD_CHANGE,'nightSHA256':NEW_CHANGE,'role':'late246-delta-after-published-source-archive'}]
  old=parent_data[PREFIX+'export_publication_chunk.py'].decode('utf8');new=night_data[CHANGE].decode('utf8');diff=list(difflib.unified_diff(old.splitlines(),new.splitlines(),fromfile='Parent246/extracted-helper',tofile='Night3/late246-helper',lineterm=''))
  changed_lines=[x for x in diff if x[:1]in('+','-')and not x.startswith(('+++','---'))]
  assert len(changed_lines)==4 and old.replace('reviewed245 release staging tree','reviewed246 release staging tree').replace('rrp-render245-publication-v1','rrp-render246-publication-v1')==new,'Helper delta exceeds the exact two string-only version edits'
  (R/'helper-schema-diff-v3.txt').write_text('\n'.join(diff)+'\n')
  namespace(plan);namespace([r['path']for r in member_list]);listed={r['path']:r for r in member_list};assert len(listed)==5128 and listed==plan
  assert len(plan)<=8192 and sum(r['bytes']for r in plan.values())==184483333<=256*1024**2
  destination=Path(composition['privateDestination']);assert destination.absolute().is_relative_to(private.absolute())and re.fullmatch('composed-source-proof-[0-9a-f]{32}',destination.name);no_links(destination,private)
  actual={};directories=0;stack=[destination]
  while stack:
   directory=stack.pop();no_links(directory,destination)
   with os.scandir(fs(directory))as entries:
    for item in entries:
     p=logical(Path(item.path));s=item.stat(follow_symlinks=False);assert not stat.S_ISLNK(s.st_mode)and not(getattr(s,'st_file_attributes',0)&0x400),'Unexpected reparse entry'
     if stat.S_ISDIR(s.st_mode):directories+=1;stack.append(p)
     else:
      assert stat.S_ISREG(s.st_mode);name=safe(p.relative_to(destination).as_posix());assert name in listed and name not in actual;digest,count=file_hash(p,destination);assert digest==listed[name]['sha256']and count==listed[name]['bytes'];actual[name]=descriptor(name,digest,count)
  assert actual==listed
  required=json.loads(parent_data[PREFIX+'recovery-dependencies/required-stage-files.json'])['files'];assert len(required)==874 and len(deps)==2030
  for row in required:assert actual[row['path']]['sha256']==row['sha256']and actual[row['path']]['bytes']==row['bytes']
  for row in deps:assert actual[row['originWorkspacePath']]['sha256']==row['sha256']and actual[row['originWorkspacePath']]['bytes']==row['bytes']
  canonical=json.loads(GUARD.read_bytes())['sourceBinding'];internal=[];external=[]
  for name,pin in canonical.items():
   if name.startswith('outputs/'):external.append({'path':name,'sha256':pin,'bodyRead':False})
   else:assert actual[name]['sha256']==pin;internal.append(name)
  assert len(internal)==1276 and len(external)==2 and external==[{**r,'bodyRead':False}for r in [{'path':e['path'],'sha256':e['sha256']}for e in composition['externalAPKMetadata']]]
  for p,pin in expected_sources.items():assert file_hash(p)[0]==pin
  report.update(status='passed-exact-authenticated-two-layer-composition-RO',completedUTC=datetime.now(timezone.utc).isoformat(),parentArchive=parent_info,nightArchive=night_info,composedFiles=len(actual),composedBytes=sum(r['bytes']for r in actual.values()),allCopiedFileHashesVerified=len(actual),actualDirectoriesChecked=directories,maximumTargetPathChars=max(len(str(destination/n))for n in actual),overlapPaths=909,changedOverlapPaths=changes,helperDeltaExactlyDocstringAndPublicationSchema245To246=True,helperDiffSHA256=sha((R/'helper-schema-diff-v3.txt').read_bytes()),required246RowsVerified=874,dependencyAliasesVerified=2030,canonicalWorkspacePinsVerified=1276,externalProductionAPKMetadataOnly=external,symlinkReparseEntries=0,casePathOrParentCollisions=0,observedFileReadRaces=0,privateDestination=str(destination),unchangedSingleLayerLimits={'maxBytes':128*1024**2,'maxTargets':4352,'maxMembers':4096},separateTwoLayerLimits={'maxBytes':256*1024**2,'maxTargets':8192},sourceBinding={p.relative_to(W).as_posix():file_hash(p)[0]for p in[Path(__file__),SCRIPT,COMPOSE,MEMBERS,OLD_REVIEW,GUARD,old_script,generator,derivation,W/'work/engine-skin-20261210/restore_sources.py']},scope='Only the exact Parent2464364+Night3checkpoint3b23/edf189a2 snapshot pair. Work created after its00:32UTC capture is not implied to be included.',limits=['All existing member bytes, including tiny LAB APKs/ELFs, were hashed as data; no payload/helper/native/SDK/Game code was imported or executed, and no new workspace was copied.','Repeated file identity/size/mtime and reparse checks observed stable reads in a trusted private namespace. This does not claim atomic protection against a hostile concurrent directory swap.','The composer permits authenticated role/prefix deltas; this independent audit additionally requires the exact sole schema-helper delta. A future source layer requires new pins/review.'])
 except BaseException as e:report['error']=repr(e);raise
 finally:
  out=R/'peer-review.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(out.read_bytes()),'status':report['status'],'files':report.get('composedFiles'),'bytes':report.get('composedBytes'),'error':report.get('error')}))
if __name__=='__main__':main()
