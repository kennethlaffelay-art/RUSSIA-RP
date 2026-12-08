"""Copy only the exact released242 runtime inputs into this isolated stage."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-evening-20261208'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 reportpath=OLD/'build/scene-build-report.json';assert sha(reportpath.read_bytes())=='7cdcdb481533a3d7bb227be24d501acb0c1762f3b35fc94d713bfb26dc6b0c82'
 report=json.loads(reportpath.read_text('utf8'));files={}
 for n,h in report['sourceSHA256'].items():
  p=OLD/n;b=p.read_bytes();assert sha(b)==h,'Released runtime source differs: '+n;files[n]=(b,h)
 b=(OLD/'toolchain/ndk.json').read_bytes();files['toolchain/ndk.json']=(b,sha(b))
 # This quoted include was present in the released tree/archive but omitted
 # from the earlier build-report map. Pin it explicitly in the new stage.
 n='integration/legacy/sha256.h';b=(OLD/n).read_bytes();assert sha(b)=='56627c1c0e8bca74970821d32643b621da5b1856be32fde48da821e6a90d31f4';files[n]=(b,sha(b))
 rows={}
 for n,(b,h)in sorted(files.items()):
  p=R/n;p.parent.mkdir(parents=True,exist_ok=True)
  if p.exists():assert p.read_bytes()==b,'Never overwrite changed source: '+n
  else:p.write_bytes(b)
  rows[n]={'bytes':len(b),'sha256':h}
 (R/'baseline.json').write_text(json.dumps({'schema':'rrp-late-baseline-v1','baseVersion':'2.4.2','baseAPK_SHA256':'bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f','baseReleaseCommit':'39805899e135743141d53a7f87a3a80d71cfdeb3','buildReportSHA256':sha(reportpath.read_bytes()),'files':rows,'historicalSourceModified':False},indent=2)+'\n',encoding='utf8')
 print(json.dumps({'files':len(rows),'bytes':sum(x['bytes']for x in rows.values()),'historicalSourceModified':False}))
if __name__=='__main__':main()
