"""Explicit public source allowlist plus private complete recovery ZIP; never deploys."""
from pathlib import Path
import configparser,datetime,hashlib,json,re,shutil,subprocess,zipfile
R=Path(__file__).resolve().parent; W=R.parents[1]
P=Path.home()/'.codex/private/russia-rp-unified/miniapp-connect-20261208'
BASE=W/'work/resource-import-20261207/shop-restore/purchase-review/final-services-server'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out=W/'outputs/RUSSIA-RP-MiniApp-integration-20261208.zip'
 assert not out.exists(),'Refusing to overwrite an existing delivery'
 files={}
 def add(p,n=None):
  assert p.is_file() and not p.is_symlink(),str(p)
  n=n or p.relative_to(R).as_posix();assert n not in files,n
  files[n]=p.read_bytes()
 for p in (R/'backend').iterdir():
  if p.is_file() and p.suffix in ('.mjs','.js','.json','.sql','.example','.py','.txt'):add(p)
 for folder in ('backend/test','backend/verification','review','delivery'):
  for p in (R/folder).rglob('*'):
   if p.is_file() and p.suffix in ('.mjs','.js','.cjs','.json','.txt','.tap','.diff'):add(p)
 for n in ('telegram_bridge.inc','tgl_sha256.inc','telegram_bridge.ini.example','build_game.py','GAME-HANDOFF.txt','game-build-verification.json','crypto-vector-verification.json','game-state-verification.json','backend-cross-language-verification.json','test_cross_language.py','cross_backend_driver.mjs','test_game_state.py','test_sha256.py','native-transport-qa/run.py','native-transport-qa/verification.json'):add(R/'game'/n)
 for n in ('access-inventory.json','private-provisioning-report.json','reference-and-tls-report.json','vps-public-inventory.json','local-sql-verification.json','test_local_sql.py','test_local_sql.mjs','probe_access.py','probe_vps_web.py','prepare_private_provisioning.py','verify_delivery_inputs.py','package_delivery.py'):add(R/n)
 old=W/'work/miniapp-crmp-20261207'
 for n in ('README.txt','READ-ONLY-GRANTS.sql.example','schema-miniapp.sql','live-schema.json','ACCOUNT-ADMIN.txt','account-admin-mapping.json','PROPERTY-VEHICLE.txt','property-vehicle-mapping.json','vehicle-models.json','vehicle-models.csv','handoff-verification.json'):
  add(old/n,'reference-schema/'+n)
 secrets=[]
 pending=json.loads((P/'pending-credentials.private.json').read_text('utf8'))
 secrets.extend(pending['passwords'].values());secrets.extend(pending['keys'].values())
 ftp=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'));secrets.append(ftp['password'])
 cfg=configparser.ConfigParser();cfg.read(W/'work/unified-launch-20261206/server/private/maze-db.cfg',encoding='utf-8-sig')
 secrets.append(cfg['client']['password'].strip('"\''))
 server=(P/'live-baseline/server.cfg').read_text('cp1251')
 for line in server.splitlines():
  if line.strip().lower().startswith('rcon_password '):secrets.append(line.split(None,1)[1].strip())
 reference=json.loads((P/'reference-account.private.json').read_text('utf8'));reference_names=[]
 def names(obj):
  if isinstance(obj,dict):
   for k,v in obj.items():
    if k.lower() in ('name','nickname') and isinstance(v,str):reference_names.append(v)
    else:names(v)
  elif isinstance(obj,list):
   for v in obj:names(v)
 names(reference)
 # The diagnostic reference is the canonical owner. Its reserved nickname is
 # already a program constant in the unmodified gameplay authorization code,
 # catalog builder, generated catalog and synthetic test. These are source
 # constants, never a private SELECT result/account record. Pin their scope;
 # passwords and keys receive no exceptions.
 constant_paths={'backend/build_catalog.py','backend/catalog.json','backend/test/repository.test.mjs','reference-schema/account-admin-mapping.json'}
 constant_matches=[]
 for n,b in files.items():
  if any(v.encode()in b for v in reference_names):
   assert n in constant_paths,'Unexpected reference identity in public member: '+n
   constant_matches.append(n)
 needles={x.encode() for x in secrets if isinstance(x,str) and len(x)>=5}
 matches=[]
 for n,b in files.items():
  if any(x in b for x in needles):matches.append(n)
  assert not re.search(r'(^|/)(node_modules|\.tooling|stage|private|local-sql-qa-[^/]+)(/|$)',n),n
 assert not matches,'Private canary matched public members: '+json.dumps(matches)
 manifest={'schema':'rrp-miniapp-public-source-kit-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'prepared_not_deployed','secretCanaryScanPassed':True,'productionCredentialsIncluded':False,'privateReferenceQueryResultIncluded':False,'existingOwnerCodeConstantFiles':constant_matches,'ownerNameConstantIsNotAPlayerRecordExport':True,'members':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(files.items())]}
 files['MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
 out.parent.mkdir(exist_ok=True)
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for n,b in sorted(files.items()):z.writestr(n,b)
 with zipfile.ZipFile(out)as z:
  assert z.testzip()is None
  assert all(z.read(n)==b for n,b in files.items())
 # Public GitHub export is derived from exactly the audited bytes, not a rescan
 # of mutable implementation folders. No private/recovery material enters it.
 export=R/'delivery-public.json'
 assert not export.exists()
 export.write_text(json.dumps({'files':[{'path':n,'encoding':'utf-8','content':b.decode('utf-8')} for n,b in sorted(files.items())]},ensure_ascii=False),encoding='utf8')
 full={}
 def private_add(p,n):
  assert p.is_file() and not p.is_symlink(),str(p)
  b=p.read_bytes()
  if n in full:assert full[n]==b
  full[n]=b
 for n,b in files.items():full['source-kit/'+n]=b
 for p in (R/'backend').iterdir():
  if p.is_file() and p.suffix in ('.mjs','.js','.json','.sql','.example','.py','.txt'):private_add(p,p.relative_to(W).as_posix())
 for folder in ('backend/test','review','delivery'):
  for p in (R/folder).rglob('*'):
   if p.is_file() and p.suffix in ('.mjs','.js','.cjs','.json','.txt','.tap','.diff'):private_add(p,p.relative_to(W).as_posix())
 pins=json.loads((BASE.parent/'narrow-build-verification.json').read_text('utf8'))['sourcePins']
 for row in pins:
  for base in (BASE,R/'game/stage'):private_add(base/row['path'],(base/row['path']).relative_to(W).as_posix())
 for n in ('gamemodes/telegram_bridge.inc','gamemodes/tgl_sha256.inc','gamemodes/rrp-telegram-bridge.amx'):private_add(R/'game/stage'/n,(R/'game/stage'/n).relative_to(W).as_posix())
 for p in (R/'game').iterdir():
  if p.is_file() and p.suffix in ('.inc','.py','.json','.example','.mjs','.txt','.diff'):private_add(p,p.relative_to(W).as_posix())
 for p in R.iterdir():
  if p.is_file() and p.suffix in ('.py','.mjs','.json') and p.name!='delivery-public.json':private_add(p,p.relative_to(W).as_posix())
 for p in (W/'work/compiler/pawnc-3.10.10-windows/bin').iterdir():
  if p.is_file():private_add(p,p.relative_to(W).as_posix())
 private_add(BASE.parent/'narrow-build-verification.json',(BASE.parent/'narrow-build-verification.json').relative_to(W).as_posix())
 private_add(BASE/'gamemodes/rrp-purchase-services-final.amx',(BASE/'gamemodes/rrp-purchase-services-final.amx').relative_to(W).as_posix())
 for p in (P/'live-baseline').rglob('*'):
  if p.is_file():private_add(p,'private-recovery/live-baseline/'+p.relative_to(P/'live-baseline').as_posix())
 for n in ('miniapp.env.pending','telegram_bridge.ini.pending','provision-admin.private.sql','pending-credentials.private.json','reference-account.private.json'):private_add(P/n,'private-recovery/'+n)
 # Original game/FTP credentials are already present in the private live
 # baseline; profiles stay recoverable only inside authenticated ciphertext.
 for n in ('maze-db.cfg','maze-ftp.json'):private_add(W/'work/unified-launch-20261206/server/private'/n,'private-recovery/'+n)
 for p in old.iterdir():
  if p.is_file() and p.suffix in ('.json','.txt','.example','.sql','.csv','.py'):private_add(p,p.relative_to(W).as_posix())
 full['RECOVERY-MANIFEST.json']=(json.dumps({'format':'private-zip-for-AES-256-GCM','publicKitSHA256':sha(out.read_bytes()),'gameCandidateSHA256':sha((R/'game/stage/gamemodes/rrp-telegram-bridge.amx').read_bytes()),'masterEncryptionKeyIncluded':False,'members':[{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(full.items())]},indent=2)+'\n').encode()
 private_zip=P/'RUSSIA-RP-MiniApp-full-source-20261208.zip'
 assert not private_zip.exists()
 with zipfile.ZipFile(private_zip,'x',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for n,b in sorted(full.items()):z.writestr(n,b)
 with zipfile.ZipFile(private_zip)as z:
  assert z.testzip()is None and all(z.read(n)==b for n,b in full.items())
 identity=subprocess.check_output(['whoami'],text=True).strip()
 acl=subprocess.run(['icacls',str(private_zip),'/inheritance:r','/grant:r',identity+':(F)','SYSTEM:(F)'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
 assert acl.returncode==0,'Private ZIP ACL restriction failed'
 report={'status':'packaged_not_deployed','publicZIP':str(out),'publicBytes':out.stat().st_size,'publicSHA256':sha(out.read_bytes()),'publicMembers':len(files),'secretCanaryScanPassed':True,'privateRecoveryZIP':str(private_zip),'privateRecoveryBytes':private_zip.stat().st_size,'privateRecoverySHA256':sha(private_zip.read_bytes()),'privateRecoveryMembers':len(full),'privateZIPAccessRestricted':True,'masterEncryptionKeyIncluded':False,'candidateGameSHA256':sha((R/'game/stage/gamemodes/rrp-telegram-bridge.amx').read_bytes()),'productionDeploymentPerformed':False}
 (R/'delivery-package-report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report))
if __name__=='__main__':main()
