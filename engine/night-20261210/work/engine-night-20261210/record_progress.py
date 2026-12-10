"""Update only root-owned work status; preserve all qualification snapshots."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[1];SKIN=W/'work/engine-skin-20261210'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def proof(p,expected):assert p.is_file()and sha(p)==expected;return {'path':p.relative_to(W).as_posix(),'sha256':expected}
status=json.loads((R/'status.json').read_bytes())
status.update(updatedUTC=datetime.now(timezone.utc).isoformat(),baseVersion='2.4.6',baseRelease='https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/tag/russia-rp-v2.4.6',phase='qualified_relative_light_transport_and_uniform_optimization',actualGameVerified=False,physicalPhoneVerified=False)
status['completed']={
 'public246All17HTTPSBodiesVerified':proof(SKIN/'validation/reviews/qa-aggregate-peer/public246/public246-independent-review.json','9f621fc9c9fc905ca7dbd4a5dce8e111d358788a391c5b704c179f0fa7005edf'),
 'ownAndroidPackageUpdateChainPeer':proof(R/'sky-validation/install-review/peer-review.json','66d586ba05cd2e0d7d380503a2b5cd4a739cc397ca02a3304283d3f93ff908c8'),
 'realSkinControlledGPUComparison':proof(R/'skin-real-assets/gpu-results-v3/comparison-report.json','00c295eb88393bbdf1ba5723db53f5211d39f962056db627069666ac85534140'),
 'realSkinIndependentPeer':proof(R/'sky-validation/real-skin-review/peer-review.json','7491e81050aee12cc3c60f64e845f1a81b9bab9838bf08603136d753821fe5af'),
 'typedV6OFFComponent':proof(R/'light-transport-v6/component-proof.json','6fa65f8ee2bd4f9ab8591ea0c35be4aa773a9848a6f1e1a24f1c19873249824b'),
 'legacyMipReadOnlyContract':proof(R/'source-audit/legacy-mip-contract/compatibility-contract.json','5cafd7fcaaf6065ca86a71b7c40497f2af8674e7335fe13da872d992afc3dea8')}
status['ongoing']=['OFF V7 common relative point/spot path and reduced varying/normal duplication','OFF private-owner uniform upload cache; no performance/FPS claim before qualification']
(R/'status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
pub=json.loads((SKIN/'publication-status.json').read_bytes());pub['independentPublicHTTPSVerification']=status['completed']['public246All17HTTPSBodiesVerified'];pub['supplementaryOwnedAndroidPackageInstallPeer']=status['completed']['ownAndroidPackageUpdateChainPeer'];pub['canonicalQASnapshotUnchanged']=sha(SKIN/'qa.json')=='6fec5c85b7b9005e66a3151fa15a0e57aa0a4bd1c1bcfc807ccb4ba5c5d2acbd';assert pub['canonicalQASnapshotUnchanged'];(SKIN/'publication-status.json').write_text(json.dumps(pub,indent=2)+'\n')
print(json.dumps({'updated':True,'proofsPinned':len(status['completed']),'physicalGameVerified':False}))
