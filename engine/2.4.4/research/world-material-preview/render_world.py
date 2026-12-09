"""Actual real-cache geometry; unchanged native vs actual C++244 matte/prelit GLSL.
Scene/light/white textures are controlled, never labeled a Game frame.
"""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,importlib.util,json,math,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1];HELPER=R/'validation/matte-independent/gpu_oracle.py'
s=importlib.util.spec_from_file_location('owned_matte_GL_plumbing',HELPER);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.SIZE=384
U,I,F,P=m.U,m.I,m.F,m.P;SIZE=384
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def unit(v):return np.asarray(v,float)/np.linalg.norm(v)
def look(eye,target=(0,0,0),up=(0,0,1)):
 eye=np.asarray(eye,float);forward=unit(np.asarray(target)-eye);right=unit(np.cross(forward,up));up=np.cross(right,forward)
 view=np.eye(4);view[0,:3]=right;view[1,:3]=up;view[2,:3]=-forward;view[:3,3]=-view[:3,:3]@eye;return view
def perspective(degrees):
 t=1/math.tan(math.radians(degrees)/2);n=.1;f=100.;return np.array([[t,0,0,0],[0,t,0,0],[0,0,-(f+n)/(f-n),-2*f*n/(f-n)],[0,0,-1,0.]])
class GPU(m.GPU):
 def __init__(self):
  super().__init__();self.g['glEnable']=self.c.fn('glEnable',None,[U]);self.g['glDepthFunc']=self.c.fn('glDepthFunc',None,[U]);self.g['glClearDepthf']=self.c.fn('glClearDepthf',None,[F])
  self('glBindTexture',0xde1,self.texture.value)
  for level,size in enumerate((16,8,4,2,1)):
   white=np.full((size,size,4),255,np.uint8);self('glTexImage2D',0xde1,level,0x1908,size,size,0,0x1908,0x1401,P(white.ctypes.data))
  self('glTexParameteri',0xde1,0x2801,0x2703);self('glTexParameteri',0xde1,0x2800,0x2601)
 def draw(self,p,model,arrays,camera,lit=True):
  self('glViewport',0,0,SIZE,SIZE)
  for cap in(0xbe2,0xbd0,0xb44,0xc11):self('glDisable',cap)
  self('glEnable',0xb71);self('glDepthFunc',0x201);self('glClearDepthf',1.);self('glClearColor',.025,.035,.05,0.);self('glClear',0x4000|0x100);self('glUseProgram',p)
  self.set(p,'ViewMatrix',look(camera));self.set(p,'ProjMatrix',perspective(38));self.set(p,'CameraPosition',camera)
  self.set(p,'AmbientLightColor',[.08,.09,.11]);self.set(p,'MaterialEmissive',[0,0,0,0]);self.set(p,'DirLightDirection',unit([-.25,-.65,.72]));self.set(p,'DirLightDiffuseColor',[.8,.72,.6] if lit else [0,0,0]);self.set(p,'AlphaModulate',1.)
  self('glActiveTexture',0x84c0);self('glBindTexture',0xde1,self.texture.value);self('glUniform1i',self('glGetUniformLocation',p,b'Diffuse'),0)
  scene=np.asarray(model['controlledSceneRootMatrix']).reshape(4,4,order='F')
  for atomic in model['atomics']:
   gi=atomic['geometry'];geo=model['geometries'][gi];world=np.asarray(model['frames'][atomic['frame']]['worldMatrix']).reshape(4,4,order='F');self.set(p,'ObjMatrix',scene@world)
   pos=arrays[f'g{gi}_positions'];normal=arrays[f'g{gi}_normals'];uv=arrays[f'g{gi}_uv'];rgba=arrays[f'g{gi}_colorsRGBA8'].astype('<f4')/255;interleaved=np.c_[pos,normal,rgba,uv].astype('<f4')
   for batch in geo['batches']:
    mat=geo['materials'][batch['material']];color=np.asarray(mat['RGBA'])/255;self.set(p,'MaterialAmbient',np.r_[color[:3]*mat['ambient'],color[3]]);self.set(p,'MaterialDiffuse',np.r_[color[:3]*mat['diffuse'],1.])
    first=batch['firstTriangle'];last=first+batch['triangleCount'];indices=arrays[f'g{gi}_indices'][first:last].reshape(-1);vertices=np.ascontiguousarray(interleaved[indices]);self('glBindBuffer',0x8892,self.buffer.value);self('glBufferData',0x8892,vertices.nbytes,P(vertices.ctypes.data),0x88e4)
    for i,count,offset in((0,3,0),(1,3,12),(2,4,24),(3,2,40)):
     self('glEnableVertexAttribArray',i);self('glVertexAttribPointer',i,count,0x1406,0,48,P(offset))
    self('glDrawArrays',4,0,len(vertices))
  self('glFinish');pixels=np.empty((SIZE,SIZE,4),np.uint8);self('glReadPixels',0,0,SIZE,SIZE,0x1908,0x1401,P(pixels.ctypes.data));assert self('glGetError')==0;return pixels
def main():
 input_path=OUT/'models.json';inputs=json.loads(input_path.read_text('utf8'));assert sha(input_path)=='6db71424ace4b4b83c46da9bd82f33cf109c4d7ba797cdff5d244a0c7d4ee491'
 scene_path=R/'build/scene-build-report.json';scene=json.loads(scene_path.read_text('utf8'));assert sha(scene_path)=='314740203267724b963c6175b49b685d4fed4a2ca1e7e2cc4311389f50d3a217'
 gpu=GPU();models=[];images={};source_pins={};failure=None
 try:
  for model in inputs['models']:
   source=R/'validation'/('prelit-independent' if model['PRELIT'] else 'matte-independent')/'candidate-manifest.json';j=json.loads(source.read_text('utf8'));row=next(x for x in j['profiles'] if x['flags']==model['controlledShaderFamily']['flags'] and x['GameQualityControlled']==3)
   for path,pin in j['sourceBinding'].items():assert sha(W/path)==pin;source_pins[path]=pin
   for name in ('lighting/prelit-next/prelit_transform.cpp','lighting/matte-next/matte_transform.cpp','normal_math/normal_adapter.cpp'):
    if str((R/name).relative_to(W)).replace('\\','/') in j['sourceBinding']:assert scene['sourceSHA256'][name]==j['sourceBinding'][(R/name).relative_to(W).as_posix()]
   src={}
   for key,d in row['stages'].items():
    p=W/d['path'];assert sha(p)==d['sha256'];src[key]=p.read_bytes()
   programs=[gpu.program(src[k+'.vertex'],src[k+'.fragment']) for k in ('before','after')];assert gpu.metadata(programs[0])==gpu.metadata(programs[1]);dataset=W/model['dataset']['path'];assert sha(dataset)==model['dataset']['sha256']
   with np.load(dataset,allow_pickle=False) as read:arrays={key:read[key].copy() for key in read.files}
   views=[]
   for name,camera in inputs['scene']['views'].items():
    before=gpu.draw(programs[0],model,arrays,camera,True);after=gpu.draw(programs[1],model,arrays,camera,True);mask=before[:,:,3]>0;assert mask.sum()>1000,(model['name'],name,'object off camera');assert np.array_equal(before[:,:,3],after[:,:,3]),'alpha/coverage changed'
    delta=after[:,:,:3].astype(int)-before[:,:,:3].astype(int);changed=np.any(delta!=0,axis=2);rgb_delta=delta[mask];zero=[gpu.draw(p,model,arrays,camera,False) for p in programs];zero_max=int(np.abs(zero[0].astype(int)-zero[1].astype(int)).max())
    if model['PRELIT']:assert np.array_equal(zero[0],zero[1]),'authored baked-only appearance changed'
    else:assert zero_max<=1,'ambient-only native reference changed'
    for label,pixels in(('before',before),('after',after)):
     path=OUT/f'{Path(model["name"]).stem}-{name}-{label}.png';assert not path.exists();Image.fromarray(np.flipud(pixels[:,:,:3]),'RGB').save(path);images[path.name]=bind(path)
    views.append({'name':name,'camera':camera,'coveredPixels':int(mask.sum()),'objectCoverageFraction':float(mask.mean()),'changedObjectPixels':int(changed[mask].sum()),'changedObjectFraction':float(changed[mask].mean()),'meanAbsoluteObjectRGBDifference':float(np.abs(rgb_delta).mean()),'maximumAbsoluteRGBDifference':int(np.abs(rgb_delta).max()),'minimumSignedRGBDifference':int(rgb_delta.min()),'maximumSignedRGBDifference':int(rgb_delta.max()),'alphaAndCoverageByteExact':True,'bakedOrAmbientOnlyMaximumByteDifference':zero_max,'bakedOnlyWholeRGBAExact':True if model['PRELIT'] else None,'beforeRGBAReadbackSHA256':hashlib.sha256(before.tobytes()).hexdigest(),'afterRGBAReadbackSHA256':hashlib.sha256(after.tobytes()).hexdigest()})
   models.append({'name':model['name'],'PRELIT':model['PRELIT'],'vertices':sum(g['vertices'] for g in model['geometries']),'triangles':sum(g['triangles'] for g in model['geometries']),'authoredSource':model['sourceDFF'],'dataset':model['dataset'],'actualSourcePair':{'profile':row['name'],'stages':row['stages']},'metadataPreserved':True,'views':views})
   for p in programs:gpu.delete(p)
   print(model['name'],'views',len(views),'MAD',[x['meanAbsoluteObjectRGBDifference'] for x in views],flush=True)
 except BaseException as e:failure=repr(e)
 finally:gpu.close()
 for path,pin in source_pins.items():assert sha(W/path)==pin
 png_bytes=sum(p.stat().st_size for p in OUT.glob('*.png'));assert png_bytes<10*1024*1024
 report={'schema':'rrp-world-real-geometry-controlled-preview-v1','status':'passed' if failure is None else 'failed','createdUTC':datetime.now(timezone.utc).isoformat(),'failure':failure,'actualGLVersion':gpu.c.version,'renderer':gpu.c.renderer,'models':models,'images':images,'PNGBytes':png_bytes,'PNGMode':'RGB display of actual framebuffer RGB. Original RGBA alpha/coverage checked before PNG alpha removal; raw RGBA hashes recorded.','scene':inputs['scene'],'controlledLight':{'AmbientRGB':[.08,.09,.11],'primaryRGB':[.8,.72,.6],'primaryDirection':unit([-.25,-.65,.72]).tolist()},'materialUniformMapping':'Controlled mapping: authored RGBA/255 times authored ambient/diffuse scalars. This is not a native Game material setter proof.','sourceBinding':{**source_pins,**{p.relative_to(W).as_posix():sha(p) for p in (Path(__file__),HELPER,HELPER.parent/'host_egl.py')}},'artifactBinding':{'CPUModels':bind(input_path),'finalNativeBuild':bind(scene_path)},'actualGame':False,'actualAndroidDriver':False,'actualES2Driver':False,'runtimeOrResourcePackChanged':False,'ownedGLContextsClosed':True,'limits':inputs['limits']+['Two real cache meshes are rendered with controlled neutral white textures, light, camera and material-uniform mapping. Authored texture pixels and Game scene/atmosphere are not used.','Actual current244 C++-generated matte/prelit shader strings are used, not rewritten hand GLSL; full native caller/hook installation is not exercised.','No physicalphone, live world/Game image, new normals/assets, scene-wide quality or performance claim.','This practical preview complements independent scalar oracles and Android link/lifecycle seals; it does not replace them.']}
 target=OUT/'comparison-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'report':bind(target),'status':report['status'],'failure':failure,'PNGBytes':png_bytes}),flush=True)
 return 0 if failure is None else 1
if __name__=='__main__':raise SystemExit(main())
