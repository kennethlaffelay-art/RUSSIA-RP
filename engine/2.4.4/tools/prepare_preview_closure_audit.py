"""Derive an additional recovery audit; preserve the original84-dependency audit."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1]
p=R/'validation/recovery/audit_closure.py';receipt=json.loads((p.parent/'recovery-closure.json').read_text('utf8'))
raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==receipt['auditSource']['sha256']
s=raw.decode('utf8')
a='  if p.suffix not in ext and not binary and not image and not lab:continue'
b="  preview_input=tuple(rel.parts[:2])in(('research','car-preview'),('research','world-material-preview'))and p.suffix in('.dff','.npz','.rgba','.bin')and p.stat().st_size<=4*1024**2\n  if p.suffix not in ext and not binary and not image and not lab and not preview_input:continue"
assert s.count(a)==1;s=s.replace(a,b)
for a,b in [('all-selected-stage-and84-dependency-preflight','all-selected-stage-and86-dependency-preflight'),("target=OUT/'recovery-closure.json'","target=OUT/'recovery-closure-with-previews.json'")]:
 assert s.count(a)==1;s=s.replace(a,b)
t=p.with_name('audit_with_previews.py')
if t.exists():assert t.read_bytes()==s.encode()
else:t.write_bytes(s.encode())
print(json.dumps({'originSHA256':hashlib.sha256(raw).hexdigest(),'derivedSHA256':hashlib.sha256(t.read_bytes()).hexdigest(),'oldAuditPreserved':True}))
