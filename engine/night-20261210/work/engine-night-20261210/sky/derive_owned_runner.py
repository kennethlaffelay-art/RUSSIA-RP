"""Bind only a new runner to the private QA server, preserving the fixture."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=R/'android-v3/run_fixture.py';s=parent.read_text('utf8');anchor="G/'validation/android-smoke/lab_common.py'";assert s.count(anchor)==1;s=s.replace(anchor,"W/'work/engine-night-20261210/android-lab/lab_common.py'")
 assert s.count('existing emulator-5580')==1;s=s.replace('existing emulator-5580','task-owned emulator-5610/private ADB5062')
 s=s.replace('rrp-owned-sky-cloud-Android-ES2-execution-v3','rrp-owned-sky-cloud-privateQA-Android-ES2-execution-v3')
 p=R/'android-v3/run_owned_fixture.py';assert not p.exists();p.write_bytes(s.encode())
 rec={'schema':'rrp-sky-v3-privateQA-runner-derivation-v1','parentSHA256':sha(parent.read_bytes()),'runnerSHA256':sha(p.read_bytes()),'helperSHA256':sha((N/'android-lab/lab_common.py').read_bytes()),'fixtureUnchanged':True,'oracleThresholdsUnchanged':True,'differentAVDExplicit':True,'GameInstalled':False}
 (R/'android-v3/owned-runner-derivation.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec))
if __name__=='__main__':main()
