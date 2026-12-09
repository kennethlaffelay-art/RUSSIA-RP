"""Bundle two bounded immutable car-preview inputs for encrypted recovery only."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1];W=R.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 manifest=R/'recovery-dependencies/manifest.json';old=manifest.read_bytes();m=json.loads(old)
 history=R/'validation/recovery/dependencies-before-preview.json'
 if not history.exists():history.write_bytes(old)
 rows=[('work/engine-upgrade-20261208/lighting/vehicle-preview/dataset/vehicle.bin','12fef16d3cf45b8dd3714fe862c98a2753662fbf84953604899b980d035dadfc',False),
  ('work/engine-upgrade-20261208/lighting/vehicle-preview/dataset-manifest.json','91ef9d3d45887105583c34032db9205cfddfc34da7e0eb515cdd32138c759862',True)]
 for name,pin,public in rows:
  p=(W/name).resolve();assert p.is_relative_to(W.resolve())and not p.is_symlink()
  b=p.read_bytes();assert 0<len(b)<=4*1024**2 and sha(b)==pin
  target='recovery-dependencies/preview/'+name;t=R/target;t.parent.mkdir(parents=True,exist_ok=True)
  if t.exists():assert t.read_bytes()==b
  else:
   with t.open('xb')as f:f.write(b)
  row={'workspacePath':name,'originWorkspacePath':name,'bundledPath':target,'bytes':len(b),'sha256':pin,'publicText':public,
   'purpose':'Immutable bounded authored-car preview input; raw dataset encrypted-archive-only, no APK/cache changes.'}
  existing=[x for x in m['files']if x['workspacePath']==name]
  if existing:assert existing==[row]
  else:m['files'].append(row)
 m.update(dependencyCount=len(m['files']),totalBytes=sum(x['bytes']for x in m['files']),previewReplayDependencies=2)
 manifest.write_text(json.dumps(m,indent=2)+'\n')
 print(json.dumps({'dependencyCount':m['dependencyCount'],'totalBytes':m['totalBytes'],'sourceStagesChanged':False,'rawDatasetPublicText':False}))
if __name__=='__main__':main()
