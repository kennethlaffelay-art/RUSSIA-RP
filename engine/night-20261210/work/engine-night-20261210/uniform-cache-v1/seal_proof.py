"""Bind actual cache CPU/ARM/GL evidence; do not rebuild or expand its scope."""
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
  actual=sha(raw);assert digest is None or actual==digest,(name,'binding drift');assert count is None or len(raw)==count;assert name not in pins or pins[name]==actual;pins[name]=actual;return {'path':name,'sha256':actual,'bytes':len(raw)}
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
 cpu,cpu_row=read(R/'build/r-f6d1e800/report.json','9f63e98bc5d58f713f75bc21f035e8982025b8b476d3bd341d5f5e705eccbf88')
 vm,vm_row=read(R/'build/r-f6d1e800/native-vm.json','b13033b4d20402c4beacd4c725124da3809ef2258e16c007deced2a48d4ecc3c')
 gpu,gpu_row=read(R/'gpu/gpu-report.json','60ddd2d6b97ea648bd60340f38ced3c52439c58751e784f8dd7b48079aa494b0')
 bridge,bridge_row=read(R/'gpu/build-report.json','532bb04016c52343e845f40667c354c27d5488148cb9b6c101f0395eb2a2ec49')
 peer,peer_row=read(W/'work/engine-night-20261210/sky-validation/uniform-cache-review/source-cpu-peer.json','76ef4514a56f0c85eaf362ca3412220b730b664731b1ed9ed39583a03a4d2855')
 for doc in(cpu,vm,gpu,bridge,peer):sources(doc)
 assert cpu['status']==vm['status']==gpu['status']=='passed'and peer['status'].startswith('passed-')
 assert cpu['deterministic']['checks']==2303 and cpu['deterministic']['failures']==0 and cpu['deterministic']['cache64Bytes']==19568
 assert all(v['checks']==2303 and not v['failures']for v in vm['ABIs'].values())
 assert gpu['logicalObjects']==14 and gpu['floatLanes']==48 and len(gpu['rows'])==32 and gpu['readyDraws']==gpu['actualGLDraws']==27
 assert gpu['all48UniformFloatReadbackComparisons']==1392 and gpu['actualWriteCallbacks']==259 and not gpu['callbackErrors']
 assert gpu['rows'][0]['writes']==14 and gpu['rows'][1]['writes']==0 and gpu['rows'][2]['writes']==1
 for name,row in cpu['artifacts'].items():artifacts['compiled-'+name]=bind(row['path'],row['sha256'],row['bytes'])
 artifacts['hostGLBridge']=bind(bridge['artifact']['path'],bridge['artifact']['sha256'],bridge['artifact']['bytes'])
 for name in('README.md','OWNER-AND-GPU-NOTES.md','uniform_cache.h','test_driver.cpp','build_and_test.py','run_native_vm.py','seal_proof.py'):bind(R/name)
 assert pins['work/engine-night-20261210/uniform-cache-v1/uniform_cache.h']=='3d4f78b1e9a00fc1baf969e8627c6b8a4d03c6e12030cbb0dc31f08d8d1700e1'
 assert pins['work/engine-night-20261210/light-transport-v6/light_transport_v6.h']=='151fe3867a52844f2a2d01b59a957488f1c76d423d252a32c14310de6ea9d2de'
 bind(W/'work/engine-night-20261210/light-transport-v6/component-proof.json','6fa65f8ee2bd4f9ab8591ea0c35be4aa773a9848a6f1e1a24f1c19873249824b')
 report={'schema':'rrp-private-owner-complete48-uniform-cache-proof-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-private-context-owner-OFF','runtimeEnabled':False,'actualGame':False,'nativeGameQueueIntegrationProven':False,'physicalPhone':False,'TSANExecuted':False,'FPSMeasured':False,'GPUTimingMeasured':False,'freshCachePerBackendRequired':True,'programMustBeBoundBeforeApplyEvenOnHit':True,'evidence':{'actualHostAndThreeABICompile':cpu_row,'actualARMInstructionVM':vm_row,'actualHostGPUResidency':gpu_row,'hostGLBridgeBuild':bridge_row,'independentSourceCPUARMPeer':peer_row},'artifactBinding':artifacts,'sourceBinding':dict(sorted(pins.items())),'results':{'deterministicChecks':2303,'ARM32VMChecks':2303,'ARM64VMChecks':2303,'cache64BytesWindows':19568,'logicalObjects':14,'floatLanes':48,'hostGPUScenarios':32,'hostGPUReadyDraws':27,'hostGPUAll48FloatReadbacks':1392,'hostGPUWriteCallbacks':259,'firstSameObjectOnlyWrites':[14,0,1],'actualLocationChangesAfterRelink':gpu['actualLocationChangesAfterRelink'],'partialFailureDoesNotDrawAndNextUploadFull14':True,'capacityUncachedFull14DoesNotDropDraw':True},'limits':['Uniform residency only. Source/ticket/camera/range/material admission remains frozen-core/private-owner work. Some identity/single-field probes are synthetic.','One context thread and private program owner only. Every unknown/external mutation, relink, location/context change or owner restart must invalidate/create a fresh cache.','Binding cannot rely on Write; zero-hit performs no callback. Owner binds the intended program before apply and candidate draw.','Failed/interrupted/refused results may leave partial GL state; caller must skip/defer/original-route that candidate and retry fresh14.','Known native ordinary uniforms must be audited disjoint from14 cached locations; unknown writes invalidate conservatively.','Host ANGLE GLES3, freestanding Windows code and ARM instruction VMs are separate scopes. No Android cache execution, real EGL loss, Game hook, physical GPU phone, battery/thermal, GPU timing or FPS claim.']}
 out=R/'cache-proof.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(out.read_bytes()),'sourceBindingCount':len(pins),'artifactBindingCount':len(artifacts)}))
if __name__=='__main__':main()
