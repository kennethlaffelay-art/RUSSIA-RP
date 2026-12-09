"""Transfer existing owned GL fixture to separate V6 C ABI, preserving V4."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;P=R.parent/'light-transport/run_gpu_pass.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=P.read_bytes();s=raw.decode()
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,a;s=s.replace(a,b)
 rep('C.POINTER(C.c_float),C.c_uint32)\nORIGINAL=', 'C.POINTER(C.c_float),C.c_uint32,C.POINTER(C.c_float))\nORIGINAL=')
 rep("('rrpH_Cone',38,4)]", "('rrpH_Cone',38,4),('rrpR_CameraOrigin',42,3),('rrpR_ObjectOriginRelative',45,3)]")
 rep("manifest=W/'work/engine-lighting-lab-20261209/spot-prototype-v4-manifest.json';assert sha(manifest.read_bytes())=='d8ec37f02a949d9e4679834c720b6c91b6d17fdc445094e986f4341b1200afc8'", "manifest=W/'work/engine-night-20261210/lights/translation-research/proposal-v6/spot-prototype-v6-manifest.json';assert sha(manifest.read_bytes())=='554b5cf51354eaef8931f1a7aac746ff90235aa9627acebc35d827e8a1ab23d7'")
 rep("'BridgeCanDetach','BridgeReset')", "'BridgeCanDetach','BridgeReset','BridgeCamera')")
 rep('C.c_uint64,C.POINTER(Input)];lib.BridgeDrawRawTicket', 'C.c_uint64,C.POINTER(Input),C.POINTER(C.c_float),C.c_uint32];lib.BridgeDrawRawTicket')
 rep('lib.BridgeEnabled.argtypes=[C.c_uint32]', 'lib.BridgeEnabled.argtypes=[C.c_uint32];lib.BridgeCamera.argtypes=[C.c_uint64,C.c_uint64,C.c_float,C.c_float,C.c_float]')
 rep("fault='normal';reuse=False", "fault='normal';reuse=False;draw_matrices={};draw_cameras={};current_camera=np.zeros(3,np.float32)")
 rep('def draw_pixels(program):', 'def draw_pixels(program,matrix=None,camera_origin=None):')
 rep("for name in('ObjMatrix','ViewMatrix','ProjMatrix'):r.matrix(program,name,np.eye(4))", "matrix=np.eye(4,dtype=np.float32)if matrix is None else matrix;camera_origin=np.zeros(3,np.float32)if camera_origin is None else camera_origin;view=np.eye(4);view[:3,3]=-camera_origin;r.matrix(program,'ObjMatrix',matrix);r.matrix(program,'ViewMatrix',view);r.matrix(program,'ProjMatrix',np.eye(4))")
 s=s.replace('New12objects','New14objects')
 rep("r.vec(program,'CameraPosition',[0,0,3])", "r.vec(program,'CameraPosition',(camera_origin+np.array([0,0,3],np.float32)).tolist())")
 rep('def on_owned(program,source_id,object_key,generation,epoch,draw_id,values,count):', 'def on_owned(program,source_id,object_key,generation,epoch,draw_id,values,count,matrix_values):')
 rep('count==42;packet=np.ctypeslib.as_array(values,shape=(42,)).copy();', 'count==48;packet=np.ctypeslib.as_array(values,shape=(48,)).copy();matrix=np.ctypeslib.as_array(matrix_values,shape=(16,)).copy().reshape(4,4);assert np.array_equal(matrix,draw_matrices[draw_id]);')
 rep("assert len(upload_calls)-start==12;images[draw_id]=draw_pixels(program);", "assert len(upload_calls)-start==14;images[draw_id]=draw_pixels(program,matrix,draw_cameras[draw_id]);")
 s=s.replace("'all42Lanes'","'all48Lanes'").replace("'newUniformCalls':12","'newUniformCalls':14").replace("e['newUniformCalls']==12","e['newUniformCalls']==14")
 rep("images[draw_id]=draw_pixels(program);assert len(upload_calls)==before;", "images[draw_id]=draw_pixels(program,draw_matrices.get(draw_id),draw_cameras.get(draw_id));assert len(upload_calls)==before;")
 rep('def submit(object_key,draw_id,p=None,role=1,frame=10,entity=20):\n  p=p or make_input();assert produce(lib.BridgeDraw,object_key,draw_id,role,frame,entity,C.byref(p))==0', '''def submit(object_key,draw_id,p=None,role=1,frame=10,entity=20,matrix=None,range_fault=0):
  p=p or make_input();matrix=np.eye(4,dtype=np.float32)if matrix is None else np.asarray(matrix,np.float32).copy();draw_matrices[draw_id]=matrix.copy();draw_cameras[draw_id]=current_camera.copy();flat=(C.c_float*16)(*matrix.flatten().tolist());assert produce(lib.BridgeDraw,object_key,draw_id,role,frame,entity,C.byref(p),flat,range_fault)==0''')
 rep('reference=draw_pixels(original_program(source_id));assert np.array_equal(images[draw_id],reference)', 'reference=draw_pixels(original_program(source_id),draw_matrices.get(draw_id),draw_cameras.get(draw_id));assert np.array_equal(images[draw_id],reference)')
 rep("assert lib.BridgeReset(*callbacks)==1;object_source[100]=1;", "assert lib.BridgeReset(*callbacks)==1;assert produce(lib.BridgeCamera,1,10,0.,0.,0.)==0;object_source[100]=1;")
 rep('C.byref(unknown))==1;images[13]', 'C.byref(unknown),None,0)==1;images[13]')
 rep('assert produce(lib.BridgeContext)==0;assert produce(lib.BridgeCreate,100,1)==0;', 'assert produce(lib.BridgeContext)==0;assert produce(lib.BridgeCamera,1,10,0.,0.,0.)==0;assert produce(lib.BridgeCreate,100,1)==0;')
 rep('for key in(100,200,300,*extra_keys):', '''# Unsafe copied new-pass input must route original before V6 bind/upload,
  # also while disabled and for explicit Other/HUD geometry.
  for mode in('world','disabled','HUD'):
   if mode=='disabled':assert produce(lib.BridgeEnabled,0)==0
   if mode=='HUD':assert produce(lib.BridgeEnabled,1)==0
   for range_fault in range(1,6):
    draw_id=500+len(expected);before=len(upload_calls);submit(100,draw_id,role=0 if mode=='HUD'else 1,range_fault=range_fault);pump();assert len(upload_calls)==before;compare_baseline(draw_id,1,'unsafe '+mode+' range '+str(range_fault)+' original route without V6 uniforms')
  # Actual matrix and ordered camera snapshot flow through the queued consumer.
  current_camera[:]=[-32768.,16384.,0.];assert produce(lib.BridgeCamera,2,10,*current_camera.tolist())==0;matrix=np.eye(4,dtype=np.float32);matrix[:3,3]=current_camera
  translated=make_input()
  for light in translated.lights:
   light.position.x+=current_camera[0];light.position.y+=current_camera[1]
  submit(100,900,translated,matrix=matrix);pump();reference=draw_pixels(original_program(1),matrix,current_camera);assert np.array_equal(images[900][:,:,3],reference[:,:,3]);assert not np.array_equal(images[900],reference)
  submit(100,901,translated,role=0,matrix=matrix);pump();compare_baseline(901,1,'translated owned HUD fresh48zero nativeRGBA')
  for key in(100,200,300,*extra_keys):''')
 rep("'rrp-owned-light-transport-GPU-pass-v1'", "'rrp-owned-v6-light-transport-GPU-pass-v1'")
 rep("'contextLosses'))}", "'contextLosses','cameraUpdates','staleCameraDraws','unsafeRangeDraws'))}")
 rep("'Explicit planar CCW finite geometry and wide V4 cones(.95/.7). Very narrow cones, GLSL inverse-square-root precision and V5 transport are separate work.'", "'Controlled planar CCW triangle, localAbs1, identity clip W1 and synthetic explicit mesh/raster leases only. Their truth is owned by this fixture; no real renderer certificate producer is implemented.'")
 rep("'42values uploaded through12GLSL names directly into exclusive programs; no native cache alias or native uniform ID is used.'", "'48 values uploaded through14GLSL names into exact exclusive V6 programs, using the immutable admitted object matrix. No native cache alias or native uniform ID is used.'")
 rep("report.update(status='passed',", "report.update(logicalUniformObjects=14,floatLanes=48,rangeCertificateProducerImplemented=False,status='passed',")
 out=R/'run_gpu_pass.py';assert not out.exists();out.write_text(s)
 provenance={'upstreamPath':P.as_posix(),'upstreamSHA256':sha(raw),'newFixtureSHA256':sha(out.read_bytes()),'generatorSHA256':sha(Path(__file__).read_bytes()),'delta':'Separate V6 C ABI, exact12 V6 pairs/14 objects/48 lanes, actual draw-owned matrix, ordered camera, pre-bind range rejection including off/HUD, retained native fallback/link/generation/source isolation.'}
 p=R/'gpu-fixture-derivation.json';assert not p.exists();p.write_text(json.dumps(provenance,indent=2)+'\n');print(json.dumps({'fixtureSHA256':sha(out.read_bytes())}))
if __name__=='__main__':main()
