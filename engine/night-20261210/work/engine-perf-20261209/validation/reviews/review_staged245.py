"""Read-only staged bindings and recovery-helper safety delta; no APK restore."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,struct
OUT=Path(__file__).resolve().parent;G=OUT.parents[1];W=G.parents[1];R=G/'release-tools';S=R/'publication/release/2.4.5'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 mf=R/'publication-manifest.json';manifest=json.loads(mf.read_bytes());assert len(manifest['files'])==39;seen=set()
 for row in manifest['files']:
  p=Path(row['localFile']);assert p.resolve().is_relative_to((R/'publication').resolve())and not p.is_symlink()and row['path']not in seen;seen.add(row['path']);raw=p.read_bytes();assert len(raw)==row['bytes']and sha(raw)==row['sha256'];assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['gitBlobSHA1']
 m=json.loads((S/'metadata.json').read_bytes());qbytes=(S/'qa.json').read_bytes();q=json.loads(qbytes);backup=json.loads((S/'source-backup.json').read_bytes());assert qbytes==(G/'qa.json').read_bytes()
 assert m['schema']=='rrp-render245-release-v1'and m['versionCode']==99 and q['schema']=='rrp-render245-qa-v1'and q['status']=='passed'and q['appInstallationVerified']is False
 assert m['base']=={'name':'RUSSIA-RP-2.4.4.apk','sha256':'3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d','bytes':375250325}
 required={'apk245-static-independent-qualification.json','graphics245-integration-independent-qualification.json','scene245-abi-independent-qualification.json','selector-optimization-independent-qualification.json','shader-byte-equivalence-independent-qualification.json'};assert len(q['validations'])==5 and{r['name']for r in q['validations']}==required
 evidence={}
 for row in q['validations']:
  name=row['name'];raw=(S/name).read_bytes();assert raw==(G/'validation/qualification'/name).read_bytes()and sha(raw)==row['reportSHA256']and row['passed']is True;evidence[name]=sha(raw)
 assert {k:m['profiles'][k]['sha256']for k in('full','compat')}==q['profileAPKSHA256']==backup['profileAPKSHA256']
 full=m['profiles']['full'];compat=m['profiles']['compat'];assert set(full['modifiedEntries'])=={'AndroidManifest.xml','lib/arm64-v8a/librrpshadows.so','lib/armeabi-v7a/librrpshadows.so'}and set(compat['modifiedEntries'])=={'AndroidManifest.xml'}
 assert {n:r['sha256']for n,r in full['modifiedEntries'].items()if n.endswith('.so')}==q['nativeLibrarySHA256']
 for profile in('full','compat'):
  row=m['profiles'][profile]['compressed'];h=hashlib.sha256();total=0
  for i,part in enumerate(row['parts']):
   assert part['name']==profile+f'.part-{i:03d}';b=(S/part['name']).read_bytes();assert 0<len(b)<=384000 and len(b)==part['bytes']and sha(b)==part['sha256'];h.update(b);total+=len(b)
  assert total==row['bytes']and h.hexdigest()==row['sha256']
 source=m['sourceBackup'];h=hashlib.sha256();total=0;header=None
 for i,part in enumerate(source['parts']):
  assert part['name']==f'source.part-{i:03d}';b=(S/part['name']).read_bytes();assert 0<len(b)<=384000 and len(b)==part['bytes']and sha(b)==part['sha256'];h.update(b);total+=len(b)
  if header is None:header=b[:60]
 assert total==source['bytes']==backup['bytes']and h.hexdigest()==source['sha256']==backup['sha256'];assert header[:8]==b'RRPBK01\0'and struct.unpack_from('<Q',header,20)[0]==backup['plaintextBytes']and header[28:60].hex()==backup['plaintextSHA256']and total==backup['plaintextBytes']+76
 assert backup['privateKeyIncluded']is False and backup['keyUploaded']is False and backup['roundTripVerified']is True and backup['independentDecryptionVerified']is True and backup['allMemberHashesVerified']is True
 template=(R/'reconstruct_release.py').read_text();frozen=template
 changes=[("EXPECTED_FULL_SHA256='PENDING_FROZEN_FULL_APK'","EXPECTED_FULL_SHA256="+repr(full['sha256'])),('EXPECTED_FULL_BYTES=0','EXPECTED_FULL_BYTES='+str(full['bytes'])),("EXPECTED_COMPAT_SHA256='PENDING_FROZEN_COMPAT_APK'","EXPECTED_COMPAT_SHA256="+repr(compat['sha256'])),('EXPECTED_COMPAT_BYTES=0','EXPECTED_COMPAT_BYTES='+str(compat['bytes'])),("EXPECTED_SOURCE_SHA256='PENDING_FROZEN_ENCRYPTED_SOURCE'","EXPECTED_SOURCE_SHA256="+repr(source['sha256'])),('EXPECTED_SOURCE_BYTES=0','EXPECTED_SOURCE_BYTES='+str(source['bytes'])),("EXPECTED_QA_SHA256='PENDING_FROZEN_QA'","EXPECTED_QA_SHA256="+repr(sha(qbytes))),('EXPECTED_EVIDENCE={}','EXPECTED_EVIDENCE='+repr(dict(sorted(evidence.items()))))]
 for old,new in changes:assert frozen.count(old)==1;frozen=frozen.replace(old,new)
 assert 'PENDING_FROZEN'not in frozen and frozen==(S/'reconstruct.py').read_text()
 wf=R/'publication/.github/workflows/publish-render-245.yml';assert wf.read_bytes()==(R/'publish.template.yml').read_bytes();assert m['resourceReference']['release']=='russia-rp-v2.4.0'and m['resourceReference']['sha256']=='bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854'
 # Old scoped recovery helper remains identical except isolated prefix and cap.
 restorer=G/'recovery-dependencies/restore_workspace.py';old=W/'work/engine-graphics-20261209/recovery-dependencies/restore_workspace.py'
 expected=old.read_text().replace("PREFIX='work/engine-graphics-20261209/'","PREFIX='work/engine-perf-20261209/'").replace("len(deps['files'])<=256","len(deps['files'])<=512");assert expected==restorer.read_text()and sha(restorer.read_bytes())=='a62db8e781af2cb8c5f346543558bab13f23ce0dcad3f72e15e0ceacd1058878'
 dep=json.loads((G/'recovery-dependencies/manifest.json').read_bytes());req=json.loads((G/'recovery-dependencies/required-stage-files.json').read_bytes());assert len(dep['files'])==266 and req['fileCount']==len(req['files'])==147
 verifier=G/'validation/recovery/verify_full_candidate_restore.py';assert sha(verifier.read_bytes())=='bd1d6849660bceab0f54fadddb163cec39fd4396e4e367ee2553f938d3096f4c'
 report={'schema':'rrp245-staged-publication-and-recovery-readonly-peer','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-staged-bindings-awaiting-actual-GHA-reconstruct','manifest':bind(mf),'stagedGitFileCount':39,'intendedPublicAssetCount':17,'allFileSHA256BytesGitBlobIDsVerified':True,'exactEightFreezeSubstitutions':True,'canonicalFiveNamesAndDigestsVerified':True,'sourceCipherReassembledHashVerifiedWithoutWriting':True,'sourceCipher':{'bytes':total,'sha256':h.hexdigest(),'authenticatedHeaderMatchesReceipt':True,'keyRead':False,'plaintextDecryptedByReviewer':False},'baseAndProfileAPKsReadOrMaterialized':False,'newAPKOrNativeBuildExecuted':False,'actualReconstructionExecutedByReviewer':False,'GitHubWorkflowExecutedByReviewer':False,'appInstallationVerified':False,'physicalGameVerified':False,'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in[R/'reconstruct_release.py',R/'prepare_publication.py',R/'create_capsules.py',R/'publish.template.yml',G/'prepare_recovery_closure.py',restorer,verifier,Path(__file__)]},'recoveryReview':{'restorerExactlyPrefixAnd512CapDeltaFromReviewed244':True,'dependencyRows':266,'requiredStageRows':147,'actualRestorePerformedByReviewer':False,'scope':'Code/metadata review only. Existing owner/QA actual806file restore is separate; privateZIP/key not read here.','limits':['Canonical/relative/case alias/ancestor collisions, prestat16MiB+boundedread,128MiB/4352plan, newemptydestination, exclusive writes and Windowslongpath safeguards are retained.','Collector recursively expands only source/artifact binding namespaces; inheritedfullGPUrerun limitations and externalAPK/SDK/keys remain explicit.','No claim that authenticated sourcecipher was independently decrypted here.']},'ownerFilesModified':False}
 target=OUT/'staged245-independent-review.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':True,'stagedFiles':39,'publicAssets':17,'sourceCipherSHA256':h.hexdigest(),'reportSHA256':sha(target.read_bytes()),'actualGHReconstructStillPending':True}))
if __name__=='__main__':main()
