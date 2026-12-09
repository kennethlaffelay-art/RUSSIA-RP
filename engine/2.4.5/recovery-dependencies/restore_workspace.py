"""Copy an authenticated extracted recovery tree into a NEW empty workspace.

No overwrite, deletion, network, signing or code execution. This helper is run
only after the owner has decrypted/verified the final archive, not on live data.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os
R=Path(__file__).resolve().parents[1]
PREFIX='work/engine-perf-20261209/'
MAX_FILE=16*1024**2
MAX_TOTAL=128*1024**2
def sha(b):return hashlib.sha256(b).hexdigest()
def fs(path):
 # Preserve support for a long original workspace on Windows without changing
 # logical/canonical containment checks or following a different destination.
 text=str(path.absolute())
 if os.name!='nt'or text.startswith('\\\\?\\'):return path
 return Path('\\\\?\\UNC\\'+text[2:]if text.startswith('\\\\')else'\\\\?\\'+text)
def safe(value):
 assert isinstance(value,str)and 0<len(value)<=1024
 p=PurePosixPath(value)
 assert not p.is_absolute()and p.as_posix()==value and '\\'not in value and ':'not in value and '\0'not in value
 assert all(x not in('','.','..')for x in p.parts)
 for part in p.parts:
  assert not any(c in part for c in '<>"|?*')and not any(ord(c)<32 for c in part)and not part.endswith(('.', ' '))
  stem=part.split('.')[0].upper()
  assert stem not in('CON','PRN','AUX','NUL')and not(len(stem)==4 and stem[:3]in('COM','LPT')and stem[3]in'123456789')
 assert p.suffix.lower()not in('.p12','.pfx','.jks','.keystore','.key')
 return p
def validate_targets(plan):
 assert isinstance(plan,dict)and len(plan)<=4352
 aliases={};total=0
 for rel,raw in plan.items():
  safe(rel);assert isinstance(raw,bytes)and len(raw)<=MAX_FILE
  total+=len(raw);assert total<=MAX_TOTAL
  alias=rel.casefold();assert alias not in aliases or aliases[alias]==rel
  aliases[alias]=rel
 for rel in plan:
  parts=PurePosixPath(rel).parts
  for n in range(1,len(parts)):
   assert '/'.join(parts[:n]).casefold()not in aliases,'Recovery file/parent-directory collision'
def build_plan(stage,manifest):
 assert manifest['noSigningKeyOrMasterAESKeyIncluded']is True and manifest['secretCanaryPassed']is True
 plan={};sources={};aliases={};total=0
 def add(target,source,expected,count):
  nonlocal total
  safe(target);assert fs(source).is_file()and not fs(source).is_symlink()
  assert type(count)is int and 0<=count<=MAX_FILE and fs(source).stat().st_size==count
  with fs(source).open('rb')as f:raw=f.read(MAX_FILE+1)
  assert len(raw)==count and sha(raw)==expected
  alias=target.casefold();assert alias not in aliases or aliases[alias]==target,'Case-insensitive recovery target alias'
  aliases[alias]=target
  if target in plan:assert plan[target]==raw,'Conflicting recovery targets: '+target
  else:
   assert total+count<=MAX_TOTAL;total+=count;plan[target]=raw;sources[target]=str(source)
 assert isinstance(manifest['members'],list)and len(manifest['members'])<=4096
 for row in manifest['members']:
  name=safe(row['path']).as_posix();add(PREFIX+name,stage/name,row['sha256'],row['bytes'])
 deps=json.loads((stage/'recovery-dependencies/manifest.json').read_text('utf8'))
 assert isinstance(deps['files'],list)and len(deps['files'])<=512
 for row in deps['files']:
  target=safe(row.get('originWorkspacePath',row['workspacePath'])).as_posix()
  assert target.startswith('work/'),'Only project workspace dependencies may be restored'
  source=stage/safe(row['bundledPath']).as_posix();add(target,source,row['sha256'],row['bytes'])
 validate_targets(plan)
 return plan
def restore(plan,destination):
 # Preflight every target before the first write. The destination itself must
 # be new or genuinely empty; no existing workspace is accepted or modified.
 validate_targets(plan)
 assert not fs(destination).is_symlink()
 if fs(destination).exists():assert fs(destination).is_dir()and not any(fs(destination).iterdir()),'Destination must be new or empty'
 base=destination.resolve()
 for rel in plan:
  target=base/rel;assert target.is_relative_to(base)and not fs(target).exists()and not fs(target).is_symlink()
 fs(destination).mkdir(parents=True,exist_ok=True)
 for rel,raw in sorted(plan.items()):
  target=base/rel;fs(target.parent).mkdir(parents=True,exist_ok=True)
  assert target.parent.resolve().is_relative_to(base)
  with fs(target).open('xb')as f:f.write(raw)
  assert sha(fs(target).read_bytes())==sha(raw)
 return {'files':len(plan),'bytes':sum(len(b)for b in plan.values()),'destination':str(base),'existingFilesOverwritten':0,'filesDeleted':0}
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--destination',type=Path,required=True);a=ap.parse_args()
 source_root=R.parents[1];mf=source_root/'RECOVERY-MANIFEST.json'
 assert mf.is_file()and not mf.is_symlink(),'Run only from an authenticated extracted archive with RECOVERY-MANIFEST.json'
 manifest=json.loads(mf.read_text('utf8'));plan=build_plan(R,manifest)
 result=restore(plan,a.destination);print(json.dumps(result))
if __name__=='__main__':main()
