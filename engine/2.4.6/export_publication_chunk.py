"""Bounded raw-byte export of the exact reviewed245 release staging tree."""
from pathlib import Path
import base64,hashlib,json,sys

import os
def fs(p):
 text=str(p.absolute())
 if os.name!='nt'or text.startswith('\\\\?\\'):return p
 return type(p)('\\\\?\\UNC\\'+text[2:]if text.startswith('\\\\')else'\\\\?\\'+text)
R=fs(Path(__file__).resolve().parent)
m=json.loads((R/'release-tools/publication-manifest.json').read_text('utf8'));rows=m['files']
assert m['schema']=='rrp-render245-publication-v1'
if sys.argv[1]=='meta':
 start=int(sys.argv[2])if len(sys.argv)>2 else 0;count=int(sys.argv[3])if len(sys.argv)>3 else 64
 assert start>=0 and 0<count<=64
 print(json.dumps([{k:r[k]for k in('path','bytes','sha256','gitBlobSHA1')}for r in rows[start:start+count]]))
else:
 index,start,count=map(int,sys.argv[1:]);assert 0<=index<len(rows)and start>=0 and 0<count<=30000
 row=rows[index];p=fs(Path(row['localFile']).resolve());assert p.is_relative_to((R/'release-tools/publication').resolve())and not p.is_symlink()
 raw=p.read_bytes();assert len(raw)==row['bytes']and hashlib.sha256(raw).hexdigest()==row['sha256']
 assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['gitBlobSHA1']
 b=raw[start:start+count];print(json.dumps({'index':index,'offset':start,'bytes':len(b),'base64':base64.b64encode(b).decode()}))
