"""Preserve the frozen helper; add path/hash diagnostics only in a new copy."""
from pathlib import Path
import hashlib
R=Path(__file__).resolve().parent;p=R/'combine_checkpoint_v4.py';raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='9eb3b90f0e267de12ec6d42ed2b55473b741f82a0402f43f162749c5fd7dec5a'
s=raw.decode('utf8');before="name=row.get('originWorkspacePath',row['workspacePath']);assert len(plan[name])==row['bytes']and sha(plan[name])==row['sha256']"
after=before+",('Dependency alias mismatch',name,'expected',row['bytes'],row['sha256'],'actual',len(plan[name]),sha(plan[name]),'capsuleWorkspacePath',row['workspacePath'])"
assert s.count(before)==1;s=s.replace(before,after);target=R/'combine_checkpoint_v4_diagnostic.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
