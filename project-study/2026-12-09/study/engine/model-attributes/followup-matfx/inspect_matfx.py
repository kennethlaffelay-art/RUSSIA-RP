"""Bounded selected94 MatFX and material-list stream metadata audit.
Uses primary vendored librw layout; no renderer/plugin/builder is executed.
Only metadata files in this new subdirectory are written; no binary exported.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,math,struct,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
AUDIT=OUT.parent
WS=AUDIT.parents[4]
R=WS/'work/resource-import-20261207/models-audit'
LIBRW=WS/'work/crmp-mobile-rebase-20261206/client/revc-android/native/vendor/librw/src'
sys.path.insert(0,str(R))
import inspect_dff as dff

def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def read(p):return json.loads(p.read_text('utf8'))
def effects(data,c):
 p=c['start'];end=c['end']
 def u():
  nonlocal p
  if p+4>end:raise ValueError('MatFX uint beyond payload')
  v=struct.unpack_from('<I',data,p)[0];p+=4;return v
 def f():
  nonlocal p
  if p+4>end:raise ValueError('MatFX float beyond payload')
  v=struct.unpack_from('<f',data,p)[0];p+=4
  if not math.isfinite(v):raise ValueError('MatFX coefficient nonfinite')
  return v
 def texture():
  nonlocal p
  flag=u()
  if not flag:return {'presentFlag':0,'texture':None}
  if p+12>end:raise ValueError('MatFX nested texture header beyond payload')
  cid,size,version=struct.unpack_from('<3I',data,p);stop=p+12+size
  if cid!=6 or stop>end:raise ValueError('MatFX expected bounded TEXTURE chunk')
  cs=dff.chunks(data,p,stop);assert len(cs)==1
  names=[dff.cstring(data,x)for x in cs[0]['children']if x['id']==2]
  if len(names)!=2:raise ValueError('MatFX nested texture strings incomplete')
  p=stop
  return {'presentFlag':flag,'texture':names[0],'mask':names[1],'bytes':12+size,'sha256':sha(data[stop-12-size:stop])}
 result={'globalEffectType':u(),'slots':[]}
 for i in range(2):
  typ=u();row={'slot':i,'type':typ}
  if typ==1:row.update(coefficient=f(),bumpedTexture=texture(),baseTexture=texture())
  elif typ==2:row.update(coefficient=f(),useFrameBufferAlpha=u(),environmentTexture=texture())
  elif typ==4:row.update(sourceBlend=u(),destinationBlend=u(),dualTexture=texture())
  elif typ not in(0,5):raise ValueError('MatFX unknown per-slot type')
  result['slots'].append(row)
 result['payloadFullyConsumed']=p==end
 result['trailingBytes']=end-p
 return result

def source_witness(p,patterns):
 return dict(bind(p),sites=[{'line':i,'pattern':pat,'text':line.strip()}
  for i,line in enumerate(p.read_text('utf8').splitlines(),1)for pat in patterns if pat in line])

def main():
 assert bind(Path(dff.__file__))['sha256']=='93c4846f9cdfb5ee206ed05625b037700cc2614bdb52d1a7aa9e1423d035abc5'
 attrs=read(AUDIT/'attributes.json');entries=read(R/'model-entry-index.json');index={(r['container'],r['name'].lower()):r for r in entries}
 sources={c:(R/'extracted'/c).open('rb')for c in('CARS.img','SKINS.img')}
 models=[];bytes_read=0;slots=materials=refs=atomics=0;refhist=collections.Counter();fxrows=[];atomicvalues=collections.Counter();opaque=collections.Counter()
 try:
  for m in attrs['models']:
   e=index[(m['sourceContainer'],m['source'].lower())];f=sources[m['sourceContainer']];f.seek(e['offset']);head=f.read(12)
   cid,size,version=struct.unpack('<3I',head);assert cid==0x10 and size+12<=16*1024**2 and size+12<=e['allocatedBytes']
   data=head+f.read(size);assert len(data)==size+12 and sha(data)==m['sourceSHA256'];bytes_read+=len(data)
   root=dff.chunks(data,0,len(data))[0];gl=dff.child(root,0x1a);rows=[];atomicrows=[]
   for gi,g in enumerate(x for x in gl['children']if x['id']==0xf):
    ml=dff.child(g,8);st=dff.child(ml,1);nmat=dff.u32(data,st['start']);assert st['end']-st['start']==4+nmat*4
    aliases=list(struct.unpack_from('<'+str(nmat)+'i',data,st['start']+4));refhist.update(str(v)for v in aliases)
    mats=[x for x in ml['children']if x['id']==7];mapped=[];next_chunk=0
    for i,ref in enumerate(aliases):
     if ref<0:mapped.append(next_chunk);next_chunk+=1
     else:
      assert ref<i
      mapped.append(mapped[ref]);refs+=1
    assert next_chunk==len(mats);slots+=nmat;materials+=len(mats)
    for mi,mat in enumerate(mats):
     mr={'geometryIndex':gi,'materialChunkIndex':mi,'materialSlotIndices':[i for i,v in enumerate(mapped)if v==mi],
         'extensionPayloads':[]}
     for ext in [x for x in mat['children']if x['id']==3]:
      for c in ext.get('children',[]):
       info={'chunkID':hex(c['id']),'bytes':c['end']-c['start'],'sha256':sha(data[c['start']:c['end']])}
       if c['id']==0x120:
        try:info['MatFX']=effects(data,c);info['parseStatus']='decoded_primary_librw_layout'
        except(ValueError,AssertionError,struct.error)as ex:info['parseStatus']='unqualified_layout';info['reasonType']=type(ex).__name__
        fxrows.append(info)
       else:opaque[(hex(c['id']),c['end']-c['start'])]+=1
       mr['extensionPayloads'].append(info)
     rows.append(mr)
   for ai,a in enumerate(x for x in root['children']if x['id']==0x14):
    for c in dff.collect(a,0x120):
     raw=data[c['start']:c['end']];info={'atomicIndex':ai,'bytes':len(raw),'sha256':sha(raw)}
     if len(raw)==4:
      value=struct.unpack('<I',raw)[0];info['effectsEnabledFlag']=value;atomicvalues[str(value)]+=1
     else:info['layout']='unqualified_atomic_payload'
     atomics+=1;atomicrows.append(info)
   models.append({'targetID':m['targetID'],'kind':m['kind'],'target':m['target'],'sourceSHA256':m['sourceSHA256'],
                  'candidateSHA256':m['candidateSHA256'],'materialChunks':rows,'atomicMatFX':atomicrows})
 finally:
  for f in sources.values():f.close()
 decoded=[r['MatFX']for r in fxrows if r['parseStatus']=='decoded_primary_librw_layout']
 nested=[]
 for r in decoded:
  for slot in r['slots']:
   for name in('bumpedTexture','baseTexture','environmentTexture','dualTexture'):
    if name in slot and slot[name]['texture']is not None:nested.append(slot[name])
 summary={'models':len(models),'sourcePayloadBytesRead':bytes_read,'materialSlots':slots,'materialChunks':materials,
          'materialSlotAliasReferences':refs,'materialListRawReferenceHistogram':dict(refhist),
          'materialMatFXPayloads':len(fxrows),'decodedMaterialMatFXPayloads':len(decoded),
          'unqualifiedMaterialMatFXPayloads':len(fxrows)-len(decoded),
          'globalEffectHistogram':dict(collections.Counter(str(r['globalEffectType'])for r in decoded)),
          'slotEffectHistogram':dict(collections.Counter(str(s['type'])for r in decoded for s in r['slots'])),
          'fullyConsumedPayloads':sum(r['payloadFullyConsumed']for r in decoded),
          'nestedTextureReferences':len(nested),'nestedTextureNames':sorted({t['texture']for t in nested}),
          'atomicMatFXPayloads':atomics,'atomicEnableValues':dict(atomicvalues),
          'opaqueMaterialExtensionSizeInventory':[{'chunkID':k,'bytes':n,'count':v}for(k,n),v in sorted(opaque.items())]}
 result={'schema':'rrp-selected94-legacy-material-matfx-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
         'status':'bounded_static_legacy_effects_metadata','summary':summary,'models':models,
         'sources':[source_witness(LIBRW/'matfx.cpp',['readAtomicMatFX','readMaterialMatFX','case MatFX::','useFBAlpha','stream->readU32()']),
                    source_witness(LIBRW/'rwplugins.h',['NOTHING =','BUMPMAP','ENVMAP','BUMPENVMAP','DUALUVTRANSFORM']),
                    source_witness(LIBRW/'geometry.cpp',['MaterialList::streamRead','matList->materials','buf[i]'])],
         'limits':['Distinct selected94 follow-up question; no historical723 DFF reparse.',
            'Decoded primary RW MatFX payloads do not establish active SAMP/CRMP runtime pass/plugin handling.',
            'Other GTA/custom material payloads are size/hash inventories only; no speculative PBR semantics assigned.',
            'No texture image inspection, shader execution, renderer load, cache activation or binary export.']}
 (OUT/'matfx-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 (OUT/'aggregate.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(summary,ensure_ascii=True))
if __name__=='__main__':main()
