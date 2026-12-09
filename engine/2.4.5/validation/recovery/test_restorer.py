"""Bounded restoration preflight tests; no archive/key/APK opened or extracted."""
from pathlib import Path
import hashlib,importlib.util,json,tempfile
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
s=importlib.util.spec_from_file_location('restore245',ROOT/'recovery-dependencies/restore_workspace.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 checks=[]
 def ok(n,value):assert value,n;checks.append(n)
 def refuses(n,fn):
  try:fn()
  except(AssertionError,ValueError,OSError):checks.append(n);return
  raise AssertionError('Expected preflight refusal: '+n)
 required=json.loads((ROOT/'recovery-dependencies/required-stage-files.json').read_text('utf8'));prefix=ROOT.relative_to(ROOT.parents[1]).as_posix()+'/'
 manifest={'noSigningKeyOrMasterAESKeyIncluded':True,'secretCanaryPassed':True,'members':[{'path':row['path'][len(prefix):],'bytes':row['bytes'],'sha256':row['sha256']}for row in required['files']]}
 assert all(row['path'].startswith(prefix)for row in required['files'])
 plan=r.build_plan(ROOT,manifest);deps=json.loads((ROOT/'recovery-dependencies/manifest.json').read_text('utf8'))
 ok('all required-stage and266 dependency targets validated before write',len(plan)==len(required['files'])+len(deps['files']))
 ok('total planned bytes stay under128MiB',sum(len(b)for b in plan.values())<=r.MAX_TOTAL)
 ok('current256 overflow is handled by bounded512 guard',len(deps['files'])>256 and len(deps['files'])<=512)
 for value in('work/a\0b.py','work/a\x01b.py','../a','/absolute','work/../bad','work/AUX.txt','work/bad.','work/bad ','work/a:b','work/a\\b','work/private.key'):
  refuses('unsafe path '+repr(value),lambda value=value:r.safe(value))
 refuses('case alias',lambda:r.validate_targets({'work/A':b'a','work/a':b'b'}))
 refuses('file-parent collision',lambda:r.validate_targets({'work/a':b'a','work/a/b':b'b'}))
 too_many={**manifest,'members':[{}]*4097};refuses('archive4097-member refusal',lambda:r.build_plan(ROOT,too_many))
 bad={**manifest,'members':[dict(manifest['members'][0],sha256='0'*64)]};refuses('member checksum drift',lambda:r.build_plan(ROOT,bad))
 with tempfile.TemporaryDirectory(prefix='restore-test-',dir=OUT)as temp:
  folder=Path(temp).resolve();assert folder.is_relative_to(OUT.resolve())and folder.parent==OUT.resolve()
  stage=folder/'stage';(stage/'recovery-dependencies').mkdir(parents=True);(stage/'recovery-dependencies/manifest.json').write_text(json.dumps({'files':[{}]*513}),'utf8')
  empty={'noSigningKeyOrMasterAESKeyIncluded':True,'secretCanaryPassed':True,'members':[]};refuses('dependency513 refusal',lambda:r.build_plan(stage,empty))
  (stage/'a.txt').write_bytes(b'a');over={**empty,'members':[{'path':'a.txt','bytes':r.MAX_FILE+1,'sha256':sha(b'a')}]};refuses('oversized descriptor pre-read refusal',lambda:r.build_plan(stage,over))
  dest=folder/'new-workspace';refuses('invalid-plan before destination creation',lambda:r.restore({'work/a':b'a','work/a/b':b'b'},dest));ok('invalid plan leaves destination absent',not dest.exists())
  tiny={'work/engine-perf-20261209/a.txt':b'alpha','work/history/ref.cpp':b'reference'};done=r.restore(tiny,dest);ok('two tiny actual files restored exactly',done['files']==2 and all((dest/k).read_bytes()==v for k,v in tiny.items()));refuses('existing workspace refused',lambda:r.restore(tiny,dest));ok('existing bytes preserved',all((dest/k).read_bytes()==v for k,v in tiny.items()))
 report={'schema':'rrp245-restorer-preflight-tests-v1','status':'passed-bounded-plan-and-tiny-copy-tests','checkCount':len(checks),'checks':checks,'requiredStageFiles':len(required['files']),'dependencyFiles':len(deps['files']),'validatedPlanTargets':len(plan),'validatedPlanBytes':sum(len(b)for b in plan.values()),'fullPlanMaterialized':False,'actualTinyCopyFiles':2,'productionAPKRead':False,'keysRead':False,'archiveAuthenticationPerformed':False,'sourceBinding':{'restorerSHA256':sha((ROOT/'recovery-dependencies/restore_workspace.py').read_bytes()),'testSHA256':sha(Path(__file__).read_bytes()),'dependencyManifestSHA256':sha((ROOT/'recovery-dependencies/manifest.json').read_bytes()),'requiredStageManifestSHA256':sha((ROOT/'recovery-dependencies/required-stage-files.json').read_bytes())},'limits':['The metadata-only full plan uses synthetic authentication flags solely to exercise guarded planning on current pinned stage/bundle inputs; it is not a decrypted/final authenticated archive claim.','Actual writes are only two tiny files under a new owned test directory. Final archive selection/AES/member hashes are a separate parent-owned step.','4352 combined targets,4096 archive members,512 dependencies,16MiB file and128MiB total bounds remain enforced.']}
 p=OUT/'restorer-tests.json';p.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':report['status'],'checks':len(checks),'targets':len(plan),'sha256':sha(p.read_bytes())}))
if __name__=='__main__':main()
