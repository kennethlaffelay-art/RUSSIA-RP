"""Independent exact FULLprofile33 vertex feedback on authored4weight assets."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C, hashlib, importlib.util, json, math, sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'skin-real-assets'

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

host=load('rrp_real_skin_owned_feedback',R.parent/'verify_host.py')
prior=load('rrp_real_skin_TF_plumbing',R.parent/'skin-review/test_transform_feedback.py')
scene=load('rrp_frozen_real_skin_scene',A/'render_skins_v3.py')

def sha(b):return hashlib.sha256(b).hexdigest()

def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)

def svd_solve(a,b):
 u,s,vh=np.linalg.svd(a);return np.einsum('nij,nj->ni',vh.swapaxes(1,2),np.einsum('nij,nj->ni',u.swapaxes(1,2),b)/s)

def capture(r,p,arrays,palette,obj,normals,feedback):
 data=np.c_[arrays['positions'],normals,arrays['uv'],arrays['weights'],arrays['boneIndices'].astype('<f4'),arrays['colors'].astype('<f4')/255].astype('<f4');r.data(data);r.call('glUseProgram',p)
 eye=np.asarray([2.6,-4.2,1.6],np.float32)
 for name,matrix in(('ObjMatrix',obj),('ViewMatrix',scene.gpu.gl.look(eye.astype(float),np.zeros(3))),('ProjMatrix',scene.gpu.gl.perspective(1))):r.matrix(p,name,matrix)
 loc=r.loc(p,'CameraPosition');r.call('glUniform3fv',loc,1,C.c_void_p(eye.ctypes.data))
 for name,value in(('MaterialAmbient',[1,1,1,1]),('MaterialDiffuse',[1,1,1,1]),('MaterialEmissive',[0,0,0,0])):r.vec(p,name,value)
 bones=np.asarray(palette[:,:3,:],'<f4').reshape(-1,4);loc=r.loc(p,'Bones[0]');assert loc>=0;r.call('glUniform4fv',loc,len(bones),C.c_void_p(bones.ctypes.data))
 for index,size,offset in((0,3,0),(1,3,12),(3,2,24),(4,4,32),(5,4,48),(2,4,64)):
  r.call('glEnableVertexAttribArray',index);r.call('glVertexAttribPointer',index,size,0x1406,0,80,C.c_void_p(offset))
 size=len(data)*40;r.call('glBindBuffer',0x8c8e,feedback);r.call('glBufferData',0x8c8e,size,None,0x88e9);r.call('glBindBufferBase',0x8c8e,0,feedback);r.call('glEnable',0x8c89);r.call('glBeginTransformFeedback',0);r.call('glDrawArrays',0,0,len(data));r.call('glEndTransformFeedback');r.call('glDisable',0x8c89);r.call('glFinish');pointer=r.call('glMapBufferRange',0x8c8e,0,size,1);assert pointer;out=np.frombuffer(C.string_at(pointer,size),'<f4').reshape(-1,10).copy();assert r.call('glUnmapBuffer',0x8c8e);assert r.call('glGetError')==0;assert np.isfinite(out).all();return out,eye

def main():
 pins={};artifacts={}
 def pin(p,expected=None):
  b=p.read_bytes();h=sha(b);assert expected is None or h==expected,(p,h,expected);pins[p.relative_to(W).as_posix()]=h;return b
 def binding(p):b=pin(p);return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
 reportpath=A/'gpu-results-v3/comparison-report.json';root=json.loads(pin(reportpath,'00c295eb88393bbdf1ba5723db53f5211d39f962056db627069666ac85534140'));assert root['passed']and root['shaderFullSecondaryProfile']==33
 for path,h in root['sourceBinding'].items():pin(W/path,h)
 models=json.loads(pin(A/'models-v2.json'));beforepath=W/'work/engine-graphics-20261209/research/headlight-feasibility/secondary-manifest.json';before=json.loads(pin(beforepath))['profiles'][33];after=json.loads(pin(N/'source-audit/overlay76-equivalence.json'))['profiles'][33];pairs=[]
 for row,base in((before,beforepath.parent),(after,W)):
  stages=[]
  for kind in('candidate.vertex','candidate.fragment'):
   b=row['stages'][kind];stages.append(pin(base/b.get('file',b.get('path')),b['sha256']))
  assert b'BoneWeight.w'in stages[0]and b'BlendIndexArray.w'in stages[0]and b'TexCoord0'in stages[0];pairs.append(stages)
 assert pairs[0][1]==pairs[1][1]
 r=host.Renderer();U=C.c_uint;I=C.c_int;P=C.c_void_p;F=C.c_float
 extra={'glTransformFeedbackVaryings':(None,[U,I,C.POINTER(C.c_char_p),U]),'glBindBufferBase':(None,[U,U,U]),'glBeginTransformFeedback':(None,[U]),'glEndTransformFeedback':(None,[]),'glMapBufferRange':(P,[U,C.c_ssize_t,C.c_ssize_t,U]),'glUnmapBuffer':(C.c_ubyte,[U]),'glUniform3fv':(None,[I,I,P]),'glVertexAttrib4f':(None,[U,F,F,F,F])};r.g.update({name:r.c.fn(name,t,args)for name,(t,args)in extra.items()});feedback=U();r.call('glGenBuffers',1,C.byref(feedback));r.buffers.append(feedback);r.texture(np.array([[[255,255,255,255]]],np.uint8));rows=[];total_vertices=0;worst_angle=worst_ref_angle=worst_world=0.
 try:
  programs=[prior.bind_program(r,*p)for p in pairs];assert r.meta(programs[0])==r.meta(programs[1])
  for model in models['models']:
   path=A/model['dataset'];pin(path,model['datasetSHA256'])
   with np.load(path,allow_pickle=False)as data:arrays={key:data[key].copy()for key in data.files}
   original_hashes={key:sha(value.tobytes())for key,value in arrays.items()};palettes,posemeta=scene.palettes(model,arrays)
   for name,palette in palettes.items():
    obj,reference,declared_target,meta=scene.scene_and_reference(arrays,palette,name,model);saved=next(x for x in root['rows']if x['model']==model['name']and x['pose']==name);assert sha(palette.tobytes())==saved['paletteSHA256']and meta==saved['math']
    old,eye=capture(r,programs[0],arrays,palette,obj,arrays['normals'],feedback.value);new,_=capture(r,programs[1],arrays,palette,obj,arrays['normals'],feedback.value);ref,_=capture(r,programs[0],arrays,palette,obj,reference,feedback.value)
    assert old[:,3:].tobytes()==new[:,3:].tobytes()==ref[:,3:].tobytes(),(model['name'],name,'positionTFbytes')
    # Independent authored4weight reconstruction. Every multiply and add rounds
    # to F32, matching the sequential source ordering before double SVD math.
    indices=arrays['boneIndices'];weights=arrays['weights'];blend=np.zeros((len(weights),3,4),np.float32)
    for lane in range(4):
     term=np.asarray(palette[indices[:,lane],:3,:]*weights[:,lane,None,None],np.float32)
     blend=term if lane==0 else np.asarray(blend+term,np.float32)
    assert sha(blend.tobytes())==saved['math']['unmodified4WeightBlendSHA256']
    o=obj[:3,:3].astype(float);b=blend[:,:,:3].astype(float);linear=np.einsum('ij,njk->nik',o,b)
    scaled=np.einsum('ij,njk->nik',o/np.abs(o).max(),b/np.abs(b).max(axis=(1,2))[:,None,None]);scaled/=np.abs(scaled).max(axis=(1,2))[:,None,None];gates=np.abs(np.linalg.det(scaled))>1e-6
    assert int(np.count_nonzero(~gates))==saved['math']['fallbackVertices']
    normals=arrays['normals'].astype(float);targets=np.empty_like(normals);targets[gates]=unit(svd_solve(linear[gates].swapaxes(1,2),normals[gates]))
    if (~gates).any():
     old_direction=np.einsum('nij,nj->ni',b[~gates],normals[~gates]);targets[~gates]=unit(svd_solve(np.repeat(o.T[None],len(old_direction),axis=0),old_direction));assert old[~gates,:3].tobytes()==new[~gates,:3].tobytes()
    analytic_difference=float(np.max(np.abs(targets-declared_target)));assert analytic_difference<1e-10
    measured=unit(new[:,:3].astype(float));reference_measured=unit(ref[:,:3].astype(float));angles=np.degrees(np.arccos(np.clip(np.sum(measured*targets,axis=1),-1,1)));ref_angles=np.degrees(np.arccos(np.clip(np.sum(measured*reference_measured,axis=1),-1,1)));maximum=float(angles.max());maximum_ref=float(ref_angles.max());assert maximum<.02 and maximum_ref<.02,(model['name'],name,maximum,maximum_ref)
    local=np.einsum('nij,nj->ni',blend[:,:,:3].astype(float),arrays['positions'].astype(float))+blend[:,:,3].astype(float);world=local@o.T+obj[:3,3].astype(float);actual_world=new[:,3:6].astype(float)+eye.astype(float);position_error=float(np.max(np.abs(actual_world-world)));assert position_error<5e-6
    worst_angle=max(worst_angle,maximum);worst_ref_angle=max(worst_ref_angle,maximum_ref);worst_world=max(worst_world,position_error);total_vertices+=len(normals)
    capture_path=R/(Path(model['name']).stem+'-'+name+'-feedback.npz');assert not capture_path.exists();np.savez_compressed(capture_path,before245=old,after246=new,reference245=ref,targetSVD=targets,objectMatrix=obj,palette=palette);artifacts[capture_path.name]=binding(capture_path)
    for label,binding_row in saved['files'].items():
     path=A/'gpu-results-v3'/binding_row['file'];pin(path,binding_row['sha256'])
     with Image.open(path)as im:rgba=np.flipud(np.asarray(im.convert('RGBA'))).copy()
     assert sha(rgba.tobytes())==binding_row['RGBA_SHA256']
    rows.append({'model':model['name'],'pose':name,'vertices':len(normals),'allPositionAndViewTFBytesExactThreeRoutes':True,'maxNewNormalAngleToSVD_Degrees':maximum,'maxNewToReferenceTFNormalAngleDegrees':maximum_ref,'maxAbsoluteWorldPositionError':position_error,'maxTargetDifferenceToRootSolve':analytic_difference,'fallbackVertices':int(np.count_nonzero(~gates)),'capture':artifacts[capture_path.name]})
   assert all(sha(arrays[key].tobytes())==h for key,h in original_hashes.items())
  result={'schema':'rrp-authored-real-skin-independent-host-TF-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'shaderFullSecondaryProfile':33,'sourceBinding':pins,'artifactBinding':artifacts,'rows':rows,'captureDraws':27,'capturedVertexRecords':total_vertices*3,'independentSVDTargetVertices':total_vertices,'maxNewNormalAngleToSVD_Degrees':worst_angle,'maxNewToReferenceTFNormalAngleDegrees':worst_ref_angle,'maxAbsoluteWorldPositionError':worst_world,'allNativePositionViewTFBytesExact':True,'ownedContextClosed':True,'actualGameFrame':False,'AndroidExecuted':False,'physicalPhone':False,'assetsModified':False,'limits':['Exact real before245andafter246FULLoverlay33programs, authored4weights/indices/positions/normals, and exact finalV3controlled palettes/object matrices. Transform-feedback uses existingvaryings and rasterizer discard, not a Game frame.','Camera/view/projection are controlled laboratory uniforms. The relative view varying reconstructs world coordinates with small F32subtraction error; exact before/afterposition bytes are compared independently.','Per-vertex SVD solves the locally constant blended affine map. Authoredweights vary across many triangles; no spatial weight derivatives, triangle-normal perpendicularity or physical surface reconstruction are claimed.','Palettes derive a separate affine copy of inverse-bind top3rows and synthetic hierarchy rotations; raw fourth rows and datasets remain unchanged. Authoredframeposes disagree for two models and are not silently treated as a native bind or animation capture.','SavedPNGlabels are authenticated by the bound draworder old/authoredN,new/authoredN,old/CPUreferenceN and each saved RGBAhash. Root image oracle separately covers full fragment textures/reflections/secondary/fog.']}
 finally:r.close()
 for p in(Path(__file__),R.parent/'verify_host.py',R.parent/'skin-review/test_transform_feedback.py',A/'render_skins_v3.py',A/'inspect_skeleton.py',A/'models-v2.json',A/'skeleton-bind-diagnostics.json'):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 assert all(sha((W/path).read_bytes())==h for path,h in pins.items());target=R/'transform-feedback-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'draws':27,'vertices':total_vertices,'maxNormalAngleDeg':worst_angle,'maxReferenceAngleDeg':worst_ref_angle,'maxWorldError':worst_world}))
if __name__=='__main__':main()
