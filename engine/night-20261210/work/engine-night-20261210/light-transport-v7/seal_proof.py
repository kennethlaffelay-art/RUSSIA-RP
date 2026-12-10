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
 cpu,cpu_row=read(R/'build/r-ea056917/report.json','fdbbaccf2a36e18da880f8a27c7596c27e45cb918e03bc7ccb39ad1c427e45bb')
 vm,vm_row=read(R/'build/r-ea056917/native-vm.json','ace3ae3bc869edb0a9c1b6f3ee579a719ce2cf3767c654249e70898b2ae0ee76')
 cache,cache_row=read(W/'work/engine-night-20261210/uniform-cache-v1/cache-proof.json','3f3a06995378d8b72215d6374c79ee573b9c3c9babf7e68fdd278883cd78f839')
 upstream,upstream_row=read(W/'work/engine-night-20261210/light-transport-v6/component-proof.json','6fa65f8ee2bd4f9ab8591ea0c35be4aa773a9848a6f1e1a24f1c19873249824b')
 source_peer,source_peer_row=read(W/'work/engine-night-20261210/sky-validation/v7-backend-review/source-cpu-peer.json','c0bf1d8c986a5ba731d8739ed7329b88e8eac88c1f15620b3b1156042ca7eb51')
 closure,closure_row=read(W/'work/engine-night-20261210/sky-validation/v7-backend-review/contract-closure.json','8644c795f8136d8ab9076a21d82af35f0bd2250c89299e263aa3cd915e578448')
 android,android_row=read(R/'android/result-62b915120c69/execution-receipt.json','6ba7b27635e01db737c15ec9f5d80742adfa80d19b41a312dee7f34b2c191b11')
 build,build_row=read(W/android['buildReceiptPath'],android['buildReceiptSHA256'])
 actual,actual_row=read(R/'android/result-62b915120c69/report.json',android['actualReportSHA256'])
 shader_host,shader_host_row=read(W/'work/engine-night-20261210/lights/translation-research/proposal-v7/host-qualification.json','3fa21246877ac2e390e0f4aa521e73b9bc679561ca2bc7c4a46f0e7fd763d3a4')
 shader_android,shader_android_row=read(W/'work/engine-night-20261210/lights/translation-research/proposal-v7/android/result-2985015c5242/execution-receipt.json','be144491cee8ef1a2dc5fbe0132f34fafcdd5c1b642bb127083ad6aa6570c69d')
 for doc in(cpu,vm,cache,upstream,source_peer,closure,android,build,shader_host):sources(doc)
 assert cpu['status']==vm['status']==android['status']==shader_host['status']==shader_android['status']=='passed'
 assert source_peer['status'].startswith('passed-')and closure['status'].startswith('passed-')
 assert cpu['deterministic']['checks']==258 and not cpu['deterministic']['failures']and all(v['checks']==258 and not v['failures']for v in vm['ABIs'].values())
 assert actual['passed']and actual['checks']==10946 and actual['producerChecks']==343 and not actual['producerFailures']
 assert actual['linkedSourceProfiles']==12 and actual['logicalObjects']==14 and actual['floatLanes']==48
 assert actual['ownedDraws']==53 and actual['uniformFloatReadbackComparisons']==2544 and actual['cacheZeroWriteDraws']==17
 assert actual['zero48NativeExactDraws']==29 and actual['originalDraws']==23 and actual['nativeRGBAExactComparisons']==52
 assert actual['V7CPUOracleDrawChecks']==53 and actual['V7MaxCPUOracleRGBErrorByte']<=3
 assert actual['cacheFallbackRoutes']==3 and actual['bindFailures']==1 and actual['unsafeRangeOriginalRoutes']==15
 assert android['canonical246InputPins']==1278 and android['canonical246InputsUnchanged']and android['fourPackageSetUnchanged']and android['mainClientStoppedBeforeAfter']
 for name,row in cpu['artifacts'].items():artifacts['compiled-'+name]=bind(row['path'],row['sha256'],row['bytes'])
 artifacts['AndroidStandaloneFixture']=bind(android['fixture']['path'],android['fixture']['sha256'],android['fixture']['bytes'])
 artifacts['AndroidBuildReceipt']=build_row;artifacts['AndroidRuntimeReport']=actual_row
 for filename,key in(('stdout.txt','rawStdoutSHA256'),('stderr.txt','rawStderrSHA256')):artifacts['Android-'+filename]=bind(R/'android/result-62b915120c69'/filename,android[key])
 for filename in('README.md','ANDROID-METRICS.md','backend.h','qualified_sources_v7.h','source-policy.json','prepare_sources.py','test_driver.cpp','build_and_test.py','run_native_vm.py','seal_proof.py'):bind(R/filename)
 assert pins['work/engine-night-20261210/light-transport-v7/backend.h']=='3734e9ce5dc4efd6fd987a9597b3acab8cf241b3bb10140e0b26071be4a2f78d'
 assert pins['work/engine-night-20261210/light-transport-v6/light_transport_v6.h']=='151fe3867a52844f2a2d01b59a957488f1c76d423d252a32c14310de6ea9d2de'
 assert pins['work/engine-night-20261210/uniform-cache-v1/uniform_cache.h']=='3d4f78b1e9a00fc1baf969e8627c6b8a4d03c6e12030cbb0dc31f08d8d1700e1'
 report={'schema':'rrp-V7-policy-frozen-transport-private-cache-combined-proof-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-combined-owned-backend-OFF','runtimeEnabled':False,'actualGame':False,'nativeGameQueueIntegrationProven':False,'actualRendererCertificateProducer':False,'physicalPhone':False,'TSANExecuted':False,'FPSMeasured':False,'actualEGLContextLoss':False,'frozenV6CoreAndDefaultPolicyChanged':False,'cacheHeaderChanged':False,'production246Changed':False,'freshCachePerBackend':True,'programBoundBeforeEveryApply':True,'evidence':{'actualHostAndThreeABICompile':cpu_row,'actualARMInstructionVM':vm_row,'frozenTransport':upstream_row,'privateUniformCache':cache_row,'independentSourceCPUARMPeer':source_peer_row,'independentContractClosure':closure_row,'combinedNativeThreadAndroidSoftwareGLES2':android_row,'V7ShaderHostQualificationSeparateScope':shader_host_row,'V7PureShaderAndroidQualificationSeparateScope':shader_android_row},'artifactBinding':artifacts,'sourceBinding':dict(sorted(pins.items())),'results':{'selfHostChecks':258,'ARM32VMChecks':258,'ARM64VMChecks':258,'newV7PoliciesAccepted':12,'defaultV6PoliciesRejectV7':12,'combinedAndroidRuntimeChecks':10946,'combinedAndroidProducerChecks':343,'combinedAndroidOwnedDraws':53,'combinedAndroidAll48UniformReadbacks':2544,'combinedAndroidZeroWriteVerifiedDraws':17,'combinedAndroidRealUniformUploadsIncludingPartialFailedAttempts':440,'ownedZeroPacketPairwiseNativeRGBAExactRuntimeChecks':29,'originalCallbackDirectNativeDrawsWithoutPairwiseComparison':23,'rawHistoricalGroupedNativeCounter':52,'ownedWholeImageAlphaRuntimeChecks':53,'V7GPUCPUOracleSourceBoundRuntimeAssertions':53,'V7ReportedWorstRGBErrorByte':actual['V7MaxCPUOracleRGBErrorByte'],'GPUOracleRGBToleranceByte':3,'GPUOracleAlphaToleranceByte':1.1,'cacheOriginalFallbacks':3,'bindFailures':1,'unsafeRangeOriginalRoutes':15,'canonical246PinsUnchanged':1278},'limits':['All GPU/oracle/readback/image comparisons are source-bound runtime assertions. Per-draw raw RGB is not persisted; independent CPU target recomputation is not independent raw GPU pixel remeasurement.','Historical raw52 combines29 owned-zero candidate/native two-image comparisons with23 direct original-native draws. Only the former are paired RGBA-exact checks.','Partial3-write failure and2-write interruption precede original callbacks whose own newUniformCalls=0; original routing does not roll back those writes. Candidate draws are suppressed until fresh14 repair.','A fresh private backend owns queue/cache/location table. Unknown external uniform mutation must invalidate; ordinary native locations are audited disjoint; intended program is bound before every apply, including0hit.','Rejected LinkProof/invalid-location allocations remain build-hook resource-ledger obligations; the API cannot delete foreign/duplicate raw handles or provide a general acceptance-cleanup handshake.','Supplied camera/mesh/raster/material certificate coherence does not prove actual Game source ownership. Native Game producer/queue/certificates and physical-device performance remain absent.','ARM instruction emulation, host ANGLE/cache evidence, pure-shader Android and combined standalone Android software GLES2 have distinct scopes. Logical context epochs do not establish actual EGL context loss.']}
 out=R/'combined-proof.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(out.read_bytes()),'sourceBindingCount':len(pins),'artifactBindingCount':len(artifacts),'status':report['status']}))
if __name__=='__main__':main()
