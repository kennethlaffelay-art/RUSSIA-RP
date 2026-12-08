"""Append-only encrypted-checkpoint input; excludes virtual machines and secrets."""
from pathlib import Path
import datetime,hashlib,json,sys,zipfile
R=Path(__file__).resolve().parent;W=R.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 private=Path.home()/'.codex/private/russia-rp-unified/engine-upgrade-20261208';private.mkdir(parents=True,exist_ok=True)
 target=private/('engine-WIP-'+stamp+'.zip');files={}
 excluded={'avd','toolchain','__pycache__','smali-baseline','smali-candidate','host-fixtures','candidate-opaque','records-opaque','records-alpha-QA-only','results','backup'}
 source_ext={'.py','.cpp','.h','.glsl','.java','.json','.txt','.diff','.map','.md','.toml'}
 for p in R.rglob('*'):
  rel=p.relative_to(R)
  if not p.is_file()or p.is_symlink()or any(x in excluded for x in rel.parts):continue
  runtime=p.suffix in('.so','.dex','.class') and (rel.parts[0]=='build'or rel.parts[:2]==('assets','client-patch'))
  pack=rel.parts[:2]==('assets','immutable-pack')and p.suffix=='.zip'
  if p.suffix in source_ext or runtime or pack:
   b=p.read_bytes();assert len(b)<=64*1024**2,'Unexpected checkpoint source size';files[rel.as_posix()]=(p,b)
 manifest={'schema':'rrp-engine-work-in-progress-checkpoint-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'WIP_not_release_not_final_qualification','deadlineUTC':'2026-12-08T04:00:00Z','baseAPK_SHA256':'bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5','baseRecoveryURL':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/tag/russia-rp-v2.3.0','noSigningKeyOrMasterAESKeyIncluded':True,'missingLargeOriginalAssetsRecoverFromPinnedPublicBase':True,'members':[{'path':n,'bytes':len(b),'sha256':sha(b)}for n,(p,b)in sorted(files.items())]}
 with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for n,(p,b)in sorted(files.items()):z.writestr('work/engine-upgrade-20261208/'+n,b)
  z.writestr('CHECKPOINT-MANIFEST.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 for n,(p,b)in files.items():assert p.read_bytes()==b,'Checkpoint source raced: '+n
 with zipfile.ZipFile(target)as z:assert z.testzip()is None
 report={'status':'WIP_checkpoint_ready_for_encryption','privateZIP':str(target),'bytes':target.stat().st_size,'sha256':sha(target.read_bytes()),'members':len(files)+1,'plaintextUploaded':False,'masterKeyIncluded':False}
 out=R/'backup';out.mkdir(exist_ok=True);(out/('checkpoint-'+stamp+'.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
