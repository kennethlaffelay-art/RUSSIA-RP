"""Derive next append-only research snapshot, including explicit246 late delta."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
p=R/'backup_state.py';old=p.read_bytes();s=old.decode('utf8')
s=s.replace("'.dll','.so','.map'}","'.dll','.so','.map','.dff','.npz','.bin','.elf','.hlsl','.c','.cc','.hpp','.cxx','.asm','.xml','.o','.obj','.exe','.dxbc','.cso'}")
anchor=" assert 1<len(files)<=4095 and sum(map(len,files.values()))<=128*1024**2"
assert s.count(anchor)==1
extra=""" # The246 full source archive is a separate immutable recovery layer.
 skin=W/'work/engine-skin-20261210';parent246=Path.home()/'.codex/private/russia-rp-unified/engine-skin-20261210/engine-246-candidate-20261209T230805Z.zip'
 assert sha(parent246.read_bytes())=='4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45'
 with zipfile.ZipFile(parent246)as z:old246={i.filename:(i.file_size,sha(z.read(i.filename)))for i in z.infolist()}
 for p0 in skin.rglob('*'):
  p=fs(p0);rel=p0.relative_to(skin)
  if not p.is_file()or p.is_symlink()or any(x in excluded for x in rel.parts)or p.name in('source-checkpoint-public.json','SOURCE-CHECKPOINT.json')or 'source-checkpoint-'in p.name or p.suffix not in ext:continue
  assert p.stat().st_size<=16*1024**2;b=p.read_bytes();name=p0.relative_to(W).as_posix()
  if b and old246.get(name)!=(len(b),sha(b)):files[name]=b;roles[name]='late246-delta-after-published-source-archive'
"""
s=s.replace(anchor,extra+anchor)
s=s.replace("'snapshotIsFinalCompletion':False,","'snapshotIsFinalCompletion':False,'collectorRevision':2,'parent246PlaintextSHA256':'4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45','parent246EncryptedSHA256':'73d3c6befece7a63bbfddc468518ef0eaa3ebeafe9d08368364ddcbc7e901e5e','parent246ReleaseURL':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/tag/russia-rp-v2.4.6',")
s=s.replace("'recoveryReadme':'work/engine-night-20261210/recovery/README.ru.txt'","'recoveryReadme':'work/engine-night-20261210/recovery/RECOVERY-NIGHT-v2.txt'")
s=s.replace("if Path(n).suffix in(ext-{'.dll','.so','.rgba','.record'})}","if Path(n).suffix in(ext-{'.dll','.so','.rgba','.record','.dff','.npz','.bin','.elf','.o','.obj','.exe','.dxbc','.cso'})and len(b)<=1024**2}")
anchor2=" payload={'files':[]}"
assert s.count(anchor2)==1;s=s.replace(anchor2," known.update(json.loads((R/'known-git-blobs.json').read_bytes())['gitBlobSHA1'])\n"+anchor2)
out=R/'backup_state_v2.py'
if out.exists():assert hashlib.sha256(out.read_bytes()).hexdigest()==json.loads((R/'checkpoint-v2-derivation.json').read_bytes())['sourceSHA256'],'Derived collector changed outside generator'
out.write_bytes(s.encode('utf8'))
(R/'checkpoint-v2-derivation.json').write_text(json.dumps({'schema':'rrp-night-checkpoint-collector-v2-derivation','parentSourceSHA256':hashlib.sha256(old).hexdigest(),'sourceSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'boundsUnchanged':{'maxMembers':4096,'maxFileBytes':16*1024**2,'maxTotalBytes':128*1024**2},'newBinaryExtensionsEncryptedArchiveOnly':['.dff','.npz','.bin','.elf'],'late246DeltaParentPlainSHA256':'4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45','largeDiagnosticTextOver1MiBEncryptedOnly':True},indent=2)+'\n')
