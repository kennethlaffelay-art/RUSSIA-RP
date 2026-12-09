"""Copy only verified, owned graphics inputs; preserve the parallel study stage."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[1];OLD=R.parent/'engine-morning-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 reportpath=OLD/'build/scene-build-report.json';raw=reportpath.read_bytes()
 assert sha(raw)=='7c181ffb9f4f61724af5f6b7afdb67f13713a81d798d1b8748ae6c705803f29c'
 d=json.loads(raw);assert len(d['sourceSHA256'])==46
 files={n:(OLD/n).read_bytes() for n in d['sourceSHA256']}
 assert all(sha(b)==d['sourceSHA256'][n] for n,b in files.items())
 for abi,row in d['artifacts'].items():
  b=(OLD/row['file']).read_bytes();assert sha(b)==row['sha256'];files[row['file']]=b
 files['build/scene-build-report.json']=raw
 for n in ('baseline.json','toolchain/ndk.json','lighting/matte-next/generate_profiles.py','lighting/matte-next/profiles-generation.json','prepare_baseline.py'):
  files[n]=(OLD/n).read_bytes()
 helpers=('archive_source.py','prepare_checkpoint.py','verify_encrypted_release.py','upload_encrypted_backup.py','export_source_chunk.py','prepare_recovery_tools.py','backup-tools/encrypt_source_backup.cjs','backup-tools/decrypt_source_backup.cjs')
 for n in helpers:
  b=(OLD/n).read_bytes()
  if n not in ('backup-tools/encrypt_source_backup.cjs','backup-tools/decrypt_source_backup.cjs'):
   b=b.decode('utf8').replace('engine-morning-20261209','engine-graphics-20261209').encode('utf8')
  files[n]=b
 for p in (OLD/'recovery-dependencies').rglob('*'):
  if p.is_file()and not p.is_symlink():
   n=p.relative_to(OLD).as_posix();b=p.read_bytes()
   if n=='recovery-dependencies/restore_workspace.py':b=b.replace(b"PREFIX='work/engine-late-20261208/'",b"PREFIX='work/engine-graphics-20261209/'")
   files[n]=b
 rows={}
 for n,b in sorted(files.items()):
  target=R/n;target.parent.mkdir(parents=True,exist_ok=True)
  assert target.resolve().is_relative_to(R.resolve())
  if target.exists():assert target.read_bytes()==b,'Never overwrite changed input: '+n
  else:target.write_bytes(b)
  rows[n]={'sha256':sha(b),'bytes':len(b)}
 record={'schema':'rrp-isolated-graphics-stage-copy-v1','reason':'Parallel project-study status was observed in the shared morning folder; copy only verified owned graphics inputs.','sourceStage':str(OLD.relative_to(W)),'targetStage':str(R.relative_to(W)),'sourceNativeReportSHA256':sha(raw),'originalStageModified':False,'files':rows}
 (R/'stage-copy.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'files':len(rows),'bytes':sum(x['bytes']for x in rows.values()),'nativeInputs':46,'originalStageModified':False}))
if __name__=='__main__':main()
