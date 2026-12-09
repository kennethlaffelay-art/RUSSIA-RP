"""Independent exact-runtime transfer plus source-bound skin/overlay integration."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
Q=Path(__file__).resolve().parent;G=Q.parents[1];W=G.parents[1]
OLD=W/'work/engine-perf-20261209';A=W/'work/engine-night-20261210/source-audit';REVIEW=W/'work/engine-night-20261210/sky-validation/skin-review'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 sources={};artifacts={};checks=0
 def pin(p,expected=None):
  nonlocal checks
  b=p.read_bytes();digest=sha(b);assert expected is None or digest==expected,(p,digest,expected);sources[p.relative_to(W).as_posix()]=digest;checks+=1;return b
 previous=OLD/'build/scene-build-report.json';current=G/'build/scene-build-report.json';old=json.loads(pin(previous,'1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479'));new=json.loads(pin(current,'50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629'));assert len(old['sourceSHA256'])==len(new['sourceSHA256'])==56 and set(old['sourceSHA256'])==set(new['sourceSHA256'])
 changed=[]
 for name,p in new['sourceSHA256'].items():
  before=pin(OLD/name,old['sourceSHA256'][name]);after=pin(G/name,p)
  if before!=after:changed.append(name)
 expected={'normal_math/normal_adapter.cpp','lighting/secondary-next/secondary_profiles.h','materials/material_bridge.cpp','build_scene.py'};assert set(changed)==expected and len(changed)==4
 for target,author,expectedsha in(('normal_math/normal_adapter.cpp','candidate-v3/normal_adapter.cpp','3a7d2fb6c9b6167008be754f3472cf3eeacb067a8cfd1bbc5ee733ed9b76e9e1'),('lighting/secondary-next/secondary_profiles.h','candidate-v3/secondary_profiles.h','53421b6870704b10d2012a79cd789ddeecd45bc99dab4e07cf2d76e41b29f5da')):assert pin(G/target,expectedsha)==pin(A/author,expectedsha)
 b=(G/'materials/material_bridge.cpp').read_bytes();assert b.count(b'2.4.6')==1 and b.replace(b'2.4.6',b'2.4.5')==(OLD/'materials/material_bridge.cpp').read_bytes()
 b=(G/'build_scene.py').read_bytes();assert b.count(b'isolated246')==1 and b.count(b",'skinCombinedNormalCorrectionPresent':True")==1;assert b.replace(b'isolated246',b'isolated245').replace(b",'skinCombinedNormalCorrectionPresent':True",b'')==(OLD/'build_scene.py').read_bytes()
 transfer=G/'provenance/runtime-transfer.json';t=json.loads(pin(transfer,'eba9ae8f7d01110295f053ca7982d7ab0d26258de1f29f1421f8613a1ee98ec5'));assert t['changedInputCount']==4 and not t['worldPointProducerEnabled']and not t['oldStagesChanged']and t['newUniformsOrVaryings']==0
 for row in t['sourceInputs']:assert row['baselineSHA256']==old['sourceSHA256'][row['path']]and row['candidateSHA256']==new['sourceSHA256'][row['path']]
 leaves=[('independentSkin',REVIEW/'skin-normal-independent-qualification.json','1933ec11f6ca342964dacfb4d0a2a30d7c694964b171e3286ffa16934afe7dc9'),('overlay76',A/'overlay76-equivalence.json','768cd346b037546e59cce3eaec8ba37c650dc4ce516871f43092f46105acfc59'),('fullCombinedHostGPU',A/'skin-full-overlay-gpu.json','676a4a235d6ca5d472804ff7039054f1513cd15b2c4ed74440588801f79ade9f')];data={}
 for key,p,digest in leaves:
  raw=pin(p,digest);d=json.loads(raw);assert d.get('passed',str(d.get('status','')).startswith('passed'))and not d.get('actualGame',False)
  if key=='overlay76':assert d['GLExecuted']is False and d['runtimeChanged']is False
  data[key]=d;artifacts[key]=bind(p)
  for n,h in d.get('sourceBinding',{}).items():pin(W/n,h)
 skin=data['independentSkin'];assert skin['independentSourceClosure']['checks']==743 and skin['independentSourceClosure']['allFourStageBytesEqualQualifiedV2'];assert skin['independentGPU']['captureDraws']==96 and skin['independentGPU']['allPositionTFBytesUnchanged']
 overlay=data['overlay76'];assert len(overlay['profiles'])==76 and all(r['newFingerprintAccepted']and r['overlayVertexEqualNewBaseline']and r['overlayFragmentByteExactToPublished244']for r in overlay['profiles']);assert not overlay['runtimeChanged']
 baseline=json.loads(pin(A/'baseline76-regeneration.json','418536eb07fb6bbba16824f47fd3230319bfed131420414610217403edc76e85'));oldoverlayPath=W/'work/engine-graphics-20261209/research/headlight-feasibility/secondary-manifest.json';oldoverlay=json.loads(pin(oldoverlayPath))
 for i,row in enumerate(overlay['profiles']):
  for label,binding in row['stages'].items():
   b=pin(W/binding['path'],binding['sha256']);assert len(b)==binding['bytes']
   if label=='candidate.vertex':assert sha(b)==baseline['candidateProfiles'][i]['stages']['baseline.vertex']['sha256']
   else:
    original=oldoverlay['profiles'][i]['stages'][label];p=oldoverlayPath.parent/original['file'];assert b==pin(p,original['sha256'])
  if i<20:
   for label,binding in row['stages'].items():original=oldoverlay['profiles'][i]['stages'][label];assert (W/binding['path']).read_bytes()==(oldoverlayPath.parent/original['file']).read_bytes()
 full=data['fullCombinedHostGPU'];assert len(full['profiles'])==76 and full['maxCombinedDifferenceByte']==0 and full['singularLegacyEntireRGBAExactChecks']==112
 for i,row in enumerate(full['profiles']):
  assert row['sameUniformAttributeMetadata']
  if i<20:assert row['staticShaderPairByteExact']
  else:
   assert row['activePrimarySecondaryReflectionFog']and len(row['cases'])==8
   for c in row['cases']:assert c['maxCombinedRGBDifferenceByte']==0 and c['alphaCoverageByteExact']
 artifacts.update(nativeBuild=bind(current),baselineBuild=bind(previous),runtimeTransfer=bind(transfer))
 expectedSO={'armeabi-v7a':'96e3345a49c1526fd21276b0298e921c25a29e2cc108b2daf3e0f9a9e0bdfa22','arm64-v8a':'54b73f62d56b4a25122c5ad9ce689b6586b998141933d80645d83a50684f395d','x86_64':'88902c45256af055b3463004a1f7851c584944ea17859d2e9cf554d15a2b8b3e'}
 for abi,row in new['artifacts'].items():
  p=G/row['file'];assert len(p.read_bytes())==row['bytes']and sha(p.read_bytes())==row['sha256']==expectedSO[abi];artifacts['nativeSO-'+abi]=bind(p);assert set(row['jniExports'])=={'Java_com_russiarp_scene_ShadowBridge_'+n for n in('disable','install','getStatsJSON')};assert set(row['needed'])=={'libEGL.so','libGLESv2.so','liblog.so','libdl.so','libm.so','libc.so'}and all(int(v,16)>=16384 for v in row['loadAlignment'])
 sources[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__).read_bytes())
 report={'schema':'rrp-graphics246-integration-independent-qualification-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),'scope':'Exact isolated246 native-source integration of qualified combined skin normal map plus regenerated secondary fingerprints; unchanged52native inputs and source-bound host GPU/geometry evidence.','sourceBinding':sources,'artifactBinding':artifacts,'checks':{'bindingChecks':checks,'nativeInputCount':56,'unchangedInputs':52,'changedInputs':4,'exactRootV3CPPAndSecondaryHeader':True,'diagnosticVersionOnlyBridgeChange':True,'buildScriptOnlyVersionAndMetadataChange':True,'exactStaticOverlayPairs':20,'secondaryProfiles':76,'allSecondaryFragmentsByteExactPublished244':True,'primary28Transfer':'Independent actualARM64pureC++exactsource closure','independentGeometryCaptures':96,'combinedHostVisibleRGBChannels':full['comparedVisibleRGBChannels'],'combinedHostMaxDifferenceByte':0,'combinedHostFallbackRGBAExactChecks':112},'changedSourcePaths':sorted(changed),'preservedFeatures':['Matte/prelit/car fragment lighting and secondary specular formulas.','245selectorCPUfastpath and existingnormal/shadow/sampler integration.','Static normal-helper output and all20staticsecondaryprogram pairs.','Existing fragment formulas, uniform/attribute/varying layouts, allsource gates and original fallback.'],'changedBehavior':'Recognized skinned programs use inverse transpose of object×locally-constant blended-bone position map. Collapsed/near-singular blends retain exact legacy normal route.','newUniforms':0,'newAttributes':0,'newVaryings':0,'newNativeJNIExports':0,'newWorldSkyHeadlightProducerEnabled':False,'actualGame':False,'physicalPhone':False,'physicalARMGPUVerified':False,'appInstallationVerified':False,'actualES2Driver':False,'actualAndroidDriver':False,'actualES3Driver':False,'hostGPUQualified':True,'limits':['This leaf binds native source integration and host shader evidence. Separate246ABI and Androidskinpixel leaves qualify their own Android software scopes.','Static full/compatAPKpayload/signature/cache checks belong to the separate APK seal; this leaf does not install or exercise fullGameclient.','Normal correction assumes locally constant skin weights; spatial weight derivatives, remeshing, animation quality and actualGameFPS/heat are not proven.','Vertex arithmetic cost increases; no FPS gain is claimed. Near-singular fallback deliberately preserves old behavior rather than constructing an inverse.','White1x1environment/diffuse textures in combinedhostoracle isolate activeFresnel/specular/fog/alpha math, not authoredreflectiontexturefrequency.','New sky/point/spot owned-pass and SPSC research remainOFFand are not linked by any of the four changed native inputs.']}
 for n,h in sources.items():assert sha((W/n).read_bytes())==h
 target=Q/'graphics246-integration-independent-qualification.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':'passed','checks':checks,'sourceBindings':len(sources),'artifactBindings':len(artifacts),'canonical':target.relative_to(W).as_posix(),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
