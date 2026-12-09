"""Seal only owned collision study metadata; no production writes."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
def sha(b): return hashlib.sha256(b).hexdigest()
def read(n): return json.loads((OUT/n).read_text('utf8'))
def main():
 inv = read('source-inventory.json'); col = read('collision-evidence.json'); ids = read('model-id-mapping.json')
 supplement = read('review-supplement.json'); edges = read('parser-edge-checks.json')
 assert all(r.get('currentTargetPinMatched') for r in inv['smallFiles'])
 assert col['summary']['selectedVehicles']==73 and col['summary']['overlayCOLPayloadsByteExact']==106
 assert edges['passed'] and len(edges['cases'])==14
 facts = [
  ('current_sources','CONFIRMED_FILE_PINS','Five small local source files match current target size/SHA256; current physical phone/install remains unknown.',['source-inventory.json']),
  ('selected_collision_closure','CONFIRMED_BOUNDED','73 selected embedded vehicle COL payloads read; 106 current overlay counterparts are source-byte-exact. Whole DFF/large IMG hashes inherited.',['collision-evidence.json']),
  ('COL3_selected_structure','CONFIRMED_REFERENCE_STATIC','72 selected COL3 payloads pass this bounded reference structure check; this is not mobile physics/Game qualification.',['collision-evidence.json']),
  ('headless_rccam','REFERENCE_CANDIDATE','ID594 rccam has a fully parsed headless legacy-layout candidate with five spheres. Missing magic is not automatically corruption; actual mobile acceptance unknown.',['collision-evidence.json','SOURCES.json']),
  ('SAMP_object_inventory','CONFIRMED_BOUNDED','Two current SAMPCOL libraries contain 1466 COL3 records; structural checks pass. Other large IMG banks not scanned.',['collision-evidence.json']),
  ('IDE_name_coverage','DECLARATIVE_ONLY','All1433 current SAMP IDE model IDs have an exact casefold COL-name match; active native binding/profile/placement unverified.',['model-id-mapping.json','review-supplement.json']),
  ('unmatched_names','UNRESOLVED_SCOPE','31 COL records have no exact name in this SAMP IDE; other IDE/profile ownership unexamined, so missing-resource verdict is not supported.',['model-id-mapping.json']),
  ('duplicate_names','OBSERVED_PRIORITY_UNKNOWN','EyePatch1 and wall032 each appear twice with differing payloads; preserve both in evidence. Actual collision loader resolution unknown.',['review-supplement.json']),
  ('empty_collision','OBSERVED_INTENT_UNKNOWN','665 records have no primary spheres/boxes/faces. Presence of a COL record is not proof of collidable floor/wall geometry.',['review-supplement.json']),
  ('ID_namespace','CONFIRMED_DATA_BOUNDARY','72 selected COL3 header IDs are0;1458 object records share header ID12868. COL header ID cannot serve as unique runtime model registry.',['model-id-mapping.json']),
  ('standalone_peds','UNQUALIFIED_REFERENCE_LAYOUT','Current-pinned peds.col does not fully qualify under this ordinary COLL parser:2 exceptions,2 face-index review cases and15281-byte unparsed tail. Not a confirmed native corruption/runtime bug.',['collision-evidence.json','review-supplement.json']),
  ('bounds_coverage','PARTIAL_STATIC','Finite/order/radius and region/index ranges checked. Full primitive containment, world transforms, suspension/damage and physics response not established.',['collision-evidence.json','GUIDE.ru.txt']),
  ('library_roundtrip','REFERENCE_TOOL_LIMIT','Generic pinned librw reader skips unknown/read-less plugins. A new exporter needs GTA plugin support or protected-payload preservation checks. Active native loader equivalence not assumed.',['SOURCES.json','GUIDE.ru.txt']),
  ('API_scope','OFFICIAL_REFERENCE_ONLY','AddSimpleModel custom download and SetObjectNoCameraCol camera contracts do not establish current mobile replacement support or repair physical COL.',['SOURCES.json','GUIDE.ru.txt']),
  ('edge_checks','PASS_SYNTHETIC_STATIC','14 in-memory parser edge cases pass; no binary fixtures, native/Game execution or rendered collision result.',['parser-edge-checks.json']),
  ('production','UNCHANGED_BY_SCOPE','No runtime/mod/source/cache/hosting changes, SQL, FTP, Game/GPU/VM/emulator, external builder execution or binary asset export.',['GUIDE.ru.txt'])]
 (OUT/'facts.json').write_text(json.dumps({'schema':'rrp-collision-fact-boundary-matrix-v1','claims':[
  {'id':k,'status':s,'claim':c,'evidence':e} for k,s,c,e in facts]},ensure_ascii=False,indent=2)+'\n','utf8')
 rows = []
 for p in sorted(OUT.iterdir()):
  if p.is_file() and p.name!='COLLISION-MANIFEST.json':
   b = p.read_bytes(); rows.append({'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)})
 result = {'schema':'rrp-current-collision-contract-study-seal-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'files':rows,'totalBytes':sum(r['bytes'] for r in rows),'scope':OUT.relative_to(WS).as_posix(),
  'status':'sealed_bounded_static_with_explicit_unknowns','productModified':False,'GameOrGPUExecuted':False,
  'allCOLFormatsQualified':False,'physicsOrInteriorRuntimeQualified':False,'binaryAssetsExported':False}
 b = (json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8'); (OUT/'COLLISION-MANIFEST.json').write_bytes(b)
 print(json.dumps({'files':len(rows),'bytes':result['totalBytes'],'claims':len(facts),'manifestSHA256':sha(b)}))
if __name__ == '__main__': main()
