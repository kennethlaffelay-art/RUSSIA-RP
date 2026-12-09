"""Independent exact-shader geometry/tangent check via actual GLES3 feedback."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,importlib.util,json,math,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[3];SOURCE=W/'work/engine-night-20261210/source-audit'
s=importlib.util.spec_from_file_location('rrp_skin_feedback_owned_context',R.parent/'verify_host.py');host=importlib.util.module_from_spec(s);s.loader.exec_module(host)
def sha(b):return hashlib.sha256(b).hexdigest()
def unit(v):return np.asarray(v,float)/np.linalg.norm(v)
def rotation(axis,angle):
 axis=unit(axis);x,y,z=axis;a=math.radians(angle);c,s=math.cos(a),math.sin(a);cross=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]);return c*np.eye(3)+(1-c)*np.outer(axis,axis)+s*cross
N=unit([.31,.68,.66]);T=unit(np.cross(N,[0,0,1]));U=np.cross(N,T)
POSITIONS=np.asarray([T*x+U*y for x,y in((-.31,-.23),(.35,-.19),(-.06,.32))],np.float32)
def cases():
 r1=rotation([1,0,0],83);r2=rotation([0,1,1],-67);r3=rotation([1,1,0],129);shear=np.array([[1.25,.31,-.12],[0,.72,.24],[.14,0,1.1]])
 return [dict(name='identity',object=np.eye(3),bones=[np.eye(3)],weights=[1],same=True),dict(name='rigid-nonaxis',object=rotation([1,2,3],37),bones=[rotation([2,-1,1],71)],weights=[1],same=True),dict(name='noncommuting-mix',object=np.eye(3),bones=[r1,r2,r3],weights=[.23,.38,.39]),dict(name='noncommuting-object-shear',object=shear,bones=[r1,r2,r3],weights=[.23,.38,.39]),dict(name='two-rigid-anisotropy',object=shear,bones=[np.eye(3),rotation([1,2,1],146)],weights=[.5,.5]),dict(name='object-and-bone-affine',object=shear,bones=[np.array([[1.7,.32,0],[.1,.64,.27],[0,-.12,1.2]])],weights=[1]),dict(name='mirrored-composition',object=shear,bones=[np.diag([-1.2,.7,1.1])],weights=[1]),dict(name='rank2-fallback',object=shear,bones=[np.diag([0,1,1])],weights=[1],fallback=True),dict(name='below-gate-fallback',object=np.eye(3),bones=[np.diag([5.e-7,1,1])],weights=[1],fallback=True),dict(name='above-gate-corrected',object=np.eye(3),bones=[np.diag([2.e-6,1,1])],weights=[1]),dict(name='uniform-small-scales',object=shear*1.e-8,bones=[r1*1.e-7,r2*1.e-7,r3*1.e-7],weights=[.23,.38,.39]),dict(name='uniform-large-scales',object=shear*1.e8,bones=[r1*1.e7,r2*1.e7,r3*1.e7],weights=[.23,.38,.39])]
def bind_program(r,vertex,fragment):
 vs=r.shader(0x8b31,vertex);fs=r.shader(0x8b30,fragment);p=r.call('glCreateProgram');r.call('glAttachShader',p,vs);r.call('glAttachShader',p,fs)
 for i,n in enumerate(('Position','Normal','GlobalColor','TexCoord0','BoneWeight','BoneIndices')):r.call('glBindAttribLocation',p,i,n.encode())
 names=(C.c_char_p*3)(b'rrpS_Normal',b'rrpS_View',b'gl_Position');r.call('glTransformFeedbackVaryings',p,3,names,0x8c8c);r.call('glLinkProgram',p);ok=C.c_int();r.call('glGetProgramiv',p,0x8b82,C.byref(ok));log=C.create_string_buffer(8192);r.call('glGetProgramInfoLog',p,len(log),None,log);assert ok.value==1,log.value.decode();r.programs.append(p);r.call('glDeleteShader',vs);r.call('glDeleteShader',fs);return p
def capture(r,p,c,feedback):
 obj=np.eye(4,dtype=np.float32);obj[:3,:3]=np.asarray(c['object'],np.float32);bones=np.zeros((12,4),np.float32)
 for i in range(4):bones[i*3:i*3+3,:3]=c['bones'][i]if i<len(c['bones'])else np.eye(3)
 weights=np.asarray(c['weights']+[0]*(4-len(c['weights'])),np.float32);data=np.concatenate((POSITIONS,np.tile(np.asarray(N,np.float32),(3,1))),axis=1);r.data(data);r.call('glUseProgram',p)
 for n,m in(('ObjMatrix',obj),('ViewMatrix',np.eye(4)),('ProjMatrix',np.eye(4))):r.matrix(p,n,m)
 for name in('CameraPosition','DirLightDirection','DirBackLightDirection','AmbientLightColor'):
  l=r.loc(p,name)
  if l>=0:
   a=np.array([0,0,0],np.float32);r.call('glUniform3fv',l,1,C.c_void_p(a.ctypes.data))
 for name,a in(('MaterialAmbient',[1,1,1,1]),('MaterialDiffuse',[1,1,1,1]),('MaterialEmissive',[0,0,0,0])):r.vec(p,name,a)
 l=r.loc(p,'Bones[0]');assert l>=0;r.call('glUniform4fv',l,12,C.c_void_p(bones.ctypes.data))
 for index,value in((2,[1,1,1,1]),(3,[.5,.5,0,1]),(4,weights),(5,[0,1,2,3])):r.call('glDisableVertexAttribArray',index);r.call('glVertexAttrib4f',index,*value)
 for index,offset in((0,0),(1,12)):r.call('glEnableVertexAttribArray',index);r.call('glVertexAttribPointer',index,3,0x1406,0,24,C.c_void_p(offset))
 r.call('glBindBuffer',0x8c8e,feedback);r.call('glBufferData',0x8c8e,120,None,0x88e9);r.call('glBindBufferBase',0x8c8e,0,feedback);r.call('glEnable',0x8c89);r.call('glBeginTransformFeedback',4);r.call('glDrawArrays',4,0,3);r.call('glEndTransformFeedback');r.call('glDisable',0x8c89);r.call('glFinish');pointer=r.call('glMapBufferRange',0x8c8e,0,120,1);assert pointer;values=np.frombuffer(C.string_at(pointer,120),np.float32).reshape(3,10).copy();assert r.call('glUnmapBuffer',0x8c8e);assert r.call('glGetError')==0;assert np.isfinite(values).all();return values,obj,bones,weights
def main():
 R.mkdir(exist_ok=True);target=R/'transform-feedback-review.json';assert not target.exists();basefile=SOURCE/'current-extraction.json';candidatefile=SOURCE/'candidate-v2-extraction.json';assert sha(candidatefile.read_bytes())=='f6578b00a9941518cd8b938632de7f85aabd5c7f74048b6b3657782de7bebd67';base=json.loads(basefile.read_bytes());candidate=json.loads(candidatefile.read_bytes());assert len(base['profiles'])==len(candidate['profiles'])==28
 helper=SOURCE/'candidate-v2/normal_adapter.cpp';assert sha(helper.read_bytes())=='1bdb09d88232cc896d4047749e38ca5582171a6d7f2352c775a8f979d1b7a27b';pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(basefile,candidatefile,helper,Path(__file__),R.parent/'verify_host.py')};r=host.Renderer();U32=C.c_uint;I=C.c_int;P=C.c_void_p;F=C.c_float
 extra={'glTransformFeedbackVaryings':(None,[U32,I,C.POINTER(C.c_char_p),U32]),'glBindBufferBase':(None,[U32,U32,U32]),'glBeginTransformFeedback':(None,[U32]),'glEndTransformFeedback':(None,[]),'glMapBufferRange':(P,[U32,C.c_ssize_t,C.c_ssize_t,U32]),'glUnmapBuffer':(C.c_ubyte,[U32]),'glUniform3fv':(None,[I,I,P]),'glVertexAttrib4f':(None,[U32,F,F,F,F])};r.g.update({n:r.c.fn(n,t,args)for n,(t,args)in extra.items()});feedback=C.c_uint();r.call('glGenBuffers',1,C.byref(feedback));r.buffers.append(feedback);r.texture(np.array([[[255,255,255,255]]],np.uint8));rows=[];worstTangent=0.;worstAngle=0.;fallback=0
 try:
  for index in(0,7,14,27):
   pairs=[]
   for row in(base['profiles'][index],candidate['profiles'][index]):
    raw=[]
    for label in('candidate.vertex','candidate.fragment'):
     b=row['stages'][label];p=W/b['path'];data=p.read_bytes();assert len(data)==b['bytes']and sha(data)==b['sha256'];pins[b['path']]=b['sha256'];raw.append(data)
    assert b'vec4(Position,1.0) * Btl' in raw[0]and b'ObjMatrix * (vec4(Position,1.0)'in raw[0];pairs.append(raw)
   programs=[bind_program(r,*pair)for pair in pairs];assert r.meta(programs[0])==r.meta(programs[1]);caseRows=[]
   for c in cases():
    before,obj,bones,weights=capture(r,programs[0],c,feedback.value);after,*_=capture(r,programs[1],c,feedback.value);assert np.array_equal(before[:,3:],after[:,3:]),(index,c['name'],'positions changed');position=after[:,3:6].astype(float);tangents=[unit(position[1]-position[0]),unit(position[2]-position[0])];normal=unit(after[0,:3].astype(float));assert np.allclose(after[:,:3],after[0,:3],rtol=0,atol=0)
    b=sum((bones[i*3:i*3+3,:3].astype(float)*float(weights[i])for i in range(4)),np.zeros((3,3)));linear=obj[:3,:3].astype(float)@b;truth=(linear@POSITIONS.astype(float).T).T;scale=max(float(np.max(np.abs(truth))),1.e-30);positionError=float(np.max(np.abs(position-truth)))/scale;assert positionError<5.e-6,(index,c['name'],positionError)
    scaled=linear/np.max(np.abs(linear));det=float(np.linalg.det(scaled));gate=abs(det)>1.e-6;assert gate!=c.get('fallback',False)
    if not gate:assert np.array_equal(before[:,:3],after[:,:3]);fallback+=1;residual=None;angle=None
    else:
     # SVD solve is independent of the GLSL cofactor construction.
     u,singular,vh=np.linalg.svd(linear.T);expected=unit(vh.T@((u.T@np.asarray(N,np.float32).astype(float))/singular));angle=math.degrees(math.acos(float(np.clip(expected@normal,-1,1))));residual=max(abs(float(t@normal))for t in tangents);worstTangent=max(worstTangent,residual);worstAngle=max(worstAngle,angle)
     assert residual<2.e-5 and angle<.02,(index,c['name'],residual,angle)
    caseRows.append({'name':c['name'],'scaledDeterminant':det,'correctedGate':gate,'relativePositionError':positionError,'normalAngleToIndependentSVDDegrees':angle,'maxNormalDotActualGPUTangent':residual,'fallbackNormalTFByteExact':not gate,'positionsTFByteExact':True,'oldNormal':before[0,:3].tolist(),'candidateNormal':after[0,:3].tolist()})
   rows.append({'profile':index,'sameUniformMetadata':True,'cases':caseRows})
  report={'schema':'rrp-independent-real-skin-transform-feedback-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'sourceBinding':pins,'profiles':rows,'realShaderPairs':4,'casesEach':12,'captureDraws':96,'maxNormalDotActualGPUTangent':worstTangent,'maxAngleToIndependentSVDDegrees':worstAngle,'fallbackNormalByteExactChecks':fallback,'runtimeChanged':False,'actualGame':False,'AndroidExecuted':False,'physicalPhone':False,'ownedContextClosed':True,'limits':['Exact real extracted shader pairs are compiled with TF varyings; this observes constant-weight affine vertex outputs, not a Game frame.','Only four of28pairs are independently sampled here; broader28pair scalar image qualification is a separate author report.','SVD oracle and tangents from actual GPU positions independently assess the new constant-weight normal map; spatial weight gradients are not modeled.','Singular/near-singular cases deliberately preserve the old route and do not claim a true inverse or reconstructed geometry normal.','No new production uniforms, attributes, varyings, native data path or Game hook is introduced by this validation.']}
 finally:r.close()
 assert all(sha((W/n).read_bytes())==h for n,h in pins.items());target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'maxTangentResidual':worstTangent,'maxAngleDeg':worstAngle,'fallbackExact':fallback}))
if __name__=='__main__':main()
