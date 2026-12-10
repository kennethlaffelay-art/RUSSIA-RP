"""Actual private-context V6 uniform residency test of the frozen C++ cache."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,threading,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1]
HELPER=N/'lights/translation-research/proposal-v6/test_v6_host.py';spec=importlib.util.spec_from_file_location('rrp_cache_gl_helpers',HELPER);h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
def sha(b):return hashlib.sha256(b).hexdigest()
class Ticket(C.Structure):_fields_=[('object',C.c_uint64),('generation',C.c_uint64),('epoch',C.c_uint64),('slot',C.c_uint32)]
class Binding(C.Structure):_fields_=[('ticket',Ticket),('source',C.c_uint32),('program',C.c_uint32)]
class Key(C.Structure):_fields_=[('binding',Binding),('context',C.c_uint64),('locations',C.c_int32*14)]
F=C.POINTER(C.c_float);WRITE=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint32,C.c_int32,C.c_uint32,C.c_uint32,F)
LAYOUT=[('MaterialEmissive',0,4),('MaterialDiffuse',4,4),('DirLightDirection',8,3),('DirLightDiffuseColor',11,3),('DirLight2Direction',14,3),('DirLight2DiffuseColor',17,3),('DirLight3Direction',20,3),('DirLight3DiffuseColor',23,3),('rrpH_Spot1',26,4),('rrpH_Spot2',30,4),('rrpH_Spot3',34,4),('rrpH_Cone',38,4),('rrpR_CameraOrigin',42,3),('rrpR_ObjectOriginRelative',45,3)]
def clone(k):return Key.from_buffer_copy(bytes(k))
def packet():return np.array([.85,1.3,1.5,-.5,.8,.7,.6,1,-.4,0,.45,1.1,.7,.4,.4,.1,.7,.25,.7,.9,-.3,.25,.9,.8,.3,.15,0,0,0,0,0,0,-1,.7,0,0,0,0,0,.95,0,2,0,0,3,0,0,-3],np.float32)
def dirty(a,b):return sum(not np.array_equal(a[o:o+n].view(np.uint32),b[o:o+n].view(np.uint32))for _,o,n in LAYOUT)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=['granted'],required=True);ap.parse_args();buildpath=R/'build-report.json';assert sha(buildpath.read_bytes())=='532bb04016c52343e845f40667c354c27d5488148cb9b6c101f0395eb2a2ec49';build=json.loads(buildpath.read_bytes());pins=dict(build['sourceBinding']);pins[buildpath.relative_to(W).as_posix()]=sha(buildpath.read_bytes());pins[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__).read_bytes());pins[HELPER.relative_to(W).as_posix()]=sha(HELPER.read_bytes());binary=W/build['artifact']['path'];assert sha(binary.read_bytes())==build['artifact']['sha256'];lib=C.CDLL(str(binary));lib.KeySize.restype=lib.CacheBytes.restype=C.c_uint64;assert lib.KeySize()==C.sizeof(Key)==104;lib.Apply.argtypes=[C.POINTER(Key),F,WRITE,C.c_void_p,C.POINTER(C.c_uint32)];lib.InvalidateProgram.argtypes=lib.ForgetProgram.argtypes=[C.c_uint64,C.c_uint32];lib.Stat.argtypes=[C.c_uint32];lib.Stat.restype=C.c_uint64
 manifest=N/'lights/translation-research/proposal-v6/spot-prototype-v6-manifest.json';assert sha(manifest.read_bytes())=='554b5cf51354eaef8931f1a7aac746ff90235aa9627acebc35d827e8a1ab23d7';m=json.loads(manifest.read_bytes());pins[manifest.relative_to(W).as_posix()]=sha(manifest.read_bytes());r=h.h.old.helper.Renderer();U=C.c_uint;I=C.c_int;r.g.update({name:r.c.fn(name,t,args)for name,(t,args)in{'glDrawArrays':(None,[U,I,I]),'glFrontFace':(None,[U]),'glGetUniformfv':(None,[U,I,F]),'glGetActiveUniform':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetAttachedShaders':(None,[U,I,C.POINTER(I),C.POINTER(U)]),'glDetachShader':(None,[U,U])}.items()});r.vbo=r.buffer(0x8892,np.c_[np.array([[-.8,-.7,0],[.8,-.7,0],[0,.8,0]],np.float32),np.tile(np.array([.2,.25,.3,.8],np.float32),(3,1)),np.full((3,2),.5,np.float32)].astype('<f4'));r.textureID=r.texture(np.array([[[170,140,110,171]]],np.uint8));owner=threading.get_ident();rows=[];nativeAudit=[];errors=[];draws=0;reads=0;calls=0;state={};nested=[];sources={};profiles={};report={'schema':'rrp-private-context-uniform-cache-actual-GPU-v1','startedUTC':datetime.now(timezone.utc).isoformat(),'status':'failed','sourceBinding':pins}
 def pair(index,kind='candidate'):
  result=[]
  for stage in('vertex','fragment'):
   b=m['profiles'][index][kind][stage];data=(W/b['path']).read_bytes();assert sha(data)==b['sha256']and len(data)==b['bytes'];pins[b['path']]=b['sha256'];result.append(data)
  return result
 def key(program,source=1,generation=1,epoch=1):
  locations=[r.loc(program,n)for n,_,_ in LAYOUT];assert len(set(locations))==14 and min(locations)>=0;k=Key();k.binding=Binding(Ticket(100+program,generation,epoch,0),source,program);k.context=epoch;k.locations[:]=locations;return k
 def native_init(program,k):
  r.call('glUseProgram',program);names=[];target=set(k.locations)if k is not None else set()
  for name in('ObjMatrix','ViewMatrix','ProjMatrix'):
   loc=r.loc(program,name)
   if loc>=0:assert loc not in target;names.append([name,loc]);r.matrix(program,name,np.eye(4))
  for name,value in(('AmbientLightColor',[.15,.16,.17]),('MaterialAmbient',[.4,.3,.2,.85]),('CameraPosition',[0,0,3]),('FogDistances',[0,0,.2]),('FogColor',[.12,.16,.2])):
   loc=r.loc(program,name)
   if loc>=0:assert loc not in target;names.append([name,loc]);r.vec(program,name,value)
  for name in('AlphaModulate','Diffuse'):
   loc=r.loc(program,name)
   if loc>=0:assert loc not in target;names.append([name,loc])
  r.scalar(program,'AlphaModulate',.7);r.sampler(program,'Diffuse',0);nativeAudit.append({'program':program,'knownOwnedDisjointNativeUniforms':names,'performedBeforeNextApply':True})
 def compile_program(index):
  p=h.h.old.program(r,*pair(index));sources[p]=pair(index);profiles[p]=index;k=key(p,index+1);native_init(p,k);meta=h.h.old.metadata(r,p,True)
  for name,_,n in LAYOUT:assert meta[name]==[0x8b51 if n==3 else 0x8b52,1]
  return p,k
 def readback(k):
  nonlocal reads
  values=np.empty(48,np.float32)
  for (_,offset,count),location in zip(LAYOUT,k.locations):
   buf=(C.c_float*4)();r.call('glGetUniformfv',k.binding.program,location,buf);values[offset:offset+count]=list(buf)[:count];reads+=count
  return values
 def draw(k):
  nonlocal draws
  assert threading.get_ident()==owner;current=I();r.call('glGetIntegerv',0x8b8d,C.byref(current));assert current.value==k.binding.program,'caller must bind even for zero-write cache hit';r.call('glViewport',0,0,64,64)
  for cap in(0xb71,0xb44,0xbd0,0xc11,0xbe2):r.call('glDisable',cap)
  r.call('glFrontFace',0x901);r.call('glActiveTexture',0x84c0);r.call('glBindTexture',0xde1,r.textureID);r.call('glBindBuffer',0x8892,r.vbo)
  for index,size,offset in((0,3,0),(1,4,12),(2,2,28)):r.call('glEnableVertexAttribArray',index);r.call('glVertexAttribPointer',index,size,0x1406,0,36,C.c_void_p(offset))
  r.call('glDisableVertexAttribArray',3);r.call('glVertexAttrib4f',3,0,0,1,1);r.call('glClearColor',.04,.05,.06,.25);r.call('glClear',0x4000);r.call('glDrawArrays',4,0,3);r.call('glFinish');pixels=np.empty((64,64,4),np.uint8);r.call('glReadPixels',0,0,64,64,0x1908,0x1401,C.c_void_p(pixels.ctypes.data));assert r.call('glGetError')==0;draws+=1;return sha(pixels.tobytes())
 @WRITE
 def writer(user,program,location,offset,count,values):
  nonlocal calls
  try:
   assert threading.get_ident()==owner;current=I();r.call('glGetIntegerv',0x8b8d,C.byref(current));assert current.value==program;index=next(i for i,(_,o,n)in enumerate(LAYOUT)if o==offset and n==count);assert location==state['key'].locations[index];r.call('glUniform'+str(count)+'fv',location,1,C.cast(values,C.c_void_p));calls+=1;state['writes'].append(index)
   trigger=state.get('trigger',0)
   if len(state['writes'])==trigger:
    if state['mode']=='fail':return 0
    if state['mode']=='invalidate':lib.InvalidateProgram(state['key'].context,program)
    if state['mode']=='reentrant':
     out=(C.c_uint32*4)();lib.Apply(C.byref(state['key']),state['expected'].ctypes.data_as(F),writer,None,out);nested.append(list(out));assert list(out)==[6,0,0,0]
    if state['mode']=='mutate-original':state['original'][0]=np.nan
   return 1
  except BaseException as e:errors.append(repr(e));return 0
 def apply(label,k,p,expectedWrites,status=0,mode='normal',trigger=0):
  before=draws;expected=np.asarray(p,np.float32).copy();state.clear();state.update(key=k,expected=expected,original=p,writes=[],mode=mode,trigger=trigger);r.call('glUseProgram',k.binding.program);out=(C.c_uint32*4)();lib.Apply(C.byref(k),p.ctypes.data_as(F),writer,None,out);actual=list(out);assert not errors,errors;assert actual[0]==status and actual[1]==expectedWrites and len(state['writes'])==expectedWrites,(label,actual,state['writes']);ready=status in(0,1);assert bool(actual[3])==ready;image=None
  if ready:
   got=readback(k);assert np.array_equal(got.view(np.uint32),expected.view(np.uint32)),(label,np.flatnonzero(got.view(np.uint32)!=expected.view(np.uint32)).tolist());image=draw(k)
  else:assert draws==before
  rows.append({'label':label,'status':actual[0],'writes':actual[1],'committed':bool(actual[2]),'drawReady':bool(actual[3]),'callerBoundProgramBeforeApply':True,'objectsWritten':state['writes'].copy(),'all48FloatReadbacksBitExact':ready,'drawSkippedWhenNotReady':not ready,'imageSHA256':image});return image
 def relink(program,index,k):
  lib.InvalidateProgram(k.context,program);r.call('glUseProgram',0);count=I();r.call('glGetProgramiv',program,0x8b85,C.byref(count));attached=(U*max(1,count.value))();got=I();r.call('glGetAttachedShaders',program,count.value,C.byref(got),attached)
  for shader in list(attached)[:got.value]:r.call('glDetachShader',program,shader)
  v,f=pair(index);vs=r.shader(0x8b31,v);fs=r.shader(0x8b30,f);r.call('glAttachShader',program,vs);r.call('glAttachShader',program,fs);r.call('glLinkProgram',program);ok=I();r.call('glGetProgramiv',program,0x8b82,C.byref(ok));assert ok.value==1;r.call('glDeleteShader',vs);r.call('glDeleteShader',fs);sources[program]=[v,f];profiles[program]=index;new=key(program,index+1,k.binding.ticket.generation+1,k.context);native_init(program,new);return new
 try:
  a,ka=compile_program(0);b,kb=compile_program(1);c,kc=compile_program(2);p=packet();lib.Reset();first=apply('first program full14',ka,p,14);assert apply('identical packet hit0',ka,p,0)==first;p1=p.copy();p1[45]=.25;apply('ObjectOriginRelative-only1',ka,p1,1);p2=p1.copy();p2[42]=.125;apply('CameraOrigin-only1',ka,p2,1);pz=p2.copy();pz[7]=+0.;apply('set positive-zero one object',ka,pz,1);pn=pz.copy();pn[7]=-0.;apply('positive-zero to negative-zero bit-sensitive',ka,pn,1);imageA=apply('negative-zero to positive-zero bit-sensitive',ka,pz,1);apply('second program full14',kb,p,14);assert apply('switchB explicitly bindA then zero-write hit',ka,pz,0)==imageA
  zero=np.zeros(48,np.float32);hud=apply('HUD zero48 writes only changed objects',ka,zero,dirty(pz,zero));assert apply('repeated HUD zero48 hit0',ka,zero,0)==hud;restored=apply('re-enable writes only changed objects',ka,p,dirty(zero,p));assert restored==first
  # Cache identity probes deliberately do not certify V6 source/range admission.
  sourceKey=clone(ka);sourceKey.binding.source=2;apply('sourceID field change forces14 cache-only identity probe',sourceKey,p,14);generationKey=clone(sourceKey);generationKey.binding.ticket.generation+=1;apply('ticket generation change same realGLuint forces14',generationKey,p,14)
  lib.InvalidateAll();epochKey=clone(generationKey);epochKey.binding.ticket.epoch+=1;epochKey.context+=1;apply('owner context-epoch invalidation and new key full14',epochKey,p,14);apply('new logical context epoch identical hit0',epochKey,p,0)
  # Relink the SAME actual GLuint; restore known native uniforms first, and
  # explicitly invalidate. The cache cannot discover uniform resets itself.
  beforeLocations=list(epochKey.locations);same=relink(a,0,epochKey);same.binding.source=epochKey.binding.source;same.binding.ticket.generation=epochKey.binding.ticket.generation;apply('same-source sameGLuint realrelink owner invalidates full14',same,p,14);changed=relink(a,11,same);locationChanges=sum(x!=y for x,y in zip(same.locations,changed.locations));assert locationChanges>0;apply('different exactV6 source realrelink/new locations sameGLuint full14',changed,p,14)
  # An actual unknown external write visibly changes residency. Never draw the
  # partial/unknown state: explicit invalidation precedes the repair apply.
  r.call('glUseProgram',a);external=np.array([.03,.04,.05,.06],np.float32);r.call('glUniform4fv',changed.locations[1],1,C.c_void_p(external.ctypes.data));assert not np.array_equal(readback(changed).view(np.uint32),p.view(np.uint32));lib.InvalidateProgram(changed.context,a);apply('unknown external GLmutation explicit invalidate repairs14',changed,p,14)
  newer=p.copy();newer[0]=1.05;newer[4]=.5;newer[8]=.5;newer[11]=.1;lib.InvalidateProgram(changed.context,a);apply('callback false after3 real GLuploads no partial draw',changed,newer,3,2,'fail',3);assert not np.array_equal(readback(changed).view(np.uint32),newer.view(np.uint32));apply('after failedwrite next draw restores full14',changed,newer,14)
  lib.InvalidateProgram(changed.context,a);apply('reentrant invalidate interrupts after2 uploads no draw',changed,p,2,3,'invalidate',2);apply('after interruptedinvalidate fresh14',changed,p,14);lib.InvalidateProgram(changed.context,a);apply('reentrant apply refused interrupts outer no draw',changed,newer,1,3,'reentrant',1);apply('after reentrantapply fresh14',changed,newer,14)
  mutable=p.copy();lib.InvalidateProgram(changed.context,a);apply('caller mutates source after firstwrite staged copy safe',changed,mutable,14,0,'mutate-original',1);assert np.isnan(mutable[0]);apply('nonfinite packet rejected0writes no draw',changed,mutable,0,4);bad=clone(changed);bad.locations[1]=bad.locations[0];apply('duplicate location key rejected0writes no draw',bad,p,0,5)
  lib.Reset();apply('capacity first residentA full14',changed,p,14);apply('capacity second residentB full14',kb,p,14);apply('capacity overflow C full14 uncached draw still ready',kc,p,14,1);apply('capacity overflow C repeat full14 uncached no drawdrop',kc,p,14,1)
  assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report.update(status='passed',completedUTC=datetime.now(timezone.utc).isoformat(),renderer=r.c.renderer,actualGLVersion=r.c.version,sourceBinding=pins,cacheCapacity=2,cacheBytes=lib.CacheBytes(),keyBytes=104,logicalObjects=14,floatLanes=48,rows=rows,readyDraws=sum(x['drawReady']for x in rows),actualGLDraws=draws,all48UniformFloatReadbackComparisons=reads,actualWriteCallbacks=calls,nestedRefusedResults=nested,actualLocationChangesAfterRelink=locationChanges,actualRelinkPreservedGLuint=a,knownNativeUniformInitializationAudits=nativeAudit,allGLOnPrivateContextThread=True,callbackErrors=errors,actualProgramSourceSHA256={str(k):[sha(x)for x in v]for k,v in sources.items()},runtimeEnabled=False,actualGame=False,physicalPhone=False,TSANExecuted=False,FPSMeasured=False,GPUTimingMeasured=False,limits=['Cache residency only. Some finite single-field/identity probes are synthetic and are not claims of admissible V6 source/camera/range snapshots; the unchanged V6 core must validate those separately.','SourceID-field-only probe exercises cache equality with a fixed exact V6 program; it does not authorize relabelling that program in the real V6 source policy.','Native matrix/Alpha/fog/sampler initialization is performed before the next apply, with actual public locations proven disjoint from all14 cache objects. Draw code never writes those14 objects.','Every actual relink/external mutation is explicitly invalidated. Same physical EGL context remains active; context-epoch case is an owner-identity/invalidation test, not actual EGL context loss.','Every ready draw binds its program before apply, including zero-write hits. drawReady means residency only, not current binding, geometry/range validity or ownership.','Callbackfalse/interrupted states can leave partially changed GL uniforms. Caller must skip their draw and repair all14 before rendering; that behavior is asserted here.','Only private context-owner thread is tested. No concurrent cache access, renderer hooks, native Game queue, Android execution, battery/thermal behavior or FPS proof.'])
 except BaseException as error:report['error']=repr(error);raise
 finally:
  r.close();report['ownedContextClosed']=True;target=R/'gpu-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'status':report['status'],'rows':len(rows),'readyDraws':sum(x['drawReady']for x in rows),'readbackFloats':reads,'callbacks':calls,'error':report.get('error')}),flush=True)
if __name__=='__main__':main()
