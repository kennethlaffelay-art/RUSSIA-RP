"""Bind Git text snapshot to the exact already encrypted private ZIP."""
from pathlib import Path
import base64,hashlib,json,sys,zipfile
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def main():
 assert len(sys.argv)==2;p=Path(sys.argv[1]).resolve();private=(Path.home()/'.codex/private/russia-rp-unified/engine-night-20261210').resolve();assert p.is_relative_to(private)and not p.is_symlink()
 checkpoint=R/'source-checkpoint-public.json';data=json.loads(checkpoint.read_bytes());assert not any(f['path']=='NIGHT-CHECKPOINT.json'for f in data['files'])
 with zipfile.ZipFile(p)as z:
  for f in data['files']:
   b=z.read(f['path']);assert len(b)==f['bytes']and sha(b)==f['sha256']and blob(b)==f['gitBlobSHA1']
   if not f['knownGitBlob']:assert (base64.b64decode(f['content'])if f['encoding']=='base64'else f['content'].encode())==b
  b=z.read('NIGHT-CHECKPOINT.json');data['files'].append({'path':'NIGHT-CHECKPOINT.json','bytes':len(b),'sha256':sha(b),'gitBlobSHA1':blob(b),'knownGitBlob':False,'encoding':'utf-8','content':b.decode('utf8')})
 checkpoint.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8');print(json.dumps({'files':len(data['files']),'payloadBytes':checkpoint.stat().st_size,'allGitInputsBoundToPrivateZIP':True}))
if __name__=='__main__':main()
