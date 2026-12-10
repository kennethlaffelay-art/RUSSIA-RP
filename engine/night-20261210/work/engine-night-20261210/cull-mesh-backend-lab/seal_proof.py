"""Seal actual CPU-only composition evidence; never infer GPU certification."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 pins={};artifacts={}
 def bind(path,expected=None,size=None):
  p=Path(path);p=p if p.is_absolute()else W/p;p=p.resolve();assert p.is_relative_to(W)
  assert p.suffix.lower()not in('.key','.jks','.keystore','.p12','.pfx')and p.name!='.env'
  data=p.read_bytes();assert len(data)<16*1024**2;actual=sha(data);assert expected is None or actual==expected;assert size is None or len(data)==size
  name=p.relative_to(W).as_posix();assert name.startswith('work/');assert name not in pins or pins[name]==actual;pins[name]=actual;return {'path':name,'sha256':actual,'bytes':len(data)}
 def read(path,expected=None):
  row=bind(path,expected);return json.loads((W/row['path']).read_bytes()),row
 cpu,cpuRow=read(R/'build/r-f4812699/report.json','54c9096724106ae2ce7892103241e13e065edc806b8f3652a4163467c24c38b3')
 vm,vmRow=read(R/'build/r-f4812699/native-vm.json','867c15fdbd9cb876473740b0ed28b2b6bb02c8608eca1ed35e5989baed69fae3')
 assert cpu['status']==vm['status']=='passed'and cpu['deterministic']['checks']==3513 and cpu['deterministic']['failures']==0
 assert cpu['computedMeshCullBackendCacheWriteTrace']==[14,0,1]and all(x['checks']==3513 for x in vm['ABIs'].values())
 for doc in(cpu,vm):
  for path,digest in doc['sourceBinding'].items():bind(path,digest)
 for name,row in cpu['artifacts'].items():artifacts[name]=bind(row['path'],row['sha256'],row['bytes'])
 ledgerRow=cpu['caseLedger'];ledger,_=read(ledgerRow['path'],ledgerRow['sha256']);assert ledger['caseCount']==384 and not ledger['actualGPU']
 counts={};triples=set()
 for row in ledger['rows']:
  w=[int(x,16)for x in row['wordsHex']];assert len(w)==256;source,layout,variant=w[1:4];assert 1<=source<=12 and layout<4 and variant<8;triples.add((source,layout,variant))
  status=w[7];counts[str(status)]=counts.get(str(status),0)+1
  assert w[4]==7 and w[5]==(6 if variant<2 else 7)
  if variant<2:assert w[6]==1 and status==1 and w[9]==1 and w[191]==1 and w[192]==0
  elif variant==7:assert status==3 and w[11]==1 and w[191]==0 and w[192]==1
  else:assert status==0 and w[6]==0 and w[191]==1 and w[192]==0
 assert len(triples)==384 and counts=={'1':96,'0':240,'3':48}
 artifacts['exactBitCaseLedger']=ledgerRow
 for n in('controlled_plan.h','test_driver.cpp','build_and_test.py','run_native_vm.py','README.md','MODEL-CONTRACT.md','seal_proof.py'):bind(R/n)
 upstream={}
 for key,path,digest in(
 ('meshBounds','work/engine-night-20261210/mesh-bounds-v1/proof.json','cc276d23039fb418d989f557faf1ae08d1e8f38078eec8677060a80f4a534158'),
 ('numericCull','work/engine-night-20261210/light-volume-cull-v1/proof.json','7fc6ecb2fe9d31f6b47f27bb4fb9a4b70c42af6e25d6884018579086ebb1f34d'),
 ('ownedMeshBackendGPUHistorical','work/engine-night-20261210/mesh-backend-lab/mesh-backend-proof.json','2e033dcb142fc20048c750fdd18fc5f6d1881e1fb783d09cde120a83ea1e1c76'),
 ('V7sourceManifest','work/engine-night-20261210/lights/translation-research/proposal-v7/relative-light-v7-manifest-v2.json','0718951f0b5c783393330c03787ad07af6d892f3894f7a99f65dd3bda5b9e8fa')):
  upstream[key]=bind(path,digest)
 manifest=json.loads((W/upstream['V7sourceManifest']['path']).read_bytes());assert len(manifest['profiles'])==12
 for profile in manifest['profiles']:
  for stage in('vertex','fragment'):
   row=profile['candidate'][stage];bind(row['path'],row['sha256'],row['bytes'])
 historical={}
 for n in('controlled_plan.h','test_driver.cpp','build_and_test.py','LIMITATION.json'):historical[n]=bind(R/'history-draft-v1'/n)
 historical['oldHappyPathBuild']=bind(R/'build/r-4d0374aa/report.json')
 peerBase=W/'work/engine-night-20261210/sky-validation/cull-mesh-backend-review'
 historical['independentDraftFailure']=bind(peerBase/'draft-v1/witness.json','e1851e7a6d057911a0d9343cc9d66ccbffc1d81edd3d8aff6f3d814bf2b7ec70')
 peer=bind(peerBase/'regression.json','25910d3ba61b1c9365d4b490436f033dc054de1981da3adecbd8659b0febf50e');math=bind(peerBase/'DOMAIN-MATH.md')
 proof={'schema':'CPU-only-controlled-cull-prepared-mesh-V7-backend-composition-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-synthetic-CPU-model-OFF','runtimeEnabled':False,'actualGame':False,'GPUExecuted':False,'ADBUsed':False,'actualAndroidProcess':False,'multithreadClaim':False,'ActualDriverEnvelopeProducer':False,'nativeGameQueueIntegrationProven':False,'frozenUpstreamCodeChanged':False,'results':{'hostChecks':3513,'ARM32VMChecks':3513,'ARM64VMChecks':3513,'compiledABIs':3,'exactBitLedgerCases':384,'exactV7SourcePolicies':12,'knownImmutableLayouts':4,'conditionalCPUQualifiedCases':96,'unknownOrStaleRetainAllCases':240,'invalidNewMeshQuarantineCases':48,'CPU48LaneResidencyComparedAtCandidateDraw':True,'computedMeshCullBackendCacheWriteTrace':[14,0,1]},'evidence':{'actualHostAnd3ABI':cpuRow,'actualBoundedARMVM':vmRow,'factoryRegressionPeer':peer,'independentConditionalMath':math},'upstream':upstream,'preservedDraft':historical,'artifactBinding':artifacts,'sourceBinding':dict(sorted(pins.items())),'limits':['The envelope certifies only a declared synthetic CPU binary32/helper model. Source SHA and copied IDs do not attest any GPU driver. Unknown/GPU emits no envelope and keeps all lights.','C++ sink is in-memory callback storage;48-lane comparisons and14/0/1 are CPU-model operations, not GL readbacks/FPS or pixel equivalence.','Four layouts of one owned triangle are fixed fixtures, not recovered Game geometry. Caller owns readable immutable byte spans and truthful leases; arbitrary pointer ownership cannot be proved numerically.','The384-case matrix uses origin camera; the derivation additionally permits the explicitly bounded translated camera. No shader/interpolator or native material/raster generator is executed here.','48 invalid new PreparedMesh cases are quarantined before candidate queue/bind/upload. The recorded original is a separate known-valid CPU-model route counter, not a GPU draw and not permission to draw corrupt input.','Frozen generic cull still accepts supplied numeric envelope data. Only this bounded factory links all computed bounds/semantic fields to controlled known PreparedMesh. This is a trusted caller contract, not cryptographic security.','The superseded draft digest-only factory failure is preserved alongside its happy-path pass report and independent adversarial witness. Corrected compiled regression and independent retest close this specific gap.','Existing backend/cache range, ordering, context, external-mutation invalidation and cleanup contracts remain required. No Game hook, live RQ, GPU activation, Android/concurrency or timing claim.']}
 out=R/'proof.json';assert not out.exists();out.write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps({'proofSHA256':sha(out.read_bytes()),'sourceBindingCount':len(pins),'artifactBindingCount':len(artifacts),'caseCounts':counts}))
if __name__=='__main__':main()
