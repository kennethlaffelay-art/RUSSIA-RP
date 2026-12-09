"""Derive small COL/name/empty-record review tables; metadata only."""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
def sha(b): return hashlib.sha256(b).hexdigest()
def read(n): return json.loads((OUT/n).read_text('utf8'))
def bind(p):
 b = p.read_bytes(); return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 evidence = read('collision-evidence.json'); mapping = read('model-id-mapping.json')
 objects = [r for bank in evidence['SAMPCOL'] for r in bank['records']]
 byname = collections.defaultdict(list)
 for bank in evidence['SAMPCOL']:
  for r in bank['records']: byname[r['recordName']].append({'archiveEntry':bank['archiveEntry'],'COLSHA256':r['sha256'],'bytes':r['bytes']})
 duplicates = [{'COLRecordName':k,'records':v,'payloadsIdentical':len({r['COLSHA256'] for r in v})==1} for k,v in byname.items() if len(v)>1]
 empty = [r['recordName'] for r in objects if not any(r['counts'].get(k,0) for k in ('spheres','boxes','faces'))]
 idecovered = {d['modelID'] for r in mapping['objects'] for d in r['matchingSAMPIDEDeclarations']}
 examples = []
 for row in mapping['objects']:
  for declaration in row['matchingSAMPIDEDeclarations']:
   if declaration['modelID'] in (19379,19377,19378,19376,19450,19453,19800):
    col = next(r for r in objects if r['recordName']==row['COLRecordName'])
    examples.append({'declarativeModelID':declaration['modelID'],'modelName':declaration['modelName'],
       'COLHeaderModelID':row['COLHeaderModelID'],'bounds':col['bounds'],'counts':col['counts'],'runtimePlacementVerified':False})
 standalone = [r for bank in evidence['standaloneStockCOL'] for r in bank['records']]
 result = {'schema':'rrp-collision-review-supplement-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'summary':{'uniqueSAMPIDEModelIDsWithExactCOLName':len(idecovered),'duplicateCOLNames':len(duplicates),
    'emptyPrimaryCollisionRecords':len(empty),'standaloneParseErrors':sum('parseErrorType' in r for r in standalone),
    'standaloneStructuralErrorRecords':sum(bool(r.get('structuralErrors')) for r in standalone)},
  'duplicateCOLNames':duplicates,'emptyPrimaryCollisionRecordNames':empty,'representativeSAMPObjects':examples,
  'unmatchedExactNames':[r for r in mapping['objects'] if not r['matchingSAMPIDEDeclarations']],
  'standaloneTrailers':[r for r in standalone if r.get('recordKind')=='trailing_bytes'],
  'limits':['Empty primary collision records may be intentional effects/decorations; not automatically rejected.',
    'Exact COL-name/IDE matches and duplicate payload equality do not establish native load order or scene collision.',
    'Representative IDs are inventory examples, not proof the current server creates these objects.']}
 (OUT/'review-supplement.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 local = WS/'work/crmp-mobile-rebase-20261206/client/revc-android/native/vendor/librw/src/plg.cpp'
 sources = {'schema':'rrp-collision-primary-sources-v1','accessedDateUTC':'2026-12-09','external':[
  {'repository':'aap/librw','commit':'18532c2e13efbc1aa43f0b00b4459831f9414de0','path':'src/plg.cpp',
   'gitBlobSHA1':'358a67a93ff0247c47a191e53a05f0d3d95f1deb','lines':[76,96],
   'url':'https://github.com/aap/librw/blob/18532c2e13efbc1aa43f0b00b4459831f9414de0/src/plg.cpp#L76-L96',
   'purpose':'Primary plugin stream behavior reference: unregistered/read-less extension payloads are skipped. Not proof active native loader uses this implementation.'},
  {'repository':'Parik27/DragonFF','commit':'d17450e7b694044b3c23232f3d5300f9d5e2732a','path':'gtaLib/col.py',
   'gitBlobSHA1':'992e8939f490b426c705046e63c73cc2e03725ae','lines':[64,88,227,295,310,353],
   'url':'https://github.com/Parik27/DragonFF/blob/d17450e7b694044b3c23232f3d5300f9d5e2732a/gtaLib/col.py',
   'purpose':'Primary author tool format reference for COL versions, bounds order, offsets, compressed vertices and explicit headless legacy interpretation. Not mobile runtime support proof.'},
  {'repository':'openmultiplayer/web','commit':'684317e485f1fc50b1a2fecd4e258dcaf96d3aec',
   'path':'frontend/docs/scripting/functions/AddSimpleModel.md','gitBlobSHA1':'84ea9f468e428cb95f8b43634d7c60db97a56cf8',
   'url':'https://github.com/openmultiplayer/web/blob/684317e485f1fc50b1a2fecd4e258dcaf96d3aec/frontend/docs/scripting/functions/AddSimpleModel.md',
   'publicURL':'https://open.mp/docs/scripting/functions/AddSimpleModel',
   'purpose':'Official custom-object API/version/world/base/new-ID reference, not current mobile replacement support proof.'},
  {'repository':'openmultiplayer/web','commit':'684317e485f1fc50b1a2fecd4e258dcaf96d3aec',
   'path':'frontend/docs/scripting/functions/SetObjectNoCameraCol.md','gitBlobSHA1':'41af01f6c48b2044e1358bdba251660b48ecfb41',
   'url':'https://github.com/openmultiplayer/web/blob/684317e485f1fc50b1a2fecd4e258dcaf96d3aec/frontend/docs/scripting/functions/SetObjectNoCameraCol.md',
   'publicURL':'https://open.mp/docs/scripting/functions/SetObjectNoCameraCol',
   'purpose':'Official distinction: camera collision API is not player/vehicle mesh collision repair; legacy boundary limitation applies.'}],
  'localLibrw':dict(bind(local),upstreamByteIdentityNotAssumed=True,
     streamReadLine=76,registeredReadCallbackLines=[88,90],unknownPayloadSkipLine=94),
  'projectEvidence':[bind(OUT/n) for n in ('source-inventory.json','collision-evidence.json','model-id-mapping.json')],
  'externalScriptsExecuted':False,'externalSourceCopiedToProject':False}
 (OUT/'SOURCES.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(result['summary']))
if __name__ == '__main__': main()
