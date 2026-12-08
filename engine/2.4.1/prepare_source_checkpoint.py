"""Secret-scanned text-only runtime/research checkpoint for connected GitHub API."""
from pathlib import Path
import configparser,datetime,hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 files={}
 def add(p,n=None):
  assert p.is_file()and not p.is_symlink();b=p.read_bytes();assert len(b)<500000
  b.decode('utf8');name=n or p.relative_to(R).as_posix();assert name not in files;files[name]=b
 for folder in ('native','materials','shadows','integration','normal_math','world','world-next','assets-next','release-tools','release241-tools','next-integration','recovery-dependencies'):
  if not (R/folder).is_dir():continue
  for p in (R/folder).rglob('*'):
   if any(part in ('publication','capsules','__pycache__')for part in p.relative_to(R).parts):continue
   if p.is_file()and p.suffix in('.cpp','.h','.glsl','.map','.txt','.py','.json','.yml')and p.stat().st_size<250000:add(p)
 for p in (R/'lighting').rglob('*'):
  if p.is_file()and p.suffix in('.cpp','.h','.glsl','.py','.txt','.json')and p.stat().st_size<250000:add(p)
 for p in (R/'third_party').rglob('*'):
  if p.is_file()and p.suffix in('.h','.txt','.json'):add(p)
 add(R/'toolchain/ndk.json')
 for n in ('status.json','bootstrap.py','build_native.py','build_scene.py','build_apk.py','archive_checkpoint.py','archive_release.py','verify_encrypted_release.py','assemble_release_qa.py','prepare_recovery_dependencies.py','restore_recovery_dependencies.py','upload_encrypted_backup.py','prepare_source_checkpoint.py','prepare_resource_parts.py','export_resource_chunk.py','export_source_chunk.py','export_publication_chunk.py','client-lineage-decision.json','RELEASE-NOTES.ru.md','RECOVERY.txt','RESOURCE-CHECKPOINT.json','qa.json'):
  if (R/n).is_file():add(R/n)
 for n in ('prepare_builder241.py','build_apk_241.py','build_apk_241_compat_snapshot.py','archive_release241.py','assemble_qa241.py','export_publication241_chunk.py','qa241.json','RELEASE-241.txt','RECOVERY-241.txt','ENGINEERING-RESULTS.ru.txt','FINAL-RECEIPT.json'):
  if (R/n).is_file():add(R/n)
 for p in (R/'assets').iterdir():
  if p.is_file()and p.suffix in('.py','.json')and p.stat().st_size<100000:add(p)
 for n in ('src/main/java/com/russiarp/unified/CacheGate.java','CacheGate.portable.diff','cachegate-patch-report.json'):add(R/'assets/client-patch'/n)
 for p in (R/'validation').glob('*qualification.json'):add(p)
 for p in (R/'validation').glob('*review.json'):
  if p.stat().st_size<250000:add(p)
 for subfolder in ('extra-mip-consumer','multi-directional-next'):
  folder=R/'validation'/subfolder
  if not folder.is_dir():continue
  for p in folder.rglob('*'):
   if p.is_file()and p.suffix in('.py','.cpp','.h','.glsl','.java','.json','.txt')and p.stat().st_size<250000:add(p)
 for p in (R/'validation').iterdir():
  if p.is_file() and p.suffix in('.cpp','.h','.py') and p.stat().st_size<250000:add(p)
 if (R/'validation/independent-validation-index.json').is_file():add(R/'validation/independent-validation-index.json')
 secrets=[]
 cfg=configparser.ConfigParser();cfg.read(W/'work/unified-launch-20261206/server/private/maze-db.cfg',encoding='utf-8-sig');secrets.append(cfg['client']['password'].strip('"\''))
 ftp=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'));secrets.append(ftp['password'])
 private=Path.home()/'.codex/private/russia-rp-unified/miniapp-connect-20261208/pending-credentials.private.json'
 if private.exists():
  d=json.loads(private.read_text('utf8'));secrets+=list(d['keys'].values())+list(d['passwords'].values())
 for n,b in files.items():assert not any(x.encode()in b for x in secrets if len(x)>=5),'Secret canary match: '+n
 for n,b in files.items():assert (R/n).read_bytes()==b,'Source changed during checkpoint: '+n
 manifest={'schema':'rrp-engine-source-checkpoint-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'source_checkpoint_consult_release_receipt_for_publication_status','gameHookInstallationFromWorldResearch':False,'secretCanaryPassed':True,'binaryGameOrTextureAssetsIncluded':False,'members':[{'path':n,'sha256':sha(b),'bytes':len(b)}for n,b in sorted(files.items())]}
 files['SOURCE-CHECKPOINT.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
 payload={'files':[{'path':n,'content':b.decode('utf8'),'gitBlobSHA1':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}for n,b in sorted(files.items())]}
 out=R/'source-checkpoint-public.json';out.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf8')
 print(json.dumps({'file':str(out),'files':len(files),'characters':len(out.read_text('utf8')),'bytes':out.stat().st_size,'secretCanaryPassed':True}))
if __name__=='__main__':main()
