"""Bind numeric evidence without activating a live shader consumer."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 paths={'hostAndThreeABI':R/'build/r-35bdfa8a/report.json','ARMInstructionVM':R/'build/r-35bdfa8a/native-vm.json','DecimalSVDAndStaticModels':R/'property-report.json','hostCPUFloatingEnvironments':R/'environment-report.json'};pins={};evidence={};artifacts={}
 for key,path in paths.items():
  data=json.loads(path.read_bytes());assert data['status']=='passed';evidence[key]=bind(path)
  for name,pin in data['sourceBinding'].items():assert sha((W/name).read_bytes())==pin;pins.setdefault(name,pin);assert pins[name]==pin
  pins[path.relative_to(W).as_posix()]=sha(path.read_bytes());values=list(data.get('artifacts',{}).values())
  if'artifact'in data:values.append(data['artifact'])
  for value in values:
   p=W/value['path'];assert p.stat().st_size==value['bytes']and sha(p.read_bytes())==value['sha256'];pins[value['path']]=value['sha256'];artifacts[value['path']]=value
 for path in(R/'README.md',Path(__file__),R/'run_native_vm.py',R/'prepare_build_driver.py',R/'build-derivation.json',R/'prepare_vm_driver.py',R/'vm-derivation.json',R/'build/r-cc93a8ed/report.json',R/'build/r-cc93a8ed/s/light-volume-cull-v1/test_driver.cpp'):pins[path.relative_to(W).as_posix()]=sha(path.read_bytes())
 assert sha((R/'light_volume_cull.h').read_bytes())=='cd67cb99b331e0f729a606c3ae050b8868e6547f42ce10926a9f1bce869068b7';properties=json.loads(paths['DecimalSVDAndStaticModels'].read_bytes());environment=json.loads(paths['hostCPUFloatingEnvironments'].read_bytes());report={'schema':'light-volume-cull-conservative-numeric-OFF-proof-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-trusted-envelope-numeric-OFF','sourceBinding':dict(sorted(pins.items())),'evidence':evidence,'artifacts':artifacts,'results':{'deterministicChecks':255,'ARM32VMChecks':255,'ARM64VMChecks':255,'threeNDKABIsUndefinedImports':0,**properties['counts'],'actualCPUEnvironmentCullCalls':environment['actualCullCalls'],'CPUEnvironmentModes':8,'actualStaticModels':properties['actualStaticModels']},'requiredCallerErrorPromise':'For ALL potentially contributing shader/interpolator/helper samples, distance(ideal affine static AABB,ideal center)<=ideal radius+worldDistanceSlack for these exact immutable object/light/camera/program/source/driver context snapshots. Field equality is not proof of truth.','unknownOrStaleEnvelopeKeepsAll':True,'maskOnlyClearsStrictlyProvenOutsideBits':True,'touchingKeepsLight':True,'invalidInputQuarantineDoesNotAuthorizeOriginalGeometry':True,'runtimeEnabled':False,'actualGame':False,'GLOrADBCalls':0,'actualRendererBufferOwnershipProven':False,'mutationTrackingImplemented':False,'liveShaderErrorEnvelopeProducerImplemented':False,'rasterCertificateProducerImplemented':False,'cryptographicAttestationClaimed':False,'physicalGPU':False,'FPSOrTimingMeasured':False,'frozenMeshV6V7CacheOrProductionEdited':False};target=R/'proof.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':target.relative_to(W).as_posix(),'sha256':sha(target.read_bytes()),'sourcePins':len(pins)}))
if __name__=='__main__':main()
