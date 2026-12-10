"""Reuse only content IDs from already pushed, verified source checkpoints."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent
target=N/'known-git-blobs.json';known=set(json.loads(target.read_bytes())['gitBlobSHA1']);inputs=[]
for p in(N/'source-checkpoint-public.json',N/'cloud-native/source-minimal-public.json',N/'cloud-geometry/source-minimal-public.json',N/'cloud-cull/source-minimal-public.json'):
 data=p.read_bytes();doc=json.loads(data);assert isinstance(doc['files'],list)
 for row in doc['files']:known.add(row['gitBlobSHA1'])
 inputs.append({'path':p.name,'sha256':hashlib.sha256(data).hexdigest(),'files':len(doc['files'])})
p=N/'cloud-native/workflow-v2-public.json';wf=json.loads(p.read_bytes());known.add(wf['gitBlobSHA1']);assert all(len(k)==40 and all(c in'0123456789abcdef'for c in k)for k in known)
target.write_text(json.dumps({'gitBlobSHA1':sorted(known)})+'\n')
checkpoint=json.loads((R/'checkpoint-edf189a2-git-proof.json').read_bytes());assert checkpoint['passed']and checkpoint['expected']==2733 and checkpoint['matched']==2733
geometry=json.loads((N/'cloud-geometry/source-git-checkpoint.json').read_bytes());assert geometry['passed']and geometry['exactBlobsVerified']==27
cull=json.loads((N/'cloud-cull/source-git-checkpoint.json').read_bytes());assert cull['passed']and cull['compileInputsUpserted']==20 and cull['allMergedBlobsVerified']
(R/'known-git-refresh.json').write_text(json.dumps({'schema':'rrp-night-known-Git-content-refresh-v4','inputs':inputs,'uniqueBlobs':len(known),'sourceCheckpointCommit':checkpoint['commit'],'componentsCommit':'6e251e646fc1125327df2ebd83c463e1c372a282','workflowFixCommit':'1cb2bc8f57a39b1992ac640cf6db7b09c42520cb','geometryCommit':geometry['commit'],'cullCompositionCommit':cull['commit']},indent=2)+'\n');print(json.dumps({'knownBlobs':len(known)}))
