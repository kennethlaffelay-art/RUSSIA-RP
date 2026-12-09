"""Preserve failed fixture and derive corrected native-library path check."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
p=R/'check_updates.py';old=p.read_bytes();s=old.decode('utf8')
assert s.count('librrpscene.so')==1;s=s.replace('librrpscene.so','librrpshadows.so')
s=s.replace("else None\n   if expected_native:","else '9e0d510aef2e723eb7822deb1f9a761334742211b7aae737a1c0f38e876418d8'\n   if expected_native:")
assert "else '9e0d510"in s
out=R/'check_updates_v2.py';assert not out.exists();out.write_bytes(s.encode('utf8'))
(R/'fixture-v2-derivation.json').write_text(json.dumps({'schema':'rrp246-package-fixture-correction-v1','originalSHA256':hashlib.sha256(old).hexdigest(),'newSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'reason':'Both first installations succeeded. The verifier then used nonexistent librrpscene.so instead of real librrpshadows.so. Original failure retained; exact full rerun from empty task-owned namespace required.','APKModified':False},indent=2)+'\n')
