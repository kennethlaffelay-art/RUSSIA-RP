"""Seal read-only installer research and bounded owned host fixture evidence."""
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
 path=W/row['path'];assert path.stat().st_size==row.get('bytes',row.get('size'))and digest(path)==row['sha256'],row['path']
def main():
 parsed={p.name:json.loads(p.read_text('utf8'))for p in OUT.glob('*.json')if p.name!='HANDOFF.json'}
 contract=parsed['installer-contract.json'];data=parsed['installer-evidence-raw.json'];write=parsed['write-cut-fixtures.json'];journal=parsed['journal-cut-fixtures.json']
 assert len(contract['methodPins'])==43 and len(contract['sourcePins'])==6
 assert write['passed']and write['totalCases']==8 and journal['passed']and len(journal['cases'])==5
 assert not write['networkUsed']and not journal['networkUsed']and not write['actualAndroidExecuted']and not journal['actualAndroidExecuted']
 for group in('sourcePins','evidence'):
  for row in contract[group].values():verify(row)
 for row in data['closedHistoricalReceipts']:verify(row);assert row['passed']
 verify(data['sourceLineage']['priorProof']);verify(data['sourceLineage']['narrowPatchReceipt']);verify(data['nativeRootAuthority'])
 for row in write['sourceClassfiles']:verify(row)
 for name in('driver','runner','jsonJar'):verify(write[name]);verify(journal[name])
 verify(journal['productionSource']);verify(journal['generatedCacheGateClass'])
 actual={(m['method']['class'],m['method']['name'],m['method']['prototype']):m for c in data['classes'].values()for m in c['methods']}
 for row in contract['methodPins'].values():assert row['codeWordsSHA256']==actual[(row['class'],row['method'],row['prototype'])]['codeWordsSHA256']
 first=json.loads((STUDY/'ui/apk-inventory.json').read_text('utf8'))
 with zipfile.ZipFile(W/data['APK'])as z:
  for name,row in data['DEX'].items():
   h=hashlib.sha256();size=0
   with z.open(name)as f:
    for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk);size+=len(chunk)
   assert size==row['bytes']and h.hexdigest()==row['sha256']
  assert sha(z.read('AndroidManifest.xml'))==first['manifest']['sha256']
  for row in data['assets'].values():assert sha(z.read(row['entry']))==row['sha256']
 assert data['sourcePlanMatchesTargetMetadata']=={'pathSizeSHA256Equal':True,'rows':313,'actualPayloadsRehashed':False}
 prior=[]
 scopes=[('ui/HANDOFF.json','3b0c1b1080ca4c54962cbebb12e447f5fc15e71e2a7d2fd4dcfa6208f9ff7e49'),
         ('ui/bootstrap/HANDOFF.json','5fb803583db30a91ed28c4e2bf5af61c0c97ce8b01a4aaaf2b1c7e48651e4fa7'),
         ('ui/gui-lifecycle/HANDOFF.json','a38782ea5b4892b1fb936a172f1e8fba926ba8a7e4443879dae5d7c5ab163d83'),
         ('ui/resource-resolution/HANDOFF.json','b53bb34a31c547a7e1e6146e73bb25e7f844729997e6f44f0842f08829285fc8')]
 for name,expected in scopes:
  path=STUDY/name;assert digest(path)==expected
  old=json.loads(path.read_text('utf8'))
  for row in old['files']:verify(row)
  prior.append({**pin(path),'pinnedFilesVerified':len(old['files']),'rewritten':False})
 files=[]
 for path in sorted(OUT.rglob('*')):
  if not path.is_file()or path==OUT/'HANDOFF.json':continue
  row=pin(path)
  scratch=any(part in('host-write-fixtures','journal-cut-fixtures')for part in path.relative_to(OUT).parts)
  row['publicPolicy']='archive-only-host-scratch'if scratch else('archive-only-large-raw'if row['bytes']>600000 else'curated-or-small-evidence')
  files.append(row)
 report={'schema':'rrp-installer-recovery-sealed-handoff-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'sealed-research-complete',
         'scope':OUT.relative_to(W).as_posix(),'entrypoints':['GUIDE.ru.txt','installer-contract.json'],'counts':contract['counts'],
         'freshChecks':{'JSONParsed':len(parsed),'sourcePins':6,'curatedMethodPins':43,'DEXEntries':2,'cacheCatalogAssets':6,'manifest':True,
                        'targetAndPlan313MetadataEqual':True,'newHostCasesPassed':13,'priorScopes':prior},
         'artifactIdentity':{'expectedFullAPKSHA256':first['APKExpectedSHA256'],'wholeAPKRehashedInThisPass':False},
         'mainFindings':['Exact current source/PIN and candidate classes15 byte identity differ from the stale resource-import CacheGate file.',
                         'SAF Wake READ and direct-path RMLT access are independent; Java per-user Environment root and native hardcoded user0 are separate contracts.',
                         'Prepared/committed recovery covers needed cache files, not all local settings or app state; stage/backup/journal/ready semantics are recorded.',
                         'Launcher uses owner/generation/single-interrupt cancellation; process lifetime and physical power-loss durability are separate unproved guarantees.',
                         '8 actual pinned write-helper cases and5 unchanged recover multi-file cut states pass on small owned host fixtures.',
                         'readyRoot is Activity memory; launchGame does not repeat all313 hashes and queued Intent is not Game/scene proof.'],
         'runtimeClaims':{'AndroidOrGameExecuted':False,'JNIInvoked':False,'HTTPDownloadExecuted':False,'productionModified':False,
                          'phonePermissionsChanged':False,'APKInstalledOrModified':False,'donorScriptsExecuted':False},
         'hostExecution':'Only selected owned Java helpers, existing JDK/JSON jar and tiny contained fixtures; one child JVM created by this runner was stopped.',
         'limits':['Historical source/compiler/ART/component receipts reused within their original APK and helper scope; closed12-case suite not rerun.',
                   'New host cases use Windows filesystem and inert/rejecting Android types; no full CacheGate.prepare or313 real payload test.',
                   'Multi-file activation cuts are supplied filesystem states; actual Android/FUSE rename timing/power loss not reproduced.',
                   'Actual GitHub availability, device grants/mount/free-space state, native hook installation and real Game remain unmeasured.',
                   'Earlier four UI scopes remain sealed and unchanged.'],
         'archivePolicy':'Large raw JSON and complete host scratch folders are kept in the encrypted full research archive. Public snapshot retains our analyzers, Java drivers, guide, compact contracts and result JSON.',
         'archiveOnlyFiles':[r for r in files if r['publicPolicy'].startswith('archive-only')],'files':files}
 target=OUT/'HANDOFF.json';target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
 print(json.dumps({'handoff':pin(target),'files':len(files),'archiveOnly':len(report['archiveOnlyFiles']),
                   'priorPins':[r['pinnedFilesVerified']for r in prior],'hostCases':13,'sealed':True}))
if __name__=='__main__':main()
