"""Recreate a bounded raw dictionary using only hash-pinned public inputs."""
import hashlib,json,pathlib,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parent
WS=ROOT.parents[1]
BASE={'size':179545229,'sha256':'7b9419c1f52aa09d715da0048789c5e8ec6c05f83592f15e9583ae795555a91c'}
ARCHIVE={'url':'https://github.com/sunshineq1/cash-samp-russia/releases/download/v1.0/Weik.zip','size':1584696938,'sha256':'090aaaf02b2697e8a6945cf4e0a82aa28c459a85d426f7a3a038e0aa8871050b'}
MEMBERS=[{'member':'texdb/player/player.pvr.dat','size':6569414,'sha256':'0ef2166249ad92f3329d2818b83bb091a083614a86dfc7b51cfe786f4db521ca'},
         {'member':'texdb/playerhi/playerhi.pvr.dat','size':27658902,'sha256':'16f48f03270d91d65d2f84b1b321fee066ddad49fdba2ae433ed48e868fa16cc'}]

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def verify(path,row):
 if path.stat().st_size!=row['size'] or sha(path)!=row['sha256']:raise ValueError('Pinned dictionary input differs: '+path.name)
def build(base,archive,dest):
 verify(base,BASE);verify(archive,ARCHIVE)
 dest.parent.mkdir(parents=True,exist_ok=True);pending=dest.with_suffix(dest.suffix+'.pending')
 total=BASE['size']+sum(r['size'] for r in MEMBERS);h=hashlib.sha256();records=[]
 try:
  with pending.open('wb') as out,base.open('rb') as f:
   for b in iter(lambda:f.read(1024*1024),b''):out.write(b);h.update(b)
   with zipfile.ZipFile(archive) as z:
    for row in MEMBERS:
     names=[n for n in z.namelist() if n==row['member'] or n.endswith('/'+row['member'])]
     if len(names)!=1:raise ValueError('Ambiguous public texture member')
     entry=z.getinfo(names[0])
     if entry.file_size!=row['size']:raise ValueError('Texture source length differs')
     digest=hashlib.sha256();count=0
     with z.open(entry) as source:
      for b in iter(lambda:source.read(1024*1024),b''):
       count+=len(b)
       if count>row['size']:raise ValueError('Oversized public texture member')
       digest.update(b);out.write(b);h.update(b)
     if count!=row['size'] or digest.hexdigest()!=row['sha256']:raise ValueError('Public texture member hash differs')
     records.append({**row,'zipMember':entry.filename})
  if pending.stat().st_size!=total:raise ValueError('Dictionary length mismatch')
  pending.replace(dest)
 except BaseException:
  if pending.exists():pending.unlink()
  raise
 return {'schema':'rrp-scene-raw-transport-dictionary-v1','file':str(dest),'size':total,'sha256':h.hexdigest(),'base':BASE,'sourceArchive':ARCHIVE,'members':records}
def main():
 base=WS/'outputs/RUSSIA-RP-2.1.0.apk';archive=WS/'work/unified-launch-20261206/cache/downloads'/('Weik-'+ARCHIVE['sha256']+'.zip')
 dest=ROOT/'build/transport-dictionary.bin';report=build(base,archive,dest)
 (ROOT/'build/transport-dictionary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
