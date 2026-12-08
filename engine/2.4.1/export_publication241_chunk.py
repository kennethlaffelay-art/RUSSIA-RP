"""Bounded export of audited public staging; no arbitrary filesystem reads."""
from pathlib import Path
import base64,hashlib,json,sys
R=Path(__file__).resolve().parent
manifest=R/'release241-tools/publication-manifest.json'
m=json.loads(manifest.read_text('utf8'));rows=m['files']
assert m['schema']=='rrp-render241-publication-v1'
if sys.argv[1]=='meta':
 start=int(sys.argv[2]) if len(sys.argv)>2 else 0;count=int(sys.argv[3]) if len(sys.argv)>3 else 64
 assert start>=0 and 0<count<=64
 print(json.dumps([{k:r[k] for k in ('path','bytes','sha256','gitBlobSHA1')} for r in rows[start:start+count]]))
else:
 index,start,count=map(int,sys.argv[1:]);assert 0<=index<len(rows) and start>=0 and 0<count<=30000
 row=rows[index];p=Path(row['localFile']).resolve();assert p.is_relative_to((R/'release241-tools/publication').resolve()) and not p.is_symlink()
 raw=p.read_bytes();assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
 assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['gitBlobSHA1']
 b=raw[start:start+count];print(json.dumps({'index':index,'offset':start,'bytes':len(b),'base64':base64.b64encode(b).decode()}))
