"""Secret-scanned text checkpoint; binaries and credentials are excluded."""
from pathlib import Path
import base64,configparser,datetime,hashlib,json

import os
def fs(p):
 text=str(p.absolute())
 if os.name!='nt'or text.startswith('\\\\?\\'):return p
 return type(p)('\\\\?\\UNC\\'+text[2:]if text.startswith('\\\\')else'\\\\?\\'+text)
R=fs(Path(__file__).resolve().parent);W=R.parents[1];OLD=R.parent/'engine-perf-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()

def main():
 files={};excluded={'__pycache__','avd','toolchain','emulator-home','publication','capsules','backup','staging'}
 ext={'.cpp','.h','.inc','.xml','.glsl','.vert','.frag','.py','.json','.txt','.md','.map','.cjs','.java','.yml','.yaml','.diff','.log'}
 for p in R.rglob('*'):
  rel=p.relative_to(R)
  if not p.is_file()or p.is_symlink()or any(n in excluded for n in rel.parts):continue
  if 'results'in rel.parts and p.suffix not in('.json','.txt'):continue
  preview=rel.parts[0] in ('sampler','validation','research') and p.suffix=='.png'
  if(p.suffix not in ext and not preview)or p.stat().st_size>=500000 or p.name in('source-checkpoint-public.json','SOURCE-CHECKPOINT.json'):continue
  b=p.read_bytes()
  if not preview:b.decode('utf8')
  files[rel.as_posix()]=b
 files['toolchain/ndk.json']=(R/'toolchain/ndk.json').read_bytes()
 required=R/'recovery-dependencies/required-stage-files.json'
 for row in json.loads(required.read_text('utf8'))['files']:
  if not row.get('publicText',True):continue
  p=(W/row['path']).resolve();assert p.is_relative_to(R.resolve())and p.is_file()and not p.is_symlink()
  b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256'];b.decode('utf8')
  files[p.relative_to(R).as_posix()]=b
 dep=R/'recovery-dependencies/manifest.json'
 if dep.exists():
  for row in json.loads(dep.read_text('utf8'))['files']:
   if not row.get('publicText',True):continue
   p=R/row['bundledPath'];b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256'];files[row['bundledPath']]=b
 handoff=R/'validation/recovery/archive-handoff.json'
 hb=handoff.read_bytes();assert sha(hb)=='27d1543ea79da19ee626ae39cb7732792acf8d3851328c795b5249ce8691f740'
 files['validation/recovery/archive-handoff.json']=hb
 for row in json.loads(hb)['sourceBinding']:
  p=R/row['path'];assert p.is_file()and not p.is_symlink()and p.resolve().is_relative_to(R.resolve())
  b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256']
  files[row['path']]=b
 cfg=configparser.ConfigParser();cfg.read(W/'work/unified-launch-20261206/server/private/maze-db.cfg',encoding='utf-8-sig')
 secrets=[cfg['client']['password'].strip('"\'')]
 ftp=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'));secrets.append(ftp['password'])
 profile=Path.home()/'.codex/private/russia-rp-unified'
 secrets.append((profile/'keystore.pass').read_text('utf8').strip())
 k=(profile/'renderer-source-aes256.key').read_bytes()
 secrets.extend([k.hex(),base64.b64encode(k).decode('ascii')])
 creds=Path.home()/'.codex/private/russia-rp-unified/miniapp-connect-20261208/pending-credentials.private.json'
 if creds.exists():
  d=json.loads(creds.read_text('utf8'));secrets+=list(d['keys'].values())+list(d['passwords'].values())
 for n,b in files.items():
  assert k not in b,'Raw master-key canary: '+n
  assert not any(s.encode()in b for s in secrets if len(s)>=5),'Secret canary: '+n
 for n,b in files.items():assert (R/n).read_bytes()==b,'Checkpoint source raced: '+n
 previews=sorted(n for n in files if n.endswith('.png'));assert sum(len(files[n])for n in previews)<=10*1024**2
 manifest={'schema':'rrp-skin-source-checkpoint-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'secretCanaryPassed':True,'originalGameBinaryOrTextureBankIncluded':False,'renderedPreviewPNGs':previews,'members':[{'path':n,'sha256':sha(b),'bytes':len(b)}for n,b in sorted(files.items())]}
 files['SOURCE-CHECKPOINT.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
 known={f['gitBlobSHA1']for f in json.loads((OLD/'source-checkpoint-public.json').read_text('utf8'))['files']}
 verified=R/'known-git-blobs.json'
 if verified.exists():known.update(json.loads(verified.read_text('utf8'))['gitBlobSHA1'])
 payload={'files':[{'path':n,'gitBlobSHA1':blob(b),'bytes':len(b),'encoding':'base64'if n.endswith('.png')else'utf-8','knownGitBlob':blob(b)in known,**({'content':base64.b64encode(b).decode('ascii')if n.endswith('.png')else b.decode('utf8')}if blob(b)not in known else{})}for n,b in sorted(files.items())]}
 out=R/'source-checkpoint-public.json';out.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf8')
 print(json.dumps({'files':len(files),'newFiles':sum(not f['knownGitBlob']for f in payload['files']),'payloadBytes':out.stat().st_size,'secretCanaryPassed':True}))
if __name__=='__main__':main()
