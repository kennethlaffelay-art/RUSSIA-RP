"""Independent raw DFF/pose contracts and offline finalPNG comparisons."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,math,struct
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'skin-real-assets'
CONTAINERS={0x10,0x0e,0x1a,0x0f,0x08,0x07,0x06,0x03,0x14}

def sha(b):return hashlib.sha256(b).hexdigest()

def chunks(data,start,end,depth=0):
 assert depth<=16;out=[];p=start
 while p<end:
  assert p+12<=end;tag,size,_=struct.unpack_from('<III',data,p);stop=p+12+size;assert stop<=end
  out.append({'id':tag,'start':p+12,'end':stop,'children':chunks(data,p+12,stop,depth+1)if tag in CONTAINERS else[]});p=stop
 assert p==end;return out

def inverse(a):
 u,s,vh=np.linalg.svd(a);assert s.min()>1e-10;return(vh.T/s)@u.T

def unit(v):return v/np.linalg.norm(v)

def rotate(axis,degrees):
 c,s=math.cos(math.radians(degrees)),math.sin(math.radians(degrees));r=np.eye(4)
 if axis==0:r[1:3,1:3]=[[c,-s],[s,c]]
 elif axis==1:r[np.ix_([0,2],[0,2])]=[[c,s],[-s,c]]
 else:r[:2,:2]=[[c,-s],[s,c]]
 return r

def main():
 pins={};artifacts={}
 def pin(p,expected=None):
  raw=p.read_bytes();actual=sha(raw);assert expected is None or actual==expected;pins[p.relative_to(W).as_posix()]=actual;return raw
 def load(p,expected=None):return json.loads(pin(p,expected))
 def binding(p):raw=pin(p);return {'path':p.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw)}
 models=load(A/'models-v2.json');oldmodels=load(A/'models.json',models['priorMetadataSHA256']);root=load(A/'gpu-results-v3/comparison-report.json','00c295eb88393bbdf1ba5723db53f5211d39f962056db627069666ac85534140')
 tf=load(R/'transform-feedback-review.json','008e62fd7f6be758b6c8bf7ed606aac31a5d5965e3a26949091aa919e8e39114');bc=load(R/'bc1-independent-review.json','1ce82e5b1fa09dc45181ec3b7b93ca2531d8ce568cb6e20c77fdbdcf64e06ae5');diagnostics=load(A/'skeleton-bind-diagnostics.json');axes=load(A/'authored-axis-diagnostics.json');texture=load(A/'textures-v2.json')
 assert root['passed']and tf['passed']and bc['status']=='passed';rows=[]
 for mi,model in enumerate(models['models']):
  raw=pin(A/model['name'],model['sourceSHA256']);assert len(raw)==model['sourceBytes'];bank=W/model['container']['path']
  with bank.open('rb')as f:f.seek(model['container']['entryOffset']);assert f.read(len(raw))==raw
  dataset=A/model['dataset'];pin(dataset,model['datasetSHA256'])
  with np.load(dataset,allow_pickle=False)as data:arrays={key:data[key].copy()for key in data.files}
  assert all(sha(value.tobytes())==model['authoredArraySHA256'][name]for name,value in arrays.items())
  for name in('positions','normals','uv','weights','boneIndices','encodedTriangles','colors'):
   if name in model['rawRanges']:
    offset,size=model['rawRanges'][name];assert raw[offset:offset+size]==arrays[name].tobytes()
   elif name=='colors':assert np.all(arrays[name]==255)
  for bi,inv in enumerate(arrays['inverseBindMatrices']):
   offset,size=model['rawRanges']['inverseMatrix'+str(bi)];assert size==64 and raw[offset:offset+size]==inv.flatten(order='F').tobytes()
  dense=[]
  for indices,weights in zip(arrays['boneIndices'],arrays['weights']):
   perbone={}
   for bone,weight in zip(indices,weights):perbone[int(bone)]=np.float32(perbone.get(int(bone),np.float32(0))+weight)
   dense.append(tuple(sorted((bone,int(np.asarray(weight).view(np.uint32)))for bone,weight in perbone.items()if weight!=0)))
  varying=sum(not(dense[a]==dense[b]==dense[c])for a,b,c in arrays['drawIndices']);assert varying==model['spatiallyVaryingBoneInfluenceTriangles']
  roots=chunks(raw,0,len(raw));assert len(roots)==1 and roots[0]['id']==0x10;frame_chunk=next(c for c in roots[0]['children']if c['id']==0xe);frame_data=next(c for c in frame_chunk['children']if c['id']==1);nf=struct.unpack_from('<I',raw,frame_data['start'])[0];extensions=[c for c in frame_chunk['children']if c['id']==3];assert len(extensions)==nf
  parents=[];world=[];ids={};hierarchy=None;frame_names={}
  for fi in range(nf):
   record=struct.unpack_from('<12fii',raw,frame_data['start']+4+56*fi);local=np.eye(4);local[:3,:3]=np.asarray(record[:9]).reshape(3,3).T;local[:3,3]=record[9:12];parent=record[12];assert -1<=parent<fi;parents.append(parent);world.append(local if parent<0 else world[parent]@local)
   for child in extensions[fi]['children']:
    if child['id']==0x11e:
     ver,boneid,count=struct.unpack_from('<3i',raw,child['start']);assert ver==0x100 and boneid not in ids;ids[boneid]=fi
     if count:assert hierarchy is None;hierarchy=[struct.unpack_from('<3i',raw,child['start']+20+12*j)for j in range(count)]
    elif child['id']==0x253f2fe:frame_names[fi]=raw[child['start']:child['end']].split(b'\0')[0].decode('ascii','replace').strip().lower()
  assert len(hierarchy)==model['bones']==32;boneframes=[ids[node[0]]for node in hierarchy];assert all(node[1]==i for i,node in enumerate(hierarchy))
  atomic=model['atomic']['frame'];assert np.asarray(world[atomic],'<f4').tobytes()==arrays['objectMatrix'].tobytes()
  canonical=arrays['inverseBindMatrices'].astype(float).copy();canonical[:,3,:]=[0,0,0,1];assert np.array_equal(canonical[:,:3,:],arrays['inverseBindMatrices'][:,:3,:]);bind=np.asarray([inverse(m)for m in canonical]);lookup={frame_names[fi]:i for i,fi in enumerate(boneframes)};assert all(name in lookup for name in('head','l foot','r foot','l upperarm','r upperarm'))
  discrepancy=max(float(np.max(np.abs(inverse(arrays['objectMatrix'].astype(float))@world[fi]@inv-np.eye(4))))for fi,inv in zip(boneframes,canonical));saved_diag=next(x for x in diagnostics if x['model']==model['name']);assert abs(discrepancy-saved_diag['bindPaletteMaxIdentityError'])<1e-10
  bone_index={fi:i for i,fi in enumerate(boneframes)};bone_parents=[];locals=[]
  for i,fi in enumerate(boneframes):
   parent=parents[fi]
   while parent>=0 and parent not in bone_index:parent=parents[parent]
   parent_index=bone_index.get(parent,-1);assert parent_index<i;bone_parents.append(parent_index);locals.append(bind[i]if parent_index<0 else canonical[parent_index]@bind[i])
  scene_rows=[x for x in root['rows']if x['model']==model['name']];posemeta=scene_rows[0]['syntheticPoseDerivation'];assert posemeta['boneParents']==bone_parents and posemeta['nodeIDs']==[node[0]for node in hierarchy]
  controlled=[]
  for i,node in enumerate(hierarchy):
   axis,angle=posemeta['jointRotationsDegrees'].get(str(node[0]),[0,0]);local=locals[i]@rotate(axis,angle);controlled.append(local if bone_parents[i]<0 else controlled[bone_parents[i]]@local)
  independent_palette=np.asarray([controlled[i]@canonical[i]for i in range(len(bind))]);independent_palette[:,3,:]=[0,0,0,1]
  object_linear=arrays['objectMatrix'][:3,:3].astype(float);up=unit(object_linear@(bind[lookup['head'],:3,3]-(bind[lookup['l foot'],:3,3]+bind[lookup['r foot'],:3,3])/2));left=object_linear@(bind[lookup['l upperarm'],:3,3]-bind[lookup['r upperarm'],:3,3]);left=unit(left-up*np.dot(left,up));front=unit(np.cross(left,up));alignment=np.eye(4);alignment[:3,:3]=np.vstack((left,-front,up));assert abs(np.linalg.det(alignment[:3,:3])-1)<1e-12
  image_rows=[];max_palette=0.
  for scene_row in scene_rows:
   capture=R/(Path(model['name']).stem+'-'+scene_row['pose']+'-feedback.npz');pin(capture)
   with np.load(capture,allow_pickle=False)as data:palette=data['palette'].copy()
   truth=np.repeat(np.eye(4)[None],32,axis=0)if scene_row['pose']=='bind'else independent_palette
   palette_error=float(np.max(np.abs(palette.astype(float)-truth)));assert palette_error<3e-7;max_palette=max(max_palette,palette_error)
   assert np.max(np.abs(alignment.flatten(order='F')-scene_row['math']['uprightDisplayAlignment']))<1e-12
   images={}
   for label,record in scene_row['files'].items():
    p=A/'gpu-results-v3'/record['file'];pin(p,record['sha256'])
    with Image.open(p)as image:images[label]=np.asarray(image.convert('RGBA')).copy()
   before,after,reference=(images[k]for k in('245-before','246-after','independent-reference'));assert all(im.shape==(384,384,4)for im in images.values());assert before[:,:,3].tobytes()==after[:,:,3].tobytes()==reference[:,:,3].tobytes();delta=np.abs(after[:,:,:3].astype(int)-reference[:,:,:3].astype(int));assert int(delta.max())==scene_row['maxReferenceRGBDifferenceByte']==0;old_delta=np.abs(before[:,:,:3].astype(int)-after[:,:,:3].astype(int));assert int(old_delta.max())==scene_row['maxOldToNewRGBDifferenceByte'];visible=before[:,:,3]>0;assert int(visible.sum())==scene_row['visiblePixels']
   image_rows.append({'pose':scene_row['pose'],'newToReferenceEntireRGBMaxByte':int(delta.max()),'beforeToAfterEntireRGBMaxByte':int(old_delta.max()),'beforeToAfterChangedVisiblePixels':int(np.count_nonzero(np.any(old_delta>0,axis=2)&visible)),'allThreeAlphaCoverageByteExact':True,'visiblePixels':int(visible.sum())})
  rows.append({'model':model['name'],'originalEntryBytesExact':True,'authoredRawArraysAndMatrixTopRowsExact':True,'bones':32,'maxAuthoredInfluences':int(np.count_nonzero(arrays['weights'],axis=1).max()),'spatiallyVaryingBoneInfluenceTriangles':varying,'authoredFrameBindMismatch':discrepancy,'independentCanonicalInverseBindPoseMaxDifference':max_palette,'independentDisplayAlignmentDeterminant':float(np.linalg.det(alignment[:3,:3])),'images':image_rows})
 assert [x['spatiallyVaryingBoneInfluenceTriangles']for x in rows]==[2553,3052,642]
 assert texture['notFoundInCheckedTEXDBs']==['miltjsgirl_body'];assert all(set(row['neutralTextureNames'])=={'miltjsgirl_body'}for row in root['rows']if row['model']=='styleMilKL.dff')
 for path,h in models['sourceBinding'].items():pin(W/path,h)
 for p in(Path(__file__),A/'render_skins_v3.py',A/'render-v3-derivation.json',A/'gpu-results-v2/comparison-report.json'):pin(p)
 artifacts.update(actualRootComparison=binding(A/'gpu-results-v3/comparison-report.json'),independentTF=binding(R/'transform-feedback-review.json'),independentBC1=binding(R/'bc1-independent-review.json'))
 result={'schema':'rrp-authored-real-skin-independent-input-pose-image-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-host-controlled-authored-asset-review','sourceBinding':pins,'artifactBinding':artifacts,'models':rows,'independentBC1Channels':bc['totalComparedRGBAChannels'],'exactFullShaderProfile':33,'independentTFDraws':27,'independentSVDTargets':tf['independentSVDTargetVertices'],'actualGameFrame':False,'physicalPhone':False,'assetsModified':False,'ADBUsed':False,'visualInspection':['Petrovichjoint-bend-object-shear245beforeand246after','copgrl1joint-bend246after','styleMilKLjoint-bend246after(neutralwhite)'],'limits':['Controlled synthetic palette and object/display/light setup only, not captured Game animation or native shader-role selection. Cop authored frame-bind residual~1e-7; two custom models~0.5/~2require explicitly derived separate rest transforms rather than assuming frame poses are bind poses.','Raw fourth matrix rows are not used as homogeneous affine rows. Only a separate laboratory copy sets[0,0,0,1]; original datasets and top3rows remain byte-exact. No claim about every native matrix-padding interpretation is added.','Per-vertex reference assumes locally constant weights.2553/3052/642triangles have varying actual per-bone influences; no spatial derivative or physical surface-normal reconstruction is claimed.','A missing name in the checkedTEXDBs is not a native runtime resolution failure. styleMilKLuses explicitly neutralwhite in allthreepaths. The other two skins use actual authoredlevel0BC1pixels independently decoded exactly; partial mip chains are not called complete.','Models/materials with no rawPRELITcolor stream use the parser explicit white default; raw authored color bytes are checked when present. Geometry/normals/UVs/weights/indices and actual source entry bytes were not regenerated.','OfflinePNGpixel diffs and source-bound draw order authenticate before/after/reference labels. Actual visible old-to-new difference is modest(max6bytes), not a claim of a new engine, full scene graphics overhaul or measured FPS.','Only bounded source entries were reread; entire IMG/DATbanks were not rehashed/copied. No APK, original cache, renderer or server data was changed.'],'externalFormatReference':'https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_compression_s3tc.txt'}
 for path,h in pins.items():assert sha((W/path).read_bytes())==h
 target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'models':len(rows),'maxPaletteError':max(x['independentCanonicalInverseBindPoseMaxDifference']for x in rows)}))
if __name__=='__main__':main()
