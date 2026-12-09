"""Relocate the unfinished read-only native palette proof to this owned stage."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=W/'work/engine-sky-lab-20261209/reference/verify_timecycle_file.py';raw=parent.read_bytes();s=raw.decode();anchor='R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[1]';assert s.count(anchor)==1;s=s.replace(anchor,'R=Path(__file__).resolve().parent;W=R.parents[3]');out=R/'timecycle-contract';out.mkdir(exist_ok=False);target=out/'verify_timecycle_file.py';target.write_bytes(s.encode())
 p=out/'derivation.json';p.write_text(json.dumps({'schema':'rrp-native-palette-proof-owned-relocation-v1','parent':{'path':parent.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw)},'outputSHA256':sha(target.read_bytes()),'changes':['Only workspace-root discovery changes; all native source slices, ABI guards, explicit stubs, format/constructor assertions and stops remain unchanged.'],'actualExecution':False},indent=2)+'\n');print(json.dumps({'verifierSHA256':sha(target.read_bytes())}))
if __name__=='__main__':main()
