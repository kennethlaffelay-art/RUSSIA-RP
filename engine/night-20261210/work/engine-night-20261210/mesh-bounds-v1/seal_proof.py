"""Bind independently checked static buffers; no rebuild/runtime activation."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 paths={'build':R/'build/r-e499c10b/report.json','nativeARMVM':R/'build/r-e499c10b/native-vm.json','propertiesAndStaticModels':R/'property-report.json','indexAndBudgetEdges':R/'edge-report.json'};pins={};evidence={}
 for key,path in paths.items():
  data=json.loads(path.read_bytes());assert data['status']=='passed';evidence[key]=bind(path)
  for name,pin in data['sourceBinding'].items():assert sha((W/name).read_bytes())==pin;(pins.setdefault(name,pin));assert pins[name]==pin
  pins[path.relative_to(W).as_posix()]=sha(path.read_bytes())
  for artifact in(data.get('artifacts',{}).values()):
   p=W/artifact['path'];assert p.stat().st_size==artifact['bytes']and sha(p.read_bytes())==artifact['sha256'];pins[artifact['path']]=artifact['sha256']
 for path in(R/'README.md',Path(__file__),R/'run_native_vm.py',R/'history-edge-v1/test_edges.py',R/'history-edge-v1/finding.json',W/'work/engine-skin-20261210/materials/sha256.h'):
  pins[path.relative_to(W).as_posix()]=sha(path.read_bytes())
 properties=json.loads(paths['propertiesAndStaticModels'].read_bytes());build=json.loads(paths['build'].read_bytes());assert build['deterministic']['checks']==268 and len(properties['actualStaticModels'])==2
 report={'schema':'owned-static-mesh-bounds-OFF-proof-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-owned-static-span-parser-OFF','evidence':evidence,'sourceBinding':dict(sorted(pins.items())),'results':{'deterministicChecks':268,'ARM32VMChecks':268,'ARM64VMChecks':268,'threeNDKABIsUndefinedImports':0,**properties['counts'],'realStaticModels':properties['actualStaticModels'],'fullSHA256Bytes':32,'maxSpanBytes':64*1024**2,'maxReferencedPositions':2**20,'resultBytes':88},'callerPrerequisites':['Genuinely readable and owned immutable allocations whose full declared lengths are accurate; no concurrent mutation.','Actual renderer buffer capture/revision lease generation and immutable Result provenance remain caller responsibilities.','Only static uncompressed binary32 local geometry; no undeformed skin claimed to bound a deformed pose.','Frozen Range549e native matrix/material/raster/camera/program/draw contracts remain separate; this computation supplies only referenced local bounds and semantic SHA.'],'runtimeEnabled':False,'actualGame':False,'GLOrADBCalls':0,'actualRendererBufferOwnershipProven':False,'mutationTrackingImplemented':False,'rasterCertificateProducerImplemented':False,'cryptographicAttestationClaimed':False,'physicalGPU':False,'FPSOrTimingMeasured':False,'frozenV6V7CacheOrProductionEdited':False};target=R/'proof.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':target.relative_to(W).as_posix(),'sha256':sha(target.read_bytes()),'sourcePins':len(pins)}))
if __name__=='__main__':main()
