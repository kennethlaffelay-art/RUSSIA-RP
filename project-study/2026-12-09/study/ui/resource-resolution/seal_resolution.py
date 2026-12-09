"""Verify bounded read-only resource/snapshot research and prior sealed scopes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,zipfile
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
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
 data=parsed['java-paths-raw.json'];contract=parsed['resource-resolution-contract.json'];resource=parsed['resource-entry-proof.json']
 assert data['classCount']==15116 and data['methodsScanned']==106339 and len(data['directCallSites'])==74
 assert len(contract['methodPins'])==33 and resource['uniqueResourceIDs']==8069
 assert contract['snapshotCache']['directJavaCallersOfSetToImageView']==[]
 for group in('ownedSourcePins','platformSourcePins','evidence'):
  for row in contract[group].values():verify(row)
 primary=parsed['primary-source-pins.json'];assert len(primary['files'])==14
 for row in primary['files']:verify(row)
 assert {r['path']for r in contract['platformSourcePins'].values()}=={r['path']for r in primary['files']}
 # Method hashes bind the compact claims to actual source bytecode evidence.
 actual={(m['method']['class'],m['method']['name'],m['method']['prototype']):m for c in data['selectedClasses'].values()for m in c['methods']}
 for m in data['gameDynamicLookupBodies']:actual[(m['method']['class'],m['method']['name'],m['method']['prototype'])]=m
 for row in contract['methodPins'].values():assert row['codeWordsSHA256']==actual[(row['class'],row['method'],row['prototype'])]['codeWordsSHA256']
 first=json.loads((OUT.parent/'apk-inventory.json').read_text('utf8'))
 with zipfile.ZipFile(W/data['APK'])as z:
  for name,row in data['DEX'].items():
   h=hashlib.sha256();size=0
   with z.open(name)as f:
    for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk);size+=len(chunk)
   assert size==row['bytes']and h.hexdigest()==row['sha256'],name
  assert sha(z.read('resources.arsc'))==resource['resourcesARSC_SHA256']
  assert sha(z.read('AndroidManifest.xml'))==first['manifest']['sha256']
  assert sha(z.read('assets/json/donate-items.json'))==resource['donateImageNames']['sha256']
 expected=[(OUT.parent/'HANDOFF.json','3b0c1b1080ca4c54962cbebb12e447f5fc15e71e2a7d2fd4dcfa6208f9ff7e49'),
           (OUT.parent/'bootstrap/HANDOFF.json','5fb803583db30a91ed28c4e2bf5af61c0c97ce8b01a4aaaf2b1c7e48651e4fa7'),
           (OUT.parent/'gui-lifecycle/HANDOFF.json','a38782ea5b4892b1fb936a172f1e8fba926ba8a7e4443879dae5d7c5ab163d83')]
 earlier=[]
 for path,expectedSHA in expected:
  assert digest(path)==expectedSHA,path.name
  old=json.loads(path.read_text('utf8'))
  for row in old['files']:verify(row)
  earlier.append({**pin(path),'pinnedFilesVerified':len(old['files']),'rewritten':False})
 files=[]
 for path in sorted(OUT.rglob('*')):
  if not path.is_file()or path==OUT/'HANDOFF.json':continue
  row=pin(path)
  row['publicPolicy']='archive-only-primary-source'if path.parent==OUT/'platform'else('archive-only-large-raw'if row['bytes']>600000 else'curated-or-small-evidence')
  files.append(row)
 report={'schema':'rrp-resource-resolution-snapshot-sealed-handoff-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
         'status':'sealed-research-complete','scope':OUT.relative_to(W).as_posix(),
         'entrypoints':['GUIDE.ru.txt','resource-resolution-contract.json'],
         'counts':contract['counts'],'allJSONParsed':len(parsed),'files':files,
         'freshChecks':{'DEXEntries':15,'ARSC':True,'manifest':True,'donateImageNameAsset':True,
                        'ownedSourcePins':4,'primarySourcePins':14,'curatedMethodPins':33,'priorScopes':earlier},
         'artifactIdentity':{'expectedFullAPKSHA256':first['APKExpectedSHA256'],'wholeAPKRehashedInThisPass':False},
         'mainFindings':['Exact brHudMoney/brHudRoot entries exist in com.russiarp.hudx; BagWindow uses unqualified lookup with app package and has null/empty fallback, not numeric fallback.',
                         'Pinned AOSP lookup compares explicit/fallback package to the loaded ARSC package name; AppCompat wrappers preserve the three arguments.',
                         'All51 fully qualified catalog image names (62 rows) match ARSC. Placeholder names and missing fields are separate from later snapshot display paths.',
                         'Full available Java inventory chain and ownership recorded; proxy has no post override or Java attach path found.',
                         'Warm bitmap applies directly. Cold receiver fills cache before View.post; detached AOSP View queues until attachment, with late tag and close guards.',
                         'Native producer/thread/attachment and actual runtime AssetManager/phone outcomes remain unmeasured.'],
         'runtimeClaims':{'AndroidOrGameExecuted':False,'UIShown':False,'JNIInvoked':False,'candidatePatchApplied':False,'deployed':False,'productModified':False},
         'limits':['Static current-payload proof, qualified source lineage and pinned Android16/API36 reference only.',
                   'No actual getIdentifier, findViewById, UI inflate, native snapshot or cold/warm delivery test executed.',
                   'Normal invoke-* / range references scanned; native/reflection/invoke-custom indirection not expanded.',
                   'No observed defect asserted solely from a package mismatch, placeholder or detached construction.',
                   'No new SDK/AVD/Game build, candidate product patch, server/API/billing work or edits to previous sealed scopes.'],
         'archivePolicy':'The complete platform/ directory remains only in the encrypted full research archive. Large raw JSON is also archive-only. Public snapshot retains hashes, our analyzers, guide and compact evidence.',
         'archiveOnlyFiles':[r for r in files if r['publicPolicy'].startswith('archive-only')]}
 target=OUT/'HANDOFF.json';target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
 print(json.dumps({'handoff':pin(target),'files':len(files),'archiveOnly':len(report['archiveOnlyFiles']),
                   'priorPins':[r['pinnedFilesVerified']for r in earlier],'sealed':True}))
if __name__=='__main__':main()
