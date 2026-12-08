"""Extract one actual production DFF + authored diffuse level0 into a bounded
standalone GLES fixture dataset. Only this vehicle-preview folder is written.
"""
from pathlib import Path
import collections,hashlib,json,math,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;ENGINE=ROOT.parents[1];WS=ROOT.parents[3]
sys.path.insert(0,str(ENGINE/'assets'))
import texture_mips as m
sys.path.insert(0,str(WS/'work/resource-import-20261207/models-audit'))
import inspect_dff as dff
import numpy as np
MODEL='infernus.dff'

def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
 p=Path(p);return {'path':str(p.relative_to(WS)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}

def find_model():
 audit=json.loads(m.AUDIT.read_text('utf8'));proof=next(r for r in audit['modelProof']if r['name']==MODEL)
 for path in sorted((m.SOURCE/'loader/img').glob('*.img')):
  with path.open('rb')as f:
   magic,n=struct.unpack('<4sI',f.read(8));assert magic==b'VER2'and n<=100000
   entries=[struct.unpack('<IHH24s',f.read(32))for _ in range(n)]
   for off,stream,archive,name in entries:
    if name.split(b'\0')[0].decode('ascii')!=MODEL:continue
    limit=(stream or archive)*2048;assert off*2048+limit<=path.stat().st_size
    f.seek(off*2048);header=f.read(12);size=struct.unpack_from('<I',header,4)[0];assert size+12<=limit
    data=header+f.read(size);assert sha(data)==proof['candidateSHA256']
    return data,path,proof
 raise ValueError('Production model not found')

def main():
 data,img,modelProof=find_model();full=dff.inspect(data);assert all(not g['native']and not g['skin']for g in full['geometry'])
 root=dff.chunks(data,0,len(data))[0];framesChunk=dff.child(root,0xe);frameStruct=dff.child(framesChunk,1)
 count=struct.unpack_from('<I',data,frameStruct['start'])[0];frames=[]
 for n in range(count):
  pos=frameStruct['start']+4+n*56;values=struct.unpack_from('<12fii',data,pos);local=np.eye(4,dtype=np.float64)
  local[:3,0]=values[:3];local[:3,1]=values[3:6];local[:3,2]=values[6:9];local[:3,3]=values[9:12];parent=values[12]
  assert np.all(np.isfinite(local))and -1<=parent<n
  names=[dff.cstring(data,x)for x in dff.collect(framesChunk['children'][n+1],0x253f2fe)]if n+1<len(framesChunk['children'])else[]
  world=local if parent<0 else frames[parent]['world']@local
  frames.append({'index':n,'name':names[0]if names else f'frame{n}','parent':parent,'world':world,'local':local})
 geos=[];materials=[];materialId=0
 for gi,g in enumerate(x for x in dff.child(root,0x1a)['children']if x['id']==0xf):
  st=dff.child(g,1);p=st['start'];flags,nt,nv,nm=struct.unpack_from('<IIII',data,p);p+=16
  assert not(flags&0x1000000)and flags&0x10 and not(flags&8)and nm==1 and nv<=65535
  uvCount=(flags>>16)&255 or(2 if flags&0x80 else 1 if flags&4 else 0);assert uvCount==1
  uv=np.frombuffer(data,dtype='<f4',count=nv*2,offset=p).reshape(nv,2).copy();p+=nv*8
  encoded=np.frombuffer(data,dtype='<u2',count=nt*4,offset=p).reshape(nt,4).copy();p+=nt*8
  # librw Geometry::streamRead: packed high16 is v0, low16 is v1.
  indices=encoded[:,[1,0,3]].astype('<u2');matids=encoded[:,2]
  sphere=struct.unpack_from('<4f',data,p);hasv,hasn=struct.unpack_from('<II',data,p+16);p+=24;assert hasv==1 and hasn==1
  vertices=np.frombuffer(data,dtype='<f4',count=nv*3,offset=p).reshape(nv,3).copy();p+=nv*12
  normals=np.frombuffer(data,dtype='<f4',count=nv*3,offset=p).reshape(nv,3).copy();p+=nv*12;assert p==st['end']
  assert np.all(np.isfinite(vertices))and np.all(np.isfinite(normals))and np.all(np.isfinite(uv))and int(indices.max())<nv
  matList=dff.child(g,8);mlst=dff.child(matList,1);nmat=struct.unpack_from('<I',data,mlst['start'])[0]
  lookup=struct.unpack_from('<'+'i'*nmat,data,mlst['start']+4);assert all(x==-1 for x in lookup)
  parsed=[]
  for mi,mat in enumerate(x for x in matList['children']if x['id']==7):
   ms=dff.child(mat,1);assert ms['end']-ms['start']==28
   mf,color,unused,textured,ambient,specular,diffuse=struct.unpack_from('<I4sIIfff',data,ms['start'])
   assert all(math.isfinite(x)and abs(x)<100 for x in(ambient,specular,diffuse))
   textures=[x for x in mat['children']if x['id']==6];assert len(textures)==int(bool(textured))
   textureName='';maskName='';sampler=0x1102
   if textures:
    strings=[dff.cstring(data,x)for x in textures[0]['children']if x['id']==2];textureName=strings[0];maskName=strings[1]if len(strings)>1 else''
    sampler=struct.unpack_from('<I',data,dff.child(textures[0],1)['start'])[0]
   plugins=[{'id':hex(x['id']),'bytes':x['end']-x['start'],'sha256':sha(data[x['start']:x['end']])}for ext in mat['children']if ext['id']==3 for x in ext.get('children',[])]
   item={'id':materialId,'geometry':gi,'materialIndex':mi,'RGBA':list(color),'ambient':ambient,'specular':specular,'diffuse':diffuse,'textureName':textureName,'maskName':maskName,'sampler':sampler,'plugins':plugins}
   materialId+=1;parsed.append(item);materials.append(item)
  assert len(parsed)==nmat and int(matids.max())<nmat
  binary=[x for ext in g['children']if ext['id']==3 for x in ext.get('children',[])if x['id']==0x50e];assert len(binary)==1
  bp=binary[0]['start'];meshFlags,meshCount,total=struct.unpack_from('<3I',data,bp);bp+=12;assert meshFlags==0 and meshCount<=nmat and total==nt*3
  splitIndices=[];splitMaterial=[]
  for _ in range(meshCount):
   nindices,material=struct.unpack_from('<II',data,bp);bp+=8;assert material<nmat and nindices%3==0 and nindices<=nt*3
   values=np.frombuffer(data,dtype='<u4',count=nindices,offset=bp).copy();bp+=nindices*4;assert int(values.max())<nv
   splitIndices.append(values.reshape(-1,3).astype('<u2'));splitMaterial.append(np.full(nindices//3,material,dtype=np.uint16))
  assert bp==binary[0]['end']
  actualIndices=np.concatenate(splitIndices);actualMaterial=np.concatenate(splitMaterial)
  assert collections.Counter(tuple(sorted(t))for t in actualIndices.tolist())==collections.Counter(tuple(sorted(t))for t in indices.tolist()),'BINMESH topology differs from authored triangles'
  # This authored exporter writes raw triangle matId0 throughout. The actual
  # BINMESH plugin supplies the authoritative per-material triangle lists.
  indices,matids=actualIndices,actualMaterial
  geos.append({'index':gi,'vertices':np.concatenate((vertices,normals,uv),axis=1).astype('<f4'),'positions':vertices,'indices':indices,'matids':matids,'materials':parsed,'sphere':sphere,'flags':hex(flags)})
 atoms=[];omitted=[]
 for atomic in(x for x in root['children']if x['id']==0x14):
  frame,geo,flags,unused=struct.unpack_from('<4I',data,dff.child(atomic,1)['start']);assert frame<len(frames)and geo<len(geos)
  entry={'frame':frame,'frameName':frames[frame]['name'],'geometry':geo,'atomicFlags':flags}
  if frames[frame]['name'].lower().endswith('_vlo'):omitted.append({**entry,'reason':'explicit-low-detail-variant'});continue
  if not(flags&4):omitted.append({**entry,'reason':'authored-atomic-render-disabled'});continue
  atoms.append(entry)
 texNames=sorted({mat['textureName']for atom in atoms for mat in geos[atom['geometry']]['materials']if mat['textureName']})
 allRecords={meta['name']:(meta,record)for meta,record in m.get_records(m.SOURCE/'texdb/loader_car','loader_car','dxt')}
 textures=[];texIds={'':0xffffffff};missing=[];dataset=ROOT/'dataset';dataset.mkdir(exist_ok=True)
 for name in texNames:
  if name not in allRecords:
   if name!='vehiclelights128':raise ValueError('Missing authored diffuse texture '+name)
   texIds[name]=None;missing.append({'texture':name,'reason':'protected runtime lamp atlas not in selected production TEXDB; batch omitted rather than replaced'});continue
  meta,record=allRecords[name]
  if record is None:raise ValueError('Unresolved authored texture alias '+name+' '+repr(meta))
  parsed=m.parse_record(record);top=parsed['raw'][:parsed['sizes'][0]];rgba=m.decode(parsed['format'],parsed['width'],parsed['height'],top)
  texIds[name]=len(textures);textures.append({'name':name,'width':parsed['width'],'height':parsed['height'],'format':hex(parsed['format']),'recordSHA256':sha(record),'encodedTopSHA256':sha(top),'decodedRGBA_SHA256':sha(rgba.tobytes()),'alphaMin':int(rgba[:,:,3].min()),'alphaMax':int(rgba[:,:,3].max()),'rgba':rgba.tobytes()})
 draws=[];points=[];omittedBatches=[]
 for atom in atoms:
  geo=geos[atom['geometry']];world=frames[atom['frame']]['world']
  homogeneous=np.concatenate((geo['positions'],np.ones((len(geo['positions']),1))),axis=1);points.append((world@homogeneous.T).T[:,:3])
  for mat in geo['materials']:
   indices=geo['indices'][geo['matids']==mat['materialIndex']].astype('<u2')
   if not len(indices):continue
   if texIds[mat['textureName']]is None:
    omittedBatches.append({'geometry':geo['index'],'frameName':atom['frameName'],'materialIndex':mat['materialIndex'],'triangles':len(indices),'texture':mat['textureName'],'reason':'missing protected runtime lamp atlas'});continue
   draws.append({'geometry':geo['index'],'frame':atom['frame'],'frameName':atom['frameName'],'worldMatrix':world.flatten(order='F').tolist(),'material':mat,'textureIndex':texIds[mat['textureName']],'indices':indices.reshape(-1)})
 allPoints=np.concatenate(points,axis=0);bounds={'minimum':allPoints.min(axis=0).tolist(),'maximum':allPoints.max(axis=0).tolist()}
 output=bytearray(struct.pack('<8sIII',b'RRPVEH1\0',len(geos),len(draws),len(textures)))
 for geo in geos:output+=struct.pack('<I',len(geo['vertices']))+geo['vertices'].tobytes()
 for draw in draws:
  mat=draw['material'];alphaTexture=draw['textureIndex']!=0xffffffff and textures[draw['textureIndex']]['alphaMin']<255
  output+=struct.pack('<5I',draw['geometry'],len(draw['indices']),draw['textureIndex'],mat['sampler'],int(mat['RGBA'][3]<255 or alphaTexture))
  output+=struct.pack('<16f',*draw['worldMatrix'])+struct.pack('<7f',*(c/255 for c in mat['RGBA']),mat['ambient'],mat['diffuse'],mat['specular'])+draw['indices'].tobytes()
 for tex in textures:output+=struct.pack('<II',tex['width'],tex['height'])+tex['rgba']
 (dataset/'vehicle.bin').write_bytes(output)
 report={'schema':'rrp-real-vehicle-laboratory-dataset-v1','model':MODEL,'displayName':'Aston Martin DB11','existingModelID':411,'sourceIMG':pin(img),'productionModelProof':modelProof,'DFF_SHA256':sha(data),
  'frames':[{k:(v.flatten(order='F').tolist()if isinstance(v,np.ndarray)else v)for k,v in x.items()}for x in frames],
  'geometries':len(geos),'vertices':sum(len(g['vertices'])for g in geos),'sourceTriangles':sum(len(g['indices'])for g in geos),'encodedAtomics':len(atoms)+len(omitted),'renderedAtomics':atoms,'omittedAtomics':omitted,'drawBatches':len(draws),'renderedTriangles':sum(len(d['indices'])//3 for d in draws),'bounds':bounds,
  'materials':materials,'textures':[{k:v for k,v in t.items()if k!='rgba'}for t in textures],'dataset':pin(dataset/'vehicle.bin'),'missingTextures':missing,'omittedMaterialBatches':omittedBatches,
  'limitations':['Standalone resource preview, not Game initialization/frame/phone benchmark.','Exact authored atomics only; dynamic Game wheel cloning, vehicle component visibility/damage, paint remap, lamp state and material plugin effects are not emulated.','One captured directional+specular+envmap shader family is used as a controlled renderer for all diffuse batches; this does not prove actual Game shader selection for each part.','Diffuse level0 pixels are CPU-decoded from original encoded production TEXDB bytes, not regenerated artwork. Same pixels and GL_LINEAR sampling in before/after.','Any blend-required batches use an explicitly controlled standard SRC_ALPHA laboratory blend state; native cutout thresholds are unknown.','Environment reflection uses a shared deterministic procedural neutral studio fallback, not a claimed actual Game environment capture.'],
  'triangleMaterialSource':'Actual0x50e BINMESH triangle lists (flags0), crosschecked as exact triangle multiset against raw geometry; raw struct material IDs are all0 in this authored export.',
  'runtimeOrResourcePackChanged':False,'parserSource':pin(Path(dff.__file__)),'generator':pin(Path(__file__))}
 (ROOT/'dataset-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({k:report[k]for k in('model','geometries','vertices','sourceTriangles','drawBatches','renderedTriangles','bounds','dataset','omittedAtomics')},ensure_ascii=False))

if __name__=='__main__':main()
