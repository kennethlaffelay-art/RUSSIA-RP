"""Secret-scanned source checkpoint and authenticated-recovery ZIP inputs.
Only this new study stage is read. Runtime APKs, player data and SDKs are external.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,base64,configparser,hashlib,json,zipfile
R=Path(__file__).resolve().parent;W=R.parents[1]
TEXT={'.py','.json','.txt','.md','.h','.cpp','.glsl','.vert','.frag','.java','.yml','.yaml','.cjs','.log'}
SKIP={'backup','snapshots','publication','toolchain','__pycache__'}
PUBLIC_EXCLUDE={'study/cache/native-caps-discovery/bank-selection/mp-selector-proof-v1.json'}
PUBLIC_EXCLUDE_PREFIX=('study/ui/resource-resolution/platform/',
                       'study/integration/world-environment/') # explicit byte-pinned review below
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--label',choices=('wip','final'),default='wip');a=ap.parse_args()
 files={};public={};json_checked=0
 for p in R.rglob('*'):
  rel=p.relative_to(R)
  if not p.is_file()or p.is_symlink()or any(n in SKIP for n in rel.parts):continue
  if p.name in('source-checkpoint-public.json','SOURCE-CHECKPOINT.json'):continue
  text=p.suffix in TEXT;picture=p.suffix=='.png';binary=p.suffix in('.so','.dll')
  if not(text or picture or binary):continue
  # One bounded FrameList trace is kept complete, private and compressed.
  limit=8*1024**2 if rel.as_posix()=='study/cache/vehicle-frames/vehicle-frames-raw.json' else 4*1024**2
  assert p.stat().st_size<=limit,'Oversized study input: '+str(rel)
  b=p.read_bytes();name=rel.as_posix();files[name]=b
  if text:b.decode('utf8')
  if p.suffix=='.json':
   def reject_constant(value):raise ValueError('Non-JSON numeric constant in '+name)
   json.loads(b.decode('utf8'),parse_constant=reject_constant);json_checked+=1
  # Large raw traces stay complete in the authenticated private recovery ZIP.
  # The source checkpoint carries their hashes; concise curated reports are public.
  if (text or picture) and len(b)<=600000 and name not in PUBLIC_EXCLUDE and not name.startswith(PUBLIC_EXCLUDE_PREFIX):public[name]=b
 # Respect explicit disposition data from captured owned handoffs. Complete raw
 # evidence remains in the authenticated private ZIP with its exact member SHA.
 disposition_excluded=set()
 def dispositions(node):
  if isinstance(node,dict):
   if str(node.get('snapshotDisposition','')).startswith('archive-only')and isinstance(node.get('path'),str):
    q=(W/node['path']).resolve()
    if q.is_relative_to(R.resolve()):disposition_excluded.add(q.relative_to(R.resolve()).as_posix())
   for value in node.values():dispositions(value)
  elif isinstance(node,list):
   for value in node:dispositions(value)
 for name,b in files.items():
  if Path(name).name=='HANDOFF.json':dispositions(json.loads(b.decode('utf8')))
 # Root-reviewed exact final subset. Future world files stay archive-only;
 # the immutable allowlist cannot silently expand.
 world_prefix='study/integration/world-environment/'
 reviewed_name='publication-policies/world-environment-final-v2.json'
 reviewed_count=0
 if reviewed_name in files:
  reviewed=files[reviewed_name]
  assert sha(reviewed)=='e16bbd567557fae456dd1e588bdd64f4f7e49a1004bd75facca5ac1f8f0ae721'
  allow=json.loads(reviewed.decode('utf8'))
  assert not allow['clockConcernCallerDetailIncluded']and not allow['mismatchFixtureIncluded']
  for row in allow['files']:
   leaf=row['name'];assert leaf==Path(leaf).name and leaf not in('', '.', '..')
   name=world_prefix+leaf;b=files[name]
   assert len(b)==row['bytes']and sha(b)==row['sha256']and len(b)<=600000
   assert Path(name).suffix in TEXT
   public[name]=b;reviewed_count+=1
  public[reviewed_name]=reviewed
 for name in disposition_excluded:public.pop(name,None)
 assert sum(map(len,files.values()))<=64*1024**2,'Study snapshot budget exceeded'
 cfg=configparser.ConfigParser();cfg.read(W/'work/unified-launch-20261206/server/private/maze-db.cfg',encoding='utf-8-sig')
 ftp=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'))
 secrets=[cfg['client']['password'].strip('"\'').encode(),ftp['password'].encode()]
 profile=Path.home()/'.codex/private/russia-rp-unified'
 for n in('keystore.pass','renderer-source-aes256.key'):
  p=profile/n
  if p.exists():
   key=p.read_bytes();secrets += [key,key.strip(),key.hex().encode(),base64.b64encode(key)]
 pending=profile/'miniapp-connect-20261208/pending-credentials.private.json'
 if pending.exists():
  d=json.loads(pending.read_text('utf8'));secrets += [s.encode()for s in list(d['keys'].values())+list(d['passwords'].values())]
 for n,b in files.items():assert not any(s in b for s in secrets if len(s)>=5),'Secret canary failed: '+n
 for n,b in files.items():assert (R/n).read_bytes()==b,'Study input changed during snapshot: '+n
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');base=json.loads((R/'status.json').read_text('utf8'))
 manifest={'schema':'rrp-morning-study-recovery-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':a.label,'noSigningKeyOrMasterAESKeyIncluded':True,'secretCanaryPassed':True,'gameBridgeInstalled':False,'candidateAPKs':{k:{'sha256':base['base'+k.title()+'APK_SHA256']}for k in('full','compat')},'baselineVersion':base['baseVersion'],'newProductionBuildIncluded':False,'members':[{'path':n,'bytes':len(b),'sha256':sha(b)}for n,b in sorted(files.items())]}
 dest=profile/'project-study-20261209';dest.mkdir(parents=True,exist_ok=True);target=dest/('project-study-'+a.label+'-'+stamp+'.zip')
 with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for n,b in sorted(files.items()):z.writestr('work/project-study-20261209/'+n,b)
  z.writestr('RECOVERY-MANIFEST.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 with zipfile.ZipFile(target)as z:assert z.testzip()is None
 for n,b in files.items():assert (R/n).read_bytes()==b,'Study input raced archive: '+n
 pmanifest={'schema':'rrp-project-study-source-v1','createdUTC':manifest['createdUTC'],'secretCanaryPassed':True,'originalGameBinaryOrTextureBankIncluded':False,'members':[{'path':n,'bytes':len(b),'sha256':sha(b)}for n,b in sorted(public.items())],'archiveOnlyMembers':[{'path':n,'bytes':len(b),'sha256':sha(b),'reason':'raw trace or binary; complete in encrypted recovery ZIP'}for n,b in sorted(files.items())if n not in public]}
 public['SOURCE-CHECKPOINT.json']=(json.dumps(pmanifest,ensure_ascii=False,indent=2)+'\n').encode()
 known=set();old=W/'work/engine-late-20261208/source-checkpoint-public.json'
 if old.exists():known.update(f['gitBlobSHA1']for f in json.loads(old.read_text('utf8'))['files'])
 local=R/'known-git-blobs.json'
 if local.exists():known.update(json.loads(local.read_text('utf8'))['gitBlobSHA1'])
 payload={'files':[{'path':n,'bytes':len(b),'sha256':sha(b),'gitBlobSHA1':gitsha(b),'encoding':'base64'if n.endswith('.png')else'utf-8','knownGitBlob':gitsha(b)in known,**({'content':base64.b64encode(b).decode()if n.endswith('.png')else b.decode('utf8')}if gitsha(b)not in known else{})}for n,b in sorted(public.items())]}
 (R/'source-checkpoint-public.json').write_text(json.dumps(payload,ensure_ascii=False),encoding='utf8')
 receipt={'schema':'rrp-study-snapshot-input-v1','privateZIP':str(target),'bytes':target.stat().st_size,'sha256':sha(target.read_bytes()),'members':len(files)+1,'publicFiles':len(public),'JSONFilesParsed':json_checked,'explicitArchiveOnlyDispositions':len(disposition_excluded),'reviewedWorldPublicAllowlistFiles':reviewed_count,'allMembersVerified':True,'secretCanaryPassed':True,'keyIncluded':False,'plaintextUploaded':False}
 backup=R/'backup';backup.mkdir(exist_ok=True);(backup/('input-'+stamp+'.json')).write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
 print(json.dumps(receipt),flush=True)
if __name__=='__main__':main()
