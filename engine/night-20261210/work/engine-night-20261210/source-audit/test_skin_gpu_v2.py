"""Actual host GPU test of exact extracted current/candidate skin shaders."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
HELPER=W/'work/engine-graphics-20261209/research/car-preview/render_car.py'
sys.path.insert(0,str(HELPER.parent));sp=importlib.util.spec_from_file_location('rrp_skin_owned_gpu',HELPER);gl=importlib.util.module_from_spec(sp);sp.loader.exec_module(gl)
original_context=gl.egl.Context;gl.egl.Context=lambda *a,**k:original_context(128,128,3)
def sha(b):return hashlib.sha256(b).hexdigest()
def unit(x):return x/np.linalg.norm(x)
N=unit(np.array([1.,1.,1.]));T=unit(np.array([1.,-1.,0.]));U=unit(np.cross(N,T))
POS=np.array([T*x+U*y for x,y in((-.22,-.18),(.22,-.18),(0,.25))])
def rotz(deg):a=math.radians(deg);c,s=math.cos(a),math.sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def cases():
 rows=[dict(name='identity',object=np.eye(3),bones=[np.eye(3)],weights=[1.],equivalent=True),dict(name='rigid90',object=np.eye(3),bones=[rotz(90)],weights=[1.],equivalent=True)]
 for angle in(60,90,120):
  for weight in(.25,.5,.75):rows.append(dict(name=f'two-rigid-{angle}-weight{weight}',object=np.eye(3),bones=[np.eye(3),rotz(angle)],weights=[1-weight,weight]))
 rows += [dict(name='bone-nonuniform',object=np.eye(3),bones=[np.diag([2.,.5,1.])],weights=[1.]),dict(name='bone-shear',object=np.eye(3),bones=[np.array([[1.,.6,0],[0,1.,.3],[0,0,1.]])],weights=[1.]),dict(name='object-and-bone',object=np.array([[1.1,.2,0],[0,.8,.1],[0,0,1.3]]),bones=[np.array([[1.4,.4,0],[0,.7,.2],[0,0,1.1]])],weights=[1.]),dict(name='mirrored-bone',object=np.eye(3),bones=[np.diag([-1.,1.,1.])],weights=[1.]),dict(name='singular-rank2',object=np.eye(3),bones=[np.diag([0.,1.,1.])],weights=[1.],fallback=True),dict(name='near-singular-rank2',object=np.eye(3),bones=[np.diag([1.e-8,1.,1.])],weights=[1.],fallback=True)]
 return rows
def bind_program(r,v,f):
 vs=r.shader(0x8b31,v);fs=r.shader(0x8b30,f);p=r.call('glCreateProgram');r.call('glAttachShader',p,vs);r.call('glAttachShader',p,fs)
 for i,n in enumerate(('Position','Normal','GlobalColor','TexCoord0','BoneWeight','BoneIndices')):r.call('glBindAttribLocation',p,i,n.encode())
 r.call('glLinkProgram',p);ok=C.c_int();r.call('glGetProgramiv',p,0x8b82,C.byref(ok));log=C.create_string_buffer(8192);r.call('glGetProgramInfoLog',p,len(log),None,log);assert ok.value==1,log.value.decode();r.programs.append(p);r.call('glDeleteShader',vs);r.call('glDeleteShader',fs);return p
def metadata(r,p,uniform):
 n=C.c_int();r.call('glGetProgramiv',p,0x8b86 if uniform else 0x8b89,C.byref(n));result={}
 for i in range(n.value):
  name=C.create_string_buffer(256);length=C.c_int();size=C.c_int();typ=C.c_uint();r.call('glGetActiveUniform'if uniform else'glGetActiveAttrib',p,i,256,C.byref(length),C.byref(size),C.byref(typ),name);result[name.value.decode()]=[typ.value,size.value]
 return result
def normal_values(c):
 o=c['object'];b=sum((m*w for m,w in zip(c['bones'],c['weights'])),np.zeros((3,3)));old=unit(np.linalg.solve(o.T,b@N));m=o/max(abs(o).ravel())@(b/max(abs(b).ravel()));m=m/max(abs(m).ravel());det=np.linalg.det(m);new=unit(np.linalg.solve((o@b).T,N))if abs(det)>1e-6 else old
 assert bool(abs(det)<=1e-6)==c.get('fallback',False)
 return old,new,b,float(det)
def draw(r,p,c,vbo,ibo,texture,emissive=False):
 old,new,b,det=normal_values(c);o=c['object'];world=(o@b@POS.T).T
 # Same orthographic camera for both variants. It displays the actual deformed
 # plane without altering the shader's bone/world position code.
 right=unit(world[1]-world[0]);face=unit(np.cross(world[1]-world[0],world[2]-world[0]));up=np.cross(face,right);view=np.eye(4);view[:3,:3]=np.vstack((right,up,face));projected=world@view[:3,:3].T;low=projected.min(0);high=projected.max(0);view[:3,3]=-(low+high)/2;projection=np.eye(4);projection[0,0]=1.6/(high[0]-low[0]);projection[1,1]=1.6/(high[1]-low[1]);projection[2,2]=.1
 obj=np.eye(4);obj[:3,:3]=o
 r.call('glViewport',0,0,r.w,r.h)
 for cap in(0xb71,0xb44,0xbd0,0xc11,0xbe2):r.call('glDisable',cap)
 r.call('glClearColor',.02,.03,.04,0);r.call('glClear',0x4000);r.call('glUseProgram',p);r.matrix(p,'ObjMatrix',obj);r.matrix(p,'ViewMatrix',view);r.matrix(p,'ProjMatrix',projection)
 r.vec(p,'AmbientLightColor',[0,0,0]);r.vec(p,'MaterialAmbient',[1,1,1,.8]);r.vec(p,'MaterialDiffuse',[.6,.65,.7,1]);r.vec(p,'MaterialEmissive',[.1,.15,.2,0]if emissive else[0,0,0,0]);r.vec(p,'DirLightDiffuseColor',[0,0,0]if emissive else[.8,.7,.6]);r.vec(p,'DirLightDirection',new);r.vec(p,'DirBackLightDirection',[0,0,0]);r.vec(p,'CameraPosition',[0,0,3]);r.vec(p,'FogDistances',[0,0,0]);r.vec(p,'FogColor',[.1,.2,.3]);r.scalar(p,'EnvMapCoefficient',0);r.scalar(p,'AlphaModulate',.7)
 bones=np.zeros((12,4),'<f4')
 for i in range(4):bones[i*3:i*3+3,:3]=c['bones'][i]if i<len(c['bones'])else np.eye(3)
 loc=r.loc(p,'Bones[0]');assert loc>=0;r.call('glUniform4fv',loc,12,C.c_void_p(bones.ctypes.data))
 r.call('glDisableVertexAttribArray',2);r.call('glVertexAttrib4f',2,1,1,1,1);r.call('glDisableVertexAttribArray',3);r.call('glVertexAttrib4f',3,.5,.5,0,1);r.call('glDisableVertexAttribArray',4);r.call('glVertexAttrib4f',4,*(c['weights']+[0.]*(4-len(c['weights']))));r.call('glDisableVertexAttribArray',5);r.call('glVertexAttrib4f',5,0,1,2,3)
 r.call('glActiveTexture',0x84c0);r.call('glBindTexture',0xde1,texture);r.sampler(p,'EnvMap',0);r.sampler(p,'Diffuse',0);r.call('glBindBuffer',0x8892,vbo);r.call('glBindBuffer',0x8893,ibo)
 for index,size,offset in((0,3,0),(1,3,12)):r.call('glEnableVertexAttribArray',index);r.call('glVertexAttribPointer',index,size,0x1406,0,24,C.c_void_p(offset))
 r.call('glDrawElements',4,3,0x1403,None);r.call('glFinish');pixels=np.empty((r.h,r.w,4),np.uint8);r.call('glReadPixels',0,0,r.w,r.h,0x1908,0x1401,C.c_void_p(pixels.ctypes.data));assert r.call('glGetError')==0;return pixels,old,new,det
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=('granted',),required=True);ap.parse_args()
 base=json.loads((R/'current-extraction.json').read_bytes());proposed=json.loads((R/'candidate-v2-extraction.json').read_bytes());assert len(base['profiles'])==len(proposed['profiles'])==28
 r=gl.Renderer();U32=C.c_uint;I=C.c_int
 for n in('glGetActiveUniform','glGetActiveAttrib'):r.g[n]=r.c.fn(n,None,[U32,U32,I,C.POINTER(I),C.POINTER(I),C.POINTER(U32),C.c_char_p])
 pins={HELPER.relative_to(W).as_posix():sha(HELPER.read_bytes()),gl.EGL_HELPER.relative_to(W).as_posix():sha(gl.EGL_HELPER.read_bytes()),Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())};rows=[];compares=0;worst=0.;fallbackExact=emissiveExact=0;maxWitness=0
 try:
  data=np.concatenate((POS,np.tile(N,(3,1))),axis=1).astype('<f4');vbo=r.buffer(0x8892,data);ibo=r.buffer(0x8893,np.array([0,1,2],'<u2'));texture=r.texture(np.array([[[255,255,255,255]]],np.uint8))
  for index,(beforeRow,afterRow)in enumerate(zip(base['profiles'],proposed['profiles'])):
   stages=[]
   for row in(beforeRow,afterRow):
    pair=[]
    for label in('candidate.vertex','candidate.fragment'):
     b=row['stages'][label];raw=(W/b['path']).read_bytes();assert len(raw)==b['bytes']and sha(raw)==b['sha256'];pins[b['path']]=b['sha256'];pair.append(raw)
    stages.append(pair)
   programs=[bind_program(r,*pair)for pair in stages];assert metadata(r,programs[0],True)==metadata(r,programs[1],True)and metadata(r,programs[0],False)==metadata(r,programs[1],False)
   wrapped=b'rrpS_Wrap'in stages[0][1];caseRows=[]
   for case in cases():
    a,old,new,det=draw(r,programs[0],case,vbo,ibo,texture);b,*_=draw(r,programs[1],case,vbo,ibo,texture);visible=(a[:,:,3]>0);assert visible.sum()>1500,(index,case['name'],visible.sum());assert np.array_equal(a[:,:,3],b[:,:,3])and np.array_equal(visible,b[:,:,3]>0)
    emax=0.
    for actual,n in((a,old),(b,new)):
     cosine=max(float(n@new),0.);response=max((cosine+.3)/1.3,0.)if wrapped else cosine;expected=np.array([.8*.6,.7*.65,.6*.7])*response*255;errors=np.abs(actual[visible,:3].astype(float)-expected);error=float(errors.max());assert error<=2.5,(index,case['name'],error,expected);compares+=int(errors.size);emax=max(emax,error)
    worst=max(worst,emax);delta=int(np.abs(a[:,:,:3].astype(int)-b[:,:,:3].astype(int)).max());maxWitness=max(maxWitness,delta)
    if case.get('fallback'):assert np.array_equal(a,b);fallbackExact+=1
    if case.get('equivalent'):assert delta<=1
    if case['name']in('two-rigid-90-weight0.5','singular-rank2'):
     ea,*_=draw(r,programs[0],case,vbo,ibo,texture,True);eb,*_=draw(r,programs[1],case,vbo,ibo,texture,True);assert np.array_equal(ea,eb);emissiveExact+=1
    caseRows.append({'name':case['name'],'visiblePixels':int(visible.sum()),'scaledCombinedDeterminant':det,'legacyToCorrectedAngleDegrees':float(math.degrees(math.acos(np.clip(old@new,-1,1)))),'maxRGBChangeByte':delta,'maxAnalyticErrorByte':emax,'alphaAndCoverageByteExact':True,'fallbackByteExact':bool(case.get('fallback'))})
   rows.append({'profile':index,'sameUniformAttributeMetadata':True,'cases':caseRows})
  report={'schema':'rrp-skinned-bone-normal-v2-independent-host-gpu-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'profiles':rows,'analyticChannelComparisons':compares,'maxAnalyticRGBErrorByte':worst,'RGBToleranceByte':2.5,'singularLegacyRGBAExactChecks':fallbackExact,'emissiveRGBAExactChecks':emissiveExact,'maxVisibleRGBChangeByte':maxWitness,'sourceBinding':pins,'newUniforms':0,'newAttributes':0,'newVaryings':0,'runtimeChanged':False,'actualGame':False,'physicalPhone':False,'limits':['Controlled constant-weight planar triangles and finite bone/object matrices, not a real animated skin or live Game frequency.','Current/proposed exact pure C++ extracted candidates are tested before secondary76 fingerprint overlay.','Zero EnvMapCoefficient and zero fog isolate diffuse-normal correctness; production reflection/fog interactions need separate broader qualification.','Spatially varying weight derivatives and physical Game/FPS/device validation remain untested.']}
 finally:r.close()
 assert all(sha((W/n).read_bytes())==s for n,s in pins.items());p=R/'skin-normal-gpu-v2.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'profiles':len(rows),'comparisons':compares,'maxError':worst,'maxRGBChange':maxWitness,'fallbackExact':fallbackExact,'emissiveExact':emissiveExact}))
if __name__=='__main__':main()
