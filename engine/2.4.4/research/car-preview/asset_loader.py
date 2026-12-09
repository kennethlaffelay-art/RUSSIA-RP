"""Read only the frozen authored vehicle dataset; no GL or resource writes."""
from pathlib import Path
import hashlib,json,struct
import numpy as np
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
OLD=WS/'work/engine-upgrade-20261208/lighting/vehicle-preview'
DATA=OLD/'dataset/vehicle.bin';MANIFEST=OLD/'dataset-manifest.json'
DATA_SHA='12fef16d3cf45b8dd3714fe862c98a2753662fbf84953604899b980d035dadfc'
MANIFEST_SHA='91ef9d3d45887105583c34032db9205cfddfc34da7e0eb515cdd32138c759862'
def sha(b):return hashlib.sha256(b).hexdigest()
def load():
 assert DATA.stat().st_size==3001274;raw=DATA.read_bytes();assert sha(raw)==DATA_SHA;assert sha(MANIFEST.read_bytes())==MANIFEST_SHA
 m=json.loads(MANIFEST.read_text('utf8'));offset=0
 def take(n):
  nonlocal offset
  assert 0<=n<=4*1024*1024 and offset+n<=len(raw);b=raw[offset:offset+n];offset+=n;return b
 def ints(n):return struct.unpack('<'+'I'*n,take(n*4))
 assert take(8)==b'RRPVEH1\0';ng,nd,nt=ints(3);assert(ng,nd,nt)==(16,55,9)
 geometries=[];draws=[];textures=[];bindings=[]
 for i in range(ng):
  nv,=ints(1);assert 0<nv<=65535;vertices=np.frombuffer(take(nv*32),dtype='<f4').reshape(nv,8).copy();assert np.isfinite(vertices).all()
  geometries.append({'vertices':vertices,'sha256':sha(vertices.tobytes())})
 atomic={a['geometry']:a for a in m['renderedAtomics']};total=0;world_positions=[]
 for i in range(nd):
  geo,count,tex,sampler,blend=ints(5);assert geo<ng and count>0 and count%3==0 and(tex==0xffffffff or tex<nt)and blend in(0,1)
  obj=np.frombuffer(take(64),dtype='<f4').reshape(4,4,order='F').copy();material=np.frombuffer(take(28),dtype='<f4').copy();indices=np.frombuffer(take(count*2),dtype='<u2').copy();vertices=geometries[geo]['vertices'];assert int(indices.max())<len(vertices)and np.isfinite(obj).all()and np.isfinite(material).all()
  atom=atomic[geo];frame=m['frames'][atom['frame']];expected=np.asarray(frame['world'],dtype='<f4').reshape(4,4,order='F');assert np.array_equal(obj,expected)
  found=[]
  for authored in m['materials']:
   if authored['geometry']!=geo or authored['sampler']!=sampler:continue
   values=np.asarray([*(c/255 for c in authored['RGBA']),authored['ambient'],authored['diffuse'],authored['specular']],dtype='<f4')
   if np.array_equal(values,material):
    tname='' if tex==0xffffffff else m['textures'][tex]['name']
    if authored['textureName']==tname:found.append(authored['id'])
  assert found,'Unbound authored material tuple'
  position=vertices[indices,:3];h=np.concatenate((position,np.ones((len(position),1),dtype=np.float32)),axis=1);world=(obj@h.T).T[:,:3];world_positions.append(world)
  draw={'geometry':geo,'texture':tex,'sampler':sampler,'blend':bool(blend),'object':obj,'material':material,'indices':indices,'frameName':frame['name'],'center':world.mean(axis=0)};draws.append(draw);total+=count//3
  bindings.append({'draw':i,'geometry':geo,'frame':atom['frame'],'frameName':frame['name'],'authoredMaterialIDs':found,'triangles':count//3,'objectSHA256':sha(np.asarray(obj,dtype='<f4').flatten(order='F').tobytes()),'indicesSHA256':sha(indices.tobytes())})
 for i in range(nt):
  w,h=ints(2);assert 0<w<=4096 and 0<h<=4096;pixels=np.frombuffer(take(w*h*4),dtype=np.uint8).reshape(h,w,4).copy();t=m['textures'][i];assert(w,h)==(t['width'],t['height'])and sha(pixels.tobytes())==t['decodedRGBA_SHA256'];textures.append({'name':t['name'],'pixels':pixels})
 assert offset==len(raw)and total==18093
 points=np.concatenate(world_positions);bounds=[points.min(axis=0),points.max(axis=0)];front=next(f for f in m['frames']if f['name']=='bump_front_stock')['world'][13];rear=next(f for f in m['frames']if f['name']=='bump_rear_stock')['world'][13];assert front>0>rear
 manifest={'schema':'rrp-real-authored-car-preview-input-v1','dataset':{'path':DATA.relative_to(WS).as_posix(),'bytes':len(raw),'sha256':DATA_SHA},'originalDatasetManifest':{'path':MANIFEST.relative_to(WS).as_posix(),'sha256':MANIFEST_SHA},'loaderSHA256':sha(Path(__file__).read_bytes()),'model':m['model'],'authoredIdentity':m['displayName'],'DFF_SHA256':m['DFF_SHA256'],'sourceIMG':m['sourceIMG'],'geometries':ng,'draws':nd,'textures':nt,'triangles':total,'authoredMaterialAndFrameBindings':bindings,'bounds':[x.tolist()for x in bounds],'upAxis':[0,0,1],'frontAxis':[0,1,0],'frontBumperY':front,'rearBumperY':rear,'readOnlyExistingResource':True,'rawAssetsCopied':False,'limitations':m['limitations'],'omittedAtomics':m['omittedAtomics'],'omittedMaterialBatches':m['omittedMaterialBatches']}
 return geometries,draws,textures,bounds,manifest
if __name__=='__main__':
 g,d,t,b,m=load();OUT.mkdir(exist_ok=True);p=OUT/'asset-manifest.json';p.write_text(json.dumps(m,indent=2)+'\n');print(json.dumps({'geometries':len(g),'draws':len(d),'textures':len(t),'triangles':m['triangles'],'bounds':m['bounds'],'sha256':sha(p.read_bytes())}))
