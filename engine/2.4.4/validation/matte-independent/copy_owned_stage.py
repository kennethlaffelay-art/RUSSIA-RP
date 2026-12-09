"""Append-only exact copy of only this agent's two explicitly owned subtrees."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;NEW=OUT.parents[1];W=NEW.parents[1]
OLD=W/'work/engine-morning-20261209'
def sha(path):
 h=hashlib.sha256()
 with path.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 target=OUT/'migration-copy-receipt.json';assert not target.exists()
 rows=[]
 for prefix in ('research/graphics-audit','validation/matte-independent'):
  src=(OLD/prefix).resolve();dst=(NEW/prefix).resolve()
  assert src.is_relative_to(OLD.resolve())and dst.is_relative_to(NEW.resolve())and not src.is_symlink()
  for path in sorted(src.rglob('*')):
   if path.is_dir():continue
   assert path.is_file()and not path.is_symlink()
   relative=path.relative_to(OLD);output=NEW/relative
   assert output.resolve().is_relative_to(NEW.resolve())and not output.exists(),str(output)
   before=sha(path);size=path.stat().st_size;assert size<16*1024*1024
   output.parent.mkdir(parents=True,exist_ok=True)
   with path.open('rb')as f,output.open('xb')as g:
    for data in iter(lambda:f.read(1048576),b''):g.write(data)
   assert output.stat().st_size==size and sha(output)==before and sha(path)==before
   rows.append({'relative':relative.as_posix(),'sha256':before,'bytes':size})
 assert sum(r['bytes']for r in rows)<10*1024*1024
 manifest=NEW/'research/graphics-audit/matte-profile-manifest.json'
 assert sha(manifest)=='703df65a1a2626c0b3be46ba13279207d898bbeb93cfdb41f69752035038cfb8'
 report={'schema':'rrp-owned-matte-subtree-exact-copy-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'sourceRoot':OLD.relative_to(W).as_posix(),'destinationRoot':NEW.relative_to(W).as_posix(),
  'prefixes':['research/graphics-audit','validation/matte-independent'],'sourceFilesModified':False,
  'foreignStatusOrRuntimeTouched':False,'files':rows,'fileCount':len(rows),'bytes':sum(r['bytes']for r in rows),
  'copiedNativeManifestSHA256':sha(manifest)}
 target.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'receiptSHA256':sha(target),'fileCount':len(rows),'bytes':report['bytes'],'copiedNativeManifestSHA256':sha(manifest)}))
if __name__=='__main__':main()
