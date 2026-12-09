"""Append-only recovery archive of this stage, excluding credentials and VMs."""
from pathlib import Path
import argparse,base64,configparser,datetime,hashlib,json,zipfile

import os
def fs(p):
 text=str(p.absolute())
 if os.name!='nt'or text.startswith('\\\\?\\'):return p
 return type(p)('\\\\?\\UNC\\'+text[2:]if text.startswith('\\\\')else'\\\\?\\'+text)
R=fs(Path(__file__).resolve().parent);W=R.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def sha_file(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--label',choices=('wip','candidate','final'),required=True);a=ap.parse_args()
 stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 private=Path.home()/'.codex/private/russia-rp-unified/engine-skin-20261210';private.mkdir(parents=True,exist_ok=True)
 target=private/('engine-246-'+a.label+'-'+stamp+'.zip');files={}
 excluded={'avd','toolchain','__pycache__','emulator-home','backup','publication','capsules','staging'}
 ext={'.py','.cpp','.h','.inc','.xml','.glsl','.vert','.frag','.java','.json','.txt','.diff','.map','.md','.toml','.log','.yml','.yaml','.cjs'}
 for p in R.rglob('*'):
  rel=p.relative_to(R)
  if not p.is_file()or p.is_symlink()or any(n in excluded for n in rel.parts):continue
  if 'results'in rel.parts and(p.suffix not in('.json','.txt')or p.stat().st_size>1024**2):continue
  if p.name in('source-checkpoint-public.json','SOURCE-CHECKPOINT.json'):continue
  own_preview=rel.parts[0] in ('sampler','validation','research')
  binary=p.suffix in('.so','.dex','.class')and(rel.parts[0]in('build','validation')or own_preview)
  rendered=own_preview and p.suffix=='.png'
  lab_apk=rel.parts[0]=='validation' and p.suffix=='.apk' and p.stat().st_size<=2*1024**2
  preview_input=tuple(rel.parts[:2])in(('research','car-preview'),('research','world-material-preview'))and p.suffix in('.dff','.npz','.rgba','.bin')and p.stat().st_size<=4*1024**2
  if p.suffix not in ext and not binary and not rendered and not lab_apk and not preview_input:continue
  b=p.read_bytes();assert len(b)<=16*1024**2,'Oversized recovery input: '+str(rel);files[rel.as_posix()]=b
 files['toolchain/ndk.json']=(R/'toolchain/ndk.json').read_bytes()
 required=R/'recovery-dependencies/required-stage-files.json'
 assert required.is_file(),'Current source/artifact closure missing'
 for row in json.loads(required.read_text('utf8'))['files']:
  p=(W/row['path']).resolve();assert p.is_relative_to(R.resolve())and p.is_file()and not p.is_symlink()
  b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256']and len(b)<=16*1024**2
  files[p.relative_to(R).as_posix()]=b
 assert sum(len(b)for n,b in files.items()if n.startswith(('sampler/','validation/','research/'))and n.endswith('.png'))<=10*1024**2,'Preview image budget exceeded'
 dep=R/'recovery-dependencies/manifest.json'
 if dep.exists():
  for row in json.loads(dep.read_text('utf8'))['files']:
   p=R/row['bundledPath'];b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256'];files[row['bundledPath']]=b
 handoff=R/'validation/recovery/archive-handoff.json'
 hb=handoff.read_bytes();assert sha(hb)=='27d1543ea79da19ee626ae39cb7732792acf8d3851328c795b5249ce8691f740'
 files['validation/recovery/archive-handoff.json']=hb
 for row in json.loads(hb)['sourceBinding']:
  p=R/row['path'];assert p.is_file()and not p.is_symlink()and p.resolve().is_relative_to(R.resolve())
  b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256']
  files[row['path']]=b
 cfg=configparser.ConfigParser();cfg.read(W/'work/unified-launch-20261206/server/private/maze-db.cfg',encoding='utf-8-sig')
 ftp=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'))
 secrets=[cfg['client']['password'].strip('"\'').encode(),ftp['password'].encode()]
 profile=Path.home()/'.codex/private/russia-rp-unified'
 if (profile/'keystore.pass').exists():secrets.append((profile/'keystore.pass').read_bytes().strip())
 if (profile/'renderer-source-aes256.key').exists():
  k=(profile/'renderer-source-aes256.key').read_bytes();secrets += [k,k.hex().encode(),base64.b64encode(k)]
 creds=profile/'miniapp-connect-20261208/pending-credentials.private.json'
 if creds.exists():
  d=json.loads(creds.read_text('utf8'));secrets += [s.encode()for s in list(d['keys'].values())+list(d['passwords'].values())]
 for n,b in files.items():assert not any(s in b for s in secrets if len(s)>=5),'Secret canary: '+n
 builds={}
 for p in('full','compat'):
  report=R/'build/game'/('246-'+p+'-build-report.json')
  if not report.exists():assert a.label=='wip';continue
  d=json.loads(report.read_text('utf8'));apk=Path(d['candidate']);assert sha_file(apk)==d['apkSHA256']and d['versionCode']==100
  builds[p]={'name':apk.name,'bytes':apk.stat().st_size,'sha256':d['apkSHA256']}
 if a.label!='wip':assert set(builds)=={'full','compat'}
 manifest={'schema':'rrp-skin-recovery-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':a.label+'_not_physical_Game_qualified','baseAPK_SHA256':'f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31','baseRecoveryURL':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/tag/russia-rp-v2.4.5','candidateAPKs':builds,'noSigningKeyOrMasterAESKeyIncluded':True,'secretCanaryPassed':True,'gameBridgeInstalled':False,'members':[{'path':n,'bytes':len(b),'sha256':sha(b)}for n,b in sorted(files.items())]}
 with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for n,b in sorted(files.items()):z.writestr('work/engine-skin-20261210/'+n,b)
  z.writestr('RECOVERY-MANIFEST.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 for n,b in files.items():assert (R/n).read_bytes()==b,'Recovery input raced: '+n
 with zipfile.ZipFile(target)as z:assert z.testzip()is None
 report={'schema':'rrp-skin-recovery-input-v1','privateZIP':str(target),'bytes':target.stat().st_size,'sha256':sha(target.read_bytes()),'members':len(files)+1,'allMembersVerified':True,'secretCanaryPassed':True,'keyIncluded':False,'plaintextUploaded':False}
 out=R/'backup';out.mkdir(exist_ok=True);(out/('release-input-'+stamp+'.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
