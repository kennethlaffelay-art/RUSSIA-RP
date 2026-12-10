"""Reuse only content IDs from already pushed, verified source checkpoints."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent
target=N/'known-git-blobs.json';known=set(json.loads(target.read_bytes())['gitBlobSHA1']);inputs=[]
for p in(N/'source-checkpoint-public.json',N/'cloud-native/source-minimal-public.json'):
 data=p.read_bytes();doc=json.loads(data);assert isinstance(doc['files'],list)
 for row in doc['files']:known.add(row['gitBlobSHA1'])
 inputs.append({'path':p.name,'sha256':hashlib.sha256(data).hexdigest(),'files':len(doc['files'])})
p=N/'cloud-native/workflow-v2-public.json';wf=json.loads(p.read_bytes());known.add(wf['gitBlobSHA1']);assert all(len(k)==40 and all(c in'0123456789abcdef'for c in k)for k in known)
target.write_text(json.dumps({'gitBlobSHA1':sorted(known)})+'\n')
(R/'known-git-refresh.json').write_text(json.dumps({'schema':'rrp-night-known-Git-content-refresh-v1','inputs':inputs,'uniqueBlobs':len(known),'sourceCheckpointCommit':'85864bf313038fe1971650a7af631827ba5c599e','componentsCommit':'6e251e646fc1125327df2ebd83c463e1c372a282','workflowFixCommit':'1cb2bc8f57a39b1992ac640cf6db7b09c42520cb'},indent=2)+'\n');print(json.dumps({'knownBlobs':len(known)}))
