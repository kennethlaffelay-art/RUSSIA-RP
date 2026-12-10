"""Extract an already AES-authenticated source layer into a NEW directory only."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,re,stat,zipfile
def sha(b):return hashlib.sha256(b).hexdigest()
def fs(p):
 text=str(p.absolute());return Path('\\\\?\\UNC\\'+text[2:]if text.startswith('\\\\')else'\\\\?\\'+text)if os.name=='nt'and not text.startswith('\\\\?\\')else p
def safe(name):
 p=PurePosixPath(name);assert name and len(name)<=1024 and p.as_posix()==name and not p.is_absolute()and all(v not in('','.','..')for v in p.parts)and not any(v in name for v in('\\',':','\0'))
 for v in p.parts:
  assert not any(c in v for c in '<>"|?*')and not any(ord(c)<32 for c in v)and not v.endswith(('.', ' '))
  stem=v.split('.')[0].rstrip(' ').upper();assert stem not in('CON','PRN','AUX','NUL','CONIN$','CONOUT$')and not re.fullmatch(r'(?:COM|LPT)[1-9¹²³]',stem)
  assert v.lower()not in('.codex','private','.ssh','.aws','.git')
 assert p.suffix.lower()not in('.key','.jks','.keystore','.pfx','.p12')and p.name.lower()!='.env';return p
def no_links(p):
 for q in(p,*p.parents):assert not fs(q).is_symlink()and not getattr(fs(q),'is_junction',lambda:False)()
def main():
 if not __debug__:raise SystemExit('Refuse optimized Python: validation guards require assertions')
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--kind',choices=('parent246','night4','tail'),required=True);ap.add_argument('--zip',type=Path,required=True);ap.add_argument('--sha256',required=True);ap.add_argument('--new-directory',type=Path,required=True);a=ap.parse_args()
 assert re.fullmatch('[a-f0-9]{64}',a.sha256)and a.zip.is_file()and not a.zip.is_symlink()and 0<a.zip.stat().st_size<=128*1024**2
 expected={'parent246':'4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45','night4':'f7e3032cf18146f8db7af09984d34b18e0349ab7b0a6374d2a04e076dec1525b'}
 if a.kind in expected:assert a.sha256==expected[a.kind]
 assert sha(a.zip.read_bytes())==a.sha256
 dest=a.new_directory.absolute();no_links(dest);assert not fs(dest).exists()
 with zipfile.ZipFile(a.zip)as z:
  infos=z.infolist();assert 1<len(infos)<=4096 and len({i.filename.casefold()for i in infos})==len(infos)and sum(i.file_size for i in infos)<=128*1024**2
  names={i.filename.casefold()for i in infos};data={}
  for i in infos:
   p=safe(i.filename);assert not i.is_dir()and not stat.S_ISLNK(i.external_attr>>16)and 0<=i.file_size<=16*1024**2
   for n in range(1,len(p.parts)):assert '/'.join(p.parts[:n]).casefold()not in names
   raw=z.read(i.filename);assert len(raw)==i.file_size;data[i.filename]=raw
  assert z.testzip()is None
  control='RECOVERY-MANIFEST.json'if a.kind=='parent246'else'NIGHT-CHECKPOINT.json';m=json.loads(data[control]);assert m['secretCanaryPassed']
  if a.kind=='parent246':
   assert len(infos)==1028 and m['noSigningKeyOrMasterAESKeyIncluded']
   targets=['work/engine-skin-20261210/'+safe(row['path']).as_posix()for row in m['members']];assert len(set(targets))==len(targets)and set(data)==set(targets)|{control}
   for row in m['members']:
    raw=data['work/engine-skin-20261210/'+safe(row['path']).as_posix()];assert len(raw)==row['bytes']and sha(raw)==row['sha256']
  else:
   assert not m['privateKeysIncluded']and len(m['members'])+1==len(infos)
   targets=[safe(row['path']).as_posix()for row in m['members']];assert len(set(targets))==len(targets)and set(data)==set(targets)|{control}
   for row in m['members']:
    raw=data[safe(row['path']).as_posix()];assert len(raw)==row['bytes']and sha(raw)==row['sha256']
   if a.kind=='night4':assert len(infos)==3423
   if a.kind=='tail':assert m['schema']=='rrp-night-recovery-closing-tail-v1'and m['parentNightArchiveSHA256']==expected['night4']and m['parent246ArchiveSHA256']==expected['parent246']and m['requiresParentSourceLayers']and not m['featureCodeChangedAfterCheckpoint']
 fs(dest).mkdir(parents=True,exist_ok=False)
 for name,raw in sorted(data.items()):
  target=dest.joinpath(*safe(name).parts);assert target.is_relative_to(dest);no_links(target);fs(target.parent).mkdir(parents=True,exist_ok=True)
  with fs(target).open('xb')as f:f.write(raw)
  assert sha(fs(target).read_bytes())==sha(raw)
 print(json.dumps({'status':'passed-authenticated-input-hash-and-new-directory-copy','files':len(data),'bytes':sum(map(len,data.values())),'destination':str(dest),'archiveSHA256':a.sha256,'payloadExecuted':False,'existingFilesOverwritten':0,'filesDeleted':0}))
if __name__=='__main__':main()
