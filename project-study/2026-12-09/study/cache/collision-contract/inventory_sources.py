"""Inventory current small COL sources, IMG directory and selected embedded metadata.
No DFF/full large-IMG parsing, cache change or binary export.
"""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json, struct, zipfile
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
MODELS = WS/'work/resource-import-20261207/models-audit'
MAT = WS/'work/unified-launch-20261206/cache/materialized-g20-r2'
ATTRS = WS/'work/project-study-20261209/study/engine/model-attributes/attributes.json'
def sha(b): return hashlib.sha256(b).hexdigest()
def bind(p):
 b = p.read_bytes()
 return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 cachepath = OUT.parent/'evidence.json'; cache = json.loads(cachepath.read_text('utf8'))
 with zipfile.ZipFile(WS/cache['APK']['path']) as z:
  raw = z.read('assets/unified/target-manifest.json'); assert sha(raw) == cache['cacheTarget']['PIN']
  target = {r['path']:r for r in json.loads(raw)['files']}
  rawplan = z.read('assets/unified/source-plan.json'); assert sha(rawplan) == cache['cacheTarget']['sourcePlanSHA256']
  plan = {r['path']:r for r in json.loads(rawplan)['files']}
 names = [n for n in target if n.endswith('.col')] + ['texdb/SAMPCOL.img','SAMP/SAMP.ide']
 witnesses = []; imgentries = []
 for name in names:
  p = MAT/name
  if not p.exists(): witnesses.append({'targetPath':name,'sourceMissing':True}); continue
  assert p.stat().st_size <= 4*1024**2
  data = p.read_bytes(); item = dict(bind(p),targetPath=name,expectedTarget=target[name],recipe=plan[name]['recipe'])
  item['currentTargetPinMatched'] = (len(data),sha(data)) == (target[name]['size'],target[name]['sha256'])
  if name.endswith('.col'): item['firstFourBytesASCII'] = data[:4].decode('ascii','replace')
  if name.endswith('.img'):
   assert data[:4] == b'VER2'; count = struct.unpack_from('<I',data,4)[0]; assert count < 10000
   for sector, stream, archive, rawname in struct.iter_unpack('<IHH24s',data[8:8+count*32]):
    n = rawname.split(b'\0',1)[0].decode('ascii'); offset = sector*2048; allocated = (stream or archive)*2048
    assert 8+count*32 <= offset and offset+allocated <= len(data)
    imgentries.append({'name':n,'offset':offset,'allocatedBytes':allocated,
                       'firstFourBytesASCII':data[offset:offset+4].decode('ascii','replace')})
  witnesses.append(item)
 attrs = json.loads(ATTRS.read_text('utf8')); hist = json.loads((MODELS/'dff-content-audit.json').read_text('utf8'))
 before = {(r['container'],r['name'].lower()):r for r in hist}
 selected = []
 for m in attrs['models']:
  old = before[(m['sourceContainer'],m['source'].lower())]
  selected.append({k:m[k] for k in ('kind','targetID','target','source','sourceContainer','sourceRootBytes','sourceSHA256','candidateSHA256')}
   | {'historicalEmbeddedCollisionMetadata':old['embeddedCollisions'],'currentOverlayCounterparts':m['after']})
 result = {'schema':'rrp-current-collision-source-inventory-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'current_small_source_pins_observed','cacheTarget':cache['cacheTarget'],'APK':cache['APK'],
  'smallFiles':witnesses,'SAMPCOLDirectory':imgentries,'selected94':selected,
  'sourceMetadata':[bind(ATTRS),bind(MODELS/'dff-content-audit.json'),bind(MODELS/'model-entry-index.json')],
  'limits':['Small local assets read/hashed only as data; no model/IMG binary exported.',
   'Other large IMG archives are only current manifest pins; not scanned, hashed or extracted.',
   'Historical embedded-collision metadata is a locator/hypothesis, not a decoded COL validity verdict.',
   'Whole APK/current phone install and Game collision behavior not verified.']}
 (OUT/'source-inventory.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'smallFiles':len(witnesses),'currentPinsMatched':sum(r.get('currentTargetPinMatched',False) for r in witnesses),
  'SAMPCOLEntries':len(imgentries),'SAMPCOLMagicHistogram':dict(collections.Counter(r['firstFourBytesASCII'] for r in imgentries)),
  'selectedModels':len(selected)}))
if __name__ == '__main__': main()
