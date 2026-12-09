"""Map COL names to current pinned IDE declarations; do not infer native binding.
Only existing metadata and a small current-pinned SAMP IDE are read.
"""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
 evidence = json.loads((OUT/'collision-evidence.json').read_text('utf8'))
 inventory = json.loads((OUT/'source-inventory.json').read_text('utf8'))
 item = next(r for r in inventory['smallFiles'] if r['targetPath']=='SAMP/SAMP.ide')
 data = (WS/item['path']).read_bytes(); assert sha(data)==item['sha256'] and item['currentTargetPinMatched']
 names = collections.defaultdict(list); section = None; entries = 0
 for line,text in enumerate(data.decode('cp1251').splitlines(),1):
  text = text.split('#',1)[0].strip()
  if not text: continue
  if text.lower()=='end': section = None; continue
  if section is None: section = text.lower(); continue
  if section not in ('objs','tobj'): continue
  values = [v.strip() for v in text.split(',')]
  try: modelid = int(values[0])
  except ValueError: continue
  if len(values)<3: continue
  names[values[1].casefold()].append({'modelID':modelid,'modelName':values[1],'TXD':values[2],
                                     'section':section,'line':line,'path':'SAMP/SAMP.ide'})
  entries += 1
 rows = []
 for bank in evidence['SAMPCOL']:
  for record in bank['records']:
   name = record.get('recordName')
   rows.append({'archiveEntry':bank['archiveEntry'],'COLRecordName':name,'COLHeaderModelID':record.get('headerModelID'),
    'matchingSAMPIDEDeclarations':names.get(name.casefold(),[]) if name else [],'runtimeBindingVerified':False})
 vehicle_declarations = json.loads((OUT.parent/'registry-profiles.json').read_text('utf8'))
 declarations = {r['modelID']:r for r in vehicle_declarations['selected94AcrossAll45IDE']}
 vehicles = []
 for row in evidence['selectedVehicles']:
  match = declarations.get(row['targetID'])
  vehicles.append({'targetID':row['targetID'],'DFF':row['target'],'COLRecordName':row['COL']['recordName'],
   'COLHeaderModelID':row['COL']['headerModelID'],'currentIDEDeclarations':match['declarations'] if match else [],
   'expectedDFFNameDeclared':match.get('expectedNameDeclared') if match else None,'runtimeBindingVerified':False})
 header_ids = collections.Counter(str(r['COLHeaderModelID']) for r in rows)
 summary = {'SAMPIDEPinnedRows':entries,'SAMPCOLRecords':len(rows),
  'recordsWithExactCasefoldNameInSAMPIDE':sum(bool(r['matchingSAMPIDEDeclarations']) for r in rows),
  'recordsWithoutExactNameInSAMPIDE':sum(not r['matchingSAMPIDEDeclarations'] for r in rows),
  'ambiguousIDENameMatches':sum(len(r['matchingSAMPIDEDeclarations'])>1 for r in rows),
  'COLHeaderModelIDHistogram':dict(header_ids),
  'selectedVehicles':len(vehicles),'selectedVehicleExpectedDFFNamesDeclared':sum(r['expectedDFFNameDeclared'] is True for r in vehicles),
  'selectedVehicleHeaderIDZeroCount':sum(r['COLHeaderModelID']==0 for r in vehicles)}
 result = {'schema':'rrp-current-COL-to-IDE-declarative-mapping-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'declarative_mapping_not_native_binding','summary':summary,'objects':rows,'vehicles':vehicles,
  'SAMPIDE':{'path':item['path'],'sha256':sha(data),'bytes':len(data),'currentTargetPinMatched':True},
  'registryProfileEvidence':{'path':'work/project-study-20261209/study/cache/registry-profiles.json',
   'sha256':sha((OUT.parent/'registry-profiles.json').read_bytes())},
  'limits':['Only exact casefold COL-name/IDE-name matching used. No fuzzy suffix rewrite or invented model IDs.',
   'Unmatched names may belong to other IDE/profile paths; they are not automatically missing resources.',
   'COL header model ID is an exporter field in these records, not an authoritative unique runtime registry.',
   'No native loader invocation, active profile/duplicate resolution, streamed instance, placement or physics result observed.']}
 (OUT/'model-id-mapping.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(summary))
if __name__ == '__main__': main()
