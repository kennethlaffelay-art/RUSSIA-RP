"""Independent RAM-only authenticated archive/Git/native source closure243."""
from pathlib import Path,PurePosixPath
import base64,hashlib,io,json,re,struct,zipfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
PREFIX='work/engine-late-20261208/'
PIN='fe1bcc8924612b2c93df8853971ea7bfd5df4f3e2c4baeccdf7bac41a0e537f2'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def file_sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 checks=0;witness=json.loads((OUT/'github-tree-witness.json').read_text('utf8'))
 assert witness['sourceCommit']['sha']=='654344297b6043e3a0b6b9183d4bc09622f7df18'
 assert witness['sourceCommit']['tree']['sha']==witness['sourceRootTree']=='2d642e7880b6d5ae0226c55c2d57327ff253cb94'
 assert witness['releaseCommit']['sha']=='d73d1b6aefaf4915b57a44a4cf60c1f8aa48cf22'
 assert witness['releaseCommit']['parents'][0]['sha']==witness['sourceCommit']['sha']
 assert witness['releaseCommit']['tree']['sha']==witness['releaseRootTree']
 assert witness['releaseEngine']['sha']==witness['engineTree']=='ca5bbbf182099baaddf4d0a57bb4cec352873d91'
 assert witness['subtreeSHA']=='898e4f83223f790150efd7b00dbf26323f163501'and witness['truncated']is False
 tree={x['path']:x for x in witness['files']};assert len(tree)==219;checks+=8
 public=json.loads((R/'source-checkpoint-public.json').read_text('utf8'));export={x['path']:x for x in public['files']};assert set(export)==set(tree);followups=[]
 for name,row in export.items():
  if'content'in row:b=row['content'].encode('utf8')if row['encoding']=='utf-8'else base64.b64decode(row['content'],validate=True)
  else:b=(R/name).read_bytes()
  if(R/name).is_file()and(R/name).read_bytes()!=b:followups.append(name)
  assert len(b)==row['bytes']==tree[name]['size']and blob(b)==row['gitBlobSHA1']==tree[name]['sha'],name;checks+=2
  if 'content'in row:
   body=row['content'].encode('utf8')if row['encoding']=='utf-8'else base64.b64decode(row['content'],validate=True)
   assert body==b;checks+=1
 cipher=R/'backup/engine-243-candidate-20261208T175112Z.zip.enc';c=cipher.read_bytes();receipt=json.loads(Path(str(cipher)+'.json').read_text('utf8'))
 assert len(c)==3912739==receipt['bytes']and sha(c)==PIN==receipt['sha256']and c[:8]==b'RRPBK01\0';checks+=3
 key=(Path.home()/'.codex/private/russia-rp-unified/renderer-source-aes256.key').read_bytes();assert len(key)==32
 plain=AESGCM(key).decrypt(c[8:20],c[60:],c[:60]);assert len(plain)==struct.unpack_from('<Q',c,20)[0]==receipt['plaintextBytes']and sha(plain)==c[28:60].hex()==receipt['plaintextSHA256'];checks+=3
 with zipfile.ZipFile(io.BytesIO(plain))as z:
  assert z.testzip()is None and len(z.namelist())==len(set(z.namelist()))==222
  manifest=json.loads(z.read('RECOVERY-MANIFEST.json'));assert manifest['noSigningKeyOrMasterAESKeyIncluded']is True and manifest['secretCanaryPassed']is True and manifest['gameBridgeInstalled']is False
  rows={x['path']:x for x in manifest['members']};assert len(rows)+1==222
  for name,row in rows.items():
   path=PurePosixPath(name);assert not path.is_absolute()and path.as_posix()==name and not any(x in('','.','..')for x in path.parts)and '\\'not in name and ':'not in name
   assert path.suffix.lower()not in('.p12','.pfx','.jks','.keystore','.key')
   b=z.read(PREFIX+name);assert len(b)==row['bytes']and sha(b)==row['sha256']
   assert not any(token in b for token in(key,key.hex().encode(),base64.b64encode(key)));checks+=4
  assert set(z.namelist())=={PREFIX+n for n in rows}|{'RECOVERY-MANIFEST.json'};checks+=5
  build=json.loads(z.read(PREFIX+'build/scene-build-report.json'));live=json.loads((R/'build/scene-build-report.json').read_text('utf8'));assert build==live and len(build['sourceSHA256'])==43
  active=[]
  for name,pin in build['sourceSHA256'].items():
   a=z.read(PREFIX+name);b=(R/name).read_bytes();assert a==b and sha(a)==pin and blob(a)==tree[name]['sha']
   active.append({'path':name,'sha256':pin,'gitPath':'engine/2.4.3/'+name,'gitBlobSHA1':tree[name]['sha'],'archiveMember':PREFIX+name,'localBuildArchiveGitMatch':True});checks+=4
  assert any(x['path']=='integration/legacy/sha256.h'for x in active)
  natives={}
  with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
   for abi in('armeabi-v7a','arm64-v8a'):
    row=build['artifacts'][abi];body=z.read(PREFIX+row['file']);entry='lib/'+abi+'/librrpshadows.so';assert body==apk.read(entry)==(R/row['file']).read_bytes()and len(body)==row['bytes']and sha(body)==row['sha256']
    report=json.loads(z.read(PREFIX+'build/game/243-full-build-report.json'));assert report['modifiedEntries'][entry]=={'bytes':len(body),'sha256':sha(body)}
    natives[entry]={'sha256':sha(body),'bytes':len(body),'archiveMember':PREFIX+row['file'],'archiveBuildAPKMatch':True};checks+=5
  deps=json.loads(z.read(PREFIX+'recovery-dependencies/manifest.json'));bundled=[]
  for row in deps['files']:
   b=z.read(PREFIX+row['bundledPath']);assert len(b)==row['bytes']and sha(b)==row['sha256']==file_sha(W/row['workspacePath'])
   bundled.append(row);checks+=3
  external=[
   'work/engine-upgrade-20261208/world/capture_immediate_queue.py',
   'work/engine-upgrade-20261208/assets/capture_native_mips.py',
   'work/engine-upgrade-20261208/assets/texture_mips.py',
   'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py',
   'work/scene-upgrade-20261206/native-research/audit_shadows.py',
   'work/render-upgrade-20261207/shadows/prove_consumer.py',
   *['work/engine-evening-20261208/'+n for n in('lighting/gradient-next/gradient_transform.cpp','lighting/gradient-next/gradient_transform.h','lighting/gradient-next/known_gradient_profile.h','materials/material_transform.h')],
  ]
  missing=[]
  for name in external:
   path=W/name;assert path.is_file();missing.append({'workspacePath':name,'bytes':path.stat().st_size,'sha256':file_sha(path),'bundledInCandidateArchive':any(x.get('workspacePath')==name for x in deps['files'])})
  dll=R/'sampler/sampler_test.dll';assert dll.is_file()
  missing.append({'workspacePath':PREFIX+'sampler/sampler_test.dll','bytes':dll.stat().st_size,'sha256':file_sha(dll),'bundledInCandidateArchive':'sampler/sampler_test.dll'in rows,'rebuildSourceIncluded':all(n in rows for n in('sampler/build_core.py','sampler/test_exports.cpp','sampler/sampler_core.cpp','sampler/sampler_core.h'))})
  overlap=[n for n in rows if n in tree]
  archive_git_mismatch=[n for n in overlap if blob(z.read(PREFIX+n))!=tree[n]['sha']]
  assert not archive_git_mismatch;checks+=len(overlap)
  result={'schema':'rrp-render243-source-archive-closure-v1','status':'passed-with-QA-replay-dependency-gaps','checks':checks,'scope':'RAM-only encrypted candidate archive integrity and exact active native source/artifact/Git closure; recovery dependency audit.','sourceCommit':witness['sourceCommit']['sha'],'releaseCommit':witness['releaseCommit']['sha'],'sourceRootTree':witness['sourceRootTree'],'engineTree':witness['engineTree'],'sourceSubtree':witness['subtreeSHA'],'GitTreeTruncated':False,'publicSourceFilesVerified':len(tree),'publicSourceActualBlobIDsChecked':True,'GitVerificationMethod':'Independently fetched exact GitHub commit/tree witnesses; locally computed canonical Git blob SHA1 of actual bytes must match each remote object ID. Individual source bodies were not downloaded again.','cipher':{'file':str(cipher.relative_to(W)).replace('\\','/'),'bytes':len(c),'sha256':PIN,'AESGCMAuthenticated':True,'plaintextSHA256':sha(plain),'archiveMembers':len(z.namelist()),'allMemberCRCsAndSHA256Verified':True,'privateKeyWrittenOrPrinted':False,'plaintextZIPWritten':False,'membersExtracted':0,'rawMasterKeyCanaryScanPassed':True},'activeInputs':active,'nativeArtifacts':natives,'archiveAndGitOverlapFiles':len(overlap),'archiveGitOverlapMismatch':archive_git_mismatch,'candidateAPKs':manifest['candidateAPKs'],'runtimeOrQAOrSealsModified':False,'actualGame':False,'appInstallationVerified':False,'essentialAPKBuildDependenciesBundled':bundled,'dependencyFinding':{'severity':'QA-replay-recovery-gap','runtimeArtifactRebuildBlockerFound':False,'standaloneQAReplayFromCandidateAlone':False,'details':'Production native sources/headers and small APK build helpers are complete. Native VM/gradient comparison scripts still require historical project helpers/sources; host QA expects a tiny sampler DLL that the archive binary allowlist excludes. These are separate from external SDK/NDK/JDK/Python/ANGLE prerequisites.','files':missing,'additionalExternalPythonPackages':['cryptography','zstandard==0.25.0','capstone','unicorn','numpy','Pillow'],'recommendedFinalSave':'Bundle the pinned historical helper/source files and tiny tested host DLL, or include a precise immutable recovery manifest/reference and explicit replay prerequisites. Keep owner signing/AES keys private.'},'limits':['No archive extraction, full APK copy/read buffer, rebuild, signing, production hook/connection, dynamic Android loading or physical phone test was performed by this verifier.','This verifies SHA-bound source/archive/binary identity, not source correctness or live Game activation.','Large Android SDK/NDK/JDK/ANGLE binaries and private signing/AES keys remain explicit external prerequisites.','Candidate archive is immutable; later follow-up audit files may exist only in the working stage/final snapshot.'],'sourceBinding':{'verifierSHA256':file_sha(Path(__file__)),'GitWitnessSHA256':file_sha(OUT/'github-tree-witness.json'),'sceneBuildReportSHA256':file_sha(R/'build/scene-build-report.json')}}
 result['publicSourceBytesScope']='Frozen source-checkpoint export bytes (or unchanged known local Git blobs), compared to the exact remote219-file tree. All43 active compiled inputs are additionally compared directly with current working bytes and archive.'
 result['currentWorkingNonRuntimeFollowups']=followups
 (OUT/'source-closure.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n','utf8')
 print(json.dumps({'status':result['status'],'checks':checks,'activeInputs':len(active),'nativeArtifacts':len(natives),'archiveMembers':len(z.namelist()),'publicSourceFiles':len(tree),'QAReplayGapFiles':len(missing),'reportSHA256':file_sha(OUT/'source-closure.json')}))
if __name__=='__main__':main()
