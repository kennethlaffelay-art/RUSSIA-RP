"""Clarify V7 contract metadata without changing any shader or V1 proof input."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
old=R/'relative-light-v7-manifest.json';assert sha(old.read_bytes())=='4025abf1ad1b340a59084abaa283c59e648d8be54f6cb3640eb3cf8ebbabdacf'
m=json.loads(old.read_bytes());originalProfiles=json.dumps(m['profiles'],sort_keys=True)
historical={k:m.pop(k)for k in('additionalVarying','spotCoordinatePolicy')if k in m}
m['historicalV6CoordinateMetadata']=historical
m['historicalV6CoordinateMetadataIsActiveContract']=False
m['parentMetadataV1']=bind(old);m['shaderGenerator']=m['generator'];m['generator']=bind(Path(__file__))
m['worldVarying']='Exactly one highp vec4 rrpR_World, with relative position.xyz and unchanged object determinant.w. No rrpW_World absolute varying remains.'
m['metadataClarification']='coordinatePolicy and varyingPolicy are the active V7 contracts. Inherited V6 point-byte-identity metadata has moved into an explicitly inactive history object.'
assert json.dumps(m['profiles'],sort_keys=True)==originalProfiles
for row in m['profiles']:
 for b in row['candidate'].values():assert sha((W/b['path']).read_bytes())==b['sha256']
p=R/'relative-light-v7-manifest-v2.json';assert not p.exists();p.write_text(json.dumps(m,indent=2)+'\n');print(json.dumps({'manifest':bind(p),'allShaderProfilesByteIdenticalToV1':True}))
