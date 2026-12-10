"""Bind actual V7-policy/frozen-core/cache combined evidence, without expansion."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 pins={};artifacts={}
 def bind(path,digest=None,count=None):
  p=Path(path);p=p if p.is_absolute()else W/p;assert p.is_relative_to(W)
  name=p.relative_to(W).as_posix();assert name.startswith('work/')and not any(x.lower()in('.codex','private','.ssh','.aws','.git')for x in p.parts)
  assert p.suffix.lower()not in('.key','.jks','.keystore','.p12','.pfx')and p.name!='.env';raw=p.read_bytes();assert len(raw)<=16*1024**2
  actual=sha(raw);assert digest is None or actual==digest,(name,'pinned drift');assert count is None or len(raw)==count;assert name not in pins or pins[name]==actual;pins[name]=actual;return {'path':name,'sha256':actual,'bytes':len(raw)}
 def read(path,digest):
  row=bind(path,digest);return json.loads((W/row['path']).read_bytes()),row
 def sources(doc):
  if isinstance(doc,dict):
   for key,value in doc.items():
    if key=='sourceBinding'and isinstance(value,dict):
     for path,digest in value.items():
      if isinstance(digest,str)and re.fullmatch('[a-f0-9]{64}',digest):bind(path,digest)
    elif key!='sourceBinding':sources(value)
  elif isinstance(doc,list):
   for value in doc:sources(value)
 cpu,cpu_row=read(R/'build/r-0711c921/report.json','597aecab4fea087b132daf9838218e05b047a7f9a1b076ad6722c1913a27a30d')
 vm,vm_row=read(R/'build/r-0711c921/native-vm.json','d8671dc87119e84df4fbbba533f9bf0520d5cde6d612384f303f0ef1b5d17c32')
 backend,backend_row=read(W/'work/engine-night-20261210/light-transport-v7/combined-proof.json','1b87f6fbcd8cb69962b8be9516aae4ad475ecadad8328f956057ba57eb2790bb')
 mesh,mesh_row=read(W/'work/engine-night-20261210/mesh-bounds-v1/proof.json','cc276d23039fb418d989f557faf1ae08d1e8f38078eec8677060a80f4a534158')
 selfproof,self_row=read(R/'self-proof.json','5b99bd863e69ffd5c31ef128dca2d28dffcf417680d2a241efc24af2d4500b58')
 android,android_row=read(R/'android/result-d9ed8e349ffe/execution-receipt.json','ca89b7b9662c0560c32c8f32f93fe8c90ecb0b9a9d55e5570450d1f2ee196e15')
 build,build_row=read(W/android['buildReceiptPath'],android['buildReceiptSHA256'])
 actual,actual_row=read(R/'android/result-d9ed8e349ffe/report.json',android['actualReportSHA256'])
 for doc in(cpu,vm,backend,mesh,selfproof,android,build):sources(doc)
 assert cpu['status']==vm['status']==android['status']=='passed'and cpu['deterministic']['checks']==645 and not cpu['deterministic']['failures']and all(v['checks']==645 for v in vm['ABIs'].values())
 assert actual['passed']and actual['computedMeshFixtures']==4 and actual['candidateBufferUploads']==6 and actual['quarantinedNewMeshes']==actual['quarantineOriginalsSeparateValidGeometry']==6
 assert actual['checks']==13523 and actual['producerChecks']==487 and not actual['producerFailures']and actual['computedBoundsDraws']==actual['ownedDraws']==65
 assert actual['uniformFloatReadbackComparisons']==3120 and actual['cacheZeroWriteDraws']==17 and actual['zero48NativeExactDraws']==33 and actual['originalDraws']==29 and actual['nativeRGBAExactComparisons']==62
 assert actual['V7CPUOracleDrawChecks']==65 and actual['V7MaxCPUOracleRGBErrorByte']<=3 and android['canonical246InputPins']==1278 and android['canonical246InputsUnchanged']and android['fourPackageSetUnchanged']and android['mainClientStoppedBeforeAfter']
 for name,row in cpu['artifacts'].items():artifacts['compiled-'+name]=bind(row['path'],row['sha256'],row['bytes'])
 artifacts['AndroidStandaloneFixture']=bind(android['fixture']['path'],android['fixture']['sha256'],android['fixture']['bytes']);artifacts['AndroidBuildReceipt']=build_row;artifacts['AndroidRuntimeReport']=actual_row
 for filename,key in(('stdout.txt','rawStdoutSHA256'),('stderr.txt','rawStderrSHA256')):artifacts['Android-'+filename]=bind(R/'android/result-d9ed8e349ffe'/filename,android[key])
 for filename in('README.md','ANDROID-METRICS.md','prepared_mesh.h','mesh_fixtures.h','mesh-fixtures.json','prepare_fixtures.py','derive_fixture.py','test_driver.cpp','build_and_test.py','run_native_vm.py','seal_proof.py'):bind(R/filename)
 assert pins['work/engine-night-20261210/light-transport-v7/backend.h']=='3734e9ce5dc4efd6fd987a9597b3acab8cf241b3bb10140e0b26071be4a2f78d'and pins['work/engine-night-20261210/mesh-bounds-v1/mesh_bounds.h']=='daacc1be21360adbebd6cfbe2b189ffcccff3bc54b5f52bb01666aea34cad2f7'
 report={'schema':'owned-computed-mesh-v7-backend-combined-proof-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-owned-mesh-byte-producer-to-GPU-OFF','runtimeEnabled':False,'actualGame':False,'nativeGameQueueIntegrationProven':False,'actualRendererCertificateProducer':False,'physicalPhone':False,'TSANExecuted':False,'FPSMeasured':False,'actualEGLContextLoss':False,'frozenMeshBackendCoreCacheChanged':False,'controlledOwnedGeometryProducer':True,'evidence':{'actualHostAndThreeABICompile':cpu_row,'actualARMInstructionVM':vm_row,'frozenV7Backend':backend_row,'frozenMeshParserAdapter':mesh_row,'selfProofFrozenBeforeADB':self_row,'actualNativeThreadAndroidSoftwareGLES2':android_row},'artifactBinding':artifacts,'sourceBinding':dict(sorted(pins.items())),'results':{'selfHostChecks':645,'ARM32VMChecks':645,'ARM64VMChecks':645,'actualComputedLayoutFixtures':4,'equivalentReferencedTriangleAcrossLayouts':True,'candidateBufferUploads':6,'quarantinedInvalidNewMeshes':6,'separateKnownValidOriginalRoutesForQuarantine':6,'candidateGPUCallsForRejectedMesh':0,'combinedAndroidChecks':13523,'producerChecks':487,'drawsWithComputedBoundsAndFullDigests':65,'all48UniformReadbacks':3120,'zeroWriteVerifiedDraws':17,'realUniformUploadsIncludingPartialAttempts':540,'ownedZeroPairedRGBAExactRuntimeChecks':33,'directOriginalDrawsWithoutPairwiseComparison':29,'historicalRawGroupedNativeCounter':62,'wholeImageAlphaRuntimeChecks':65,'sourceBoundV7OracleDrawChecks':65,'reportedWorstRGBErrorByte':actual['V7MaxCPUOracleRGBErrorByte'],'RGBToleranceByte':3,'alphaToleranceByte':1.1,'canonical246PinsUnchanged':1278},'limits':['Four immutable owned layout fixtures of one triangle, not four recovered Game assets. Pointer readability/ownership/immutability are caller obligations; no universal buffer identity or source-capture certificate.','Semantic SHA covers ordered referenced positions/indices, whole storage SHA covers attribute/padding bytes. Exact retained bytes are supplied to GLBufferData with queried extent; this is not cryptographic GPU-memory attestation.','Known four controlled-triangle helper envelopes remain true because referenced geometry is identical across layouts; no general renderer raster/material producer exists.','Six bad new spans are quarantined before candidate GL. CPU validation can read owned bytes; original fallback uses a separate known-valid original fixture, never the corrupt indices.','Raw62 combines33 owned-zero candidate/native two-image comparisons with29 direct original-native draws. Per-draw raw RGB is absent; oracle/readbacks are source-bound runtime assertions.','540writes include535 owned-event writes plus3+2 partial failed/interrupted writes. Candidate draws are suppressed until fresh14 repair; original callback0writes is callback-only.','One producer and context-thread sink on Android software GLES2. ARMVM/host/NDK compile are separate scopes. No Game hook/RQ, physical phone, actual EGL loss, GPU timing or FPS claim.']}

 out=R/'mesh-backend-proof.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(out.read_bytes()),'sourceBindingCount':len(pins),'artifactBindingCount':len(artifacts),'status':report['status']}))
if __name__=='__main__':main()
