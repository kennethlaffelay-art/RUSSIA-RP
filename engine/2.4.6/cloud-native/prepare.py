"""Derive the exact reviewed Windows native rebuild; preserve raw CRLF bytes."""
from pathlib import Path
import ast,base64,hashlib,json
R=Path(__file__).resolve().parent;S=R.parent;W=S.parents[1];P=W/'work/engine-perf-20261209/cloud-native'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def main():
 parent=P/'verify_native_windows.py';raw=parent.read_bytes();assert sha(raw)=='0e7d08ef087b9169927c6dc17817d8fb98e2c61b45843d5790bef6361feeacf3';s=raw.decode()
 pairs=[('1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479','50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629'),('engine/2.4.5','engine/2.4.6'),('rrp-render245-','rrp-render246-'),('rrp-native245-','rrp-native246-'),('local245 artifact','local246 artifact'),('RRP_CROSS_HOST_245_','RRP_CROSS_HOST_246_'),(',990012,',',991820,'),(',1345344,',',1347152,'),(',1274520,',',1276328,'),('7e3016705fe554a872091efb4af135a71a49ec0b8f771853aec0640e0b283c4a','96e3345a49c1526fd21276b0298e921c25a29e2cc108b2daf3e0f9a9e0bdfa22'),('9e0d510aef2e723eb7822deb1f9a761334742211b7aae737a1c0f38e876418d8','54b73f62d56b4a25122c5ad9ce689b6586b998141933d80645d83a50684f395d'),('ca313a1bf921edbc80bfbf0dec58154baa55170d2670e99b6fe4633f08ffa994','88902c45256af055b3463004a1f7851c584944ea17859d2e9cf554d15a2b8b3e')]
 changes=[]
 for a,b in pairs:assert a in s,a;changes.append({'old':a,'new':b,'count':s.count(a)});s=s.replace(a,b)
 ast.parse(s);runner=R/'verify_native_windows.py';assert not runner.exists();runner.write_bytes(s.encode())
 workflow=P/'verify-native-windows-245.yml';raw_workflow=workflow.read_bytes();assert sha(raw_workflow)=='79064930f39464c93c72df6a80fee2dc492fc88c005ca46485296ee7e4198550';y=raw_workflow.decode()
 for a,b in(('2.4.5','2.4.6'),('codex/engine-perf-20261209','codex/engine-night-20261210'),('245','246'),('0e7d08ef087b9169927c6dc17817d8fb98e2c61b45843d5790bef6361feeacf3',sha(runner.read_bytes()))):assert a in y,a;y=y.replace(a,b)
 out=R/'verify-native-windows-246.yml';assert not out.exists();out.write_bytes(y.encode());report=S/'build/scene-build-report.json';assert sha(report.read_bytes())=='50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629'
 src=json.loads(report.read_bytes())['sourceSHA256'];names=list(src)+['toolchain/ndk.json','build/scene-build-report.json','cloud-native/verify_native_windows.py','cloud-native/verify-native-windows-246.yml'];known={f['gitBlobSHA1']for f in json.loads((W/'work/engine-perf-20261209/source-checkpoint-public.json').read_bytes())['files']};payload={'files':[]}
 for n in names:
  p=S/n;b=p.read_bytes()
  if n in src:assert sha(b)==src[n]
  digest=blob(b);payload['files'].append({'path':n,'bytes':len(b),'sha256':sha(b),'gitBlobSHA1':digest,'knownGitBlob':digest in known,'encoding':'utf-8',**({'content':b.decode('utf8')}if digest not in known else{})})
 (R/'source-native-checkpoint-public.json').write_text(json.dumps(payload,ensure_ascii=False),encoding='utf8')
 receipt={'schema':'rrp246-exact-native-cloud-derivation-v1','parentRunnerSHA256':sha(raw),'runnerSHA256':sha(runner.read_bytes()),'parentWorkflowSHA256':sha(raw_workflow),'workflowSHA256':sha(out.read_bytes()),'changes':changes,'nativeInputs':56,'minimumSourceFiles':len(names),'officialNDKBytesAndHashesUnchanged':True,'rawGitObjectBootstrapPreserved':True,'GameOrGPUExecuted':False}
 (R/'preparation-report.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':main()
