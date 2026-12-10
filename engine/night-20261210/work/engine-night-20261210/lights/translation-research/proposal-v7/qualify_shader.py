"""Bind existing independent V7 shader proofs without widening their scopes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parents[2];W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path,expected):
 p=W/path;raw=p.read_bytes();assert sha(raw)==expected;return {'path':path,'bytes':len(raw),'sha256':expected}
bindings={
 'semanticManifest':('work/engine-night-20261210/lights/translation-research/proposal-v7/relative-light-v7-manifest-v2.json','0718951f0b5c783393330c03787ad07af6d892f3894f7a99f65dd3bda5b9e8fa'),
 'sourceManifestAtHostTest':('work/engine-night-20261210/lights/translation-research/proposal-v7/relative-light-v7-manifest.json','4025abf1ad1b340a59084abaa283c59e648d8be54f6cb3640eb3cf8ebbabdacf'),
 'hostGPU':('work/engine-night-20261210/lights/translation-research/proposal-v7/host-qualification.json','3fa21246877ac2e390e0f4aa521e73b9bc679561ca2bc7c4a46f0e7fd763d3a4'),
 'sourcePolicyAndCost':('work/engine-night-20261210/lights/translation-research/proposal-v7/source-policy-cost.json','a372407a5e65f362167fc2993c9f66588bcfc115be8f943dd02d9a6571914869'),
 'hostIndependentPeer':('work/engine-night-20261210/sky-validation/v7-review/peer-review.json','9854f2b63c44e4d82811b2888e70c9eb579f7ff927ff168dde14cdca9717d4ad'),
 'AndroidBuild':('work/engine-night-20261210/lights/translation-research/proposal-v7/android/build-report.json','b55df4cf4897bbb615d710ba9e6aa5bf9458da030115f9e4b3eab695cbff2db2'),
 'AndroidExecution':('work/engine-night-20261210/lights/translation-research/proposal-v7/android/result-2985015c5242/execution-receipt.json','be144491cee8ef1a2dc5fbe0132f34fafcdd5c1b642bb127083ad6aa6570c69d'),
 'AndroidIndependentPeer':('work/engine-night-20261210/sky-validation/v7-android-review/peer-review.json','8db6d9d73e6d57eb4102510652125b3d2fe7248f5a267b2fde93dcf94ce85057')}
def main():
 evidence={name:pin(*pair)for name,pair in bindings.items()};manifest=json.loads((W/evidence['semanticManifest']['path']).read_bytes());v1=json.loads((W/evidence['sourceManifestAtHostTest']['path']).read_bytes());assert manifest['profiles']==v1['profiles']and manifest['historicalV6CoordinateMetadataIsActiveContract']is False and manifest['runtimeEnabled']is False
 sources={}
 for row in manifest['profiles']:
  for stage,b in row['candidate'].items():
   raw=(W/b['path']).read_bytes();assert sha(raw)==b['sha256']and len(raw)==b['bytes'];sources[b['path']]=b['sha256']
 assert len(manifest['profiles'])==12 and len(sources)==24
 host=json.loads((W/evidence['hostGPU']['path']).read_bytes());execution=json.loads((W/evidence['AndroidExecution']['path']).read_bytes());ap=W/'work/engine-night-20261210/lights/translation-research/proposal-v7/android/result-2985015c5242/report.json';assert sha(ap.read_bytes())==execution['actualReportSHA256'];android=json.loads(ap.read_bytes())
 assert host['status']=='passed'and execution['status']=='passed'and android['passed']and android['draws']==4356 and android['profiles']==12 and host['caseCountPerProfile']==android['casesPerProfile']==121
 assert host['RGBToleranceByteUnchanged']==android['RGBToleranceByte']==3 and host['alphaOracleToleranceByteUnchanged']==android['alphaOracleToleranceByte']==1.1
 assert host['V7MaxRGBErrorByte']<=3 and android['V7MaxRGBErrorByte']<=3 and len(android['records'])==1452
 result={'schema':'rrp-v7-scoped-shader-qualification-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-host-and-software-Android-OFF-shaders','runtimeEnabled':False,'production246Changed':False,'physicalARMGameVerified':False,'actualGameFrameVerified':False,'evidence':evidence,'sourceBinding':{**sources,Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())},'profiles':12,'casesPerProfile':121,'host':{'renderer':host['renderer'],'maxRGBErrorByte':host['V7MaxRGBErrorByte'],'wholeImageAlphaExact':host['wholeImageAlphaExactChecks'],'nativeOffPairedRGBAExact':host['nativeOffRGBAExactChecks'],'smallPointRescueWitnesses':host['smallSinglePointRescueWitnesses']},'Android':{'renderer':android['renderer'],'actualGLVersion':android['actualGLVersion'],'maxReportedRGBErrorByte':android['V7MaxRGBErrorByte'],'checks':android['checks'],'draws':4356,'wholeImageAlphaExact':android['wholeImageAlphaExactChecks'],'nativeOffPairedRGBAExact':android['nativeOffRGBAExactChecks'],'smallPointRescueWitnesses':android['smallSinglePointRescueWitnesses'],'directQueriedUniformLayout':{'objects':14,'floatLanes':48},'nativeConsumerExecutedInThisFixture':False,'canonicalWorkspacePinsUnchanged':1278},'staticHostCompilerCostVsV6':{'all12VertexSlotDelta':-1,'all12FragmentSlotDelta':-66,'varyingVectorDelta':-1,'mobileISAOrTimingOrFPSMeasured':False},'limits':['V7 all-relative point output intentionally supersedes V6 absolute point-byte identity. Both old raw source and discrepancies remain retained.','Shader fixture uploads queried uniforms directly. Native queue/snapshot/backend/cache execution belongs to separately bound combined component evidence.','Actual host Intel ANGLE and software Android SwiftShader only; no physical Mali/Adreno/Game performance or runtime source capture is established.','Source/range/camera/material prerequisites, truthful mesh/raster certificates and independent private program ownership remain mandatory for future live integration.']}
 out=R/'QUALIFICATION.json';assert not out.exists();out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(out.read_bytes()),'sourcePairs':12,'proofs':len(evidence),'runtimeEnabled':False}))
if __name__=='__main__':main()
