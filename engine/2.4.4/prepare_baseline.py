"""Append-only copy of exact released 243 native inputs into the morning stage."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-late-20261208'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 reportpath=OLD/'build/scene-build-report.json';raw=reportpath.read_bytes()
 assert sha(raw)=='704cdb997ec940ece2498737b41caf15ae46d0f7cad2105a09f56478a4684b1e'
 report=json.loads(raw);assert len(report['sourceSHA256'])==43
 files={n:(OLD/n).read_bytes() for n in report['sourceSHA256']}
 assert all(sha(b)==report['sourceSHA256'][n] for n,b in files.items())
 files['toolchain/ndk.json']=(OLD/'toolchain/ndk.json').read_bytes()
 rows={}
 for n,b in sorted(files.items()):
  p=R/n;p.parent.mkdir(parents=True,exist_ok=True)
  if p.exists():assert p.read_bytes()==b,'Never overwrite changed source: '+n
  else:p.write_bytes(b)
  rows[n]={'sha256':sha(b),'bytes':len(b)}
 baseline={'schema':'rrp-morning-baseline-v1','baseVersion':'2.4.3','baseVersionCode':97,
 'baseAPK_SHA256':'b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae',
 'baseReleaseCommit':'d73d1b6aefaf4915b57a44a4cf60c1f8aa48cf22',
 'baseSourceCommit':'b74b6a7ec7ef2693b6e484484874c55e982f97da','baseBuildReportSHA256':sha(raw),
 'historicalSourceModified':False,'files':rows}
 (R/'baseline.json').write_text(json.dumps(baseline,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'files':len(rows),'bytes':sum(x['bytes']for x in rows.values()),'nativeInputs':43,'historicalSourceModified':False}))
if __name__=='__main__':main()
