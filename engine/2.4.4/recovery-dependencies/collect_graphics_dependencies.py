"""Append pinned small historical inputs needed by244 builders/research replay.

No old files, credentials, SDK trees, APKs or published artifacts are modified.
Only exact input copies plus the owned manifest/report are written.
"""
from pathlib import Path,PurePosixPath
import hashlib,json
ROOT=Path(__file__).resolve().parents[1];W=ROOT.parents[1];OUT=ROOT/'recovery-dependencies'
LATE=W/'work/engine-late-20261208'
def sha(b):return hashlib.sha256(b).hexdigest()
def safe(value):
 p=PurePosixPath(value);assert not p.is_absolute()and p.as_posix()==value and'\\'not in value and':'not in value and all(v not in('','.','..')for v in p.parts)
 assert p.parts[0]=='work'and not any(v in('private','backup','publication','capsules')for v in p.parts)
 return p
def main():
 manifest_path=OUT/'manifest.json';manifest=json.loads(manifest_path.read_text('utf8'));rows=manifest['files'];known={r.get('originWorkspacePath',r['workspacePath']):r for r in rows}
 assert len(known)==len(rows)
 for row in rows:
  b=(ROOT/row['bundledPath']).read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256']
 buildraw=(LATE/'build/scene-build-report.json').read_bytes();assert sha(buildraw)=='704cdb997ec940ece2498737b41caf15ae46d0f7cad2105a09f56478a4684b1e'
 build=json.loads(buildraw);assert len(build['sourceSHA256'])==43
 paths={('work/engine-late-20261208/'+n):'Pinned243 baseline source/probe rebuild and read-only lineage comparison; not a new244 runtime input.'for n in build['sourceSHA256']}
 for n in('build/scene-build-report.json','toolchain/ndk.json','build_apk.py','release-tools/reconstruct_release.py','release-tools/prepare_publication.py','release-tools/create_capsules.py','release-tools/publish.template.yml','archive_source.py','prepare_checkpoint.py','verify_encrypted_release.py','upload_encrypted_backup.py','export_source_chunk.py','backup-tools/encrypt_source_backup.cjs','backup-tools/decrypt_source_backup.cjs','source-checkpoint-public.json'):
  paths['work/engine-late-20261208/'+n]='Exact parent input for244 derivation or source-checkpoint generation; never includes parent private keys.'
 for n in('probe_handoff.py','probe_uniform_queue.py'):
  paths['work/engine-late-20261208/research/headlight-handoff/'+n]='Finite RW/light/queue VM dependency for world and headlight transport research.'
 paths['work/engine-evening-20261208/research/host-cross-driver/extract_reuse.py']='Bounded pure C++ VM allocator/capture helper for secondary baseline and candidate replay.'
 paths['work/engine-late-20261208/validation/anisotropy/host_egl.py']='Historical source for already-isolated host EGL helper; native Android/Game startup not implied.'
 added=[]
 for origin,purpose in sorted(paths.items()):
  safe(origin);source=W/origin;assert source.resolve().is_relative_to(W.resolve())and source.is_file()and not source.is_symlink()
  assert 0<source.stat().st_size<=2*1024**2
  raw=source.read_bytes();raw.decode('utf8')
  if origin.startswith('work/engine-late-20261208/'):
   rel=origin[len('work/engine-late-20261208/'):]
   if rel in build['sourceSHA256']:assert sha(raw)==build['sourceSHA256'][rel]
  if origin in known:
   row=known[origin];assert row['sha256']==sha(raw)and row['bytes']==len(raw);continue
  bundled='recovery-dependencies/qa-history/'+origin;target=ROOT/bundled;target.parent.mkdir(parents=True,exist_ok=True)
  if target.exists():assert target.read_bytes()==raw
  else:
   with target.open('xb')as f:f.write(raw)
  row={'workspacePath':origin,'originWorkspacePath':origin,'bundledPath':bundled,'bytes':len(raw),'sha256':sha(raw),'publicText':True,'purpose':purpose};rows.append(row);known[origin]=row;added.append(origin)
 assert len(rows)<=256
 manifest.update(schema='rrp-render244-small-recovery-dependencies-v1',files=sorted(rows,key=lambda r:r.get('originWorkspacePath',r['workspacePath'])),dependencyCount=len(rows),totalBytes=sum(r['bytes']for r in rows),oldStagesModified=False)
 manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf8')
 report={'schema':'rrp-render244-recovery-dependency-collection-v1','status':'passed-small-input-copy','manifestSHA256':sha(manifest_path.read_bytes()),'dependencyCount':len(rows),'dependencyBytes':sum(r['bytes']for r in rows),'addedCount':len(added),'addedOrigins':added,'source':{'path':Path(__file__).relative_to(ROOT).as_posix(),'sha256':sha(Path(__file__).read_bytes())},'oldStagesModified':False,'privateKeysRead':False,'APKReadOrCopied':False,'limits':['Source/build and finite-research helper closure only. Official SDK/NDK, Python packages, exact published baseline APK and owner private signing/AES material remain external.','Historical bootstrap/isolation helpers are retained for provenance; they must not be rerun over a restored final tree or the unrelated morning stage.','Some historical comparison reports retain old origin paths and optional comparison files; this collection does not claim that every historical audit can be reproduced without its separately pinned old release.']}
 (OUT/'collection-report.json').write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({k:report[k]for k in('status','manifestSHA256','dependencyCount','dependencyBytes','addedCount')}))
if __name__=='__main__':main()
