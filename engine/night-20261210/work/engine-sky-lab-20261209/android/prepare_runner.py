"""Derive a fixture-only runner from the reviewed local isolation guard."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=W/'work/engine-lighting-lab-20261209/android/run_fixture.py';raw=parent.read_bytes();s=raw.decode()
 for old,new,count in(
  ('standalone OFF fixture','standalone owned sky/cloud fixture',1),
  ('6c27a9b38a157374d41bba98ec4dbb72bfeabf490971b970582265d64af4d078','aa0935bc9cb3ed514ecfded8cb4c5293998e498947116b1e22c110c262f41256',1),
  ('a5a1cab795a60e06177a47e008d681aff210bbf68589d194af0e66ccbe5618b5','589b47d619a160d8f8e38b94c78c43e0c7eb01ee96cde83476ca33325434c0fe',1),
  ('1238640','1192360',1),('rrp_spot_lab_helpers','rrp_sky_lab_helpers',1),
  ('rrp-lighting-lab-q01a2324a-spot-v4-','rrp-sky-lab-q01a2324a-sky-v2-',2),
  ('spot-fixture','sky-fixture',4),('rrp-OFF-spot-v4-Android-ES2-execution-v1','rrp-owned-sky-cloud-Android-ES2-execution-v1',1)):
  assert s.count(old)==count,(old,s.count(old),count);s=s.replace(old,new)
 out=R/'run_fixture.py';assert not out.exists();out.write_bytes(s.encode())
 p=R/'runner-derivation.json';assert not p.exists();p.write_text(json.dumps({'schema':'rrp-owned-sky-fixture-runner-derivation-v1','parent':{'path':parent.relative_to(W).as_posix(),'sha256':sha(raw)},'outputSHA256':sha(out.read_bytes()),'mainClientGuardAndPublishedPinsPreserved':True,'actualExecution':False},indent=2)+'\n');print(json.dumps({'runnerSHA256':sha(out.read_bytes())}))
if __name__=='__main__':main()
