"""Read only the 94 selected DFFs and their overlay counterparts; no asset export.
Reuses frozen inspect_dff for structural validation. Extra data stays aggregate metadata.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,importlib.util,json,math,struct,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
R=W/'work/resource-import-20261207/models-audit';OVERLAY=R/'candidate-production-overlay'
sys.path.insert(0,str(R))
import inspect_dff as dff
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def normstats(data,pos,count):
 low=math.inf;high=0.;zero=0;outside=0
 for x,y,z in struct.iter_unpack('<3f',memoryview(data)[pos:pos+12*count]):
  length=math.sqrt(x*x+y*y+z*z);low=min(low,length);high=max(high,length)
  zero+=length<1e-8;outside+=abs(length-1.)>0.01
 return {'count':count,'lengthMin':low if count else None,'lengthMax':high if count else None,'zeroLength':zero,'outsideUnitLengthTolerance01':outside}
def colorstats(data,pos,n):
 mins=[255]*4;maxs=[0]*4;zero=partial=opaque=nonwhite=0
 for rgba in struct.iter_unpack('<4B',memoryview(data)[pos:pos+4*n]):
  for j,v in enumerate(rgba):mins[j]=min(mins[j],v);maxs[j]=max(maxs[j],v)
  zero+=rgba[3]==0;partial+=0<rgba[3]<255;opaque+=rgba[3]==255;nonwhite+=rgba[:3]!=(255,255,255)
 return {'count':n,'minimumRGBA':mins,'maximumRGBA':maxs,'alpha0':zero,'alpha1to254':partial,'alpha255':opaque,'nonWhiteRGB':nonwhite}
def protected(data):
 root=dff.chunks(data,0,len(data))[0];rows=[]
 def walk(c,path=(),parent=None):
  if 'children'in c:
   for i,x in enumerate(c['children']):walk(x,(*path,i),c['id'])
  elif not(c['id']==2 and parent==6):rows.append((path,c['id'],c['version'],sha(data[c['start']:c['end']])))
 walk(root);return rows
def extra(data):
 root=dff.chunks(data,0,len(data))[0];gl=dff.child(root,0x1a);geos=[g for g in gl['children']if g['id']==0xf];out=[]
 atomics=[]
 for c in root['children']:
  if c['id']==0x14:
   st=dff.child(c,1);frame,geo,flags,unused=struct.unpack_from('<4I',data,st['start']);atomics.append({'frame':frame,'geometry':geo,'flags':hex(flags)})
 for gi,g in enumerate(geos):
  st=dff.child(g,1);p=st['start'];flags,nt,nv,nm=struct.unpack_from('<4I',data,p);p+=16
  native=bool(flags&0x1000000);nuv=(flags>>16)&255 or(2 if flags&0x80 else 1 if flags&4 else 0)
  row={'index':gi,'vertices':nv,'triangles':nt,'flags':hex(flags),'native':native,'texcoordSets':nuv,
   'normalFlag':bool(flags&0x10),'prelightFlag':bool(flags&8),'lightFlag':bool(flags&0x20),'modulateMaterialColorFlag':bool(flags&0x40)}
  uv=[];tris=[]
  if not native:
   row['prelight']=colorstats(data,p,nv)if flags&8 else None
   if flags&8:p+=nv*4
   for ui in range(nuv):
    begin=p;umin=vmin=math.inf;umax=vmax=-math.inf;outside=0
    for u,v in struct.iter_unpack('<2f',memoryview(data)[p:p+8*nv]):
     umin=min(umin,u);umax=max(umax,u);vmin=min(vmin,v);vmax=max(vmax,v);outside+=u<0 or u>1 or v<0 or v>1
    uv.append({'set':ui,'minimum':[umin,vmin],'maximum':[umax,vmax],'verticesOutside01':outside,'offset':begin});p+=nv*8
   tris=list(struct.iter_unpack('<4H',memoryview(data)[p:p+nt*8]));p+=nt*8
  morphs=[];first_vertices=None
  for mi in range(nm):
   hasv,hasn=struct.unpack_from('<II',data,p+16);p+=24;vstart=p if hasv else None
   if hasv:p+=nv*12
   nstart=p if hasn else None
   if hasn:p+=nv*12
   morphs.append({'index':mi,'hasVertices':bool(hasv),'hasNormals':bool(hasn),'normals':normstats(data,nstart,nv)if hasn else None})
   if mi==0:first_vertices=vstart
  assert p==st['end']
  if not native:
   for u in uv:
    degenerates=0
    for a,b,mat,c in tris:
     x,y=struct.unpack_from('<2f',data,u['offset']+a*8);s,t=struct.unpack_from('<2f',data,u['offset']+b*8);m,n=struct.unpack_from('<2f',data,u['offset']+c*8)
     degenerates+=abs((s-x)*(n-y)-(t-y)*(m-x))<=1e-12
    u['uvDegenerateTrianglesEpsilon1e12']=degenerates;u.pop('offset')
  row['UV']=uv;row['morphs']=morphs
  ml=dff.child(g,8);ms=dff.child(ml,1);nmat=dff.u32(data,ms['start']);mats=[m for m in ml['children']if m['id']==7]
  row['materialSlots']=nmat;row['materialChunks']=len(mats);row['materials']=[]
  for mi,m in enumerate(mats):
   s=dff.child(m,1);size=s['end']-s['start'];mr={'index':mi,'structBytes':size,'pluginIDs':dict(collections.Counter(hex(x['id'])for x in dff.collect(m,3)for x in x.get('children',[])))}
   if size in(16,28):
    q=s['start'];mr['RGBA']=list(data[q+4:q+8]);mr['textured']=bool(dff.u32(data,q+12))
    if size==28:mr['surfaceAmbientSpecularDiffuse']=list(struct.unpack_from('<3f',data,q+16))
   row['materials'].append(mr)
  skin=[]
  for sk in dff.collect(g,0x116):
   q=sk['start'];nb,nu,nw,pad=struct.unpack_from('<4B',data,q)
   if native:skin.append({'native':True});continue
   indices=q+4+nu;weights=indices+nv*4;hist=collections.Counter();used=set();maxerr=0.;negative=0;fourth=0;maxw=0.;outsidezero=0;rawmax=0
   for vi,ws in enumerate(struct.iter_unpack('<4f',memoryview(data)[weights:weights+nv*16])):
    hist[str(sum(w>1e-6 for w in ws))]+=1;maxerr=max(maxerr,abs(sum(ws)-1.));negative+=sum(w<0 for w in ws);fourth+=ws[3]>1e-6;maxw=max(maxw,ws[3])
    for j,w in enumerate(ws):
     index=data[indices+vi*4+j];rawmax=max(rawmax,index);outsidezero+=w<=1e-6 and index>=nb
     if w>1e-6:used.add(index)
   skin.append({'bones':nb,'declaredUsedBones':nu,'declaredMaxWeights':nw,'positiveInfluenceHistogramEpsilon1e6':dict(hist),
    'actualWeightedBoneIndicesCount':len(used),'maxWeightedBoneIndex':max(used)if used else None,'maxRawBoneIndexIncludingZeroWeightSlots':rawmax,
    'zeroWeightSlotsOutsideDeclaredPalette':outsidezero,'verticesWithPositiveFourthWeight':fourth,'maximumFourthWeight':maxw,
    'maxAbsWeightSumError':maxerr,'negativeWeightComponents':negative})
  row['skin']=skin
  # Logical decoded core attribute bytes, not measured GPU stride/packing.
  row['logicalCoreVertexAttributeBytes']=12+(12 if morphs and morphs[0]['hasNormals']else 0)+8*nuv+(4 if flags&8 else 0)+(20 if skin and not native else 0)
  out.append(row)
 return {'atomicCount':len(atomics),'atomics':atomics,'geometry':out}
def img_index(p):
 with p.open('rb')as f:
  header=f.read(8);assert header[:4]==b'VER2';count=struct.unpack_from('<I',header,4)[0];assert 0<count<20000
  raw=f.read(count*32);assert len(raw)==count*32;result={}
  for sector,stream,archive,name in struct.iter_unpack('<IHH24s',raw):
   name=name.split(b'\0',1)[0].decode('ascii').lower();assert name not in result
   offset=sector*2048;allocated=(stream or archive)*2048;assert 8+count*32<=offset and offset+allocated<=p.stat().st_size
   result[name]={'offset':offset,'allocatedBytes':allocated}
 return result
def read_payload(f,e):
 f.seek(e['offset']);head=f.read(12);assert len(head)==12;cid,size,version=struct.unpack('<3I',head);assert cid==0x10 and size+12<=e['allocatedBytes']and size+12<=16*1024**2
 body=f.read(size);assert len(body)==size;return head+body
def main():
 assert bind(Path(dff.__file__))['sha256']=='93c4846f9cdfb5ee206ed05625b037700cc2614bdb52d1a7aa9e1423d035abc5'
 selection=json.loads((R/'production-selection.json').read_text('utf8'));assert len(selection['models'])==94
 proof=json.loads((R/'production-overlay-audit.json').read_text('utf8'));proofby={r['name'].lower():r for r in proof['modelProof']};choices={r['target'].lower():r for r in proof['modelChoices']}
 source_index=json.loads((R/'model-entry-index.json').read_text('utf8'));sourceby={(r['container'],r['name'].lower()):r for r in source_index}
 historical=json.loads((R/'dff-content-audit.json').read_text('utf8'));oldby={(r['container'],r['name'].lower()):r for r in historical}
 manifest=json.loads((R/'production-overlay-manifest.json').read_text('utf8'));banks={}
 for row in manifest['files']:
  if row['path'].endswith('.img'):
   p=OVERLAY/row['path'];assert p.stat().st_size==row['size'];banks[row['path']]={'path':p,'index':img_index(p),'receiptSHA256':row['sha256']}
 source_files={c:(R/'extracted'/c).open('rb')for c in('CARS.img','SKINS.img')};after_files={n:r['path'].open('rb')for n,r in banks.items()};models=[];source_bytes=after_bytes=after_count=0
 try:
  for model in selection['models']:
   target=model['target'].lower();choice=choices[target];kind=choice['kind'];container='SKINS.img'if kind=='ped'else'CARS.img';entry=sourceby[(container,model['source'].lower())];before=read_payload(source_files[container],entry);source_bytes+=len(before);pr=proofby[target]
   assert sha(before)==pr['sourceSHA256']and len(before)==pr['bytesBefore'];parsed=dff.inspect(before);attribute=extra(before);old=oldby[(container,model['source'].lower())]
   assert old['pass']and all(json.loads(json.dumps(parsed[k]))==old[k]for k in('frames','vertices','triangles','geometry'))
   leaf=protected(before);after=[]
   for name,bank in banks.items():
    if target not in bank['index']:continue
    payload=read_payload(after_files[name],bank['index'][target]);after_bytes+=len(payload);after_count+=1
    assert len(payload)==pr['bytesAfter']and sha(payload)==pr['candidateSHA256'];assert protected(payload)==leaf
    after.append({'bank':name,'rootBytes':len(payload),'sha256':sha(payload),'nonTextureLeafPayloadsByteExact':True})
   assert after
   models.append({'targetID':model['targetID'],'kind':kind,'source':model['source'],'target':model['target'],
    'sourceContainer':container,'sourceRootBytes':len(before),'sourceSHA256':sha(before),'candidateSHA256':pr['candidateSHA256'],
    'historicalSelectedMetadataEqual':True,'after':after,'frames':parsed['frames'],'HAnimNodeCounts':sorted(set(h['nodes']for h in parsed['hanim']if h['nodes'])),
    'vertices':parsed['vertices'],'triangles':parsed['triangles'],'chunkIDs':parsed['chunks'],**attribute})
 finally:
  for f in [*source_files.values(),*after_files.values()]:f.close()
 geos=[g for m in models for g in m['geometry']];mats=[r for g in geos for r in g['materials']];skins=[r for g in geos for r in g['skin']];morphs=[r for g in geos for r in g['morphs']]
 summary={'models':len(models),'cars':sum(m['kind']!='ped'for m in models),'skins':sum(m['kind']=='ped'for m in models),'geometryChunks':len(geos),
  'atomics':sum(m['atomicCount']for m in models),'uniqueGeometryVertices':sum(m['vertices']for m in models),'triangles':sum(m['triangles']for m in models),
  'nativeGeometryChunks':sum(g['native']for g in geos),'UVSetHistogram':dict(collections.Counter(str(g['texcoordSets'])for g in geos)),
  'morphTargets':len(morphs),'morphsWithNormals':sum(r['hasNormals']for r in morphs),'geometryNormalFlagCount':sum(g['normalFlag']for g in geos),
  'zeroLengthNormalCount':sum(r['normals']['zeroLength']for r in morphs if r['normals']),'normalLengthOutsideTolerance01':sum(r['normals']['outsideUnitLengthTolerance01']for r in morphs if r['normals']),
  'prelitGeometryCount':sum(g['prelightFlag']for g in geos),'prelitVertexCount':sum(g['prelight']['count']for g in geos if g.get('prelight')),
  'prelitPartialAlphaVertices':sum(g['prelight']['alpha1to254']for g in geos if g.get('prelight')),'prelitZeroAlphaVertices':sum(g['prelight']['alpha0']for g in geos if g.get('prelight')),
  'materialSlots':sum(g['materialSlots']for g in geos),'materialChunks':len(mats),'materialChunksWithNonOpaqueAlpha':sum(r.get('RGBA',[0,0,0,255])[3]<255 for r in mats),
  'skinGeometryCount':len(skins),'skinBoneCountHistogram':dict(collections.Counter(str(r.get('bones'))for r in skins)),
  'maxActualPositiveInfluences':max((int(k)for r in skins for k,v in r.get('positiveInfluenceHistogramEpsilon1e6',{}).items()if v),default=0),
  'verticesWithPositiveFourthWeight':sum(r.get('verticesWithPositiveFourthWeight',0)for r in skins),
  'skinGeometryWithPositiveFourthWeights':sum(r.get('verticesWithPositiveFourthWeight',0)>0 for r in skins),
  'maximumFourthWeight':max((r.get('maximumFourthWeight',0)for r in skins),default=0),
  'maxRawBoneIndexIncludingZeroWeightSlots':max((r.get('maxRawBoneIndexIncludingZeroWeightSlots',0)for r in skins),default=0),
  'zeroWeightSlotsOutsideDeclaredPalette':sum(r.get('zeroWeightSlotsOutsideDeclaredPalette',0)for r in skins),
  'UV0DegenerateTriangleCount':sum(g['UV'][0]['uvDegenerateTrianglesEpsilon1e12']for g in geos if g['UV']),
  'sourceDFFPayloadsParsed':len(models),'overlayDFFPayloadsHashAndLeavesChecked':after_count,'boundedSourcePayloadBytesRead':source_bytes,'boundedOverlayPayloadBytesRead':after_bytes}
 result={'schema':'rrp-selected94-model-render-attributes-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed_bounded_static_selected94',
  'inputs':[bind(R/n)for n in ('inspect_dff.py','audit_models.py','production-selection.json','frozen-production.json','production-overlay-audit.json','production-overlay-manifest.json','model-entry-index.json','dff-content-audit.json','extracted-resources.json')],
  'banks':[{'path':r['path'].relative_to(W).as_posix(),'bytes':r['path'].stat().st_size,'expectedWholeFileSHA256FromReceipt':r['receiptSHA256'],'wholeFileRehashed':False}for r in banks.values()],
  'summary':summary,'models':models,'limits':['Only94selected source DFFs parsed; historical723binary parsing not repeated. Metadata JSON reused for selected comparisons only.',
   'Whole large IMG hashes inherited from pinned receipts; selected DFF payload hashes and overlay nontexture leaf invariants freshly checked.',
   'Logical vertex bytes are decoded attribute accounting, not native GPU VBO stride or measured bandwidth.',
   'No binary assets exported or modified; no Game/GPU/model loading/cache activation. Bind pose and static attributes do not prove animated/runtime appearance.',
   'No standard tangent basis inferred; opaque/custom/native plugin contents beyond old parser scope remain unqualified.']}
 (OUT/'attributes.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8');(OUT/'aggregate.json').write_text(json.dumps({'schema':'rrp-selected94-render-aggregate-v1','createdUTC':result['createdUTC'],**summary},indent=2)+'\n','utf8')
 print(json.dumps(summary,ensure_ascii=True))
if __name__=='__main__':main()
