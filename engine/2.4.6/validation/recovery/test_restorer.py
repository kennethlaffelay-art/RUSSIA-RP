"""Pure preflight functions and two tiny copies; no CLI/payload/native execution."""
from pathlib import Path
import hashlib,importlib.util,json,uuid
R=Path(__file__).resolve().parent;ROOT=R.parents[1]
spec=importlib.util.spec_from_file_location('rrp246_copy_only_restorer',ROOT/'restore_sources.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 checks=[]
 def ok(name,value):assert value,name;checks.append(name)
 def refuses(name,fn):
  try:fn()
  except(AssertionError,ValueError,OSError,KeyError):checks.append(name);return
  raise AssertionError('Expected preflight refusal: '+name)
 required_path=ROOT/'recovery-dependencies/required-stage-files.json';dep_path=ROOT/'recovery-dependencies/manifest.json';required=json.loads(required_path.read_bytes());deps=json.loads(dep_path.read_bytes())
 members={row['path'][len(r.PREFIX):]:{'path':row['path'][len(r.PREFIX):],'bytes':row['bytes'],'sha256':row['sha256']}for row in required['files']}
 for name in('recovery-dependencies/manifest.json','recovery-dependencies/required-stage-files.json','recovery-dependencies/external-prerequisites.json','restore_sources.py'):
  raw=r.fs(ROOT/name).read_bytes();members[name]={'path':name,'bytes':len(raw),'sha256':sha(raw)}
 metadata={'noSigningKeyOrMasterAESKeyIncluded':True,'secretCanaryPassed':True,'members':list(members.values())}
 plan=r.build_plan(ROOT,metadata);ok('all authenticated required inputs and dependency aliases plan before writes',len(plan)==len(members)+len(deps['files']))
 ok('actual2030 alias inventory fits measured2048 cap',len(deps['files'])==2030 and deps['maxDependencies']==r.MAX_DEPENDENCIES==2048)
 ok('full source-only plan remains under128MiB',sum(len(b)for b in plan.values())<=r.MAX_TOTAL)
 ok('all deduplicated objects are explicitly selected required members',all(row['bundledPath']in members for row in deps['objects']))
 for value in('../a','/absolute','work/../bad','work/AUX.txt','work/bad.','work/bad ','work/a:b','work/a\\b','work/a\0b','work/a\x01b','work/private.key','work/.env','work/.codex/x','work/NUL/x','work/LPT9.log'):
  refuses('unsafe path '+repr(value),lambda value=value:r.safe(value))
 refuses('case-insensitive aliases',lambda:r.validate_targets({'work/A':b'a','work/a':b'b'}))
 refuses('file/parent collision',lambda:r.validate_targets({'work/a':b'a','work/a/b':b'b'}))
 refuses('case-insensitive parent collision',lambda:r.validate_targets({'work/A':b'a','work/a/b':b'b'}))
 refuses('more than4352 target guard',lambda:r.validate_targets({'work/'+str(i):b''for i in range(4353)}))
 payload=b'x'*r.MAX_FILE
 refuses('128MiB total pre-write guard',lambda:r.validate_targets({'work/'+str(i):payload for i in range(9)}))
 refuses('16MiB per-file pre-write guard',lambda:r.validate_targets({'work/big':payload+b'x'}));del payload
 refuses('4097 archive member bound',lambda:r.build_plan(ROOT,{**metadata,'members':[{}]*4097}))
 refuses('false authenticated-owner flags',lambda:r.build_plan(ROOT,{**metadata,'secretCanaryPassed':False}))
 bad=[dict(row)for row in metadata['members']];bad[0]['sha256']='0'*64;refuses('member checksum drift before copying',lambda:r.build_plan(ROOT,{**metadata,'members':bad}))
 missing=[row for row in metadata['members']if row['path']!=deps['objects'][0]['bundledPath']];refuses('unselected blob even if it exists on disk',lambda:r.build_plan(ROOT,{**metadata,'members':missing}))
 temp=R/('tiny-copy-'+uuid.uuid4().hex);assert temp.absolute().parent==R.absolute()and temp.is_relative_to(R);temp.mkdir(exist_ok=False)
 source=temp/'stage';(source/'recovery-dependencies').mkdir(parents=True)
 dep={'schema':'rrp-render246-deduplicated-recovery-dependencies-v1','files':[{}]*2049,'dependencyCount':2049,'maxDependencies':2048};req={'schema':'rrp-render246-required-stage-bound-files-v1','files':[],'fileCount':0}
 for name,value in(('manifest.json',dep),('required-stage-files.json',req)):(source/'recovery-dependencies'/name).write_text(json.dumps(value))
 small={'noSigningKeyOrMasterAESKeyIncluded':True,'secretCanaryPassed':True,'members':[{'path':'recovery-dependencies/'+name,'bytes':(source/'recovery-dependencies'/name).stat().st_size,'sha256':sha((source/'recovery-dependencies'/name).read_bytes())}for name in('manifest.json','required-stage-files.json')]}
 refuses('dependency2049 descriptor preflight guard',lambda:r.build_plan(source,small))
 destination=temp/'new-workspace';refuses('invalid plan leaves new destination absent',lambda:r.restore({'work/a':b'a','work/a/b':b'b'},destination));ok('destination absent after failed preflight',not destination.exists())
 long='work/engine-skin-20261210/original/'+('component-'*8)+'/'+('source-'*10)+'/fixture.txt';tiny={long:b'alpha','work/history/reference.cpp':b'reference'}
 result=r.restore(tiny,destination);ok('exact two tiny files actually copied',result['files']==2 and all(r.fs(destination/name).read_bytes()==raw for name,raw in tiny.items()));ok('actual copied target exercises Windows MAX_PATH support',len(str((destination/long).absolute()))>260)
 refuses('existing workspace refused without overwrite',lambda:r.restore(tiny,destination));ok('existing bytes retained',all(r.fs(destination/name).read_bytes()==raw for name,raw in tiny.items()))
 report={'schema':'rrp246-copy-only-restorer-tests-v1','status':'passed-preflight-and-two-tiny-file-copy','checks':checks,'checkCount':len(checks),'metadataPlanTargets':len(plan),'metadataPlanBytes':sum(len(b)for b in plan.values()),'requiredMemberCount':len(members),'dependencyAliases':len(deps['files']),'uniqueRecoveryObjects':len(deps['objects']),'fullPlanMaterialized':False,'actualTinyCopyFiles':2,'actualTinyCopyRoot':temp.relative_to(ROOT).as_posix(),'maximumTinyPathChars':len(str((destination/long).absolute())),'restorerCLIExecuted':False,'restoredPayloadExecuted':False,'nativeCodeOrSDKExecuted':False,'productionAPKRead':False,'keysRead':False,'sourceBinding':{'restorerSHA256':sha((ROOT/'restore_sources.py').read_bytes()),'testSHA256':sha(Path(__file__).read_bytes()),'dependencyManifestSHA256':sha(dep_path.read_bytes()),'requiredStageManifestSHA256':sha(required_path.read_bytes())},'limits':['The metadata-only full plan uses synthetic authentication intent flags solely to test preflight over current pinned small inputs; it is not final archive/AES verification.','Only two tiny files are written in a new retained owned test directory; no existing workspace is overwritten, no cleanup/delete is performed.','The trusted fresh destination namespace must not be concurrently replaced by another actor; exclusive creation and repeated path/hash checks do not claim atomic protection against hostile directory swaps.']}
 p=R/'restorer-tests.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'checks':len(checks),'targets':len(plan),'bytes':report['metadataPlanBytes'],'longPathChars':report['maximumTinyPathChars']}))
if __name__=='__main__':main()
