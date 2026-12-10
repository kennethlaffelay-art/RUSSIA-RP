"""Bounded, secret-scanned snapshot and Git text checkpoint of active research."""
from pathlib import Path
from datetime import datetime,timezone
import base64,configparser,hashlib,json,os,uuid,zipfile
R=Path(__file__).resolve().parent;W=R.parents[1]
def fs(p):
 s=str(p.absolute());return Path('\\\\?\\'+s)if os.name=='nt'and not s.startswith('\\\\?\\')else p
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def main():
 scopes=[W/'work/engine-lighting-lab-20261209',W/'work/engine-sky-lab-20261209',R];excluded={'__pycache__','avd','android-user','emulator-home','backup','publication','capsules','snapshots'}
 ext={'.py','.cpp','.h','.inc','.glsl','.vert','.frag','.json','.md','.txt','.log','.cjs','.java','.yml','.yaml','.diff','.png','.rgba','.record','.dll','.so','.map','.dff','.npz','.bin','.elf','.hlsl','.c','.cc','.hpp','.cxx','.asm','.xml','.o','.obj','.exe','.dxbc','.cso'}
 files={};roles={}
 for scope in scopes:
  for p0 in scope.rglob('*'):
   p=fs(p0);rel=p0.relative_to(scope)
   if not p.is_file()or p.is_symlink()or any(x in excluded for x in rel.parts)or p.name in('source-checkpoint-public.json','SOURCE-CHECKPOINT.json')or 'source-checkpoint-'in p.name:continue
   if p.suffix not in ext:
    if p.suffix or not any(x in rel.parts for x in('android','android-v3','precision-diagnostics','build')):continue
    with p.open('rb')as f:
     if f.read(4)!=b'\x7fELF':continue
   assert p.stat().st_size<=16*1024**2
   b=p.read_bytes();assert p.read_bytes()==b,'Source raced while reading: '+str(p0)
   name=p0.relative_to(W).as_posix();files[name]=b;roles[name]='new-laboratory-and-night-stage'
 # Preserve late245 receipts/helpers without duplicating its frozen full archive.
 perf=W/'work/engine-perf-20261209';parent=Path.home()/'.codex/private/russia-rp-unified/engine-perf-20261209/engine-245-candidate-20261209T043735Z.zip'
 with zipfile.ZipFile(parent)as z:
  old={i.filename:(i.file_size,sha(z.read(i.filename)))for i in z.infolist()}
 for p0 in perf.rglob('*'):
  p=fs(p0);rel=p0.relative_to(perf)
  if not p.is_file()or p.is_symlink()or any(x in excluded for x in rel.parts)or p.name in('source-checkpoint-public.json','SOURCE-CHECKPOINT.json')or p.suffix not in ext:continue
  if p.stat().st_size>16*1024**2:raise ValueError('Late receipt exceeds bound')
  b=p.read_bytes();name=p0.relative_to(W).as_posix()
  if b and old.get(name)!=(len(b),sha(b)):files[name]=b;roles[name]='late245-delta'
 # The246 full source archive is a separate immutable recovery layer.
 skin=W/'work/engine-skin-20261210';parent246=Path.home()/'.codex/private/russia-rp-unified/engine-skin-20261210/engine-246-candidate-20261209T230805Z.zip'
 assert sha(parent246.read_bytes())=='4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45'
 with zipfile.ZipFile(parent246)as z:old246={i.filename:(i.file_size,sha(z.read(i.filename)))for i in z.infolist()}
 for p0 in skin.rglob('*'):
  p=fs(p0);rel=p0.relative_to(skin)
  if not p.is_file()or p.is_symlink()or any(x in excluded for x in rel.parts)or p.name in('source-checkpoint-public.json','SOURCE-CHECKPOINT.json')or 'source-checkpoint-'in p.name or p.suffix not in ext:continue
  assert p.stat().st_size<=16*1024**2;b=p.read_bytes();name=p0.relative_to(W).as_posix()
  if b and old246.get(name)!=(len(b),sha(b)):files[name]=b;roles[name]='late246-delta-after-published-source-archive'
 # Explicit external dependencies used by completed research proofs.
 external_manifest=R/'recovery/evidence-external-dependencies-v2.json'
 external=json.loads(external_manifest.read_bytes());assert external['schema']=='rrp-night-external-evidence-dependencies-v1'
 for row in external['files']:
  name=row['path'];rel=Path(name);assert name.startswith('work/')and not rel.is_absolute()and all(x not in('..','.')for x in rel.parts)
  p=fs(W/name);assert p.is_file()and not p.is_symlink()and p.resolve().is_relative_to(fs(W).resolve())and 0<row['bytes']<=16*1024**2
  b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256']
  if name in files:assert files[name]==b
  else:files[name]=b;roles[name]='new-night-evidence-extra-dependency'
 assert 1<len(files)<=4095 and sum(map(len,files.values()))<=128*1024**2
 # Actual credential canaries remain local and are never copied or printed.
 profile=Path.home()/'.codex/private/russia-rp-unified';key=(profile/'renderer-source-aes256.key').read_bytes();assert len(key)==32
 secrets=[key,key.hex().encode(),base64.b64encode(key),(profile/'keystore.pass').read_text('utf8').strip().encode()]
 ftp=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'));secrets.append(ftp['password'].encode())
 cfg=configparser.ConfigParser();cfg.read(W/'work/unified-launch-20261206/server/private/maze-db.cfg',encoding='utf-8-sig');secrets.append(cfg['client']['password'].strip('"\'').encode())
 for n,b in files.items():assert not any(s in b for s in secrets if len(s)>=5),'Secret canary failed: '+n
 for n,b in files.items():assert fs(W/n).read_bytes()==b,'Source raced; retry with new snapshot'
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');uid=uuid.uuid4().hex[:8];private=profile/'engine-night-20261210';private.mkdir(parents=True,exist_ok=True);target=private/f'engine-night-checkpoint-{stamp}-{uid}.zip'
 m={'schema':'rrp-night-engine-checkpoint-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'deadlineUTC':'2026-12-10T02:00:00Z','members':[{'path':n,'bytes':len(b),'sha256':sha(b),'role':roles[n]}for n,b in sorted(files.items())],'secretCanaryPassed':True,'privateKeysIncluded':False,'actualGame':False,'snapshotIsFinalCompletion':False,'collectorRevision':4,'extraEvidenceDependencyManifestSHA256':sha(external_manifest.read_bytes()),'parent246PlaintextSHA256':'4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45','parent246EncryptedSHA256':'73d3c6befece7a63bbfddc468518ef0eaa3ebeafe9d08368364ddcbc7e901e5e','parent246ReleaseURL':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/tag/russia-rp-v2.4.6','parent245PlaintextSHA256':'236150870e5f981d3e7fc0bf400f9ce2e480dc3b3a1d3199016ff99710f70c78','recoveryReadme':'work/engine-night-20261210/recovery/RECOVERY-NIGHT-v2.txt'}
 with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for n,b in sorted(files.items()):z.writestr(n,b)
  z.writestr('NIGHT-CHECKPOINT.json',(json.dumps(m,indent=2)+'\n').encode())
 with zipfile.ZipFile(target)as z:
  assert z.testzip()is None and len(z.infolist())==len(files)+1
  for row in m['members']:b=z.read(row['path']);assert len(b)==row['bytes']and sha(b)==row['sha256']
 public={n:b for n,b in files.items()if Path(n).suffix in(ext-{'.dll','.so','.rgba','.record','.dff','.npz','.bin','.elf','.o','.obj','.exe','.dxbc','.cso'})and len(b)<=1024**2}
 known=set()
 for s in(W/'work/engine-graphics-20261209/source-checkpoint-public.json',perf/'source-checkpoint-public.json'):
  for f in json.loads(s.read_bytes())['files']:known.add(f['gitBlobSHA1'])
 known.update(json.loads((R/'known-git-blobs.json').read_bytes())['gitBlobSHA1'])
 payload={'files':[]}
 for n,b in sorted(public.items()):
  binary=n.endswith('.png')
  if not binary:b.decode('utf8')
  digest=blob(b);payload['files'].append({'path':n,'bytes':len(b),'sha256':sha(b),'gitBlobSHA1':digest,'knownGitBlob':digest in known,'encoding':'base64'if binary else'utf-8',**({'content':base64.b64encode(b).decode()if binary else b.decode('utf8')}if digest not in known else{})})
 source=R/'source-checkpoint-public.json';source.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf8')
 rec={'schema':'rrp-night-checkpoint-preparation-v1','plaintext':str(target),'bytes':target.stat().st_size,'sha256':sha(target.read_bytes()),'members':len(files)+1,'uncompressedBytes':sum(map(len,files.values())),'publicFiles':len(public),'publicPayloadBytes':source.stat().st_size,'secretCanaryPassed':True,'actualGame':False}
 (R/'snapshots').mkdir(exist_ok=True);(R/'snapshots'/f'{stamp}-{uid}.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec))
if __name__=='__main__':main()
