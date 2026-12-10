"""Preserve checkout failure; avoid materializing deep proof fixture paths."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
old=R/'verify-components-night.yml';raw=old.read_bytes();assert sha(raw)=='732a39651bbdd0128a43b3b78eb824c0732f66750abc59ae8debdbc8e94b22c0';s=raw.decode('utf8')
a='    steps:\n      - uses: actions/checkout@';b="    steps:\n      - name: Allow long paths in this disposable Windows runner\n        run: git config --global core.longpaths true\n      - uses: actions/checkout@";assert s.count(a)==1;s=s.replace(a,b)
a='          persist-credentials: false\n';b='          persist-credentials: false\n          sparse-checkout: |\n            .github\n          sparse-checkout-cone-mode: true\n';assert s.count(a)==1;s=s.replace(a,b)
p=R/'verify-components-night-v2.yml';assert not p.exists();p.write_bytes(s.encode('utf8'))
(R/'workflow-v2-derivation.json').write_text(json.dumps({'schema':'rrp-night-components-checkout-fix-v1','parentWorkflowSHA256':sha(raw),'workflowSHA256':sha(p.read_bytes()),'failedRun':48438362886,'failedJob':148783102585,'cause':'Checkout attempted a393-character recovery test fixture path with default Windows Git path handling, before compiler/NDK/bootstrap ran.','change':'Enable long paths in the disposable runner and check out only.github; source compiler inputs still come from exact pinned Git objects, never normalized checkout bytes.','compilerHelperChanged':False,'manifestSHA256':'b7ceb9744ae17a85a7a05c285c26efec5524e724b7226eeb1352713e0ca31840','nativeExpectedHashesChanged':False},indent=2)+'\n')
payload={'path':'.github/workflows/verify-components-night.yml','bytes':p.stat().st_size,'gitBlobSHA1':hashlib.sha1(b'blob '+str(p.stat().st_size).encode()+b'\0'+p.read_bytes()).hexdigest(),'content':s};(R/'workflow-v2-public.json').write_text(json.dumps(payload));print(json.dumps(payload))
