"""Run the exact unchanged failing V2 on the same owned AVD as V3."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2];OLD=W/'work/engine-sky-lab-20261209/android'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out=R/'android-v2-recheck';out.mkdir(exist_ok=False)
 report=(OLD/'build-report.json').read_bytes();assert sha(report)=='aa0935bc9cb3ed514ecfded8cb4c5293998e498947116b1e22c110c262f41256';(out/'build-report.json').write_bytes(report)
 s=(OLD/'run_fixture.py').read_text('utf8');s=s.replace('R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[1]','R=Path(__file__).resolve().parent;W=R.parents[3]');s=s.replace("G/'validation/android-smoke/lab_common.py'","W/'work/engine-night-20261210/android-lab/lab_common.py'");s=s.replace('existing emulator-5580','task-owned emulator-5610/private ADB5062');s=s.replace('sky-v2-','sky-v2-recheck-');s=s.replace('rrp-owned-sky-cloud-Android-ES2-execution-v1','rrp-owned-sky-cloud-privateQA-Android-ES2-V2-recheck')
 (out/'run_fixture.py').write_bytes(s.encode());(out/'derivation.json').write_text(json.dumps({'schema':'rrp-sky-V2-same-AVD-recheck-derivation-v1','fixtureBinaryUnchanged':True,'buildReceiptUnchanged':True,'thresholdsAndOraclesUnchanged':True,'runnerSHA256':sha(s.encode()),'parentRunnerSHA256':sha((OLD/'run_fixture.py').read_bytes())},indent=2)+'\n')
if __name__=='__main__':main()
