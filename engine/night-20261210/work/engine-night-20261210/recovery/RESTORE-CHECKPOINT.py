"""Preflight every member and extract into a NEW empty workspace only."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,stat,zipfile
def sha(b):return hashlib.sha256(b).hexdigest()
def fs(p):
 s=str(p.absolute());return Path('\\\\?\\'+s)if os.name=='nt'and not s.startswith('\\\\?\\')else p
def main():
 ap=argparse.ArgumentParser();ap.add_argument('zip',type=Path);ap.add_argument('new_workspace',type=Path);a=ap.parse_args();dest=fs(a.new_workspace.resolve());assert not dest.exists(),'Destination must not exist'
 with zipfile.ZipFile(a.zip)as z:
  infos=z.infolist();assert 1<len(infos)<=4096 and len({i.filename.casefold()for i in infos})==len(infos);assert sum(i.file_size for i in infos)<=128*1024**2
  m=json.loads(z.read('NIGHT-CHECKPOINT.json'));rows=m['members'];assert len(rows)+1==len(infos)and m['secretCanaryPassed']and not m['privateKeysIncluded'];lookup={r['path']:r for r in rows};assert set(lookup)|{'NIGHT-CHECKPOINT.json'}==set(z.namelist())
  for i in infos:
   n=i.filename;p=PurePosixPath(n);assert p.as_posix()==n and not p.is_absolute()and all(x not in('','.','..')for x in p.parts)and not any(x in n for x in('\\',':','\0'))and not stat.S_ISLNK(i.external_attr>>16)and 0<=i.file_size<=16*1024**2
   if n!='NIGHT-CHECKPOINT.json':b=z.read(n);assert len(b)==lookup[n]['bytes']and sha(b)==lookup[n]['sha256']
  assert z.testzip()is None
  dest.mkdir(parents=True,exist_ok=False)
  for i in infos:
   p=dest.joinpath(*PurePosixPath(i.filename).parts);assert p.absolute().is_relative_to(dest.absolute());p.parent.mkdir(parents=True,exist_ok=True)
   with p.open('xb')as f:f.write(z.read(i.filename))
  for r in rows:assert sha(dest.joinpath(*PurePosixPath(r['path']).parts).read_bytes())==r['sha256']
 print(json.dumps({'passed':True,'files':len(infos),'memberHashesVerifiedBeforeAndAfter':True,'codeExecutedFromArchive':False,'privateKeysIncluded':False,'scope':'New empty workspace extraction only; SDK/Game/parent encrypted archives remain separate dependencies.'}))
if __name__=='__main__':main()
