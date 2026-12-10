"""Independent RO cloud-source/log/ELF audit. No rebuild or payload execution."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json,re,struct
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];G=N/'cloud-geometry';OLD=N/'cloud-native'
COMMIT='fd4dcc7f550dc8e4723de0e93138ae1fb6c04183';HELPER='311ab85f4df45824d4b1851e922a9d3f9569e36200e04a445e660c20d30c477e';MANIFEST='e162c016628dc6b7339314867dd5e499e0daaf8693e75ef3a446dfc7896be480'
def sha(b):return hashlib.sha256(b).hexdigest()
def literal_assignment(text,name):
 rows=[x for x in ast.parse(text).body if isinstance(x,ast.Assign)and any(isinstance(t,ast.Name)and t.id==name for t in x.targets)];assert len(rows)==1;return ast.literal_eval(rows[0].value)
def elf_check(raw):
 assert raw[:6]==b'\x7fELF'+bytes([raw[4],1]);bits=raw[4];assert bits in(1,2)
 phoff=struct.unpack_from('<Q'if bits==2 else'<I',raw,32 if bits==2 else 28)[0];phsize,phcount=struct.unpack_from('<HH',raw,54 if bits==2 else 42);loads=[]
 for n in range(phcount):
  fields=struct.unpack_from('<IIQQQQQQ'if bits==2 else'<IIIIIIII',raw,phoff+n*phsize)
  if fields[0]==1:
   offset,address=(fields[2],fields[3])if bits==2 else(fields[1],fields[2]);assert fields[7]>=16384 and(address-offset)%16384==0;loads.append(fields[7])
 shoff=struct.unpack_from('<Q'if bits==2 else'<I',raw,40 if bits==2 else 32)[0];shsize,shcount=struct.unpack_from('<HH',raw,58 if bits==2 else 46);undefined=0
 for n in range(shcount):
  s=struct.unpack_from('<IIQQQQIIQQ'if bits==2 else'<IIIIIIIIII',raw,shoff+n*shsize)
  if s[1]!=11:continue
  offset,size,entry=s[4],s[5],s[9];assert entry==(24 if bits==2 else 16)and offset+size<=len(raw)and size%entry==0
  for j in range(size//entry):
   sym=struct.unpack_from('<IBBHQQ'if bits==2 else'<IIIBBH',raw,offset+j*entry);undefined+=bool(sym[0]and sym[3 if bits==2 else 5]==0)
 assert loads and undefined==0;return loads
def tree_digest(rows):
 root={}
 for path,digest in rows.items():
  parts=path.split('/');node=root
  for part in parts[:-1]:node=node.setdefault(part,{})
  assert parts[-1]not in node;node[parts[-1]]=digest
 def rec(node):
  body=bytearray()
  for name,value in sorted(node.items(),key=lambda x:(x[0]+('/'if isinstance(x[1],dict)else'')).encode()):
   mode=b'40000'if isinstance(value,dict)else b'100644';digest=rec(value)if isinstance(value,dict)else value;body.extend(mode+b' '+name.encode()+b'\0'+bytes.fromhex(digest))
  return hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest()
 return rec(root)
def main():
 paths=[G/name for name in('inputs.json','verify_components_windows.py','cloud-success-proof.json','cloud-success-log.json','cloud-success-run.json','workflow.yml','derivation.json','workflow-derivation.json','source-minimal-public.json','source-git-checkpoint.json','prepare.py','prepare_workflow.py')]+[OLD/'verify_components_windows.py',OLD/'verify-components-night-v2.yml',R/'remote-api-snapshot.json',R/'remote-trees.json',G/'source-git-checkpoint-scope.json',R/'audit_cloud.py',R/'derive_auditor_v2.py',Path(__file__)];pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in paths}
 assert sha((G/'inputs.json').read_bytes())==MANIFEST and sha((G/'verify_components_windows.py').read_bytes())==HELPER;m=json.loads((G/'inputs.json').read_bytes());proof=json.loads((G/'cloud-success-proof.json').read_bytes());log=json.loads((G/'cloud-success-log.json').read_bytes());run=json.loads((G/'cloud-success-run.json').read_bytes());remote=json.loads((R/'remote-api-snapshot.json').read_bytes());checkpoint=json.loads((G/'source-git-checkpoint.json').read_bytes())
 assert run['sourceCommit']==proof['sourceCommit']==log['sourceCommit']==checkpoint['commit']==COMMIT and run['runID']==log['runID']==48443285272 and run['jobID']==log['jobID']==148800295700 and run['conclusion']=='success'
 apiRuns=remote['runs']['value']['structuredContent']['workflow_runs'];apiJobs=remote['jobs']['value']['structuredContent']['jobs'];assert any(x['id']==run['runID']and x['status']=='completed'and x['conclusion']=='success'for x in apiRuns);job=next(x for x in apiJobs if x['id']==run['jobID']);assert job['run_id']==run['runID']and job['conclusion']=='success'and all(x['conclusion']=='success'for x in job['steps'])
 workflow=(G/'workflow.yml').read_bytes();remoteBodies=[]
 for item in remote['files']:
  assert item['status']=='fulfilled'and not item['value']['isError'];row=item['value']['structuredContent'];raw=row['content'].encode();assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['sha']and COMMIT in row['display_url'];remoteBodies.append(raw)
 assert remoteBodies==[workflow,(G/'verify_components_windows.py').read_bytes(),(G/'inputs.json').read_bytes()]
 old=(OLD/'verify_components_windows.py').read_bytes();assert sha(old)=='854e11c1ddf0fee5705f3c95b5768c1b1172c6aea3913da5be4eff21171476fb';assert old.decode().replace("len(m['projects'])==2","len(m['projects'])==3").replace('cloud-native','cloud-geometry').encode()==(G/'verify_components_windows.py').read_bytes();common=literal_assignment(old.decode(),'COMMON');assert common==literal_assignment((G/'verify_components_windows.py').read_text(),'COMMON')
 parentWorkflow=(OLD/'verify-components-night-v2.yml').read_bytes();assert sha(parentWorkflow)=='3b9e2ded6f51506dc375961d19eb9eafcb5ce98095386d955b11a1c1f500cb3b';recreated=parentWorkflow.decode();rules={'Independently rebuild renderer V7 and uniform cache on Windows':'Independently rebuild renderer geometry and conservative light culling','verify-components-night.yml':'verify-geometry-night.yml','cloud-native/':'cloud-geometry/','rrp-night-render-components':'rrp-night-render-geometry','all six native artifacts':'all nine native artifacts','854e11c1ddf0fee5705f3c95b5768c1b1172c6aea3913da5be4eff21171476fb':HELPER,'b7ceb9744ae17a85a7a05c285c26efec5524e724b7226eeb1352713e0ca31840':MANIFEST,'renderer-components-windows-':'renderer-geometry-windows-'}
 for before,after in rules.items():assert before in recreated;recreated=recreated.replace(before,after)
 assert recreated.encode()==workflow
 for needle in("persist-credentials: false","contents: read","runs-on: windows-2022","--fail --location --retry 2 --max-time 300","git','show',os.environ['GITHUB_SHA']+':'+prefix+name",HELPER,MANIFEST):assert needle in workflow.decode()
 ndk={'revision':'27.3.13750724','url':'https://dl.google.com/android/repository/android-ndk-r27d-windows.zip','bytes':781506724,'sha1':'56607cbccd3642d4a1991f6bb3114a00f884f426','sha256':'82094f53e66a76b6a9ec4fc35a5076091a92de3b91d13c5d4a7cfdb226304c59'};assert m['NDK']==proof['NDK']==ndk and proof['officialArchiveVerifiedInThisRun']and not proof['localDryRun']
 for key in('bytes','sha1','sha256'):assert str(ndk[key])in workflow.decode()
 lines=[re.sub(r'^\d{4}-\d\d-\d\dT[^Z]+Z\s?','',s)for s in log['content'].splitlines()];begin=lines.index('RRP_NIGHT_COMPONENTS_BEGIN');end=lines.index('RRP_NIGHT_COMPONENTS_END');assert begin+2==end and json.loads(lines[begin+1])==proof;assert lines.count('RRP_NIGHT_COMPONENTS_BEGIN')==lines.count('RRP_NIGHT_COMPONENTS_END')==1 and COMMIT in lines
 artifacts=[];union={}
 for project in m['projects']:
  buildRow=project['sourceBuildReport'];buildRaw=(W/buildRow['path']).read_bytes();assert sha(buildRaw)==buildRow['sha256'];pins[buildRow['path']]=buildRow['sha256'];build=json.loads(buildRaw);assert build['status']=='passed'and build['sourceBinding']==project['sourceBinding']and project['compileFlags']==common
  cloud=next(x for x in proof['projects']if x['label']==project['label']);assert cloud['sourceBuildReport']==buildRow
  for name,pin in project['sourceBinding'].items():assert sha((W/name).read_bytes())==pin;union.setdefault(name,pin);assert union[name]==pin;pins[name]=pin
  for abi,expected in project['expected'].items():
   a=build['artifacts'][abi];raw=(W/a['path']).read_bytes();assert len(raw)==a['bytes']==expected['bytes']and sha(raw)==a['sha256']==expected['sha256'];assert raw[4]==expected['elfClass']and int.from_bytes(raw[18:20],'little')==expected['machine'];loads=elf_check(raw);cloudABI=cloud['ABIs'][abi];assert cloudABI['sha256']==sha(raw)and cloudABI['bytes']==len(raw)and cloudABI['loadAlignments']==loads and cloudABI['undefinedImports']==0 and cloudABI['passed']and cloudABI['byteIdentical'];command=next(x for x in build['commands']if '--target='+expected['target']in x);assert command[2:-4]==common
   records=[json.loads(line)for line in lines if line.startswith('{"project":')];assert {'project':project['label'],'abi':abi,'sha256':sha(raw),'byteIdentical':True}in records;pins[a['path']]=a['sha256'];artifacts.append({'project':project['label'],'ABI':abi,'path':a['path'],'bytes':len(raw),'sha256':sha(raw),'undefinedSymbolsIndependentlyParsed':0,'PT_LOADAlignments':loads})
 assert len(union)==proof['sourceInputs']==22 and union==proof['sourceBinding']and len(artifacts)==9 and proof['status']=='passed'and proof['verificationSourceSHA256']==HELPER and proof['sourceManifestSHA256']==MANIFEST
 assert proof['allSourcePinsVerifiedBeforeCompile']and proof['allSourcePinsUnchangedAfterCompile']and not proof['payloadExecuted']and not proof['AndroidOrGraphicsDriverExecuted']and not proof['actualGame']and not proof['runtimeEnabled']and not proof['privateKeysRead']
 public=json.loads((G/'source-minimal-public.json').read_bytes())['files'];assert len(public)==28;allowed=set(union)|{x['sourceBuildReport']['path']for x in m['projects']}|{(G/x).relative_to(W).as_posix()for x in('inputs.json','verify_components_windows.py')}|{'.github/workflows/verify-geometry-night.yml'};assert {x['path']for x in public}==allowed;blobRows={}
 for row in public:
  assert row['encoding']=='utf-8';raw=row['content'].encode();assert sha(raw)==row['sha256'];blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert blob==row['gitBlobSHA1'];actual=workflow if row['path'].startswith('.github/')else(W/row['path']).read_bytes();assert raw==actual;blobRows[row['path']]=blob
 minimalCompileTree=tree_digest({n:b for n,b in blobRows.items()if n.startswith('work/')});assert checkpoint['exactBlobsVerified']==27 and blobRows['.github/workflows/verify-geometry-night.yml']==checkpoint['workflowSHA1']
 trees=json.loads((R/'remote-trees.json').read_bytes());scope=json.loads((G/'source-git-checkpoint-scope.json').read_bytes());assert not trees['newTree']['truncated']and not trees['baseTree']['truncated'];newRows=[x for x in trees['newTree']['tree']if x['type']=='blob'];baseRows=[x for x in trees['baseTree']['tree']if x['type']=='blob'];assert all(x['mode']=='100644'for x in newRows+baseRows);newMap={x['path']:x['sha']for x in newRows};baseMap={x['path']:x['sha']for x in baseRows};assert len(newMap)==2746 and len(baseMap)==2733
 subtree=tree_digest(newMap);assert subtree==checkpoint['subtree']==trees['newTree']['sha']and tree_digest(baseMap)==scope['baseNight3Subtree']==trees['baseTree']['sha'];upserts={n:b for n,b in blobRows.items()if n.startswith('work/')};merged=dict(baseMap);merged.update(upserts);assert merged==newMap
 changes=[{'path':n,'previous':baseMap.get(n),'current':b}for n,b in sorted(upserts.items())if baseMap.get(n)!=b];assert changes==scope['changes']and len(changes)==13 and all(x['previous']is None for x in changes);assert scope['baseBlobs']==2733 and scope['actualSubtreeBlobs']==2746 and scope['upsertedWorkPaths']==27 and scope['allMergedBlobsVerified']

 for name,pin in pins.items():assert sha((W/name).read_bytes())==pin
 report={'schema':'cloud-geometry-independent-source-log-static-ELF-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-cross-host-compile-static-only','sourceBinding':dict(sorted(pins.items())),'remoteAPIConfirmedRun':{'commitFilter':COMMIT,'run':48443285272,'job':148800295700,'conclusion':'success','URL':run['URL']},'remoteCommitWorkflowHelperManifestExact':True,'helperDerivationOnlyProjectCountAndOutputPrefix':True,'commonCompileFlagsUnchanged':True,'workflowDerivationExactEightStrings':True,'officialNDKSizeSHA1SHA256CloudGuards':ndk,'downloadedNDKAgain':False,'recompiledOrExecutedPayload':False,'cloudLogProofExactlyParsed':True,'sourceInputsCurrentHashVerified':22,'currentLocalAndCloudReportedArtifacts':artifacts,'gitMinimalPublicFileBlobsIndependentlyVerified':28,'GitIncremental2746BlobSubtreeIndependentlyRecomputed':subtree,'base2733BlobTreeIndependentlyRecomputed':scope['baseNight3Subtree'],'exact27UpsertsWith13New14IdenticalAndNoOtherChanges':True,'standalone27CompileBlobSetTreeSHA1':minimalCompileTree,'initialAuditorIncorrectStandaloneTreeAssumptionPreserved':'history-auditor-v1/finding.json','workflowBlobSHA1':checkpoint['workflowSHA1'],'privateKeysRead':False,'GLOrADBCalls':0,'AndroidOrGraphicsDriverExecutedByCloud':False,'actualGame':False,'scope':'Actual cloud compilation/static byte identity/import/16K alignment evidence plus current saved ELF parse. This does not execute or qualify runtime CPU/GPU/Game behavior, live renderer certificates or physical phone performance.'};target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'sourceInputs':22,'artifacts':9,'gitFiles':28,'subtree':subtree}))
if __name__=='__main__':main()
