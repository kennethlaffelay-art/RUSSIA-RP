"""Restore only absent hash-bound small build helpers; never overwrite files."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[1]

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--apply',action='store_true');args=ap.parse_args()
 m=json.loads((R/'recovery-dependencies/manifest.json').read_text('utf8'));assert len(m['files'])==4
 rows=[]
 for row in m['files']:
  rel=row['workspacePath'];assert PurePosixPath(rel).as_posix()==rel and not PurePosixPath(rel).is_absolute() and ':' not in rel and '\\' not in rel and '..' not in PurePosixPath(rel).parts
  source=(R/row['bundledPath']).resolve();assert source.is_relative_to((R/'recovery-dependencies/original').resolve()) and not source.is_symlink()
  raw=source.read_bytes();assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
  target=(W/rel).resolve();assert target.is_relative_to(W.resolve()) and not target.is_symlink()
  if target.exists():assert target.read_bytes()==raw,'Existing helper differs; never overwrite';status='existing-exact'
  elif args.apply:
   target.parent.mkdir(parents=True,exist_ok=True)
   with target.open('xb') as f:f.write(raw)
   status='restored-missing'
  else:status='missing-would-restore'
  rows.append({'path':rel,'status':status,'sha256':row['sha256']})
 print(json.dumps({'apply':args.apply,'files':rows}),flush=True)
if __name__=='__main__':main()
