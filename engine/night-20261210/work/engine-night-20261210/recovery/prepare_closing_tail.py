"""Append-only recovery/verification tail; forbid post-checkpoint feature changes."""
from pathlib import Path
from datetime import datetime,timezone
import base64,configparser,hashlib,json,uuid,zipfile
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def fs(p):
 text=str(p.absolute());return Path('\\\\?\\'+text)if not text.startswith('\\\\?\\')else p
def main():
 base=Path.home()/'.codex/private/russia-rp-unified/engine-night-20261210/engine-night-checkpoint-20261210T012006Z-c66b3818.zip'
 assert sha(base.read_bytes())=='f7e3032cf18146f8db7af09984d34b18e0349ab7b0a6374d2a04e076dec1525b'
 with zipfile.ZipFile(base)as z:prior={i.filename:(i.file_size,sha(z.read(i.filename)))for i in z.infolist()};main_manifest=json.loads(z.read('NIGHT-CHECKPOINT.json'))
 excluded={'backup','snapshots','__pycache__','avd','android-user','emulator-home','publication','capsules'}
 extensions={'.py','.json','.txt','.md','.log','.cjs','.cpp','.h','.inc','.glsl','.vert','.frag','.yml','.yaml','.dll','.so','.npz','.dff','.bin','.elf','.o','.obj','.exe','.dxbc','.cso','.rgba','.png','.record'}
 files={};feature_files=0
 for p0 in N.rglob('*'):
  rel=p0.relative_to(N);p=fs(p0)
  if not p.is_file()or p.is_symlink()or any(x in excluded for x in rel.parts)or p.suffix not in extensions or 'source-checkpoint-'in p.name or p.name in('source-checkpoint-public.json','closing-tail-public.json'):continue
  raw=p.read_bytes();name=p0.relative_to(W).as_posix();entry=(len(raw),sha(raw));assert p.read_bytes()==raw
  if p.suffix in{'.cpp','.h','.inc','.glsl','.vert','.frag','.dll','.so','.npz','.dff','.bin','.elf','.o','.obj','.exe','.dxbc','.cso','.rgba','.png','.record'}:
   assert prior.get(name)==entry,('Feature source/artifact changed after freeze',name);feature_files+=1
  if prior.get(name)==entry:continue
  assert name.startswith('work/engine-night-20261210/recovery/')or rel.as_posix()in{'status.json','record_progress.py','SESSION-RESULT.ru.txt','RECOVERY-FINAL.ru.txt'},('Unexpected post-checkpoint mutation',name)
  assert len(raw)<=4*1024**2;files[name]=raw
 receipt=N/'snapshots/20261210T012006Z-c66b3818.json';files[receipt.relative_to(W).as_posix()]=receipt.read_bytes()
 for p0 in(W/'work/engine-skin-20261210/publication-status.json',):
  name=p0.relative_to(W).as_posix();raw=p0.read_bytes()
  if prior.get(name)!=(len(raw),sha(raw)):files[name]=raw
 assert 1<len(files)<=254 and all(len(raw)<=4*1024**2 for raw in files.values())and sum(map(len,files.values()))<=16*1024**2
 profile=Path.home()/'.codex/private/russia-rp-unified';key=(profile/'renderer-source-aes256.key').read_bytes();assert len(key)==32
 secrets=[key,key.hex().encode(),base64.b64encode(key),(profile/'keystore.pass').read_text('utf8').strip().encode()]
 ftp=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'));secrets.append(ftp['password'].encode())
 cfg=configparser.ConfigParser();cfg.read(W/'work/unified-launch-20261206/server/private/maze-db.cfg',encoding='utf-8-sig');secrets.append(cfg['client']['password'].strip('"\'').encode())
 for name,raw in files.items():assert not any(secret in raw for secret in secrets if len(secret)>=5),'Secret canary failed: '+name
 meta={'schema':'rrp-night-recovery-closing-tail-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'parentNightArchiveSHA256':'f7e3032cf18146f8db7af09984d34b18e0349ab7b0a6374d2a04e076dec1525b','parentNightCipherSHA256':'ffe3c257a8674fc3523e52daf4b01b46cddbdbb7e301a1c6c5a1e92624ca2cc7','parentNightGitCommit':'bc73725c75932d78d61dd462432a3f1d073fac99','parent246ArchiveSHA256':'4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45','members':[{'path':name,'bytes':len(raw),'sha256':sha(raw),'role':'post-checkpoint-recovery-verification-and-status'}for name,raw in sorted(files.items())],'secretCanaryPassed':True,'privateKeysIncluded':False,'featureFilesVerifiedUnchanged':feature_files,'featureCodeChangedAfterCheckpoint':False,'actualGame':False,'requiresParentSourceLayers':True,'scope':'Authenticated source-tooling and recovery/verification tail. Extract separately into a new directory; use the explicit portable composition recipe. No feature source or runtime artifact delta.'}
 virtual=(json.dumps(meta,indent=2)+'\n').encode();assert len(files)+1<=255 and len(virtual)<=4*1024**2 and sum(map(len,files.values()))+len(virtual)<=16*1024**2
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');uid=uuid.uuid4().hex[:8];target=profile/'engine-night-20261210'/f'engine-night-closing-tail-{stamp}-{uid}.zip'
 with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for name,raw in sorted(files.items()):z.writestr(name,raw)
  z.writestr('NIGHT-CHECKPOINT.json',virtual)
 with zipfile.ZipFile(target)as z:
  assert z.testzip()is None
  for row in meta['members']:assert sha(z.read(row['path']))==row['sha256']
 public=[]
 for name,raw in sorted(files.items()):
  if len(raw)>1024**2:continue
  public.append({'path':name,'bytes':len(raw),'sha256':sha(raw),'gitBlobSHA1':blob(raw),'encoding':'utf-8','content':raw.decode('utf8')})
 public.append({'path':'NIGHT-CLOSING-TAIL.json','bytes':len(virtual),'sha256':sha(virtual),'gitBlobSHA1':blob(virtual),'encoding':'utf-8','content':virtual.decode('utf8')})
 (R/'closing-tail-public.json').write_text(json.dumps({'files':public},ensure_ascii=False),encoding='utf8')
 report={'schema':'rrp-closing-tail-preparation-v1','plaintext':str(target),'bytes':target.stat().st_size,'sha256':sha(target.read_bytes()),'members':len(files)+1,'payloadBytes':sum(map(len,files.values())),'publicFiles':len(public),'publicCharacters':len((R/'closing-tail-public.json').read_text('utf8')),'featureFilesUnchanged':feature_files,'secretCanaryPassed':True}
 destination=R/('closing-tail-'+uid+'.json');assert not destination.exists();destination.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
