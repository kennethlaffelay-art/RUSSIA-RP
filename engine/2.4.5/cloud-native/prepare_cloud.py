"""Prepare only245 cloud-host reproduction sources; no Git/download/build/run."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json
OUT=Path(__file__).resolve().parent;G=OUT.parent;W=G.parents[1];OLD=W/'work/engine-graphics-20261209/cloud-native'
PARENT_RUNNER='4dd17a1dbe2a31620758b8a5dd0dfb74b79df2b2861613fbeb86dd130ad71940'
PARENT_WORKFLOW='212a9ea52c314ef3b2c268ba7e313ac8f1d8b6bc1860cd359e1f0cf90dd39421'
REPORT='1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479'
def sha(b):return hashlib.sha256(b).hexdigest()
def one(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def save(p,b):
 if p.exists():assert p.read_bytes()==b,'Never overwrite changed helper'
 else:p.write_bytes(b)
def main():
 parent_runner=(OLD/'verify_native_windows.py').read_bytes();parent_workflow=(OLD/'verify-native-windows-244.yml').read_bytes();assert sha(parent_runner)==PARENT_RUNNER and sha(parent_workflow)==PARENT_WORKFLOW
 native=G/'build/scene-build-report.json';assert sha(native.read_bytes())==REPORT;report=json.loads(native.read_bytes());assert len(report['sourceSHA256'])==56
 for name,pin in report['sourceSHA256'].items():assert sha((G/name).read_bytes())==pin
 s=parent_runner.decode().replace('\r\n','\n').replace('2.4.4','2.4.5').replace('render244','render245').replace('rrp-native244-','rrp-native245-').replace('CROSS_HOST_244','CROSS_HOST_245').replace('local244 artifact','local245 artifact')
 s=one(s,"REPORT_SHA='314740203267724b963c6175b49b685d4fed4a2ca1e7e2cc4311389f50d3a217'","REPORT_SHA='"+REPORT+"'")
 for old,new in [('986844','990012'),('1341840','1345344'),('1270680','1274520'),('57e9fd504f76504b48ca7a645ecd82d77ce067f30672006e56f030a7733e49dc','7e3016705fe554a872091efb4af135a71a49ec0b8f771853aec0640e0b283c4a'),('753fc211162f711586b3438045c45cc7d04f2fcbb2fc8cc2828546f016d21f64','9e0d510aef2e723eb7822deb1f9a761334742211b7aae737a1c0f38e876418d8'),('65f2622f395a8431ff016d3752b11bc0f863f7d35cba3ec61add9a19a53a98be','ca313a1bf921edbc80bfbf0dec58154baa55170d2670e99b6fe4633f08ffa994')]:s=one(s,old,new)
 compile(s,'verify_native_windows.py','exec');runner=OUT/'verify_native_windows.py';save(runner,s.encode());runner_sha=sha(runner.read_bytes())
 t=parent_workflow.decode().replace('\r\n','\n').replace('2.4.4','2.4.5').replace('244','245').replace('codex/engine-graphics-20261209','codex/engine-perf-20261209')
 t=one(t,'engine/2.4.5/cloud-native/**','engine/2.4.5/cloud-native/verify_native_windows.py');t=one(t,PARENT_RUNNER,runner_sha)
 workflow=OUT/'verify-native-windows-245.yml';save(workflow,t.encode())
 # Compare compile root order against the current production builder AST.
 actual=ast.parse((G/'build_scene.py').read_text());main=next(n for n in actual.body if isinstance(n,ast.FunctionDef)and n.name=='main');comprehension=next(n.value for n in main.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='files'for v in n.targets));files=list(ast.literal_eval(comprehension.generators[0].iter))
 addition=next(n for n in main.body if isinstance(n,ast.AugAssign)and isinstance(n.target,ast.Name)and n.target.id=='files')
 files += [ast.literal_eval(n.right)for n in addition.value.elts]
 parsed=ast.parse(s);cloudfiles=ast.literal_eval(next(n.value for n in parsed.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='FILES'for v in n.targets)));assert files==list(cloudfiles)and len(files)==18
 expected=ast.literal_eval(next(n.value for n in parsed.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='EXPECTED'for v in n.targets)))
 for abi,(_,machine,count,pin)in expected.items():
  a=report['artifacts'][abi];assert (machine,count,pin)==(a['elfMachine'],a['bytes'],a['sha256']);assert sha((G/a['file']).read_bytes())==pin
 assert 'PENDING'not in s and s.count('engine/2.4.5/')==2 and 'rrp-native245-'in s and 'allSourcePinsVerifiedBeforeCompile=True'in s and 'allSourcePinsUnchangedAfterCompile'in s
 assert 'paths: [.github/workflows/verify-native-windows-245.yml, engine/2.4.5/cloud-native/verify_native_windows.py]'in t
 assert 'persist-credentials: false'in t and 'contents: read'in t and 'history/**'not in t and 'cloud-native/**'not in t and runner_sha in t
 receipt={'schema':'rrp245-cloud-native-helper-preparation','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'prepared_frozen_not_triggered','sourceCommit':None,'parentRunnerSHA256':PARENT_RUNNER,'parentWorkflowSHA256':PARENT_WORKFLOW,'runner':{'path':runner.relative_to(W).as_posix(),'bytes':runner.stat().st_size,'sha256':runner_sha},'workflow':{'path':workflow.relative_to(W).as_posix(),'bytes':workflow.stat().st_size,'sha256':sha(workflow.read_bytes())},'nativeReportSHA256':REPORT,'nativeSourceInputs':56,'compileRootOrderMatchesCurrentBuilder':True,'compileRoots':files,'expectedArtifacts':expected,'sourcePrefix':'engine/2.4.5','branch':'codex/engine-perf-20261209','lineEndings':'LF','rawGitShowMaterializationRequired':True,'NDKDownloadPerformedLocally':False,'nativeBuildExecutedLocally':False,'GitChangedOrWorkflowTriggered':False,'GameFrame':False,'appInstallationVerified':False,'sourceSHA256':sha(Path(__file__).read_bytes()),'limits':['Prepared workflow, not an actual cloud result.','Same official Windows NDK archive authenticated by byte count/SHA1/project-pinnedSHA256; no SDK content or signing key is published.','Root must push exact raw helper bytes; the workflow checks their bootstrap SHA before any Python runner execution.']}
 p=OUT/'preparation-report.json';save(p,(json.dumps(receipt,indent=2)+'\n').encode());print(json.dumps({'runnerSHA256':runner_sha,'workflowSHA256':sha(workflow.read_bytes()),'reportSHA256':sha(p.read_bytes()),'nativeCompileRoots':len(files)}))
if __name__=='__main__':main()
