"""Actual owned host GLES pass behind the C++ immutable queue and consumer gates."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,queue,sys,threading,uuid
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[2]
OLD=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent/test_gpu.py'
s=importlib.util.spec_from_file_location('rrp_owned_pass_gl_helpers',OLD);old=importlib.util.module_from_spec(s);s.loader.exec_module(old)
def sha(b):return hashlib.sha256(b).hexdigest()
class Vec(C.Structure):_fields_=[('x',C.c_float),('y',C.c_float),('z',C.c_float)]
class Light(C.Structure):_fields_=[('position',Vec),('rgb',Vec),('axis',Vec),('radius',C.c_float),('inner',C.c_float),('outer',C.c_float),('role',C.c_uint32)]
class Input(C.Structure):_fields_=[('frame',C.c_uint64),('entity',C.c_uint64),('valid',C.c_double),('dynamic',C.c_double),('spots',C.c_double),('diffuse',Vec),('lights',Light*3)]
class BuildResult(C.Structure):_fields_=[('program',C.c_uint32),('linked',C.c_uint32),('exclusive',C.c_uint32),('reserved',C.c_uint32),('epoch',C.c_uint64),('vertex',C.c_ubyte*32),('fragment',C.c_ubyte*32)]
BUILD=C.CFUNCTYPE(C.c_uint32,C.c_uint32,C.c_uint64,C.c_uint64,C.c_uint64,C.POINTER(BuildResult))
RETIRE=C.CFUNCTYPE(None,C.c_uint32,C.c_uint64,C.c_uint32)
OWNED=C.CFUNCTYPE(None,C.c_uint32,C.c_uint32,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64,C.POINTER(C.c_float),C.c_uint32,C.POINTER(C.c_float))
ORIGINAL=C.CFUNCTYPE(None,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64)
LAYOUT=[('MaterialEmissive',0,4),('MaterialDiffuse',4,4),('DirLightDirection',8,3),('DirLightDiffuseColor',11,3),('DirLight2Direction',14,3),('DirLight2DiffuseColor',17,3),('DirLight3Direction',20,3),('DirLight3DiffuseColor',23,3),('rrpH_Spot1',26,4),('rrpH_Spot2',30,4),('rrpH_Spot3',34,4),('rrpH_Cone',38,4),('rrpR_CameraOrigin',42,3),('rrpR_ObjectOriginRelative',45,3)]
def make_input(shift=0.,spots=2):
 p=Input();p.frame=10;p.entity=20;p.valid=p.dynamic=7;p.spots=spots;p.diffuse=Vec(.8,.7,.6)
 for i,(position,color,radius)in enumerate((((-.4+shift,0,.45),(1.1,.7,.4),.85),((.4,.1,.7),(.25,.7,.9),1.3),((-.3,.25,.9),(.8,.3,.15),1.5))):
  p.lights[i]=Light(Vec(*position),Vec(*color),Vec(-position[0],-position[1],-position[2]),radius,.95,.7,2 if spots&(1<<i)else 1)
 return p
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=['granted'],required=True);ap.add_argument('--bridge-report',type=Path,required=True);args=ap.parse_args()
 br=args.bridge_report.resolve();assert br.is_relative_to((R/'gpu-validation').resolve());build=json.loads(br.read_bytes());assert build['WindowsImports']==0
 for n,pin in build['sourceBinding'].items():assert sha((W/n).read_bytes())==pin
 binary=W/build['artifact']['path'];assert sha(binary.read_bytes())==build['artifact']['sha256']
 manifest=W/'work/engine-night-20261210/lights/translation-research/proposal-v6/spot-prototype-v6-manifest.json';assert sha(manifest.read_bytes())=='554b5cf51354eaef8931f1a7aac746ff90235aa9627acebc35d827e8a1ab23d7';profiles=json.loads(manifest.read_bytes())['profiles']
 out=R/'gpu-validation'/('run-'+uuid.uuid4().hex[:12]);out.mkdir(exist_ok=False);source_pins={manifest.relative_to(W).as_posix():sha(manifest.read_bytes()),OLD.relative_to(W).as_posix():sha(OLD.read_bytes())}
 for helper in(Path(__file__).resolve(),W/'work/engine-graphics-20261209/research/car-preview/render_car.py',W/'work/engine-graphics-20261209/research/car-preview/asset_loader.py',W/'work/engine-late-20261208/sampler/host_egl.py'):source_pins[helper.relative_to(W).as_posix()]=sha(helper.read_bytes())
 lib=C.CDLL(str(binary));lib.BridgeReset.argtypes=[BUILD,RETIRE,OWNED,ORIGINAL]
 for name in('BridgeCreate','BridgeDestroy','BridgeDraw','BridgeDrawRawTicket','BridgeTicket','BridgeEnabled','BridgeContext','BridgeQuiesce','BridgeProcess','BridgeCanDetach','BridgeReset','BridgeCamera'):getattr(lib,name).restype=C.c_uint32
 lib.BridgeCreate.argtypes=[C.c_uint64,C.c_uint32];lib.BridgeDestroy.argtypes=[C.c_uint64];lib.BridgeDraw.argtypes=[C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint64,C.c_uint64,C.POINTER(Input),C.POINTER(C.c_float),C.c_uint32];lib.BridgeDrawRawTicket.argtypes=[C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint64,C.POINTER(Input)];lib.BridgeTicket.argtypes=[C.c_uint64,C.POINTER(C.c_uint64)];lib.BridgeEnabled.argtypes=[C.c_uint32];lib.BridgeCamera.argtypes=[C.c_uint64,C.c_uint64,C.c_float,C.c_float,C.c_float]
 for name in('BridgeSizeInput','BridgeSizeBuild','BridgeStats'):getattr(lib,name).restype=C.c_uint64
 lib.BridgeStats.argtypes=[C.c_uint32];assert lib.BridgeSizeInput()==C.sizeof(Input)==208 and lib.BridgeSizeBuild()==C.sizeof(BuildResult)==88
 jobs=queue.Queue();producer_ident=[];producer_errors=[]
 def producer_loop():
  producer_ident.append(threading.get_ident())
  while True:
   task=jobs.get()
   if task is None:return
   fn,arguments,result,done=task
   try:result.append(fn(*arguments))
   except BaseException as e:producer_errors.append(repr(e))
   finally:done.set()
 producer_thread=threading.Thread(target=producer_loop,name='owned-light-producer');producer_thread.start()
 def produce(fn,*arguments):
  result=[];done=threading.Event();jobs.put((fn,arguments,result,done));assert done.wait(30)and not producer_errors;assert len(result)==1;return result[0]
 r=old.helper.Renderer();context_ident=threading.get_ident();U=C.c_uint;I=C.c_int;P=C.c_void_p
 additions={'glFrontFace':(None,[U]),'glDrawArrays':(None,[U,I,I]),'glGetActiveUniform':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetActiveAttrib':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetUniformfv':(None,[U,I,C.POINTER(C.c_float)]),'glGetShaderPrecisionFormat':(None,[U,U,C.POINTER(I),C.POINTER(I)])}
 r.g.update({name:r.c.fn(name,t,types)for name,(t,types)in additions.items()});r.vbo=r.buffer(0x8892,np.zeros((3,9),'<f4'));r.textureID=r.texture(np.array([[[170,140,110,171]]],np.uint8))
 precision=I();ranges=(I*2)();r.call('glGetShaderPrecisionFormat',0x8b30,0x8df2,ranges,C.byref(precision));assert precision.value>=23
 errors=[];events=[];program_info={};pool={};native={};object_source={};images={};expected={};upload_calls=[];uniform_roundtrips=0;fault='normal';reuse=False;draw_matrices={};draw_cameras={};current_camera=np.zeros(3,np.float32)
 def sources(source_id,kind):
  row=profiles[source_id-1];data=[]
  for stage in('vertex','fragment'):
   item=row[kind][stage];p=W/item['path'];b=p.read_bytes();assert len(b)==item['bytes']and sha(b)==item['sha256'];source_pins[item['path']]=item['sha256'];data.append(b)
  return data
 def compile_pair(v,f,allow_failure=False):
  vs=r.shader(0x8b31,v);fs=r.shader(0x8b30,f);p=r.call('glCreateProgram');r.call('glAttachShader',p,vs);r.call('glAttachShader',p,fs)
  for index,name in enumerate(('Position','GlobalColor','TexCoord0','Normal')):r.call('glBindAttribLocation',p,index,name.encode())
  r.call('glLinkProgram',p);linked=I();r.call('glGetProgramiv',p,0x8b82,C.byref(linked));log=C.create_string_buffer(8192);r.call('glGetProgramInfoLog',p,len(log),None,log);r.call('glDeleteShader',vs);r.call('glDeleteShader',fs)
  if linked.value:r.programs.append(p)
  else:r.call('glDeleteProgram',p)
  if not allow_failure:assert linked.value==1,log.value.decode()
  return p,bool(linked.value),log.value.decode()
 def original_program(source_id):
  if source_id not in native:native[source_id]=compile_pair(*sources(source_id,'native'))[0]
  return native[source_id]
 def draw_pixels(program,matrix=None,camera_origin=None):
  assert threading.get_ident()==context_ident
  positions=np.array([[-.8,-.7,0],[.8,-.7,0],[0,.8,0]],float);colors=np.tile([.2,.25,.3,.8],(3,1));data=np.c_[positions,colors,np.full((3,2),.5)].astype('<f4');r.call('glBindBuffer',0x8892,r.vbo);r.call('glBufferData',0x8892,data.nbytes,C.c_void_p(data.ctypes.data),0x88e4);r.call('glViewport',0,0,64,64)
  for cap in(0xb71,0xb44,0xbd0,0xc11,0xbe2):r.call('glDisable',cap)
  r.call('glFrontFace',0x901);r.call('glClearColor',.04,.05,.06,.25);r.call('glClear',0x4000);r.call('glUseProgram',program)
  matrix=np.eye(4,dtype=np.float32)if matrix is None else matrix;camera_origin=np.zeros(3,np.float32)if camera_origin is None else camera_origin;view=np.eye(4);view[:3,3]=-camera_origin;r.matrix(program,'ObjMatrix',matrix);r.matrix(program,'ViewMatrix',view);r.matrix(program,'ProjMatrix',np.eye(4))
  # Ordinary original uniforms only. New14objects are NEVER written here.
  r.vec(program,'AmbientLightColor',[.15,.16,.17]);r.vec(program,'MaterialAmbient',[.4,.3,.2,.85]);r.scalar(program,'AlphaModulate',.7);r.vec(program,'CameraPosition',(camera_origin+np.array([0,0,3],np.float32)).tolist());r.vec(program,'FogDistances',[0,0,.2]);r.vec(program,'FogColor',[.12,.16,.2]);r.sampler(program,'Diffuse',0)
  r.call('glActiveTexture',0x84c0);r.call('glBindTexture',0xde1,r.textureID)
  for index,size,offset in((0,3,0),(1,4,12),(2,2,28)):r.call('glEnableVertexAttribArray',index);r.call('glVertexAttribPointer',index,size,0x1406,0,36,C.c_void_p(offset))
  r.call('glDisableVertexAttribArray',3);r.call('glVertexAttrib4f',3,0,0,1,1);r.call('glDrawArrays',4,0,3);r.call('glFinish');pixels=np.empty((64,64,4),np.uint8);r.call('glReadPixels',0,0,64,64,0x1908,0x1401,C.c_void_p(pixels.ctypes.data));assert r.call('glGetError')==0;return pixels
 def on_build(source_id,object_key,generation,epoch,answer):
  try:
   assert threading.get_ident()==context_ident
   v,f=sources(source_id,'candidate');actual_v,actual_f=sha(v),sha(f);linked=True;log='';reused=False
   if fault=='failed-link':
    text=f.decode();assert text.count('void main()')==1;text=text.replace('void main()','varying highp vec3 rrpMissingLink;void main()',1);before,after=text.rsplit('}',1);f=(before+'gl_FragColor.rgb+=rrpMissingLink;}'+after).encode();actual_f=sha(f);program,linked,log=compile_pair(v,f,True);assert not linked
   elif fault=='duplicate':
    program=next(p for p,info in program_info.items()if info['sourceId']==source_id and info['active']);actual_v,actual_f=program_info[program]['actualHashes'];assert actual_v==sha(v)and actual_f==sha(f)
   elif reuse and pool.get(source_id):
    program=pool[source_id].pop();info=program_info[program];actual_v,actual_f=info['actualHashes'];assert (actual_v,actual_f)==(sha(v),sha(f));linked_query=I();r.call('glGetProgramiv',program,0x8b82,C.byref(linked_query));assert linked_query.value==1;reused=True
   else:program,linked,log=compile_pair(v,f)
   if linked:
    actual=old.metadata(r,program,True)
    for name,offset,count in LAYOUT:assert actual[name]==[0x8b51 if count==3 else 0x8b52,1]and r.loc(program,name)>=0,(name,actual)
    before=old.metadata(r,original_program(source_id),True);assert all(actual[name]==value for name,value in before.items());assert {name for name in actual if name not in before}=={name for name,_,_ in LAYOUT}
    program_info.setdefault(program,{'sourceId':source_id,'actualHashes':(actual_v,actual_f)})['active']=True
   result=answer.contents;result.program=program;result.linked=int(linked);result.exclusive=1;result.epoch=epoch
   for i,value in enumerate(bytes.fromhex(actual_v)):result.vertex[i]=value
   for i,value in enumerate(bytes.fromhex(actual_f)):result.fragment[i]=value
   events.append({'kind':'build','sourceId':source_id,'object':object_key,'generation':generation,'epoch':epoch,'program':program,'actualGLLinkStatus':linked,'actualHashes':[actual_v,actual_f],'controlledFault':fault,'programResourceReused':reused,'linkLog':log,'thread':threading.get_ident()});return 1
  except BaseException as e:errors.append('build:'+repr(e));return 0
 def on_retire(program,epoch,lost):
  try:
   assert threading.get_ident()==context_ident;info=program_info[program];info['active']=False;pool.setdefault(info['sourceId'],[]).append(program);r.call('glUseProgram',0);events.append({'kind':'retire','program':program,'epoch':epoch,'componentContextLost':bool(lost),'actualEGLContextDestroyed':False,'thread':threading.get_ident()})
  except BaseException as e:errors.append('retire:'+repr(e))
 def on_owned(program,source_id,object_key,generation,epoch,draw_id,values,count,matrix_values):
  nonlocal uniform_roundtrips
  try:
   assert threading.get_ident()==context_ident and count==48;packet=np.ctypeslib.as_array(values,shape=(48,)).copy();matrix=np.ctypeslib.as_array(matrix_values,shape=(16,)).copy().reshape(4,4);assert np.array_equal(matrix,draw_matrices[draw_id]);assert np.isfinite(packet).all();assert program_info[program]['active'];r.call('glUseProgram',program);start=len(upload_calls)
   for name,offset,components in LAYOUT:
    r.vec(program,name,packet[offset:offset+components].tolist());got=(C.c_float*4)();r.call('glGetUniformfv',program,r.loc(program,name),got);assert np.array_equal(np.array(list(got)[:components],np.float32),packet[offset:offset+components]);upload_calls.append({'program':program,'drawId':draw_id,'name':name,'values':packet[offset:offset+components].tolist()});uniform_roundtrips+=components
   assert len(upload_calls)-start==14;images[draw_id]=draw_pixels(program,matrix,draw_cameras[draw_id]);events.append({'kind':'owned','sourceId':source_id,'object':object_key,'generation':generation,'epoch':epoch,'program':program,'drawId':draw_id,'all48Lanes':packet.tolist(),'newUniformCalls':14,'thread':threading.get_ident()})
  except BaseException as e:errors.append('owned:'+repr(e))
 def on_original(object_key,generation,epoch,draw_id):
  try:
   assert threading.get_ident()==context_ident;before=len(upload_calls);source_id=object_source.get(object_key,1);program=original_program(source_id);images[draw_id]=draw_pixels(program,draw_matrices.get(draw_id),draw_cameras.get(draw_id));assert len(upload_calls)==before;events.append({'kind':'original','object':object_key,'generation':generation,'epoch':epoch,'program':program,'drawId':draw_id,'newUniformCalls':0,'thread':threading.get_ident()})
  except BaseException as e:errors.append('original:'+repr(e))
 callbacks=[BUILD(on_build),RETIRE(on_retire),OWNED(on_owned),ORIGINAL(on_original)]
 def pump():
  limit=0
  while lib.BridgeProcess():limit+=1;assert limit<=128
  assert not errors,errors
 def ticket(object_key):
  result=(C.c_uint64*4)();assert produce(lib.BridgeTicket,object_key,result)==1;return list(result)
 def submit(object_key,draw_id,p=None,role=1,frame=10,entity=20,matrix=None,range_fault=0):
  p=p or make_input();matrix=np.eye(4,dtype=np.float32)if matrix is None else np.asarray(matrix,np.float32).copy();draw_matrices[draw_id]=matrix.copy();draw_cameras[draw_id]=current_camera.copy();flat=(C.c_float*16)(*matrix.flatten().tolist());assert produce(lib.BridgeDraw,object_key,draw_id,role,frame,entity,C.byref(p),flat,range_fault)==0
 def compare_baseline(draw_id,source_id,label):
  reference=draw_pixels(original_program(source_id),draw_matrices.get(draw_id),draw_cameras.get(draw_id));assert np.array_equal(images[draw_id],reference),(label,int(np.abs(images[draw_id].astype(int)-reference.astype(int)).max()));expected[draw_id]={'label':label,'nativeRGBAByteExact':True,'sourceId':source_id}
 report={'schema':'rrp-owned-v6-light-transport-GPU-pass-v1','startedUTC':datetime.now(timezone.utc).isoformat(),'status':'failed','buildReceiptSHA256':sha(br.read_bytes()),'sourceBinding':source_pins,'actualGame':False,'nativeQueueIntegrationProven':False,'runtimeEnabled':False}
 try:
  assert lib.BridgeReset(*callbacks)==1;assert produce(lib.BridgeCamera,1,10,0.,0.,0.)==0;object_source[100]=1;assert produce(lib.BridgeCreate,100,1)==0;early=make_input();submit(100,1,early);early.dynamic=0;early.lights[0].radius=0;assert not events,'No GPU callback may run before consumer processes queued commands';pump();assert not np.array_equal(images[1],draw_pixels(original_program(1)));initial_ticket=ticket(100);initial_program=next(e['program']for e in events if e['kind']=='owned')
  submit(100,2,role=0);pump();compare_baseline(2,1,'HUD gets complete zero only on owned candidate')
  assert produce(lib.BridgeEnabled,0)==0;submit(100,3);pump();compare_baseline(3,1,'disabled resident zero writer')
  assert produce(lib.BridgeEnabled,1)==0;submit(100,4,frame=11);pump();compare_baseline(4,1,'stale frame')
  submit(100,5,entity=21);pump();compare_baseline(5,1,'wrong current entity')
  bad=make_input();bad.spots=.0005;submit(100,6,bad);pump();compare_baseline(6,1,'strict host mask rejects near-integer')
  submit(100,7,make_input(shift=.7));pump();assert not np.array_equal(images[1],images[7]),'copied world position must change lighting spatially'
  reuse=True;assert produce(lib.BridgeCreate,100,1)==0;submit(100,8,role=0);pump();new_ticket=ticket(100);assert new_ticket[1]!=initial_ticket[1];assert any(e['kind']=='build'and e['programResourceReused']and e['program']==initial_program for e in events);compare_baseline(8,1,'same actual GL program reused, stale values cleared')
  stale=make_input();assert produce(lib.BridgeDrawRawTicket,*initial_ticket,9,C.byref(stale))==1;pump();compare_baseline(9,1,'old generation routes to original without new uniforms')
  fault='failed-link';object_source[200]=12;assert produce(lib.BridgeCreate,200,12)==0;before=len(upload_calls);submit(200,10);pump();assert len(upload_calls)==before;compare_baseline(10,12,'actual failed GL link routes to native source')
  fault='normal';assert produce(lib.BridgeCreate,200,12)==0;submit(200,11,role=0);pump();compare_baseline(11,12,'fog/AlphaModulate family zero preserves native RGBA')
  fault='duplicate';object_source[300]=1;assert produce(lib.BridgeCreate,300,1)==0;before=len(upload_calls);submit(300,12);pump();assert len(upload_calls)==before;compare_baseline(12,1,'duplicate active program rejected')
  fault='normal';before=len(upload_calls);assert produce(lib.BridgeCreate,400,99)==3;unknown=make_input();assert produce(lib.BridgeDraw,400,13,1,10,20,C.byref(unknown),None,0)==1;images[13]=draw_pixels(original_program(1));assert len(upload_calls)==before;expected[13]={'label':'unknown source RouteOriginal handled by caller, new pass skipped','nativeRGBAByteExact':True}
  assert produce(lib.BridgeContext)==0;assert produce(lib.BridgeCamera,1,10,0.,0.,0.)==0;assert produce(lib.BridgeCreate,100,1)==0;submit(100,14,role=0);pump();epoch_ticket=ticket(100);assert epoch_ticket[2]==2;compare_baseline(14,1,'component context epoch revoke/recreate')
  assert produce(lib.BridgeDrawRawTicket,*new_ticket,15,C.byref(unknown))==1;pump();compare_baseline(15,1,'old context ticket cannot upload into reused GL name')
  extra_keys=[]
  for source_id in range(2,12):
   key=1000+source_id;extra_keys.append(key);object_source[key]=source_id;assert produce(lib.BridgeCreate,key,source_id)==0;submit(key,100+source_id*2);submit(key,101+source_id*2,role=0);pump();compare_baseline(101+source_id*2,source_id,'exact source'+str(source_id)+' owned HUD zero');reference=draw_pixels(original_program(source_id));assert np.array_equal(images[100+source_id*2][:,:,3],reference[:,:,3]),'per-profile alpha must remain native';assert not np.array_equal(images[100+source_id*2],reference),'per-profile enabled world lighting witness'
  # Unsafe copied new-pass input must route original before V6 bind/upload,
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
  for key in(100,200,300,*extra_keys):
   result=produce(lib.BridgeDestroy,key)
   assert result in(0,3)
  pump();assert lib.BridgeCanDetach()==0;assert produce(lib.BridgeQuiesce)==0;assert lib.BridgeCanDetach()==0;pump();assert lib.BridgeCanDetach()==1;assert produce(lib.BridgeCreate,100,1)==3
  assert all(e['thread']==context_ident for e in events)and producer_ident[0]!=context_ident
  owned=[e for e in events if e['kind']=='owned'];assert all(e['newUniformCalls']==14 for e in owned)
  for e in owned:
   if e['drawId']in expected:assert all(x==0 for x in e['all48Lanes']),e
  assert all(sha((W/n).read_bytes())==pin for n,pin in source_pins.items());assert all(sha((W/n).read_bytes())==pin for n,pin in build['sourceBinding'].items())
  successful_sources=sorted({e['sourceId']for e in events if e['kind']=='build'and e['actualGLLinkStatus']});assert successful_sources==list(range(1,13))
  report.update(logicalUniformObjects=14,floatLanes=48,rangeCertificateProducerImplemented=False,status='passed',completedUTC=datetime.now(timezone.utc).isoformat(),actualGLVersion=r.c.version,renderer=r.c.renderer,vendor=r.c.vendor,fragmentHighpBits=precision.value,width=64,height=64,consumerThread=context_ident,producerThread=producer_ident[0],allGLCallbacksOnConsumerThread=True,callbackErrors=errors,events=events,uniformUploads=upload_calls,uniformFloatReadbackComparisons=uniform_roundtrips,ownedDraws=len(owned),actualSourcePoliciesLinked=successful_sources,nativeExactCases=expected,imageSHA256={str(k):sha(v.tobytes())for k,v in images.items()},statistics={name:lib.BridgeStats(i)for i,name in enumerate(('creates','linked','failedLinks','duplicatePrograms','retired','ownedDraws','zeroDraws','originalDraws','staleControls','contextLosses','cameraUpdates','staleCameraDraws','unsafeRangeDraws'))},canDetach=True,numpyVersion=np.__version__,pythonVersion=sys.version,limits=['Owned host ANGLE GLES3 context and C++ own queue only; no original Game/native RQ/physical Android client or actual EGL context loss is executed.','Controlled planar CCW triangle, localAbs1, identity clip W1 and synthetic explicit mesh/raster leases only. Their truth is owned by this fixture; no real renderer certificate producer is implemented.','48 values uploaded through14GLSL names into exact exclusive V6 programs, using the immutable admitted object matrix. No native cache alias or native uniform ID is used.','Uniform readback, route isolation and byte-exact disabled native comparisons qualify this finite owned pass, not live object/source/thread lifetime in the game.','The original fallback callback takes no new-light payload. Queue-full RouteOriginal requires an external original renderer; this fixture does not replace its scheduler.'])
 finally:
  jobs.put(None);producer_thread.join(timeout=10);assert not producer_thread.is_alive();r.close();report['ownedContextClosed']=True;report['producerThreadClosed']=True
  p=out/'report.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'status':report['status'],'errors':errors,'ownedDraws':report.get('ownedDraws'),'nativeExactCases':len(expected),'uniformFloatReadbackComparisons':uniform_roundtrips}),flush=True)
if __name__=='__main__':main()
