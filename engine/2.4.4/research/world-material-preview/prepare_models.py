"""Bounded real world-cache DFF extraction; only this new research directory is written."""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,importlib.util,json,math,struct,sys
import numpy as np
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
PARSER=R/'research/vertex-color-audit/audit_world_dff_v2.py'
s=importlib.util.spec_from_file_location('reviewed_bounded_rw_chunks',PARSER);rw=importlib.util.module_from_spec(s);s.loader.exec_module(rw)
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}
def text(data,c):return data[c['start']:c['end']].split(b'\0',1)[0].decode('ascii','replace')
def canonical(t):return min(tuple(t),tuple(t[1:])+tuple(t[:1]),tuple(t[2:])+tuple(t[:2]))
def parse(data):
 root=rw.chunks(data,0,len(data));assert len(root)==1 and root[0]['id']==0x10;root=root[0]
 fc=rw.child(root,0xe);fs=rw.child(fc,1);nf=struct.unpack_from('<I',data,fs['start'])[0];assert fs['end']-fs['start']==4+nf*56 and nf<=64
 frames=[];exts=[x for x in fc['children'] if x['id']==3];assert len(exts)==nf
 for i in range(nf):
  p=fs['start']+4+i*56;v=struct.unpack_from('<12fii',data,p);local=np.eye(4);local[:3,0]=v[0:3];local[:3,1]=v[3:6];local[:3,2]=v[6:9];local[:3,3]=v[9:12]
  parent=v[12];assert -1<=parent<nf and parent!=i and np.isfinite(local).all();names=rw.collect(exts[i],0x253f2fe)
  frames.append({'index':i,'parent':parent,'name':text(data,names[0]) if names else f'frame{i}','local':local})
 def world(i,seen=()):
  assert i not in seen;f=frames[i];return f['local'] if f['parent']<0 else world(f['parent'],(*seen,i))@f['local']
 for f in frames:f['world']=world(f['index']);assert abs(np.linalg.det(f['world'][:3,:3]))>1e-10
 gl=rw.child(root,0x1a);ng=struct.unpack_from('<I',data,rw.child(gl,1)['start'])[0];geos=[]
 for gi,g in enumerate(x for x in gl['children'] if x['id']==0xf):
  st=rw.child(g,1);p=st['start'];flags,nt,nv,nm=struct.unpack_from('<4I',data,p);p+=16
  assert flags&0x10 and not flags&0x1000000 and not rw.collect(g,0x116) and nm==1 and 0<nv<=65535 and 0<nt<=10000
  ranges={};prelit=bool(flags&8);colors=np.full((nv,4),255,np.uint8)
  if prelit:ranges['colorsRGBA8']=[p,nv*4];colors=np.frombuffer(data,np.uint8,nv*4,p).reshape(nv,4).copy();p+=nv*4
  nuv=(flags>>16)&255 or (2 if flags&0x80 else 1 if flags&4 else 0);assert nuv==1
  ranges['uvFloat32']=[p,nv*8];uv=np.frombuffer(data,'<f4',nv*2,p).reshape(nv,2).copy();p+=nv*8
  ranges['rawTriangles16']=[p,nt*8];enc=np.frombuffer(data,'<u2',nt*4,p).reshape(nt,4).copy();p+=nt*8;raw_indices=enc[:,[1,0,3]];raw_mats=enc[:,2];assert raw_indices.max()<nv
  sphere=struct.unpack_from('<4f',data,p);hasv,hasn=struct.unpack_from('<II',data,p+16);p+=24;assert hasv==hasn==1
  ranges['positionsFloat32']=[p,nv*12];pos=np.frombuffer(data,'<f4',nv*3,p).reshape(nv,3).copy();p+=nv*12
  ranges['normalsFloat32']=[p,nv*12];normal=np.frombuffer(data,'<f4',nv*3,p).reshape(nv,3).copy();p+=nv*12;assert p==st['end']
  assert np.isfinite(pos).all() and np.isfinite(normal).all() and np.isfinite(uv).all();assert (np.linalg.norm(normal,axis=1)>1e-5).all()
  ml=rw.child(g,8);ms=rw.child(ml,1);nmat=struct.unpack_from('<I',data,ms['start'])[0];lookup=struct.unpack_from('<'+'i'*nmat,data,ms['start']+4);assert all(x==-1 for x in lookup)
  materials=[]
  for mi,mat in enumerate(x for x in ml['children'] if x['id']==7):
   m=rw.child(mat,1);assert m['end']-m['start']==28;mf,rgba,unused,textured,ambient,specular,diffuse=struct.unpack_from('<I4sIIfff',data,m['start']);assert all(math.isfinite(x) for x in (ambient,specular,diffuse))
   textures=[x for x in mat['children'] if x['id']==6];assert len(textures)==bool(textured);assert not rw.collect(mat,0x120);name=mask='';sampler=None
   if textures:
    strings=[text(data,x) for x in textures[0]['children'] if x['id']==2];name=strings[0];mask=strings[1] if len(strings)>1 else '';sampler=struct.unpack_from('<I',data,rw.child(textures[0],1)['start'])[0]
   materials.append({'index':mi,'flags':mf,'RGBA':list(rgba),'ambient':ambient,'specular':specular,'diffuse':diffuse,'textureName':name,'maskName':mask,'samplerBits':sampler})
  assert len(materials)==nmat and raw_mats.max()<nmat
  bins=rw.collect(g,0x50e);assert len(bins)==1;bm=bins[0];bp=bm['start'];bflags,nmesh,total=struct.unpack_from('<3I',data,bp);bp+=12;assert bflags in (0,1) and nmesh<=nmat
  batches=[];indices=[];matids=[];read_count=0;degenerate=0
  for batch in range(nmesh):
   count,mid=struct.unpack_from('<II',data,bp);bp+=8;assert mid<nmat and count<=100000 and bp+count*4<=bm['end'];seq=np.frombuffer(data,'<u4',count,bp).copy();bp+=count*4;read_count+=count;assert seq.max()<nv
   if bflags==0:assert count%3==0;tri=seq.reshape(-1,3)
   else:
    tri=np.array([(seq[i-2],seq[i-1],seq[i]) if i%2==0 else (seq[i-1],seq[i-2],seq[i]) for i in range(2,count)],dtype='<u4');valid=np.array([len(set(t))==3 for t in tri]);degenerate+=int((~valid).sum());tri=tri[valid]
   start=len(indices);indices.extend(tri.tolist());matids.extend([mid]*len(tri));batches.append({'index':batch,'material':mid,'firstTriangle':start,'triangleCount':len(tri),'sourceIndices':count})
  assert read_count==total and bp==bm['end'];indices=np.array(indices,dtype='<u2');matids=np.array(matids,dtype='<u2');assert len(indices)==nt
  unoriented=collections.Counter(tuple(sorted(t)) for t in indices.tolist())==collections.Counter(tuple(sorted(t)) for t in raw_indices.tolist());assert unoriented,'BINMESH and raw triangle topology differ'
  oriented=collections.Counter(canonical(t) for t in indices.tolist())==collections.Counter(canonical(t) for t in raw_indices.tolist())
  geos.append({'index':gi,'flags':flags,'prelit':prelit,'positions':pos,'normals':normal,'uv':uv,'colorsRGBA8':colors,'indices':indices,'matids':matids,'rawIndices':raw_indices,'rawMaterialIDs':raw_mats,'materials':materials,'batches':batches,'sphere':sphere,'rawRanges':ranges,'BINMESH':{'flags':bflags,'sourceIndexCount':total,'stripDegenerateTrianglesSkipped':degenerate,'rawTopologyMultisetExact':unoriented,'rawOrientedTopologyMultisetExact':oriented}})
 assert ng==len(geos);atomics=[]
 for a in (x for x in root['children'] if x['id']==0x14):
  frame,geo,flags,unused=struct.unpack_from('<4I',data,rw.child(a,1)['start']);assert frame<nf and geo<ng and flags&4;atomics.append({'frame':frame,'geometry':geo,'flags':flags})
 assert atomics
 return frames,geos,atomics
def main():
 assert not (OUT/'models.json').exists();records_path=R/'research/vertex-color-audit/world-geometry-records-v2.json';records=json.loads(records_path.read_text('utf8'));models=[];source_total=0
 for name,container,expected_prelit in [('pumpkin01.dff','samp.img',False),('postbox1.dff','gta3.img',True)]:
  row=next(x for x in records if x['name']==name and x['container']==container);img=rw.CACHE/container;offset=row['offset']+row['UVAnimationDictionaryPrefixBytes'];assert offset+row['bytes']<=img.stat().st_size and row['bytes']<1024*1024
  with img.open('rb') as f:f.seek(offset);data=f.read(row['bytes'])
  assert sha(data)==row['sha256'];source_total+=len(data);source=OUT/('source-'+name);assert not source.exists();source.write_bytes(data);frames,geos,atomics=parse(data);assert all(g['prelit']==expected_prelit for g in geos)
  arrays={};geometry=[]
  for g in geos:
   gi=g['index']
   for key in ('positions','normals','uv','colorsRGBA8','indices','matids','rawIndices','rawMaterialIDs'):arrays[f'g{gi}_{key}']=g[key]
   normal=g['normals'].astype(float);normal/=np.linalg.norm(normal,axis=1,keepdims=True);tri=normal[g['indices']];variation=np.max(np.stack([1-(tri[:,i]*tri[:,(i+1)%3]).sum(1) for i in range(3)]),axis=0)
   geometry.append({k:g[k] for k in ('index','flags','prelit','materials','batches','sphere','rawRanges','BINMESH')}|{'vertices':len(g['positions']),'triangles':len(g['indices']),'normalVaryingTriangleFraction':float(np.mean(variation>.01)),'colorMinRGBA':g['colorsRGBA8'].min(0).tolist(),'colorMaxRGBA':g['colorsRGBA8'].max(0).tolist(),'authoredArraySHA256':{k:sha(g[k].tobytes()) for k in ('positions','normals','uv','colorsRGBA8')},'rawRangeSHA256':{k:sha(data[start:start+size]) for k,(start,size) in g['rawRanges'].items()}})
  arrays['frameLocal']=np.stack([f['local'] for f in frames]);arrays['frameWorld']=np.stack([f['world'] for f in frames]);dataset=OUT/(Path(name).stem+'.npz');assert not dataset.exists();np.savez_compressed(dataset,**arrays)
  with np.load(dataset,allow_pickle=False) as read:
   assert set(read.files)==set(arrays)
   for key,value in arrays.items():assert read[key].dtype==value.dtype and read[key].shape==value.shape and read[key].tobytes()==value.tobytes()
  points=[]
  for a in atomics:
   g=geos[a['geometry']];matrix=frames[a['frame']]['world'];points.append((np.c_[g['positions'],np.ones(len(g['positions']))]@matrix.T)[:,:3])
  points=np.concatenate(points);low=points.min(0);high=points.max(0);center=(low+high)/2;scale=2/max(high-low);scene_root=np.eye(4);scene_root[:3,:3]*=scale;scene_root[:3,3]=-center*scale
  models.append({'name':name,'sourceContainer':{'path':img.relative_to(W).as_posix(),'bytes':img.stat().st_size,'entryOffset':offset,'wholeContainerSHA256Recomputed':False},'sourceDFF':bind(source),'dataset':bind(dataset),'PRELIT':expected_prelit,'geometries':geometry,'frames':[{'index':f['index'],'name':f['name'],'parent':f['parent'],'localMatrix':f['local'].flatten(order='F').tolist(),'worldMatrix':f['world'].flatten(order='F').tolist()} for f in frames],'atomics':atomics,'worldBounds':{'min':low.tolist(),'max':high.tolist()},'controlledSceneRootMatrix':scene_root.flatten(order='F').tolist(),'controlledShaderFamily':{'flags':'0x202a' if expected_prelit else '0x2022','GameQuality':3,'roleInferredForControlledTestOnly':True},'controlledTexture':'Shared neutral white full-mip RGBA fixture. Authored texture references/UVs preserved in dataset, authored image pixels not used.'})
 assert source_total<3*1024*1024
 result={'schema':'rrp-world-real-geometry-controlled-preview-input-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'CPU-prepared-no-GPU','models':models,'sourceDFFBytesTotal':source_total,'allArrayRoundtripsBitExact':True,'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes()) for p in (Path(__file__),PARSER)},'artifactBinding':{'censusRecords':bind(records_path)},'scene':{'resolution':[384,384],'up':[0,0,1],'fieldOfViewDegrees':38,'views':{'front':[2.8,-3.6,2.1],'side':[-3.2,-2.8,1.8],'upper':[2.,-2.7,3.8]},'target':[0,0,0],'lightsControlled':True,'newGeometryAdded':False},'actualGame':False,'actualGPUExecuted':False,'runtimeOrResourcePackChanged':False,'limits':['Real serialized cache geometry/material/normal/UV/baked-color arrays are preserved; controlled shader role and light/uniform binding do not prove actual Game AssignShader decisions or live material frequency.','Selected DFF entry hashes match the frozen census; entire1.2GB IMG containers are not rehashed or copied by this bounded extraction.','BINMESH is the actual batch/material source. Triangle-strip conversion uses standard alternating GL winding and omits only repeated-index degenerate triangles; topology is crosschecked against raw triangles.','Authored image textures and native pipeline plugin effects are not emulated; neutral texture/light/camera controls will be labeled explicitly.','No authored arrays are regenerated, no normals created, no Game/client/phone/server activity occurs.']}
 target=OUT/'models.json';target.write_text(json.dumps(result,indent=2)+'\n','utf8');total=sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file());assert total<3*1024*1024;print(json.dumps({'report':bind(target),'newCPUFilesBytes':total,'models':[{'name':m['name'],'v':sum(g['vertices'] for g in m['geometries']),'tri':sum(g['triangles'] for g in m['geometries']),'prelit':m['PRELIT'],'BINMESH':m['geometries'][0]['BINMESH']} for m in models]}),flush=True)
if __name__=='__main__':main()
