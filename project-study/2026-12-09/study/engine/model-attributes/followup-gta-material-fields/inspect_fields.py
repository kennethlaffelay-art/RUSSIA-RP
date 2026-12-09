"""Read only chunk headers and tiny selected GTA material payloads.
Each payload must match sealed followup-matfx SHA256; no whole DFF re-read.
Reference: aap/rwtools f00a861451371fe1435e21b0404722eff7389686,
src/dffread.cpp Git blob 04a04bf197b972a153a9b659612e2c0e833e37be,
lines 1194-1212. Runtime meaning/handling remains unqualified.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,math,struct
OUT=Path(__file__).resolve().parent
AUDIT=OUT.parent
WS=AUDIT.parents[4]
R=WS/'work/resource-import-20261207/models-audit'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}

def main():
 attrs=read(AUDIT/'attributes.json');old=read(AUDIT/'followup-matfx/matfx-evidence.json')
 previous={(m['kind'],m['targetID']):m for m in old['models']}
 entries=read(R/'model-entry-index.json');index={(r['container'],r['name'].lower()):r for r in entries}
 sources={c:(R/'extracted'/c).open('rb')for c in('CARS.img','SKINS.img')}
 header_bytes=payload_bytes=headers=0;rows=[]
 def chunk(f,p,end):
  nonlocal header_bytes,headers
  if p+12>end:raise ValueError('Header outside bounded parent')
  f.seek(p);h=f.read(12);header_bytes+=len(h);headers+=1
  assert len(h)==12 and headers<100000
  cid,size,version=struct.unpack('<3I',h);stop=p+12+size
  if stop>end:raise ValueError('Chunk outside bounded parent')
  return {'id':cid,'start':p+12,'end':stop,'version':version}
 def children(f,c):
  p=c['start'];out=[]
  while p<c['end']:
   child=chunk(f,p,c['end']);out.append(child);p=child['end']
  assert p==c['end'];return out
 def one(cs,cid):
  found=[c for c in cs if c['id']==cid];assert len(found)==1;return found[0]
 try:
  for m in attrs['models']:
   entry=index[(m['sourceContainer'],m['source'].lower())];f=sources[m['sourceContainer']]
   root=chunk(f,entry['offset'],entry['offset']+entry['allocatedBytes'])
   assert root['id']==0x10 and root['end']-entry['offset']==m['sourceRootBytes']
   gl=one(children(f,root),0x1a);geos=[g for g in children(f,gl)if g['id']==0xf]
   assert len(geos)==len(m['geometry'])
   oldm=previous[(m['kind'],m['targetID'])]
   oldmat={(r['geometryIndex'],r['materialChunkIndex']):r for r in oldm['materialChunks']}
   for gi,g in enumerate(geos):
    ml=one(children(f,g),8);mats=[a for a in children(f,ml)if a['id']==7]
    assert len(mats)==m['geometry'][gi]['materialChunks']
    for mi,mat in enumerate(mats):
     extensions=[c for c in children(f,mat)if c['id']==3]
     prev=oldmat[(gi,mi)]
     expected={x['chunkID']:x for x in prev['extensionPayloads']if x['chunkID']in('0x253f2f6','0x253f2fc')}
     for ext in extensions:
      for c in children(f,ext):
       name=hex(c['id'])
       if name not in('0x253f2f6','0x253f2fc'):continue
       n=c['end']-c['start'];assert n<=64
       f.seek(c['start']);b=f.read(n);payload_bytes+=len(b)
       assert len(b)==n and name in expected
       assert (len(b),sha(b))==(expected[name]['bytes'],expected[name]['sha256'])
       row={'kind':m['kind'],'targetID':m['targetID'],'target':m['target'],'geometryIndex':gi,
            'materialChunkIndex':mi,'chunkID':name,'bytes':n,'sha256':sha(b),
            'freshPayloadHashMatchedSealedMatFXInventory':True}
       if name=='0x253f2f6':
        assert n==28
        level=struct.unpack_from('<f',b)[0];assert math.isfinite(level)
        text=b[4:-4].split(b'\0',1)[0]
        try:label=text.decode('ascii');encoding='ascii'
        except UnicodeDecodeError:label=None;encoding='unqualified_non_ascii'
        row['referenceFields']={'specularLevel':level,'specularName':label,'nameByteCapacity':len(b)-8,
                                'nameEncoding':encoding,'lastFourBytesIgnoredByReference':True}
       else:
        assert n==24
        values=struct.unpack_from('<5f',b);assert all(math.isfinite(v)for v in values)
        row['referenceFields']={'reflectionChannelAmount':list(values[:4]),'reflectionIntensity':values[4],
                                'lastFourBytesIgnoredByReference':True}
       rows.append(row)
 finally:
  for f in sources.values():f.close()
 specs=[r for r in rows if r['chunkID']=='0x253f2f6'];reflection=[r for r in rows if r['chunkID']=='0x253f2fc']
 coeffs=[r['referenceFields']['specularLevel']for r in specs]
 intensities=[r['referenceFields']['reflectionIntensity']for r in reflection]
 summary={'selectedModelsTraversed':len(attrs['models']),'headersRead':headers,'headerBytesRead':header_bytes,
          'payloadBytesRead':payload_bytes,'totalBoundedReadBytes':header_bytes+payload_bytes,
          'specularPayloads':len(specs),'reflectionPayloads':len(reflection),
          'specularNames':dict(collections.Counter(r['referenceFields']['specularName']for r in specs)),
          'specularLevelRange':[min(coeffs),max(coeffs)],
          'specularNonzeroLevels':sum(v!=0 for v in coeffs),
          'reflectionIntensityRange':[min(intensities),max(intensities)],
          'reflectionNonzeroIntensity':sum(v!=0 for v in intensities),
          'reflectionIntensityGreaterThanOne':sum(v>1 for v in intensities),
          'reflectionChannelAmountRanges':[[min(r['referenceFields']['reflectionChannelAmount'][i]for r in reflection),
                                           max(r['referenceFields']['reflectionChannelAmount'][i]for r in reflection)]for i in range(4)],
          'allPayloadHashesMatchedSealedMetadata':True,'wholeDFFPayloadsRehashed':False}
 result={'schema':'rrp-selected94-gta-legacy-material-reference-fields-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
         'status':'reference_layout_fields_not_runtime_semantics','summary':summary,'rows':rows,
         'sourceReference':{'repository':'aap/rwtools','commit':'f00a861451371fe1435e21b0404722eff7389686',
          'path':'src/dffread.cpp','gitBlobSHA1':'04a04bf197b972a153a9b659612e2c0e833e37be','lines':[1194,1212],
          'url':'https://github.com/aap/rwtools/blob/f00a861451371fe1435e21b0404722eff7389686/src/dffread.cpp#L1194-L1212',
          'accessedDateUTC':'2026-12-09','accessMethod':'connected GitHub fetch_file and web browse',
          'enumDeclaration':{'path':'include/renderware.h','gitBlobSHA1':'984d6dd9cc6e855dad250c5dc8d7571d685ae234',
                             'lines':[111,115],'chunkIDs':['0x253f2f6','0x253f2fc']},
          'role':'Primary author tool reference, not current native implementation or official mobile ABI'},
         'sealedInputs':[bind(AUDIT/'attributes.json'),bind(AUDIT/'followup-matfx/matfx-evidence.json')],
         'limits':['Only chunk headers and 28/24-byte material fields read; 94 complete DFF hashes are inherited from sealed inventories.',
            'Each tiny payload fresh SHA256 matches previously sealed per-payload hash; structural traversal is bounded to selected94.',
            'Field names follow pinned archived rwtools layout. Current SAMP/mobile native usage, bit packing and reflected image are unverified.',
            'specularName is a field name in the reference tool, not proven current texture dependency or runtime lookup.',
            'No roughness/metalness interpretation, texture lookup, shader execution, asset modification or binary export.']}
 (OUT/'fields-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 (OUT/'aggregate.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(summary,ensure_ascii=True))
if __name__=='__main__':main()
