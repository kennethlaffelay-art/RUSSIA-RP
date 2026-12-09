"""Read-only bounded source/dependency selection + tiny restorer negatives.

No credentials/keys, original APKs, live DB/Game, Git or source archive writes.
Only this owned validation report and a tiny new positive test directory write.
"""
from pathlib import Path
import hashlib,importlib.util,json,uuid
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];W=ROOT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def selection():
 files={};excluded={'avd','toolchain','__pycache__','emulator-home','backup','publication','capsules','staging'}
 ext={'.py','.cpp','.h','.inc','.xml','.glsl','.vert','.frag','.java','.json','.txt','.diff','.map','.md','.toml','.log','.yml','.yaml','.cjs'}
 for p in ROOT.rglob('*'):
  rel=p.relative_to(ROOT)
  if not p.is_file()or p.is_symlink()or any(n in excluded for n in rel.parts):continue
  if 'results'in rel.parts and(p.suffix not in('.json','.txt')or p.stat().st_size>1024**2):continue
  if p.name in('source-checkpoint-public.json','SOURCE-CHECKPOINT.json'):continue
  preview=rel.parts[0]in('sampler','validation','research')
  binary=p.suffix in('.so','.dex','.class')and(rel.parts[0]in('build','validation')or preview)
  image=preview and p.suffix=='.png'
  lab=rel.parts[0]=='validation'and p.suffix=='.apk'and p.stat().st_size<=2*1024**2
  preview_input=tuple(rel.parts[:2])in(('research','car-preview'),('research','world-material-preview'))and p.suffix in('.dff','.npz','.rgba','.bin')and p.stat().st_size<=4*1024**2
  if p.suffix not in ext and not binary and not image and not lab and not preview_input:continue
  assert p.stat().st_size<=16*1024**2;files[rel.as_posix()]=p
 files['toolchain/ndk.json']=ROOT/'toolchain/ndk.json'
 deps=json.loads((ROOT/'recovery-dependencies/manifest.json').read_text('utf8'))
 for row in deps['files']:
  path=ROOT/row['bundledPath'];assert path.stat().st_size==row['bytes']and sha(path.read_bytes())==row['sha256'];files[row['bundledPath']]=path
 return files,deps
def main():
 files,deps=selection();members=[{'path':n,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}for n,p in sorted(files.items())]
 spec=importlib.util.spec_from_file_location('rrp244_recovery_restorer',ROOT/'recovery-dependencies/restore_workspace.py');restore=importlib.util.module_from_spec(spec);spec.loader.exec_module(restore)
 assert restore.PREFIX=='work/engine-graphics-20261209/'
 # These flags solely let the finite model validate names/hashes. This is not
 # a secret-canary run or an authenticated final archive.
 model={'noSigningKeyOrMasterAESKeyIncluded':True,'secretCanaryPassed':True,'members':members}
 plan=restore.build_plan(ROOT,model);assert len(members)<=4096 and len(plan)<=4352 and sum(len(b)for b in plan.values())<=128*1024**2
 checks=[{'name':'all-selected-stage-and86-dependency-preflight','passed':True,'plannedTargets':len(plan)}]
 for label,value in(('NUL','work/a\0b.py'),('control','work/a\x01b.py'),('traversal','work/../bad.py'),('absolute','/tmp/bad'),('reserved','work/NUL.txt'),('trailing-dot','work/a.')):
  try:restore.safe(value)
  except AssertionError:checks.append({'name':label,'rejected':True})
  else:raise AssertionError(label+' accepted')
 for label,bad in(('file-parent',{'work/a':b'x','work/a/b':b'y'}),('case-alias',{'work/a':b'x','work/A':b'y'})):
  try:restore.validate_targets(bad)
  except AssertionError:checks.append({'name':label,'rejected':True})
  else:raise AssertionError(label+' accepted')
 destination=OUT/('tiny-restore-'+uuid.uuid4().hex)
 tiny={'work/demo/a.py':b'# bounded recovery fixture\n','work/demo/data.txt':b'244\n'}
 result=restore.restore(tiny,destination);assert result['files']==2 and result['existingFilesOverwritten']==result['filesDeleted']==0
 try:restore.restore(tiny,destination)
 except AssertionError:checks.append({'name':'existing-destination-refused','rejected':True})
 else:raise AssertionError('Existing directory accepted')
 checks.append({'name':'new-empty-tiny-copy','passed':True,'files':2,'destination':destination.relative_to(ROOT).as_posix()})
 native_path=ROOT/'build/scene-build-report.json';native=json.loads(native_path.read_text('utf8'));mismatch=[]
 for name,pin in native['sourceSHA256'].items():
  p=ROOT/name
  if not p.is_file()or sha(p.read_bytes())!=pin:mismatch.append(name)
 mandatory=('prepare_builder.py','build_apk.py','prepare_release_tools.py','release-tools/reconstruct_release.py','release-tools/prepare_publication.py','release-tools/create_capsules.py','release-tools/publish.template.yml','RECOVERY-244.txt','recovery-dependencies/restore_workspace.py')
 assert all(n in files for n in mandatory)
 report={'schema':'rrp-render244-recovery-closure-audit-v1','status':'passed-selection-and-preflight','caseCount':len(checks),'checks':checks,'selectedMembersObserved':len(members),'selectedBytesObserved':sum(r['bytes']for r in members),'plannedRestoreTargets':len(plan),'plannedRestoreBytes':sum(len(b)for b in plan.values()),'maximumMembers':4096,'maximumRestoreBytes':128*1024**2,'dependencyCount':len(deps['files']),'dependencyBytes':sum(r['bytes']for r in deps['files']),'activeBuildReport':bind(native_path),'activeSourcePinsObserved':len(native['sourceSHA256']),'activeSourcePinMismatchesAtObservation':mismatch,'sourceBinding':{n:bind(ROOT/n)for n in mandatory},'dependencyManifest':bind(ROOT/'recovery-dependencies/manifest.json'),'externalPrerequisites':bind(ROOT/'recovery-dependencies/external-prerequisites.json'),'auditSource':bind(Path(__file__)),'actualFinalArchiveAuthenticated':False,'secretCanaryRun':False,'actualGame':False,'keysRead':False,'oldStagesModified':False,'limits':['Current source selection/preflight only; root owns final AES-GCM archive, member/hash/canary verification and publication. Current producer activity can add files or replace the build report after this observation.','Tiny positive actual restore is2files; full planned recovery is validated entirely in memory and not copied.','Historical bootstrap/isolation scripts and optional old resource comparisons are provenance, not a promise to reconstruct every previous workspace or private owner environment.','Official SDK/NDK/packages, the exact243 signed baseline and private signing/AES owner files remain external and listed separately.']}
 target=OUT/'recovery-closure-with-previews.json';target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({k:report[k]for k in('status','caseCount','selectedMembersObserved','selectedBytesObserved','plannedRestoreTargets','dependencyCount','activeSourcePinsObserved','activeSourcePinMismatchesAtObservation')}))
if __name__=='__main__':main()
