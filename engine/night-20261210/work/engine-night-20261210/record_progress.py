"""Update only root-owned work status; preserve all qualification snapshots."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[1];SKIN=W/'work/engine-skin-20261210'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def proof(p,expected):assert p.is_file()and sha(p)==expected;return {'path':p.relative_to(W).as_posix(),'sha256':expected}
status=json.loads((R/'status.json').read_bytes())
status.update(updatedUTC=datetime.now(timezone.utc).isoformat(),baseVersion='2.4.6',baseRelease='https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/tag/russia-rp-v2.4.6',phase='qualified_OFF_world_light_backend_mesh_bounds_and_conservative_culling',actualGameVerified=False,physicalPhoneVerified=False)
status['completed']={
 'public246All17HTTPSBodiesVerified':proof(SKIN/'validation/reviews/qa-aggregate-peer/public246/public246-independent-review.json','9f621fc9c9fc905ca7dbd4a5dce8e111d358788a391c5b704c179f0fa7005edf'),
 'ownAndroidPackageUpdateChainPeer':proof(R/'sky-validation/install-review/peer-review.json','66d586ba05cd2e0d7d380503a2b5cd4a739cc397ca02a3304283d3f93ff908c8'),
 'realSkinControlledGPUComparison':proof(R/'skin-real-assets/gpu-results-v3/comparison-report.json','00c295eb88393bbdf1ba5723db53f5211d39f962056db627069666ac85534140'),
 'realSkinIndependentPeer':proof(R/'sky-validation/real-skin-review/peer-review.json','7491e81050aee12cc3c60f64e845f1a81b9bab9838bf08603136d753821fe5af'),
 'typedV6OFFComponent':proof(R/'light-transport-v6/component-proof.json','6fa65f8ee2bd4f9ab8591ea0c35be4aa773a9848a6f1e1a24f1c19873249824b'),
 'legacyMipReadOnlyContract':proof(R/'source-audit/legacy-mip-contract/compatibility-contract.json','5cafd7fcaaf6065ca86a71b7c40497f2af8674e7335fe13da872d992afc3dea8'),
 'relativePointSpotV7Shader':proof(R/'lights/translation-research/proposal-v7/QUALIFICATION.json','1410f7975437579876d054ab70d5306222332ce066fd7b6abef74c61bc0f526c'),
 'uniformUploadCache':proof(R/'uniform-cache-v1/cache-proof.json','3f3a06995378d8b72215d6374c79ee573b9c3c9babf7e68fdd278883cd78f839'),
 'V7BackendWithCache':proof(R/'light-transport-v7/combined-proof.json','1b87f6fbcd8cb69962b8be9516aae4ad475ecadad8328f956057ba57eb2790bb'),
 'cloudV7AndCacheReproductionPeer':proof(R/'sky-validation/cloud-components-review/peer-review.json','476067a79a17a466145928d21e7c027cf9c4d420129ee6c1adb5cef1f33615ce'),
 'computedStaticMeshBounds':proof(R/'mesh-bounds-v1/proof.json','cc276d23039fb418d989f557faf1ae08d1e8f38078eec8677060a80f4a534158'),
 'computedStaticMeshBoundsPeer':proof(R/'sky-validation/mesh-bounds-review/peer-review.json','f316e4a5fa5404606d4dd7b246ce184709a3a1929536eb7ac313c2647cd05994'),
 'conservativeLightVolumeCulling':proof(R/'light-volume-cull-v1/proof.json','7fc6ecb2fe9d31f6b47f27bb4fb9a4b70c42af6e25d6884018579086ebb1f34d'),
 'conservativeLightVolumeCullingPeer':proof(R/'sky-validation/light-volume-cull-review/peer-review.json','d8b0088165c8a7384ced0320359e5d7a6b5e1a6b8442dd6f178d5e3155ab9087'),
 'controlledMeshToBackendAndroid':proof(R/'mesh-backend-lab/mesh-backend-proof.json','2e033dcb142fc20048c750fdd18fc5f6d1881e1fb783d09cde120a83ea1e1c76'),
 'controlledMeshToBackendIndependentPeer':proof(R/'sky-validation/mesh-backend-review/peer-review.json','8a1651c5086d034243e04351d7902d290eeab0d08d1ccbf610815872ee05ac01'),
 'cloudGeometryReproductionPeer':proof(R/'sky-validation/cloud-geometry-review/peer-review.json','169c018b171c63f2ddffd5849c46fc16b80488b3bcabc932c600091c9ee3d0cd'),
 'CPUModelCullMeshBackend':proof(R/'cull-mesh-backend-lab/proof.json','e5c0f216f246de6a1b8d6abf56ec59b65bd12616c64000a8f9b76affc5cd387c'),
 'CPUModelCullMeshBackendIndependentPeer':proof(R/'sky-validation/cull-mesh-backend-review/peer-review.json','93bdbf2cef0822ba303cf38993911b877136537b23593320e7ff51ea6b04ea41'),
 'actualNativeProducerStaticMap':proof(R/'source-audit/live-producer-map/integration-map.json','4489e0f1e8ba3fe1f41789b4357b3a88e10c35a2edc79bf30582d9d0dc5558a6'),
 'cloudCPUModelCompositionPeer':proof(R/'sky-validation/cloud-cull-review/peer-review.json','7dccc8e55b8f121d010874ec8ebe83ab1ed94c2282ad88b1b8422fd6a3a711d9'),
 'actualNativeProducerStaticMapIndependentPeer':proof(R/'sky-validation/live-producer-review/peer-review.json','f4b5ce1db26a1cce9616f924a67c642d11da8edf94829d5f99b38bda925d92bc')}
status['ongoing']=['Final complete source snapshot, actual restore and build verification from recovered sources']
closing=R/'android-lab/shutdown-receipt.json'
if closing.exists():
 report=json.loads(closing.read_bytes());assert report['status']=='passed-owned-only-orderly-shutdown'and report['canonicalInputsVerified']==1278 and report['ownedPortsClosed']==[5062,5610,5611]and report['configurationUnchanged']and report['mainClientStoppedAndNeverLaunchedBefore']
 status['ownedQALaboratoryClosed']={'path':closing.relative_to(W).as_posix(),'sha256':sha(closing),'completedUTC':report['completedUTC'],'configurationUnchanged':True,'userDevicesChanged':False}
status['runtimeScopes']={'published246':'Skin/object normal correction only; existing qualified244/245 features preserved','newLightingV7CacheMeshCull':'OFF experimental source components and controlled fixtures; not added to published246','performance':'Reduced measured upload callback counts and ANGLE static instructions; physical-phone FPS not measured','geometry':'Computed immutable owned CPU buffers in controlled upload fixtures; no universal live Game ownership attestation'}
(R/'status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
pub=json.loads((SKIN/'publication-status.json').read_bytes());pub['independentPublicHTTPSVerification']=status['completed']['public246All17HTTPSBodiesVerified'];pub['supplementaryOwnedAndroidPackageInstallPeer']=status['completed']['ownAndroidPackageUpdateChainPeer'];pub['canonicalQASnapshotUnchanged']=sha(SKIN/'qa.json')=='6fec5c85b7b9005e66a3151fa15a0e57aa0a4bd1c1bcfc807ccb4ba5c5d2acbd';assert pub['canonicalQASnapshotUnchanged'];(SKIN/'publication-status.json').write_text(json.dumps(pub,indent=2)+'\n')
print(json.dumps({'updated':True,'proofsPinned':len(status['completed']),'physicalGameVerified':False}))
