"""Export only hash-pinned public resource parts, never private files."""
from pathlib import Path
import base64,hashlib,json,sys
R=Path(__file__).resolve().parent;m=json.loads((R/'resource-public-manifest.json').read_text('utf8'))
if sys.argv[1]=='meta':print(json.dumps([{k:r[k]for k in('path','bytes','sha256','gitBlobSHA1')}for r in m['files']]))
else:
 index,start,count=map(int,sys.argv[1:]);assert 0<=index<len(m['files'])and start>=0 and 0<count<=30000
 row=m['files'][index];p=Path(row['localFile']).resolve();assert p.is_relative_to((R/'resource-parts').resolve())and not p.is_symlink()
 raw=p.read_bytes();assert len(raw)==row['bytes']and hashlib.sha256(raw).hexdigest()==row['sha256']
 b=raw[start:start+count];print(json.dumps({'index':index,'offset':start,'bytes':len(b),'base64':base64.b64encode(b).decode()}))
