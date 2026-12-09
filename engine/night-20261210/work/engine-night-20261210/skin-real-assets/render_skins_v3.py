"""Exact245/246 full shaders on authored skins, controlled poses, independent input-normal reference."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
gpu=load('rrp_authored_skin_gpu',N/'source-audit/test_skin_gpu_v2.py');sk=load('rrp_authored_skin_skeleton',R/'inspect_skeleton.py')
gpu.gl.egl.Context=lambda *a,**k:gpu.original_context(384,384,3)
def sha(b):return hashlib.sha256(b).hexdigest()
def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
def rotation(axis,deg):
 a=math.radians(deg);c,s=math.cos(a),math.sin(a);m=np.eye(4)
 if axis==0:m[1:3,1:3]=[[c,-s],[s,c]]
 elif axis==1:m[np.ix_([0,2],[0,2])]=[[c,s],[-s,c]]
 else:m[:2,:2]=[[c,-s],[s,c]]
 return m
def palettes(model,arrays):
 frames,boneframes,h,ids=sk.skeleton((R/model['name']).read_bytes());raw=arrays['inverseBindMatrices'];inv=raw.astype(float).copy();inv[:,3,:]=[0,0,0,1]
 assert np.array_equal(inv[:,:3,:],raw[:,:3,:]);bind=np.linalg.inv(inv);index={fi:i for i,fi in enumerate(boneframes)};parents=[];local=[]
 for i,fi in enumerate(boneframes):
  parent=frames[fi]['parent']
  while parent>=0 and parent not in index:parent=frames[parent]['parent']
  pi=index.get(parent,-1);assert pi<i;parents.append(pi);local.append(bind[i]if pi<0 else np.linalg.solve(bind[pi],bind[i]))
 # These are explicit laboratory joint rotations, not captured Game animation.
 angles={21:(1,35),22:(2,-25),23:(0,55),31:(1,-20),32:(2,18),33:(0,65),41:(0,-18),42:(0,35),51:(0,12),52:(0,20)}
 world=[]
 for i,node in enumerate(h['nodes']):
  transform=local[i]@rotation(*angles.get(node[0],(0,0)));world.append(transform if parents[i]<0 else world[parents[i]]@transform)
 posed=np.asarray([world[i]@inv[i]for i in range(len(inv))]);posed[:,3,:]=[0,0,0,1]
 return {'bind':np.repeat(np.eye(4)[None],len(inv),axis=0).astype('<f4'),'joint-bend':posed.astype('<f4'),'joint-bend-object-shear':posed.astype('<f4')},{'boneParents':parents,'nodeIDs':[node[0]for node in h['nodes']],'jointRotationsDegrees':{str(k):list(v)for k,v in angles.items()},'inverseBindTopThreeRowsPreserved':True,'rawPaddingRowsNotUsedAsHomogeneousMatrix':True,'bindRestDerivedFromInverseBindRatherThanAuthoredFramePose':True,'originalFrameBindDeviationReceiptSHA256':sha((R/'skeleton-bind-diagnostics.json').read_bytes())}
def blended(arrays,palette):
 # Match the four GLSL float32 multiply/add steps, retaining authored weights.
 idx=arrays['boneIndices'];weights=arrays['weights'];m=(palette[idx[:,0],:3,:]*weights[:,0,None,None]).astype('<f4')
 for lane in range(1,4):m=(m+(palette[idx[:,lane],:3,:]*weights[:,lane,None,None]).astype('<f4')).astype('<f4')
 return m
def display_alignment(arrays,model):
 rows=json.loads((R/'authored-axis-diagnostics.json').read_bytes());row=next(x for x in rows if x['model']==model['name']);lookup={x['name'].strip().lower():x['bone']for x in row['bones']}
 raw=arrays['inverseBindMatrices'].astype(float).copy();raw[:,3,:]=[0,0,0,1];bind=np.linalg.inv(raw);o=arrays['objectMatrix'][:3,:3].astype(float)
 head=bind[lookup['head'],:3,3];feet=(bind[lookup['l foot'],:3,3]+bind[lookup['r foot'],:3,3])*.5
 up=unit(o@(head-feet));left=o@(bind[lookup['l upperarm'],:3,3]-bind[lookup['r upperarm'],:3,3]);left=unit(left-up*np.dot(left,up));front=unit(np.cross(left,up))
 rotation=np.eye(4);rotation[:3,:3]=np.vstack((left,-front,up));assert np.linalg.det(rotation[:3,:3])>.999999 and np.max(np.abs(rotation[:3,:3]@rotation[:3,:3].T-np.eye(3)))<1e-10
 return rotation
def scene_and_reference(arrays,palette,name,model):
 b=blended(arrays,palette);p=arrays['positions'];deformed=np.einsum('nij,nj->ni',b[:,:,:3],p)+b[:,:,3];object=display_alignment(arrays,model)@arrays['objectMatrix'].astype(float)
 if name.endswith('shear'):object=np.array([[1.1,.18,0,0],[0,.8,.08,0],[.05,0,1.15,0],[0,0,0,1.]])@object
 points=(np.c_[deformed,np.ones(len(p))]@object.T)[:,:3];low=points.min(0);high=points.max(0);scale=2/max(high-low);root=np.eye(4);root[:3,:3]*=scale;root[:3,3]=-(low+high)*.5*scale;obj=(root@object).astype('<f4');o=obj[:3,:3].astype(float);ref=[];targets=[];gates=[]
 for matrix,normal in zip(b[:,:,:3].astype(float),arrays['normals'].astype(float)):
  normalized=(o/np.abs(o).max())@(matrix/np.abs(matrix).max());normalized/=np.abs(normalized).max();det=float(np.linalg.det(normalized));gates.append(det)
  if abs(det)>1e-6:
   target=unit(np.linalg.solve((o@matrix).T,normal));ref.append(unit(np.linalg.solve(matrix,o.T@target)))
  else:target=unit(np.linalg.solve(o.T,matrix@normal));ref.append(normal)
  targets.append(target)
 return obj,np.asarray(ref,'<f4'),np.asarray(targets),{'scaledCombinedDeterminantMinAbs':min(abs(x)for x in gates),'fallbackVertices':sum(abs(x)<=1e-6 for x in gates),'unmodified4WeightBlendSHA256':sha(b.tobytes()),'controlledObjectMatrix':obj.flatten(order='F').tolist(),'uprightDisplayAlignment':display_alignment(arrays,model).flatten(order='F').tolist(),'CPUReferenceNormalSHA256':sha(np.asarray(ref,'<f4').tobytes()),'CPUTargetNormalSHA256':sha(np.asarray(targets,'<f8').tobytes())}
def draw(r,p,arrays,model,palette,obj,normals,textures):
 colors=arrays['colors'].astype('<f4')/255.;data=np.c_[arrays['positions'],normals,arrays['uv'],arrays['weights'],arrays['boneIndices'].astype('<f4'),colors].astype('<f4');vbo=r.buffer(0x8892,data)
 eye=np.asarray([2.6,-4.2,1.6]);r.call('glViewport',0,0,r.w,r.h)
 for cap in(0xb44,0xbd0,0xc11,0xbe2):r.call('glDisable',cap)
 r.call('glEnable',0xb71);r.call('glDepthFunc',0x203);r.call('glDepthMask',1);r.call('glClearColor',.055,.065,.085,0);r.call('glClear',0x4000|0x100);r.call('glUseProgram',p)
 r.matrix(p,'ObjMatrix',obj);r.matrix(p,'ViewMatrix',gpu.gl.look(eye,np.array([0.,0.,0.])));r.matrix(p,'ProjMatrix',gpu.gl.perspective(1));r.vec(p,'CameraPosition',eye)
 r.vec(p,'AmbientLightColor',[.22,.24,.28]);r.vec(p,'MaterialEmissive',[0,0,0,0]);r.vec(p,'DirLightDiffuseColor',[.9,.85,.8]);r.vec(p,'DirLightDirection',unit(np.array([.5,-.4,.75])));r.vec(p,'DirBackLightDirection',[0,0,0]);r.vec(p,'DirLight2DiffuseColor',[.11,.16,.22]);r.vec(p,'DirLight2Direction',unit(np.array([.7,.3,.5])));r.vec(p,'DirLight3DiffuseColor',[.13,.08,.05]);r.vec(p,'DirLight3Direction',unit(np.array([-.8,.2,.4])));r.vec(p,'FogDistances',[0,0,.03]);r.vec(p,'FogColor',[.11,.14,.18]);r.scalar(p,'EnvMapCoefficient',.15);r.scalar(p,'AlphaModulate',.9)
 bones=np.asarray(palette[:,:3,:],'<f4').reshape(-1,4);location=r.loc(p,'Bones[0]');assert location>=0;r.call('glUniform4fv',location,len(bones),C.c_void_p(bones.ctypes.data))
 r.call('glActiveTexture',0x84c0);r.call('glBindTexture',0xde1,r.environment);r.sampler(p,'EnvMap',0);r.sampler(p,'Diffuse',1);r.call('glBindBuffer',0x8892,vbo)
 for index,size,offset in((0,3,0),(1,3,12),(3,2,24),(4,4,32),(5,4,48),(2,4,64)):
  r.call('glEnableVertexAttribArray',index);r.call('glVertexAttribPointer',index,size,0x1406,0,80,C.c_void_p(offset))
 for batch in model['batches']:
  mat=model['materials'][batch['material']];rgba=np.asarray(mat['RGBA'])/255.;r.vec(p,'MaterialAmbient',[*(rgba[:3]*mat['ambient']),rgba[3]]);r.vec(p,'MaterialDiffuse',[*(rgba[:3]*mat['diffuse']),1])
  tex=textures.get(mat['texture'],r.white);r.call('glActiveTexture',0x84c1);r.call('glBindTexture',0xde1,tex);modes={0:0x2901,1:0x2901,2:0x8370,3:0x812f,4:0x812f};r.call('glTexParameteri',0xde1,0x2802,modes[(mat['sampler']>>8)&15]);r.call('glTexParameteri',0xde1,0x2803,modes[(mat['sampler']>>12)&15])
  start=batch['start'];indices=arrays['drawIndices'][start:start+batch['triangles']].reshape(-1);ibo=r.buffer(0x8893,indices);r.call('glBindBuffer',0x8893,ibo);r.call('glDrawElements',4,len(indices),0x1403,None)
 r.call('glFinish');pixels=np.empty((r.h,r.w,4),np.uint8);r.call('glReadPixels',0,0,r.w,r.h,0x1908,0x1401,C.c_void_p(pixels.ctypes.data));assert r.call('glGetError')==0;return pixels
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=('granted',),required=True);ap.parse_args();out=R/'gpu-results-v3';out.mkdir(exist_ok=True);assert not any(out.iterdir()),'Output must be empty'
 inputs=json.loads((R/'models-v2.json').read_bytes());texmeta=json.loads((R/'textures-v2.json').read_bytes());base=W/'work/engine-graphics-20261209/research/headlight-feasibility';old=json.loads((base/'secondary-manifest.json').read_bytes())['profiles'][33];new=json.loads((N/'source-audit/overlay76-equivalence.json').read_bytes())['profiles'][33];pairs=[];pins={}
 for stages,prefix in((old['stages'],base),(new['stages'],W)):
  pair=[]
  for kind in('candidate.vertex','candidate.fragment'):
   row=stages[kind];path=prefix/row.get('file',row.get('path'));data=path.read_bytes();assert sha(data)==row['sha256'];pins[path.relative_to(W).as_posix()]=sha(data);pair.append(data)
  assert b'BlendIndexArray.w'in pair[0]and b'TexCoord0'in pair[0];pairs.append(pair)
 assert pairs[0][1]==pairs[1][1]
 r=gpu.gl.Renderer();rows=[];checks=0
 for name in('glGetActiveUniform','glGetActiveAttrib'):r.g[name]=r.c.fn(name,None,[C.c_uint,C.c_uint,C.c_int,C.POINTER(C.c_int),C.POINTER(C.c_int),C.POINTER(C.c_uint),C.c_char_p])
 try:
  programs=[gpu.bind_program(r,*pair)for pair in pairs];assert gpu.metadata(r,programs[0],True)==gpu.metadata(r,programs[1],True)
  r.environment=r.texture(gpu.gl.environment());r.white=r.texture(np.array([[[255,255,255,255]]],np.uint8));textures={}
  for name,row in texmeta['found'].items():
   p=R/row['dataset'];assert sha(p.read_bytes())==row['datasetSHA256'];pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
   with np.load(p,allow_pickle=False)as n:rgba=n['pixels'].copy()
   assert sha(rgba.tobytes())==row['decodedRGBA_SHA256'];textures[name]=r.texture(rgba)
  for model in inputs['models']:
   p=R/model['dataset'];assert sha(p.read_bytes())==model['datasetSHA256'];pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
   with np.load(p,allow_pickle=False)as n:arrays={k:n[k].copy()for k in n.files}
   poses,posemeta=palettes(model,arrays)
   for name,palette in poses.items():
    obj,ref,targets,mathmeta=scene_and_reference(arrays,palette,name,model);images=[draw(r,programs[0],arrays,model,palette,obj,arrays['normals'],textures),draw(r,programs[1],arrays,model,palette,obj,arrays['normals'],textures),draw(r,programs[0],arrays,model,palette,obj,ref,textures)];a,b,expected=images;visible=a[:,:,3]>0;assert visible.sum()>1500;assert np.array_equal(a[:,:,3],b[:,:,3])and np.array_equal(b[:,:,3],expected[:,:,3]);delta=np.abs(b[:,:,:3].astype(int)-expected[:,:,:3].astype(int));maxerror=int(delta.max());assert maxerror<=3,(model['name'],name,maxerror);checks+=int(visible.sum())*3
    files={}
    for label,image in zip(('245-before','246-after','independent-reference'),images):
     path=out/(Path(model['name']).stem+'-'+name+'-'+label+'.png');Image.fromarray(np.flipud(image),'RGBA').save(path)
     with Image.open(path)as im:assert np.array_equal(np.flipud(np.asarray(im)),image)
     files[label]={'file':path.name,'bytes':path.stat().st_size,'sha256':sha(path.read_bytes()),'RGBA_SHA256':sha(image.tobytes())}
    rows.append({'model':model['name'],'pose':name,'vertices':model['vertices'],'triangles':model['triangles'],'visiblePixels':int(visible.sum()),'authoredTextureNamesUsed':[m['texture']for m in model['materials']if m['texture']in textures],'neutralTextureNames':[m['texture']for m in model['materials']if m['texture']not in textures],'maxReferenceRGBDifferenceByte':maxerror,'maxOldToNewRGBDifferenceByte':int(np.abs(a[:,:,:3].astype(int)-b[:,:,:3].astype(int)).max()),'alphaCoverageByteExactAllThree':True,'paletteSHA256':sha(palette.tobytes()),'syntheticPoseDerivation':posemeta,'math':mathmeta,'files':files});print(json.dumps({k:rows[-1][k]for k in('model','pose','visiblePixels','maxReferenceRGBDifferenceByte','maxOldToNewRGBDifferenceByte')}),flush=True)
  report={'schema':'rrp246-authored-skin-controlled-GPU-comparison-v3','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'renderer':r.c.renderer,'version':r.c.version,'width':r.w,'height':r.h,'fourInfluencesUsedWithoutRenormalizingAuthoredWeights':True,'shaderFullSecondaryProfile':33,'allFragmentSourceByteExact':True,'referenceRGBToleranceByte':3,'comparedVisibleRGBChannels':checks,'rows':rows,'sourceBinding':pins,'actualGameFrame':False,'physicalPhone':False,'FPSBenchmarked':False,'assetsModified':False,'limits':['Actual cache geometry/UV/normals/material batches/4weights/indices and two authoredlevel0 textures; controlled synthetic pose, camera and light uniforms. Display orientation is a rigid control derived from named Head/Foot/UpperArm inverse-bind pivots, not a Game model placement.','Per-vertex reference solves locally constant affine bone blending; spatially varying weight derivatives and physical surface-normal reconstruction are not claimed.','Custom authored frame poses differ from inverse-bind rest; the synthetic hierarchy explicitly derives separate rest transforms from canonical inverse-bind copies.','Raw fourth matrix rows are RW padding; separate affine copies replace only those padding rows with [0,0,0,1]. Original arrays remain byte-identical.','styleMilKL uses an explicitly neutral white texture because its name is absent from the checked TEXDBs; no full native TXD lookup failure is claimed.','Same original partial-mip level0 texture pixels/GL_LINEAR throughout; no full-mip completeness or live shader-role selection claim.']}
 finally:r.close()
 for p in(Path(__file__),R/'parse_skin.py',R/'inspect_skeleton.py',R/'models-v2.json',R/'textures-v2.json',R/'authored-axis-diagnostics.json',N/'source-audit/test_skin_gpu_v2.py',gpu.HELPER,gpu.gl.EGL_HELPER):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 assert all(sha((W/p).read_bytes())==h for p,h in pins.items());assert sum(p.stat().st_size for p in out.iterdir())<10*1024**2
 p=out/'comparison-report.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'draws':len(rows)*3,'referenceChannels':checks}),flush=True)
if __name__=='__main__':main()
