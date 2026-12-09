"""Seal bounded APK update metadata; no APK body hashing or device action."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,zipfile
OUT=Path(__file__).resolve().parent;W=OUT.parents[4];STUDY=OUT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(path):
 h=hashlib.sha256()
 with path.open('rb')as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def pin(path):return {'path':path.relative_to(W).as_posix(),'bytes':path.stat().st_size,'sha256':digest(path)}
def verify(row):
 path=W/row['path'];assert path.stat().st_size==row['bytes']and digest(path)==row['sha256'],row['path']
def main():
 parsed={p.name:json.loads(p.read_text('utf8'))for p in OUT.glob('*.json')if p.name!='HANDOFF.json'}
 data=parsed['apk-identity-proof.json'];contract=parsed['update-contract.json'];receipt=parsed['receipt-bindings.json']
 assert len(data['profiles'])==3 and len(contract['externalPrimarySources'])==12
 assert data['samePresentedCertificateAcrossProfiles']and data['profiles']['retained201']['package']!='com.russiarp.client'
 for row in contract['evidence'].values():verify(row)
 verify(data['existingCurrentQualification']);verify(data['historical201Receipt']);verify(data['AXMLReader'])
 verify(receipt['currentQualification']);verify(receipt['historical201']['receipt']);verify(receipt['historical201']['readableReceipt'])
 for row in receipt['currentProfiles'].values():
  verify(row['buildReceipt'])
  for item in row['officialToolLogs'].values():verify(item)
 for row in data['profiles'].values():
  path=W/row['path'];assert path.stat().st_size==row['bytes']
  with zipfile.ZipFile(path)as z:assert sha(z.read('AndroidManifest.xml'))==row['manifestSHA256']
  block=row['signingMetadata']
  with path.open('rb')as f:f.seek(block['signingBlockOffset']);raw=f.read(block['signingBlockBytes'])
  assert len(raw)==block['signingBlockBytes']and sha(raw)==block['signingBlockSHA256']
  assert all(len(s['signers'])==1 and not s['signers'][0]['proofOfRotationAttributePresent']for s in block['schemes'])
 prior=[]
 scopes=[('ui/HANDOFF.json','3b0c1b1080ca4c54962cbebb12e447f5fc15e71e2a7d2fd4dcfa6208f9ff7e49'),
         ('ui/bootstrap/HANDOFF.json','5fb803583db30a91ed28c4e2bf5af61c0c97ce8b01a4aaaf2b1c7e48651e4fa7'),
         ('ui/gui-lifecycle/HANDOFF.json','a38782ea5b4892b1fb936a172f1e8fba926ba8a7e4443879dae5d7c5ab163d83'),
         ('ui/resource-resolution/HANDOFF.json','b53bb34a31c547a7e1e6146e73bb25e7f844729997e6f44f0842f08829285fc8'),
         ('cache/installer-recovery/HANDOFF.json','52c9886473ec4795c5601fdd6dfdc989bf09fbc6d9d5daa2244ae71e1a704c53')]
 for name,expected in scopes:
  path=STUDY/name;assert digest(path)==expected
  old=json.loads(path.read_text('utf8'))
  for row in old['files']:verify(row)
  prior.append({**pin(path),'pinnedFilesVerified':len(old['files']),'rewritten':False})
 files=[{**pin(path),'publicPolicy':'curated-or-small-evidence'}for path in sorted(OUT.iterdir())if path.is_file()and path.name!='HANDOFF.json']
 report={'schema':'rrp-apk-update-contract-sealed-handoff-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'sealed-research-complete',
         'scope':OUT.relative_to(W).as_posix(),'entrypoints':['GUIDE.ru.txt','update-contract.json'],
         'counts':{'profiles':3,'freshManifests':3,'freshPublicSigningBlocks':3,'currentOfficialReceiptProfiles':2,'primaryDocuments':12},
         'checks':{'allJSONParsed':len(parsed),'allEvidencePinsVerified':True,'freshBoundedManifestAndSigningBlockHashes':True,'priorScopes':prior},
         'mainFindings':['Retained2.0.1 is com.russiarp.moshud/code82; current full/compat are com.russiarp.client/code97. It is a package transition, not an in-place update relationship.',
                         'All3 expose the same public certificate SHA256464b211c… and ARM64/ARMv7 with minSDK26/targetSDK36; no extracted v3 proof-of-rotation attribute.',
                         'Current full/compat official v2/v3 and alignment evidence is inherited from exact pinned receipts; sparse certificate reading alone does not validate protected APK payload.',
                         'Installer status, launcher opening, cache verification and actual Game are separate gates; historical user failure remains undiagnosed without that attempt installer result.',
                         'Package rename does not automatically transfer current-context private journal/preferences/URI grants solely because shared RMLT and certificate exist.'],
         'runtimeClaims':{'installOrUninstall':False,'ADBOrPhone':False,'APKModified':False,'privateKeyOrKeystoreRead':False,
                          'wholeAPKRehashed':False,'freshApksignerPayloadVerify':False,'GameExecuted':False},
         'limits':['Fresh bounded public metadata and qualified existing exact-artifact receipts only; current installation flags remain unverified.',
                   'Historical2.0.1 install/translatedARM32 result is not the user phone or native ARM64/Game success.',
                   'No specific cause inferred for the past failed installation and no phone logs requested.',
                   'v3 signer SDK bounds and v3 presence do not change manifest minSDK or establish rotation.',
                   'Earlier five scopes are sealed and unchanged.'],
         'archivePolicy':'All files in this scope are compact analysis/source metadata suitable for the public study snapshot; no APKs, keys or source payload copies added.',
         'files':files}
 target=OUT/'HANDOFF.json';target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
 print(json.dumps({'handoff':pin(target),'files':len(files),'priorPins':[r['pinnedFilesVerified']for r in prior],'sealed':True}))
if __name__=='__main__':main()
