"""Publish post-tail receipts and the final mutable status without new features."""
from pathlib import Path
from datetime import datetime,timezone
import base64,configparser,hashlib,json,zipfile
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
receipt=R/'closing-publication-receipt.json';pub=json.loads(receipt.read_bytes());assert pub['passed']and pub['tailMazeFullRetrievalSHA256Verified']and pub['sourceBlobsVerifiedAtClosingCommit']==3179
peer=R/'closing-tail-data-peer.json';assert sha(peer.read_bytes())=='1980170f051e88f2d0eba580e999026be5d4fc565c1bf73934afc8bb23e3fdb4'
static=R/'closing-tail-source-peer.json';assert sha(static.read_bytes())=='669fb29a5197570b4ef5af855e8a86156e681d9a47d3f348d6082742c2c3dbe6'
status=json.loads((N/'status.json').read_bytes());status.update(state='complete',phase='completed_timeboxed_engine_source_stage',updatedUTC=datetime.now(timezone.utc).isoformat(),completedUTC=datetime.now(timezone.utc).isoformat(),ongoing=[],actualGameVerified=False,physicalPhoneVerified=False)
status['closingPublication']={'receipt':receipt.relative_to(W).as_posix(),'receiptSHA256':sha(receipt.read_bytes()),'tailCipherSHA256':pub['tailCipherSHA256'],'tailGitCommit':pub['closingTailGitCommit'],'all3179SourceBlobsVerified':True,'tailDataPeerSHA256':sha(peer.read_bytes()),'staticSourcePeerSHA256':sha(static.read_bytes()),'metadataVersionNote':'The immutable tail contains the status at creation; this final status and post-tail receipts are separately versioned in the final Git metadata commit. Feature code is unchanged.'}
(N/'status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
base={};profile=Path.home()/'.codex/private/russia-rp-unified'
for name,pin in [('engine-night-checkpoint-20261210T012006Z-c66b3818.zip','f7e3032cf18146f8db7af09984d34b18e0349ab7b0a6374d2a04e076dec1525b'),('engine-night-closing-tail-20261210T015232Z-1126547b.zip','3eea53d300b738f533c716be7554773792f963b18720fb635c8ab193f39ae7fb')]:
 p=profile/'engine-night-20261210'/name;assert sha(p.read_bytes())==pin
 with zipfile.ZipFile(p)as z:
  for row in json.loads(z.read('NIGHT-CHECKPOINT.json'))['members']:base[row['path']]=(row['bytes'],row['sha256'])
key=(profile/'renderer-source-aes256.key').read_bytes();secrets=[key,key.hex().encode(),base64.b64encode(key),(profile/'keystore.pass').read_text('utf8').strip().encode()]
ftp=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'));secrets.append(ftp['password'].encode());cfg=configparser.ConfigParser();cfg.read(W/'work/unified-launch-20261206/server/private/maze-db.cfg',encoding='utf-8-sig');secrets.append(cfg['client']['password'].strip('"\'').encode())
files=[];excluded={'backup','snapshots','__pycache__','avd','android-user','emulator-home','publication','capsules'}
for p in N.rglob('*'):
 rel=p.relative_to(N)
 if not p.is_file()or p.is_symlink()or any(s in excluded for s in rel.parts)or p.suffix not in('.py','.json','.txt','.md','.log','.cjs','.yml','.yaml')or p.name in('source-checkpoint-public.json','closing-tail-public.json','final-metadata-public.json')or 'source-checkpoint-'in p.name:continue
 name=p.relative_to(W).as_posix();raw=p.read_bytes()
 if base.get(name)==(len(raw),sha(raw)):continue
 assert name.startswith('work/engine-night-20261210/recovery/')or rel.as_posix()=='status.json'
 assert len(raw)<=1024**2 and not any(s in raw for s in secrets if len(s)>=5)
 files.append({'path':name,'sha256':sha(raw),'gitBlobSHA1':blob(raw),'encoding':'utf-8','content':raw.decode('utf8')})
assert 1<len(files)<=40
target=R/'final-metadata-public.json';assert not target.exists();target.write_text(json.dumps({'files':files},ensure_ascii=False),encoding='utf8');print(json.dumps({'files':len(files),'characters':len(target.read_text('utf8')),'secretCanaryPassed':True,'nativeFeaturesChanged':False}))
