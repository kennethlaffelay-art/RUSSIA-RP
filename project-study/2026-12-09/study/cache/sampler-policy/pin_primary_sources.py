"""Pin primary public specifications in memory; no copyrighted document copies."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,urllib.request
OUT=Path(__file__).resolve().parent
SOURCES=[
 ('EXT-anisotropy','https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_filter_anisotropic.txt','Last updated May 23, 2018','2018-05-23; OpenGL extension187 / OpenGL ES extension41',['Anisotropy is independent from MIN/MAG selection.','Extension supports a queryable maximum of at least2; request>=1, implementation may clamp values above its maximum.','Higher maximum does not certify performance or quality.']),
 ('GLES2','https://registry.khronos.org/OpenGL/specs/es/2.0/es_full_spec_2.0.pdf',None,'OpenGL ES2.0.25, 2010-11-02',['Mipmap filtering requires the necessary complete levels.','Core ES2 NPOT restrictions and state selection differ from extension-enabled NPOT.']),
 ('OES-NPOT','https://registry.khronos.org/OpenGL/extensions/OES/OES_texture_npot.txt','Author Revision: 3','Revision3; last modified2011-03-07',['Core ES2 NPOT needs CLAMP_TO_EDGE and a non-mip MIN filter; this extension removes those restrictions.']),
 ('GLES3','https://registry.khronos.org/OpenGL/specs/es/3.0/es_spec_3.0.pdf',None,'OpenGL ES3.0.6, 2019-11-01',['A nonzero bound sampler object supplies sampling parameters for its unit separately from texture-object parameters.','Texture binding and sampler binding are per texture unit.'])]
def main():
 rows=[]
 for ident,url,token,version,claims in SOURCES:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RRP-readonly-contract-study/1'}),timeout=30)as r:raw=r.read(8*1024*1024);headers=dict(r.headers)
  assert len(raw)<8*1024*1024
  if token:assert token in raw.decode('utf8')
  rows.append(dict(id=ident,URL=url,version=version,readUTC=datetime.now(timezone.utc).isoformat(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),responseLastModified=headers.get('Last-Modified'),documentSavedLocally=False,supports=claims))
 p=OUT/'primary-sources.json';assert not p.exists();p.write_bytes((json.dumps(dict(schema='rrp-sampler-primary-sources-v1',sources=rows),indent=2)+'\n').encode());print(p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
if __name__=='__main__':main()
