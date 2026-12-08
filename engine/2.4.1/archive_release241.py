"""Create a bounded, reproducible recovery input without private credentials."""
from pathlib import Path
import argparse,configparser,datetime,hashlib,json,zipfile
R=Path(__file__).resolve().parent;W=R.parents[1]

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--label',default='candidate');args=ap.parse_args()
 assert args.label in ('candidate','final')
 stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 private=Path.home()/'.codex/private/russia-rp-unified/engine-upgrade-20261208'
 assert private.is_dir(),'Existing private backup directory required'
 target=private/('engine-241-'+args.label+'-'+stamp+'.zip');files={}
 excluded={'avd','toolchain','__pycache__','smali-baseline','smali-candidate','host-fixtures','candidate-opaque','records-opaque','records-alpha-QA-only','backup','capsules','publication','resource-parts','emulator-home','standalone','staging'}
 sources={'.py','.cpp','.h','.glsl','.java','.json','.txt','.diff','.map','.md','.toml','.yml','.yaml','.cjs'}
 for p in R.rglob('*'):
  rel=p.relative_to(R)
  if not p.is_file() or p.is_symlink() or any(n in excluded for n in rel.parts):continue
  if p.name in ('source-checkpoint-public.json','release-public-payload.json'):continue
  # Reports preserve observed results; large images/driver caches are not recovery inputs.
  if 'results' in rel.parts and (p.suffix not in ('.json','.txt') or p.stat().st_size>2*1024**2):continue
  binary=p.suffix in ('.so','.dex','.class') and (rel.parts[0]=='build' or rel.parts[:2]==('assets','client-patch'))
  pack=False  # Generation23 pack is unchanged and pinned by the public2.4.0 reference.
  if p.suffix not in sources and not binary and not pack:continue
  b=p.read_bytes();assert len(b)<=64*1024**2,'Unexpected recovery member size: '+str(rel)
  files[rel.as_posix()]=b
 # Preserve the small pinned compiler manifest, never the large SDK/NDK installation.
 files['toolchain/ndk.json']=(R/'toolchain/ndk.json').read_bytes()
 # Scan known secrets in the bounded member set, never print the secret values.
 cfg=configparser.ConfigParser();cfg.read(W/'work/unified-launch-20261206/server/private/maze-db.cfg',encoding='utf-8-sig')
 secrets=[cfg['client']['password'].strip('"\'')]
 ftp=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'));secrets.append(ftp['password'])
 creds=Path.home()/'.codex/private/russia-rp-unified/miniapp-connect-20261208/pending-credentials.private.json'
 if creds.exists():
  d=json.loads(creds.read_text('utf8'));secrets+=list(d['keys'].values())+list(d['passwords'].values())
 for n,b in files.items():assert not any(s.encode() in b for s in secrets if len(s)>=5),'Secret canary matched member: '+n
 builds={}
 for profile in ('full','compat'):
  p=R/'build/game'/('241-'+profile+'-build-report.json');d=json.loads(p.read_text('utf8'))
  apk=Path(d['candidate']);assert apk.is_file() and sha(apk.read_bytes())==d['apkSHA256']
  assert d['versionCode']==95 and d['certificateSHA256']=='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
  builds[profile]={'name':apk.name,'bytes':apk.stat().st_size,'sha256':d['apkSHA256']}
 manifest={'schema':'rrp-engine241-recovery-manifest-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':args.label+'_component_qualified_not_physical_Game_qualified','baseAPK_SHA256':'58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6','baseRecoveryURL':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/tag/russia-rp-v2.4.0','candidateAPKs':builds,'noSigningKeyOrMasterAESKeyIncluded':True,'secretCanaryPassed':True,'gameBridgeInstalled':False,'originalLargeAssetsRecoverFromPinnedPublicBase':True,'resourcePackReference':{'url':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.4.0/resources-bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854.zip','sha256':'bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854','bytes':33933648},'members':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(files.items())]}
 with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for n,b in sorted(files.items()):z.writestr('work/engine-upgrade-20261208/'+n,b)
  z.writestr('RECOVERY-MANIFEST.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 for n,b in files.items():assert (R/n).read_bytes()==b,'Recovery input changed during snapshot: '+n
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for n,b in files.items():assert z.read('work/engine-upgrade-20261208/'+n)==b
 report={'schema':'rrp-engine241-recovery-input-v1','privateZIP':str(target),'bytes':target.stat().st_size,'sha256':sha(target.read_bytes()),'members':len(files)+1,'allMembersVerified':True,'secretCanaryPassed':True,'keyIncluded':False,'plaintextUploaded':False}
 out=R/'backup';out.mkdir(exist_ok=True);(out/('release-input-'+stamp+'.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
