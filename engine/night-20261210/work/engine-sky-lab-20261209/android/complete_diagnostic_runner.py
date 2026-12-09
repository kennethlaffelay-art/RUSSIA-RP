"""Complete only the runner after the first diagnostic build already succeeded."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;D=R/'diagnostic-v2'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 report=D/'build-report.json';b=json.loads(report.read_bytes());binary=D/'sky-fixture-x86_64';assert b['diagnosticChangesOnly']and sha(binary.read_bytes())==b['artifact']['sha256']
 s=(R/'run_fixture.py').read_text('utf8');s=s.replace('R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[1]','R=Path(__file__).resolve().parent;L=R.parents[1];W=L.parents[1]')
 for a,new in(('aa0935bc9cb3ed514ecfded8cb4c5293998e498947116b1e22c110c262f41256',sha(report.read_bytes())),('589b47d619a160d8f8e38b94c78c43e0c7eb01ee96cde83476ca33325434c0fe',b['artifact']['sha256']),('1192360',str(b['artifact']['bytes'])),('sky-v2-','sky-diagnostic-v2-')):assert a in s;s=s.replace(a,new)
 p=D/'run_fixture.py';assert not p.exists();p.write_bytes(s.encode());print(json.dumps({'runnerSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
