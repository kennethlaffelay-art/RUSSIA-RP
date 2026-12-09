"""Bind the finite compiled/VM/owned-GPU evidence to the current component."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes,hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def load(name,pin):
 p=R/name;b=p.read_bytes();assert sha(b)==pin;return p,json.loads(b)
def main():
 host_path,host=load('build/run-3c149a50f754/report.json','e96f7a8b6decc392edd86202b6f18e454ca52421fec8f246d6b30b501e41f580')
 vm_path,vm=load('build/run-3c149a50f754/native-vm.json','ec47a171ab199713103e94ea94dfa9f54006110f7f38b971cea4e0d245600518')
 gpu_path,gpu=load('gpu-validation/run-c8883f58b7dc/report.json','44551d91e27132e1b437fbc0b1000a5ca9c6b0851cb566393dcd1c9ab5871b0b')
 bridge_path,bridge=load('gpu-validation/bridge-4fedc4c8dc43/build-report.json','51275471bc41b7d7cdd56f06b0bd7ccd17031f440e8679be559895d35aca7953')
 policy_path,policies=load('source-policy.json','b256c8dd7a6eb6db75bdb01e35775c9561e74081fe281faed167fa30c7136558')
 assert host['status']==vm['status']==gpu['status']=='passed'and host['deterministic']['checks']==664 and host['deterministic']['failures']==0
 assert all(vm['ABIs'][abi]['checks']==664 for abi in('armeabi-v7a','arm64-v8a'))and vm['buildReceiptSHA256']==sha(host_path.read_bytes())
 c=host['concurrency'];assert c['CXXProduced']==c['CXXConsumed']==200000 and c['CXXOrderOrPayloadErrors']==c['nonfiniteOrNoncanonicalUploads']==c['unexpectedOriginalRoutes']==0 and c['threadsClosed']
 assert gpu['buildReceiptSHA256']==sha(bridge_path.read_bytes())and gpu['actualSourcePoliciesLinked']==list(range(1,13))and gpu['ownedDraws']==30 and len(gpu['nativeExactCases'])==23 and gpu['uniformFloatReadbackComparisons']==1260
 assert gpu['allGLCallbacksOnConsumerThread']and gpu['canDetach']and gpu['ownedContextClosed']and gpu['producerThreadClosed']and not gpu['callbackErrors']
 bindings={}
 for report in(host,bridge,gpu,policies):
  for name,pin in report['sourceBinding'].items():assert sha((W/name).read_bytes())==pin;assert name not in bindings or bindings[name]==pin;bindings[name]=pin
 for p in(Path(__file__).resolve(),R/'README.ru.md',R/'run_native_vm.py',R/'build_gpu_bridge.py',R/'run_gpu_pass.py'):bindings[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 assert vm['runnerSHA256']==sha((R/'run_native_vm.py').read_bytes())
 loader=vm['loader'];assert sha((W/loader['path']).read_bytes())==loader['sha256'];bindings[loader['path']]=loader['sha256']
 artifacts={}
 for name,row in host['artifacts'].items():
  p=W/row['path'];assert len(p.read_bytes())==row['bytes']and sha(p.read_bytes())==row['sha256'];artifacts[name]=bind(p)
  if name!='Windows':assert row['undefinedImports']==0
 p=W/bridge['artifact']['path'];assert sha(p.read_bytes())==bridge['artifact']['sha256'];artifacts['GPUBridge']=bind(p)
 dll=ctypes.CDLL(str((W/host['artifacts']['Windows']['path']).resolve()));sizes={}
 for name in('GetSizeQueue','GetSizeProducer','GetSizeConsumer','GetSizeSnapshot','GetSizeUniformPacket'):
  fn=getattr(dll,name);fn.restype=ctypes.c_uint64;sizes[name]=fn()
 assert sizes['GetSizeUniformPacket']==42*4
 controls=['queued producer draw before consumer link','immutable copy after source mutation','strict finite and integer mask gates','three fully updated or zeroed slots','explicit geometry/frame/entity lease','resident full-zero HUD/disable writer','generation tombstone after destroy/rebuild','consumer-only source/link/context/exclusive program qualification','no new uniform payload for fallback/stock/failed/unknown/stale','bounded deferred lifecycle control cannot be overtaken','Quiesce producer stop plus consumer ACK before detach','reentrant callback pump cannot consume later Destroy mid-draw']
 report={'schema':'rrp-owned-light-transport-component-proof-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-engine-owned-pass-OFF','runtimeEnabled':False,'actualGame':False,'nativeQueueIntegrationProven':False,'physicalPhone':False,'TSANExecuted':False,'evidence':{'compiledHostAndThreeABI':bind(host_path),'nativeARMInstructions':bind(vm_path),'actualOwnedHostGPU':bind(gpu_path),'GPUBridgeBuild':bind(bridge_path),'sourcePolicy':bind(policy_path)},'sourceBinding':dict(sorted(bindings.items())),'artifactBinding':artifacts,'qualifiedControls':controls,'WindowsX64FixedSizes':sizes,'fixedCoreBytesWindowsX64':sum(sizes[n]for n in('GetSizeQueue','GetSizeProducer','GetSizeConsumer')),'GLSLUniformObjectCount':12,'GLSLFloatLanesPerDraw':42,'limits':['Own SPSC and own context program roles only, not a proven native RQ sidecar or Game integration.','Producer and consumer are separately owned single threads; the caller must not copy live queue/registry objects or invoke arbitrary external destruction inside callbacks.','Build callback is trusted integration code and must authenticate actual bytes/capabilities/GL_LINK_STATUS; packet source hashes alone are not shader/program ownership.','Source V4 point/spot policy uses controlled wide cones and intentionally differs from native kind1 energy; no double-add of existing native directional response is qualified.','Only the current actual IntelANGLE host driver, synthetic ARM instruction VMs and freestanding Windows concurrency are covered. No Android threading/GLES2 pipeline/device/real Game draw is tested here.','Component context epoch loss is tested without destroying the actual host EGL context; real context reset and native shader lifetime remain separate.','No physical-device FPS, allocator/resident-memory benchmark, new assets or production release is claimed.']}
 p=R/'component-proof.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'sourceFiles':len(bindings),'fixedCoreBytes':report['fixedCoreBytesWindowsX64'],'status':report['status']}))
if __name__=='__main__':main()
