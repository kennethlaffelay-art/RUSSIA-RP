"""Pin completed engine/recovery results; remote tail publication follows."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(name,expected=None):
 p=N/name;actual=sha(p)
 if expected:assert actual==expected
 return {'path':p.relative_to(W).as_posix(),'sha256':actual}
status=json.loads((N/'status.json').read_bytes());assert len(status['completed'])==22
for row in status['completed'].values():assert sha(W/row['path'])==row['sha256']
build=json.loads((R/'recovered-build-c66b3818.json').read_bytes());assert build['status']=='passed'and build['nativeArtifactsByteIdentical']==18 and build['restoredOriginalFilesUnchanged']==5571
status.update(updatedUTC=datetime.now(timezone.utc).isoformat(),phase='engine_source_and_recovered_build_qualified_final_publication',sourceStageComplete=True,actualGameVerified=False,physicalPhoneVerified=False,ongoing=['Publish and verify the authenticated recovery/verification tail'])
status['recovery']={'mainSourceCheckpoint':pin('recovery/checkpoint-c66b3818-git-proof.json'),'mainCipherSHA256':'ffe3c257a8674fc3523e52daf4b01b46cddbdbb7e301a1c6c5a1e92624ca2cc7','twoLayerCopyPeer':pin('recovery/composition-peer-v4/peer-review-v2.json','372d1067b5462fd78df030d7ed9eb9051445fd1559d686fcb0d76f6202ea0d0e'),'recoveredNativeBuild':pin('recovery/recovered-build-c66b3818.json'),'recoveredBuildAndPortablePeer':pin('recovery/composition-peer-v4/rebuild-peer.json','cefac4834c5575c2061af96d71e8358475b11ff1f27256e385b03477ecf5343a'),'portableHelper':pin('recovery/combine_checkpoint_v6.py','9d5d9bc185bb70ab14752534eb389d8ed56ceae6b605b75c92836565776dbe5f'),'extractorPeer':pin('recovery/extraction-peer-v2.json','694f17cf6741424bdcf53aa3373df34b145760e6ac26f1ed711a62b0b231bcdc'),'currentOriginDependencyAliases':2029,'historicalBundledAliasRebindings':1,'historicalDependencyBodiesPreserved':2030,'currentCompletedProofWorkspacePins':1852,'restoredSourceFiles':5571,'nativeComponentArtifactsByteIdentical':18,'closedGameBodiesRemainExternal':True}
(N/'status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'sourceStageComplete':True,'nativeArtifactsFromRecoveredSources':18,'finalPublicationPending':True}))
