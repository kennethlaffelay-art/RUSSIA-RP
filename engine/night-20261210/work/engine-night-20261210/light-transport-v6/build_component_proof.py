"""Bind only actual passed V6 component evidence, preserving separate scopes."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,re
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--android-receipt',type=Path,required=True);ap.add_argument('--android-receipt-sha256',required=True);a=ap.parse_args()
 pins={};artifacts={}
 def bind(path,digest=None,count=None):
  p=Path(path);p=p if p.is_absolute()else W/p;assert p.is_relative_to(W)
  name=p.relative_to(W).as_posix();assert name.startswith('work/')and not any(x.lower()in('.codex','private','.ssh','.aws','.git')for x in p.parts)
  assert p.suffix.lower()not in('.key','.jks','.keystore','.p12','.pfx')and p.name!='.env'
  data=p.read_bytes();assert len(data)<=16*1024**2
  actual=sha(data);assert digest is None or actual==digest,(name,'pinned binding drift');assert count is None or len(data)==count
  assert name not in pins or pins[name]==actual;pins[name]=actual;return {'path':name,'sha256':actual,'bytes':len(data)}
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
 cpu,cpu_row=read(R/'build/run-4c8ef67b748e/report.json','24b49bdc0e4eb353fc7d088f4ddb8819313fc5d4dc73cd67cb2fb1f1c656e34f')
 vm,vm_row=read(R/'build/run-4c8ef67b748e/native-vm.json','30817f7d613a99619f9f9d6f3f1ee897fa922df170bec4f51df3567d59686e22')
 gpu,gpu_row=read(R/'gpu-validation/run-829e0a2a66b2/report.json','3efad0b14f6eea1e1015d159df946d5937ca0df511ffbaa2384b2efc1a24d350')
 bridge,bridge_row=read(R/'gpu-validation/b-3c0ff6f9/build-report.json','6e199ee6a920a8909eb7a74baf50f66696c981ca4bfe3dc4a30564952d5e9710')
 ranges,range_row=read(W/'work/engine-night-20261210/lights/translation-research/proposal-v6/range-contract-v1/HANDOFF.json','2b095d7465a7efb71bd3fafb0abf7351653cdcf4df43a51c5f449cf7cb0c3cbb')
 android,android_row=read(a.android_receipt.resolve(),a.android_receipt_sha256)
 assert android_row['path'].startswith(R.relative_to(W).as_posix()+'/android/')
 android_build,android_build_row=read(W/android['buildReceiptPath'],android['buildReceiptSHA256'])
 android_actual,android_actual_row=read(a.android_receipt.resolve().parent/'report.json',android['actualReportSHA256'])
 for doc in(cpu,vm,gpu,bridge,android,android_build):sources(doc)
 assert cpu['status']==vm['status']==gpu['status']==android['status']=='passed'
 assert cpu['deterministic']['checks']==1304 and cpu['deterministic']['failures']==0
 assert cpu['concurrency']['CXXProduced']==cpu['concurrency']['CXXConsumed']==200000 and cpu['concurrency']['CXXOrderOrPayloadErrors']==0
 assert set(vm['ABIs'])=={'armeabi-v7a','arm64-v8a'}and all(v['checks']==1304 and v['failures']==0 for v in vm['ABIs'].values())
 assert gpu['actualSourcePoliciesLinked']==list(range(1,13))and gpu['ownedDraws']==29 and gpu['uniformFloatReadbackComparisons']==1392 and len(gpu['nativeExactCases'])==39
 assert android['logicalUniformObjects']==14 and android['floatLanes']==48 and android['twoNativeThreads']and android['allGLOnConsumerThread']
 assert android['canonical246InputPins']==1278 and android['canonical246InputsUnchanged']and android['fourPackageSetUnchanged']and android['mainClientStoppedBeforeAfter']
 for name,row in cpu['artifacts'].items():artifacts['compiled-'+name]=bind(row['path'],row['sha256'],row['bytes'])
 artifacts['hostGPUBridge']=bind(bridge['artifact']['path'],bridge['artifact']['sha256'],bridge['artifact']['bytes'])
 artifacts['AndroidStandaloneFixture']=bind(android['fixture']['path'],android['fixture']['sha256'],android['fixture']['bytes'])
 artifacts['AndroidBuildReceipt']=android_build_row;artifacts['AndroidActualReport']=android_actual_row
 for filename,key in(('stdout.txt','rawStdoutSHA256'),('stderr.txt','rawStderrSHA256')):artifacts['Android-'+filename]=bind(a.android_receipt.resolve().parent/filename,android[key])
 for row in[ranges['header'],ranges['parentAdapterUnchanged'],*ranges['files'],*ranges['reports']]:bind(row['path'],row['sha256'],row['bytes'])
 for filename in('README.md','source-policy.json','qualified_sources_v6.h','light_transport_v6.h','core-derivation.json','derive_core.py','prepare_sources.py','build_and_test.py','build-runner-derivation-v2.json','build_gpu_bridge.py','gpu_bridge.cpp','run_gpu_pass.py','derive_gpu_fixture.py','gpu-fixture-derivation.json','run_native_vm.py','test_driver.cpp','build_component_proof.py'):bind(R/filename)
 assert pins['work/engine-night-20261210/light-transport/light_transport.h']=='dcb64ea67356974ecefa2555a3da69130e88b609c6ef52ca00f3d32a0eb02fd6'
 assert pins['work/engine-night-20261210/light-transport-v6/light_transport_v6.h']=='151fe3867a52844f2a2d01b59a957488f1c76d423d252a32c14310de6ea9d2de'
 native,build_row=read(W/'work/engine-skin-20261210/build/scene-build-report.json','50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629')
 assert len(native['sourceSHA256'])==56
 for path,digest in native['sourceSHA256'].items():bind(W/'work/engine-skin-20261210'/path,digest)
 bind(W/'work/engine-skin-20261210/qa.json','6fec5c85b7b9005e66a3151fa15a0e57aa0a4bd1c1bcfc807ccb4ba5c5d2acbd')
 report={'schema':'rrp-owned-V6-light-transport-component-proof-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-engine-owned-V6-OFF','runtimeEnabled':False,'actualGame':False,'nativeGameQueueIntegrationProven':False,'rangeCertificateProducerImplemented':False,'physicalPhone':False,'TSANExecuted':False,'production246Changed':False,'frozenV4Changed':False,'logicalUniformObjects':14,'floatLanes':48,'evidence':{'actualHostAndThreeABICompile':cpu_row,'actualARMInstructionVM':vm_row,'actualOwnedHostGPU':gpu_row,'hostGPUBridgeBuild':bridge_row,'conditionalRangeAdmission':range_row,'actualNativeThreadAndroidSoftwareGLES2':android_row,'unchangedProductionNativeBuild':build_row},'artifactBinding':artifacts,'sourceBinding':dict(sorted(pins.items())),'results':{'deterministicChecks':1304,'hostTwoThreadPackets':200000,'ARM32VMChecks':1304,'ARM64VMChecks':1304,'hostGPUExactPoliciesLinked':12,'hostGPUOwnedDraws':29,'hostGPUUniformLaneReadbacks':1392,'hostGPUNativeRGBAExactCases':39,'AndroidNativeProducerConsumerThreads':True,'AndroidCanonical246PinsUnchanged':1278,'cameraControlsFIFO':True,'unsafeOffHUDRangeRoutesOriginalBeforeV6Bind':True,'ownedOffHUDFresh48Zero':True},'limits':['This is a new bounded queue and exclusive owned pass, not compatibility with Game/native RQ, native uniform IDs or native shader-cache aliases.','Source-qualified camera/matrix/mesh capture and a real raster/helper/material certificate producer remain absent. Supplied coherent bounds do not prove actual geometry ownership.','Finite native AlphaModulate/texture/view/projection/fog safety is outside the48-lane API; fixtures use controlled native values. Rejected geometry routes original but this does not repair inherently invalid native assets.','Queue-full RouteOriginal requires the caller to preserve its original draw. Only the first pending control is retained; later DeferredControl intents require caller retry.','canDetach is consumer-local ACK, not producer join; owner must finish producer/scope/callback lifetimes before destruction. Directexecute is test-only; integration pumps processOne.','ARM instruction emulation, host ANGLE GLES3 and Android standalone software GLES2 are distinct scopes. Logical context epochs are not actual EGL context destruction. No physical ARM frame/FPS/TSAN/universal-driver result is claimed.']}
 out=R/'component-proof.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(out.read_bytes()),'sourceBindingCount':len(pins),'artifactBindingCount':len(artifacts),'status':report['status']}))
if __name__=='__main__':main()
