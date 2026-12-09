"""Copy verified extracted246 sources into a NEW workspace; execute no payload.

Run only after the owner independently decrypts/authenticates the archive. This
helper does not authenticate AES, execute restored code or rebuild/install APKs.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,re,stat
R=Path(__file__).resolve().parent
PREFIX='work/engine-skin-20261210/'
MAX_FILE=16*1024**2;MAX_TOTAL=128*1024**2;MAX_MEMBERS=4096;MAX_TARGETS=4352
# Actual preliminary inventory has2028 aliases. Smaller512/1024 caps do not fit.
MAX_DEPENDENCIES=2048
def sha(b):return hashlib.sha256(b).hexdigest()
def fs(p):
 t=str(p.absolute())
 return p if os.name!='nt'or t.startswith('\\\\?\\')else Path('\\\\?\\UNC\\'+t[2:]if t.startswith('\\\\')else'\\\\?\\'+t)
def logical(p):
 t=str(p)
 if t.startswith('\\\\?\\UNC\\'):t='\\\\'+t[8:]
 elif t.startswith('\\\\?\\'):t=t[4:]
 return Path(t)
def safe(value):
 assert isinstance(value,str)and 0<len(value)<=1024
 p=PurePosixPath(value);assert not p.is_absolute()and p.as_posix()==value and not any(x in value for x in('\\',':','\0'))and all(x not in('','.','..')for x in p.parts)
 assert p.suffix.lower()not in('.p12','.pfx','.jks','.keystore','.key')and p.name!='.env'
 assert not any(x.lower()in('.codex','private','.ssh','.aws','.git')for x in p.parts)
 for part in p.parts:
  assert not any(c in part for c in '<>"|?*')and not any(ord(c)<32 for c in part)and not part.endswith(('.', ' '))
  stem=part.split('.')[0].upper();assert stem not in('CON','PRN','AUX','NUL')and not(len(stem)==4 and stem[:3]in('COM','LPT')and stem[3]in'123456789')
 return p
def no_links(p,base):
 p=p.absolute();base=base.absolute();assert p.is_relative_to(base)
 for entry in(p,*p.parents):
  q=fs(entry);assert not q.is_symlink()and not(getattr(q,'is_junction',lambda:False)()),'Symlink/reparse point rejected'
  if entry==base:break
def read_exact(p,count,digest,base):
 assert type(count)is int and 0<=count<=MAX_FILE and isinstance(digest,str)and re.fullmatch('[a-f0-9]{64}',digest)
 no_links(p,base);q=fs(p);before=q.stat();assert stat.S_ISREG(before.st_mode)and before.st_size==count
 with q.open('rb')as f:
  opened=os.fstat(f.fileno());assert (opened.st_dev,opened.st_ino,opened.st_size)==(before.st_dev,before.st_ino,before.st_size);raw=f.read(MAX_FILE+1)
 after=q.stat();assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)and len(raw)==count and sha(raw)==digest
 no_links(p,base);return raw
def validate_targets(plan):
 assert isinstance(plan,dict)and len(plan)<=MAX_TARGETS
 aliases={};total=0
 for rel,raw in plan.items():
  p=safe(rel);assert p.parts[0]=='work'and isinstance(raw,bytes)and len(raw)<=MAX_FILE
  total+=len(raw);assert total<=MAX_TOTAL
  alias=rel.casefold();assert alias not in aliases or aliases[alias]==rel,'Case-insensitive target collision';aliases[alias]=rel
 for rel in plan:
  parts=PurePosixPath(rel).parts
  for i in range(1,len(parts)):assert '/'.join(parts[:i]).casefold()not in aliases,'File/parent-directory collision'
def build_plan(stage,manifest):
 original=stage.absolute();assert not fs(original).is_symlink()and not(getattr(fs(original),'is_junction',lambda:False)())
 stage=logical(fs(original).resolve());assert manifest['noSigningKeyOrMasterAESKeyIncluded']is True and manifest['secretCanaryPassed']is True
 members=manifest['members'];assert isinstance(members,list)and len(members)<=MAX_MEMBERS
 plan={};stage_data={};total=0;aliases={}
 def add(target,raw):
  nonlocal total
  safe(target);fold=target.casefold();assert fold not in aliases or aliases[fold]==target;aliases[fold]=target
  if target in plan:assert plan[target]==raw,'Conflicting same-path recovery payload'
  else:total+=len(raw);assert total<=MAX_TOTAL;plan[target]=raw
 for row in members:
  assert isinstance(row,dict);rel=safe(row['path']).as_posix();assert rel not in stage_data,'Duplicate archive member'
  raw=read_exact(stage/rel,row['bytes'],row['sha256'],stage);stage_data[rel]=raw;add(PREFIX+rel,raw)
 assert 'recovery-dependencies/manifest.json'in stage_data and'recovery-dependencies/required-stage-files.json'in stage_data,'Required control manifests must be authenticated archive members'
 deps=json.loads(stage_data['recovery-dependencies/manifest.json']);required=json.loads(stage_data['recovery-dependencies/required-stage-files.json'])
 assert deps['schema']=='rrp-render246-deduplicated-recovery-dependencies-v1'and isinstance(deps['files'],list)and len(deps['files'])<=MAX_DEPENDENCIES and deps['dependencyCount']==len(deps['files'])and deps['maxDependencies']==MAX_DEPENDENCIES
 assert required['schema']=='rrp-render246-required-stage-bound-files-v1'and isinstance(required['files'],list)and len(required['files'])<=MAX_MEMBERS and required['fileCount']==len(required['files'])
 for row in required['files']:
  target=safe(row['path']).as_posix();assert target.startswith(PREFIX);rel=target[len(PREFIX):];assert rel in stage_data,'Archive extension filter omitted a mandatory input'
  raw=stage_data[rel];assert type(row['bytes'])is int and len(raw)==row['bytes']and sha(raw)==row['sha256'],'Required-stage binding differs'
 dep_targets=set()
 for row in deps['files']:
  target=safe(row.get('originWorkspacePath',row['workspacePath'])).as_posix();assert target.startswith('work/')and target not in dep_targets,'Duplicate dependency target';dep_targets.add(target)
  source=safe(row['bundledPath']).as_posix();assert source in stage_data,'Dependency object/current shared member was not authenticated in archive'
  raw=stage_data[source];assert type(row['bytes'])is int and len(raw)==row['bytes']and sha(raw)==row['sha256'],'Dependency alias does not match stored bytes';add(target,raw)
 validate_targets(plan);return plan
def restore(plan,destination):
 validate_targets(plan);destination=destination.absolute();q=fs(destination)
 assert not q.is_symlink()and not(getattr(q,'is_junction',lambda:False)())
 if q.exists():assert q.is_dir()and not any(q.iterdir()),'Destination must be new or genuinely empty'
 base=logical(fs(destination).resolve());no_links(destination,destination)
 for rel in plan:
  target=base/rel;assert target.is_relative_to(base);no_links(target,base);assert not fs(target).exists()
 fs(base).mkdir(parents=True,exist_ok=True)
 for rel,raw in sorted(plan.items()):
  target=base/rel;no_links(target,base);fs(target.parent).mkdir(parents=True,exist_ok=True);no_links(target,base);assert logical(fs(target.parent).resolve()).is_relative_to(base)
  with fs(target).open('xb')as f:f.write(raw)
  assert read_exact(target,len(raw),sha(raw),base)==raw
 return {'files':len(plan),'bytes':sum(len(v)for v in plan.values()),'destination':str(base),'existingFilesOverwritten':0,'filesDeleted':0,'payloadCodeExecuted':False}
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--destination',type=Path,required=True);args=ap.parse_args()
 root=R.parents[1];mf=root/'RECOVERY-MANIFEST.json';assert mf.is_file()and not mf.is_symlink(),'Use an independently authenticated extracted source archive'
 manifest=json.loads(mf.read_bytes());result=restore(build_plan(R,manifest),args.destination);print(json.dumps(result))
if __name__=='__main__':main()
