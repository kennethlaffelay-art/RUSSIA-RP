"""Metadata-only integrity review of six owned seals and small pinned references.
No assets, PWN, credentials, native libraries or large archive rehash.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent
AUDIT=OUT.parent
WS=AUDIT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def checked(row):
 p=(WS/row['path']).resolve();assert p.is_relative_to(WS.resolve())and p.stat().st_size<=8*1024**2
 b=p.read_bytes();return {'path':row['path'],'bytes':len(b),'sha256':sha(b),
  'matches':len(b)==row['bytes']and sha(b)==row['sha256']}
def main():
 names=['MODEL-ATTRIBUTES-MANIFEST.json','followup-material-contract/LINT-MANIFEST.json',
        'followup-matfx/MATFX-MANIFEST.json','followup-gta-material-fields/FIELDS-MANIFEST.json',
        'followup-native-material-symbols/NATIVE-MATERIAL-MANIFEST.json',
        'followup-geometry-extensions/GEOMETRY-EXTENSION-MANIFEST.json']
 seals=[];files=[]
 for name in names:
  p=AUDIT/name;b=p.read_bytes();m=json.loads(b);files.extend(checked(r)for r in m['files'])
  seals.append({'path':p.relative_to(WS).as_posix(),'sha256':sha(b),'ownedFiles':len(m['files'])})
 attrs=read(AUDIT/'attributes.json');cache=read(AUDIT/'cache-provenance.json');shader=read(AUDIT/'shader-compatibility.json')
 refs=[*attrs['inputs'],cache['cacheEvidence'],shader['sourceProof'],shader['captureScript'],shader['generationProof'],shader['qualificationReceipt']]
 inv=shader['currentKnownProfileInventory'];refs.extend([inv,inv['sourceHeader']])
 invobj=read(WS/inv['path']);refs.append(invobj['buildReport'])
 refs={r['path']:r for r in refs};sourcechecks=[checked(r)for r in refs.values()]
 result={'schema':'rrp-selected94-six-seal-metadata-closure-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'passed'if all(r['matches']for r in files+sourcechecks)else'mismatch_review_required',
  'seals':seals,'ownedFileChecks':files,'smallReferenceChecks':sourcechecks,
  'assetsOrLargeArchivesRehashed':False,'nativeCodeOrGameExecuted':False,'priorSealsModified':False,
  'limits':['Only owned metadata files and specifically pinned small source/report references checked.',
    'Whole APK/IMG/pack hashes and physical phone state not checked by this integrity review.']}
 (OUT/'integrity-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'status':result['status'],'seals':len(seals),'ownedFiles':len(files),'smallReferences':len(sourcechecks)}))
 assert result['status']=='passed'
if __name__=='__main__':main()
