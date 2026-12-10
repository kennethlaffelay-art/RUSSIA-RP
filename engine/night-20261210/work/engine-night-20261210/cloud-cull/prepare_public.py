"""Export only the pinned UTF-8 compile inputs for Git publication."""
from pathlib import Path
import base64,configparser,hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
manifest=json.loads((R/'inputs.json').read_bytes());pins={}
for project in manifest['projects']:
 for name,pin in project['sourceBinding'].items():
  if name in pins:assert pins[name]==pin
  pins[name]=pin
 row=project['sourceBuildReport'];pins[row['path']]=row['sha256']
for name in ('inputs.json','verify_components_windows.py'):
 p=R/name;pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
profile=Path.home()/'.codex/private/russia-rp-unified';key=(profile/'renderer-source-aes256.key').read_bytes()
secrets=[key,key.hex().encode(),base64.b64encode(key),(profile/'keystore.pass').read_text('utf8').strip().encode()]
ftp=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'));secrets.append(ftp['password'].encode())
cfg=configparser.ConfigParser();cfg.read(W/'work/unified-launch-20261206/server/private/maze-db.cfg',encoding='utf-8-sig');secrets.append(cfg['client']['password'].strip('"\'').encode())
files=[]
for name,pin in sorted(pins.items()):
 p=W/name;raw=p.read_bytes();assert sha(raw)==pin and len(raw)<=2*1024**2 and not any(s in raw for s in secrets if len(s)>=5)
 files.append({'path':name,'sha256':pin,'gitBlobSHA1':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),'encoding':'utf-8','content':raw.decode('utf8')})
raw=(R/'workflow.yml').read_bytes();assert not any(s in raw for s in secrets if len(s)>=5)
files.append({'path':'.github/workflows/verify-cull-composition-night.yml','sha256':sha(raw),'gitBlobSHA1':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),'encoding':'utf-8','content':raw.decode('utf8')})
out=R/'source-minimal-public.json';assert not out.exists();out.write_text(json.dumps({'files':files},ensure_ascii=False),encoding='utf8')
print(json.dumps({'files':len(files),'characters':len(out.read_text('utf8')),'secretCanaryPassed':True}))
