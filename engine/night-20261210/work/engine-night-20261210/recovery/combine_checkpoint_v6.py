"""Compose two authenticated source layers only into a NEW private workspace."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,importlib.util,json,re,uuid,zipfile
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1];SKIN=W/'work/engine-skin-20261210'
PARENT_SHA='4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45'
# The selected local checkpoint receipt is pinned in the output report.
def sha(b):return hashlib.sha256(b).hexdigest()
def sha_file(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
 return h.hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('preflight','restore'),required=True);ap.add_argument('--checkpoint-id',required=True);ap.add_argument('--parent-zip',type=Path,required=True);ap.add_argument('--parent-extracted-root',type=Path,required=True);ap.add_argument('--night-zip',type=Path,required=True);ap.add_argument('--night-extracted-root',type=Path,required=True);a=ap.parse_args();assert re.fullmatch('[0-9a-f]{8}',a.checkpoint_id)
 receipts=list((N/'snapshots').glob('*-'+a.checkpoint_id+'.json'));assert len(receipts)==1;receipt=receipts[0];checkpoint=json.loads(receipt.read_bytes());assert checkpoint['secretCanaryPassed']and not checkpoint['actualGame'];NIGHT_SHA=checkpoint['sha256']
 helper=SKIN/'restore_sources.py';assert sha_file(helper)=='1ac55b9f8ab70d3c032c14709783358e9f7d3648fb56805a68824a2bcf2a62b2'
 spec=importlib.util.spec_from_file_location('rrp_frozen_source_restorer',helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 previous=SKIN/'validation/recovery/postarchive/full-restore-review.json';assert sha_file(previous)=='1c83ccc48eb07802f919396c48f6ac768e7f9c21c80ba3460b6ec105e2795f60';review=json.loads(previous.read_bytes())
 parent_zip=a.parent_zip.resolve();assert parent_zip.is_file()and not a.parent_zip.is_symlink()and sha_file(parent_zip)==PARENT_SHA
 extracted=a.parent_extracted_root.resolve();assert extracted.is_dir();stage=extracted/'work/engine-skin-20261210'
 with zipfile.ZipFile(parent_zip)as z:manifest_bytes=z.read('RECOVERY-MANIFEST.json')
 assert (extracted/'RECOVERY-MANIFEST.json').read_bytes()==manifest_bytes
 plan=m.build_plan(stage,json.loads(manifest_bytes));assert len(plan)==3057 and sum(map(len,plan.values()))==117784242
 night_private=Path.home()/'.codex/private/russia-rp-unified/engine-night-20261210';night_zip=a.night_zip.resolve();assert night_zip.is_file()and not a.night_zip.is_symlink()and night_zip.stat().st_size==checkpoint['bytes']and sha_file(night_zip)==NIGHT_SHA
 night_root=a.night_extracted_root.resolve();assert night_root.is_dir()
 with zipfile.ZipFile(night_zip)as z:night_manifest=z.read('NIGHT-CHECKPOINT.json')
 assert (night_root/'NIGHT-CHECKPOINT.json').read_bytes()==night_manifest;meta=json.loads(night_manifest);assert len(meta['members'])+1==checkpoint['members']and meta['collectorRevision']in(2,3,4) and meta['secretCanaryPassed']and not meta['privateKeysIncluded']
 assert sum(row['bytes']for row in meta['members'])+len(night_manifest)<=128*1024**2
 overlaps=0;changes=[]
 for row in meta['members']:
  name=m.safe(row['path']).as_posix();raw=m.read_exact(night_root/name,row['bytes'],row['sha256'],night_root)
  if name in plan:
   overlaps+=1
   if plan[name]!=raw:
    role=row['role'];allowed=(role=='new-laboratory-and-night-stage'and name.startswith(('work/engine-night-20261210/','work/engine-lighting-lab-20261209/','work/engine-sky-lab-20261209/')))or(role=='late246-delta-after-published-source-archive'and name.startswith('work/engine-skin-20261210/'))or(role=='late245-delta'and name.startswith('work/engine-perf-20261209/'))
    assert allowed,('Unexpected layer conflict',name,role);changes.append({'path':name,'priorSHA256':sha(plan[name]),'nightSHA256':sha(raw),'role':role})
  plan[name]=raw
 plan['work/engine-night-20261210/recovery/NIGHT-CHECKPOINT-'+a.checkpoint_id+'.json']=night_manifest
 # Two independent <=128MiB/4096-member layers are composed. Original single-
 # archive restorer guards remain unchanged; this separate two-layer cap is256MiB.
 assert len(plan)<=8192 and sum(map(len,plan.values()))<=256*1024**2
 folded={}
 for name,raw in plan.items():
  m.safe(name);assert name.startswith('work/')and len(raw)<=16*1024**2;assert name.casefold()not in folded;folded[name.casefold()]=name
 for name in plan:
  parts=Path(name).parts
  for i in range(1,len(parts)):assert '/'.join(parts[:i]).casefold()not in folded
 guard=N/'lights/translation-research/proposal-v6/android/result-f5fe3c8bafd8/canonical246-inputs-before-after.json';assert sha_file(guard)=='718d5bcde1f60aaa10d8d5dde950e8da1b739a6901917aa658373555e2838ee4';canonical=json.loads(guard.read_bytes())['sourceBinding'];external=[];internal=0
 for name,pin in canonical.items():
  if name.startswith('outputs/'):
   external.append({'path':name,'sha256':pin,'bodyCopiedOrRead':False});continue
  assert name in plan and sha(plan[name])==pin,('Canonical246 collision',name);internal+=1
 required=json.loads(plan['work/engine-skin-20261210/recovery-dependencies/required-stage-files.json'])['files']
 for row in required:assert len(plan[row['path']])==row['bytes']and sha(plan[row['path']])==row['sha256']
 deps=json.loads(plan['work/engine-skin-20261210/recovery-dependencies/manifest.json'])['files']
 historical_aliases=[]
 for row in deps:
  name=row.get('originWorkspacePath',row['workspacePath']);current=plan[name]
  if len(current)==row['bytes']and sha(current)==row['sha256']:continue
  # Only the owned emulator's diagnostic output acquired a final shutdown tail.
  # It is neither a canonical production input nor a required native source row.
  assert name=='work/engine-night-20261210/android-lab/emulator.stdout.log'and name not in canonical
  assert row['sourceKind']=='deduplicated-blob'and row['bundledPath']=='recovery-dependencies/objects/'+row['sha256']+'.txt'
  historical='work/engine-skin-20261210/'+row['bundledPath'];assert historical in plan
  assert len(plan[historical])==row['bytes']and sha(plan[historical])==row['sha256']
  assert any(c['path']==name and c['priorSHA256']==row['sha256']and c['nightSHA256']==sha(current)and c['role']=='new-laboratory-and-night-stage'for c in changes)
  historical_aliases.append({'originalWorkspacePath':name,'historicalBundledWorkspacePath':historical,'historicalBytes':row['bytes'],'historicalSHA256':row['sha256'],'currentBytes':len(current),'currentSHA256':sha(current),'reason':'Owned QA shutdown appended diagnostic lines; both exact versions retained. Historical246 qualification replay uses its isolated base layer or this explicit historical binding.'})
 report={'schema':'rrp-two-source-layer-composition-v2','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-preflight','mode':a.mode,'explicitInputPaths':{'parentZIP':str(parent_zip),'parentExtractedRoot':str(extracted),'nightZIP':str(night_zip),'nightExtractedRoot':str(night_root)},'parent246ArchiveSHA256':PARENT_SHA,'nightArchiveSHA256':NIGHT_SHA,'parentTargets':3057,'nightMembers':checkpoint['members'],'overlappingPaths':overlaps,'changedOverlapPaths':changes,'composedFiles':len(plan),'composedBytes':sum(map(len,plan.values())),'canonicalWorkspacePinsPreserved':internal,'externalAPKMetadata':external,'required246RowsPreserved':len(required),'dependencyAliasesPreserved':len(deps)-len(historical_aliases),'historicalDependencyAliasRebindings':historical_aliases,'dependencyBodiesPreservedTotal':len(deps),'singleArchiveRestorerLimitsChanged':False,'twoLayerUpperBoundBytes':256*1024**2,'codeExecutedFromSourcePayload':False,'GameSDKOrPrivateKeysReadOrCopied':False,'existingFilesOverwritten':0,'filesDeleted':0}
 report['sourceBinding']={p.relative_to(W).as_posix():sha_file(p)for p in(Path(__file__),helper,previous,guard,receipt)}
 if a.mode=='restore':
  dest=night_private/('composed-source-proof-'+uuid.uuid4().hex);assert not dest.exists()and dest.resolve().is_relative_to(night_private.resolve());m.fs(dest).mkdir(parents=True,exist_ok=False)
  for name,raw in sorted(plan.items()):
   target=dest/name;m.no_links(target,dest);m.fs(target.parent).mkdir(parents=True,exist_ok=True);assert m.logical(m.fs(target.parent).resolve()).is_relative_to(dest.resolve())
   with m.fs(target).open('xb')as f:f.write(raw)
  for name,raw in plan.items():assert m.read_exact(dest/name,len(raw),sha(raw),dest)==raw
  members=[{'path':name,'bytes':len(raw),'sha256':sha(raw)}for name,raw in sorted(plan.items())];member_bytes=(json.dumps({'schema':'rrp-composed-source-member-list-v1','members':members},indent=2)+'\n').encode();target=R/('composed-portable-members-'+a.checkpoint_id+'.json');assert not target.exists();target.write_bytes(member_bytes)
  report.update(status='passed-actual-new-workspace-copy-and-hash',privateDestination=str(dest),allCopiedHashesVerified=len(plan),composedMemberManifestSHA256=sha(member_bytes))
 out=R/('composition-portable-'+a.mode+'-'+a.checkpoint_id+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in('changedOverlapPaths','externalAPKMetadata')},indent=2))
if __name__=='__main__':main()
