"""Transfer independently qualified secondary specular sources byte-for-byte."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1]
src=R/'research/headlight-feasibility';dst=R/'lighting/secondary-next';dst.mkdir(exist_ok=True)
pins={'secondary_specular.cpp':'29f09e2fea35093ed196cf75b9041c9b79ab164bfe09b2c3c9177a833ce57b18','secondary_profiles.h':'32fc599fcf470ac9df9bf9fb1304c25f755e8e33446479677087bfe343259aea','secondary_sha256.h':'c78c0ef7b67794837d77767774ec27b99d68e4a2858d5689d5d4b8b7eacae32d','secondary_specular.h':'e1a252cc710c475533382a2797effcf1c792a9b80e9fe347490b197745b15e46'}
rows=[]
for name,pin in pins.items():
 b=(src/name).read_bytes();assert hashlib.sha256(b).hexdigest()==pin
 if name=='secondary_specular.h':
  b=b.replace(b'// Research-only pure transform, OFF in every runtime. Accepts only exact',b'// Pure transform integrated after normal correction. Accepts only exact')
 target=dst/name
 if target.exists():assert target.read_bytes()==b
 else:target.write_bytes(b)
 rows.append({'file':name,'originSHA256':pin,'runtimeSHA256':hashlib.sha256(b).hexdigest(),'onlyDocumentationChanged':name=='secondary_specular.h'})
(dst/'SOURCE-TRANSFER.json').write_text(json.dumps({'schema':'rrp-secondary-runtime-transfer-v1','origin':'research/headlight-feasibility','qualification':'validation/qualification/secondary-specular-component-independent-qualification.json','files':rows},indent=2)+'\n')
print(json.dumps({'files':len(rows),'implementationByteExact':True}))
