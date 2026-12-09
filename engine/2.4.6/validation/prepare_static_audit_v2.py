"""Preserve the superseded self-log bundle; rerun with explicit tool-log registry."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json
R=Path(__file__).resolve().parent;S=R.parent;Q=R/'qualification'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=Q/'verify_apk246_static.py';raw=parent.read_bytes();s=raw.decode();before=Q/'apk246-static-independent-qualification.json';old=before.read_bytes();assert sha(old)=='098b5c771ec38f63a57fb3ad0e0f13a4bbd27958eeaf70c04d508e02dba2befc'
 drift=R/'apk246-static/verification.stdout.txt';summary=drift.read_bytes();assert len(summary)==503 and sha(summary)=='c63a45553c3df6ef79d7462ed65f3a6c3c6f1fdc7c9479765617296baab484cc'
 changes=[]
 for a,b in(("LOG=R/'validation/apk246-static'","LOG=R/'validation/apk246-static-v2'"),("CHUNK=1024*1024","CHUNK=1024*1024\nTOOL_LOGS=[]"),("(LOG/name).write_text(text,'utf8')","(LOG/name).write_text(text,'utf8')\n    TOOL_LOGS.append(LOG/name)"),("for path in sorted(LOG.glob('*.txt')):","for path in sorted(set(TOOL_LOGS)):")):
  assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b);changes.append({'old':a,'new':b})
 ast.parse(s);out=Q/'verify_apk246_static_v2.py';assert not out.exists();out.write_bytes(s.encode())
 history=R/'apk246-static-history';history.mkdir(exist_ok=True);saved=history/'qualification-098b5c77-self-log-drift.json';assert not saved.exists();assert before.resolve().is_relative_to(S.resolve())and saved.resolve().is_relative_to(S.resolve());before.rename(saved);assert saved.read_bytes()==old and not before.exists()
 (history/'verification-post-seal-summary.txt').write_bytes(summary)
 repair={'schema':'rrp246-static-evidence-self-log-repair-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'rerun-required','oldCanonicalSHA256':sha(old),'oldCanonicalPreservedAt':saved.relative_to(S).as_posix(),'observedPostSealStdoutSHA256':sha(summary),'observedPostSealStdoutBytes':len(summary),'oldArtifactBindingExpectedEmpty':True,'emptyLogFabricatedOrRestored':False,'originalVerifierUnchanged':True,'parentVerifierSHA256':sha(raw),'newVerifierSHA256':sha(out.read_bytes()),'changes':changes,'reason':'Old wildcard collected the outer redirected stdout before the process finished. The actual static checks passed, but that artifact binding drifted. New verifier records only logs it explicitly wrote from official tool calls.','APKsChanged':False,'signatureKeyRead':False,'newCanonicalPending':True}
 (history/'repair-receipt.json').write_text(json.dumps(repair,indent=2)+'\n');print(json.dumps({'newVerifierSHA256':sha(out.read_bytes()),'oldEvidencePreserved':True,'emptyLogFabricated':False}))
if __name__=='__main__':main()
