"""Copy the exact released 241 source baseline into an isolated evening tree."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
OLD=R.parent/'engine-upgrade-20261208'

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 files={}
 for folder in ('materials','integration','normal_math','shadows'):
  for p in (OLD/folder).rglob('*'):
   if p.is_file()and p.suffix in('.cpp','.h','.map'):
    files[p.relative_to(OLD).as_posix()]=p
 for p in (OLD/'lighting').glob('*'):
  if p.is_file()and p.suffix in('.cpp','.h'):files[p.relative_to(OLD).as_posix()]=p
 for p in (OLD/'lighting/multi-directional-next').glob('*'):
  if p.is_file()and p.suffix in('.cpp','.h'):files[p.relative_to(OLD).as_posix()]=p
 files['materials/material_link.cpp']=OLD/'next-integration/material_link.cpp'
 files['toolchain/ndk.json']=OLD/'toolchain/ndk.json'
 receipt={}
 for n,p in sorted(files.items()):
  b=p.read_bytes();dest=R/n;dest.parent.mkdir(parents=True,exist_ok=True)
  if dest.exists():assert dest.read_bytes()==b,'Never overwrite changed source: '+n
  else:dest.write_bytes(b)
  receipt[n]={'originalPath':p.relative_to(OLD).as_posix(),'bytes':len(b),'sha256':sha(b)}
 report={'schema':'rrp-evening-baseline-v1','baseVersion':'2.4.1','sourceCommit':'48f8b1f8415ae0462b84ad00200163fc2744f75a','files':receipt,'historicalSourceModified':False}
 (R/'baseline.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'files':len(receipt),'bytes':sum(x['bytes']for x in receipt.values()),'historicalSourceModified':False}))
if __name__=='__main__':main()
