"""Bounded geometry-extension header/prefix metadata, not asset/model loading.
Only selected94 source ranges; no whole DFF, textures or binary export.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,struct
OUT=Path(__file__).resolve().parent
AUDIT=OUT.parent
WS=AUDIT.parents[4]
R=WS/'work/resource-import-20261207/models-audit'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def main():
 attrs=read(AUDIT/'attributes.json');index={(r['container'],r['name'].lower()):r for r in read(R/'model-entry-index.json')}
 files={c:(R/'extracted'/c).open('rb')for c in('CARS.img','SKINS.img')}
 headers=headerbytes=prefixbytes=0;rows=[];modelpins=[]
 def head(f,p,end):
  nonlocal headers,headerbytes
  if p+12>end:raise ValueError('Header outside selected range')
  f.seek(p);b=f.read(12);headers+=1;headerbytes+=len(b);assert len(b)==12 and headers<100000
  cid,n,v=struct.unpack('<3I',b);assert p+12+n<=end
  return {'id':cid,'start':p+12,'end':p+12+n,'version':v}
 def children(f,c):
  p=c['start'];out=[]
  while p<c['end']:
   child=head(f,p,c['end']);out.append(child);p=child['end']
  assert p==c['end'];return out
 def one(cs,cid):
  found=[c for c in cs if c['id']==cid];assert len(found)==1;return found[0]
 try:
  for m in attrs['models']:
   e=index[(m['sourceContainer'],m['source'].lower())];f=files[m['sourceContainer']]
   root=head(f,e['offset'],e['offset']+e['allocatedBytes']);assert root['id']==0x10 and root['end']-e['offset']==m['sourceRootBytes']
   gl=one(children(f,root),0x1a);geos=[g for g in children(f,gl)if g['id']==0xf];assert len(geos)==len(m['geometry'])
   modelpins.append({'targetID':m['targetID'],'kind':m['kind'],'target':m['target'],
     'expectedSourceDFFSHA256Inherited':m['sourceSHA256'],'wholeDFFRehashedByThisFollowup':False})
   for gi,g in enumerate(geos):
    for extension in[c for c in children(f,g)if c['id']==3]:
     for c in children(f,extension):
      n=c['end']-c['start'];row={'targetID':m['targetID'],'kind':m['kind'],'target':m['target'],
            'geometryIndex':gi,'chunkID':hex(c['id']),'bytes':n}
      if c['id']==0x253f2fd:
       assert n>=4;f.seek(c['start']);b=f.read(4);assert len(b)==4;prefixbytes+=4
       flag=struct.unpack('<I',b)[0];row.update(meshExtensionFirstWord=flag,
           fullPayloadRead=n==4,prefixSHA256=sha(b),hasNoFurtherPayloadBytes=n==4)
      rows.append(row)
 finally:
  for f in files.values():f.close()
 mesh=[r for r in rows if r['chunkID']=='0x253f2fd']
 summary={'selectedModels':len(modelpins),'geometryChunks':sum(len(m['geometry'])for m in attrs['models']),
   'geometryExtensionChunks':len(rows),'headersRead':headers,'headerBytesRead':headerbytes,
   'prefixBytesRead':prefixbytes,'totalBoundedReadBytes':headerbytes+prefixbytes,
   'meshExtensionCount':len(mesh),'meshExtensionSizeHistogram':dict(collections.Counter(str(r['bytes'])for r in mesh)),
   'meshExtensionFirstWordHistogram':dict(collections.Counter(str(r['meshExtensionFirstWord'])for r in mesh)),
   'meshExtensionExactlyFourByteZeroStubs':sum(r['bytes']==4 and r['meshExtensionFirstWord']==0 for r in mesh),
   'extraNightColorChunk0x253f2f9Count':sum(r['chunkID']=='0x253f2f9'for r in rows),
   'geometryExtensionChunkSizeInventory':[{'chunkID':cid,'bytes':n,'count':v}for(cid,n),v in sorted(collections.Counter((r['chunkID'],r['bytes'])for r in rows).items())]}
 result={'schema':'rrp-selected94-geometry-extension-prefix-study-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'bounded_header_prefix_observation','summary':summary,'modelPins':modelpins,'rows':rows,
  'sourceReference':{'repository':'aap/rwtools','commit':'f00a861451371fe1435e21b0404722eff7389686',
    'path':'src/dffread.cpp','gitBlobSHA1':'04a04bf197b972a153a9b659612e2c0e833e37be','referenceReadFunctionLine':595,
    'url':'https://github.com/aap/rwtools/blob/f00a861451371fe1435e21b0404722eff7389686/src/dffread.cpp#L595-L643',
    'accessedDateUTC':'2026-12-09','role':'Primary author tool stream reference, not current renderer implementation'},
  'limits':['Complete selected DFF source hashes are inherited from sealed attributes; this follow-up reads only headers and four-byte prefixes.',
    'A zero stub with no remaining bytes cannot contain extra vertex/UV/color arrays in that payload; other extension types retain their separate scope.',
    'No arbitrary opaque payload recursion, new tangent/normal generation, Game/GPU load, data modification or binary export.',
    'This is not a claim about all donor meshes, all project objects/accessories, or runtime shader attribute bindings.']}
 (OUT/'geometry-extension-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 (OUT/'aggregate.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({k:v for k,v in summary.items()if k!='geometryExtensionChunkSizeInventory'}))
if __name__=='__main__':main()
