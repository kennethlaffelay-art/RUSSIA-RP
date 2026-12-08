"""Separate extension: native produced-light constants -> queued snapshot -> recorded GL API.
No live GL, installed hook or Android process. Preserves frozen14-case proof.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('handoff_frozen14',OUT/'probe_handoff.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
W=b.W;arm=b.arm
QUEUE=0x3400000;RING=0x3500000;SHADER=0x3340000;EMU=0x3341000
SELECT='_ZN9EmuShader6SelectEb';RQSELECT='_ZN9ES2Shader6SelectEv';PROCESS='_ZN11RenderQueue7ProcessEv'
GL_NAMES=('glUseProgram','glUniform1fv','glUniform2fv','glUniform3fv','glUniform4fv','glUniformMatrix3fv','glUniformMatrix4fv','glVertexAttrib4fv')

def sha(raw):return hashlib.sha256(raw).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}

class VM(b.VM):
 def __init__(self,data):
  super().__init__(data);self.external={};self.extra_stubs={};self.GL=[];self.guardEvents=[]
  for index,sym in enumerate(self.e.symbols):
   if sym['name'] and not sym['section']:self.external[0x1000000+16*index]=sym['name']
  for section in self.e.sections:
   if section['type']not in (4,9):continue
   for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
    slot,info=struct.unpack_from('<QQ',data,off);index=info>>32;typ=info&0xffffffff
    if typ in (1025,1026) and index<len(self.e.symbols) and not self.e.symbols[index]['section']:
     self.p64(slot,0x1000000+16*index)
  for name in ('_Z14OS_MutexCreatePKc','_Z15IsLowSpecDevicev','_Z14OS_MutexObtainPv','_Z15OS_MutexReleasePv','_Z14RQ_CheckThreadv'):
   self.extra_stubs[self.symbol(name)]=name
  for name in (SELECT,RQSELECT,'_ZN9ES2ShaderC2Ev','_ZN9ES2Shader17SetVectorConstantE24RQShaderVectorConstantIDPKfi',PROCESS,'_Z25RQ_Command_rqSelectShaderRPc'):
   self.trace[self.symbol(name)]=name
 def hook(self,u,pc,size,user):
  name=self.external.get(pc) or self.extra_stubs.get(pc)
  if name:
   args=[u.reg_read(getattr(arm,'UC_ARM64_REG_X'+str(n)))for n in range(4)]
   if name=='malloc':assert args[0]==1024*1024;self.ret(RING);return
   if name=='_Z14OS_MutexCreatePKc':self.ret(0x2700000);return
   if name in ('_Z15IsLowSpecDevicev','_Z14OS_MutexObtainPv','_Z15OS_MutexReleasePv','_Z14RQ_CheckThreadv'):self.ret();return
   if name=='__cxa_guard_acquire':self.guardEvents.append(name);self.ret(int(bytes(u.mem_read(args[0],1))[0]==0));return
   if name=='__cxa_guard_release':self.guardEvents.append(name);u.mem_write(args[0],b'\1');self.ret();return
   if name=='memcmp':
    assert args[2]<=4096
    left=bytes(u.mem_read(args[0],args[2]));right=bytes(u.mem_read(args[1],args[2]))
    self.ret(((left>right)-(left<right))&0xffffffffffffffff);return
   if name in ('memcpy','memmove'):
    assert args[2]<=4096;u.mem_write(args[0],bytes(u.mem_read(args[1],args[2])));self.ret(args[0]);return
   if name=='memset':
    assert args[2]<=4096;u.mem_write(args[0],bytes([args[1]&255])*args[2]);self.ret(args[0]);return
   if name in GL_NAMES:
    row={'API':name,'args':args,'nativeLR':hex(u.reg_read(arm.UC_ARM64_REG_LR))}
    if name.startswith('glUniform'):
     size=16 if 'Matrix4' in name else 9 if 'Matrix3' in name else int(name[len('glUniform')])
     ptr=args[3]if 'Matrix' in name else args[2]
     assert args[1]<=64 and ptr<0x4000000
     row['values']=self.floats(ptr,size*args[1]);row['payloadAddress']=hex(ptr)
    elif name=='glVertexAttrib4fv':row['values']=self.floats(args[1],4)
    self.GL.append(row);self.ret();return
   raise AssertionError(('Unmodeled external',name,hex(u.reg_read(arm.UC_ARM64_REG_LR))))
  super().hook(u,pc,size,user)
 def queue_setup(self):
  self.call('_ZN11RenderQueueC1Ev',QUEUE);self.p64(self.symbol('renderQueue'),QUEUE)
  assert bytes(self.u.mem_read(QUEUE+0x3e8,2))==b'\1\1'
  self.u.mem_write(SHADER,bytes(0x500));self.call('_ZN9ES2ShaderC2Ev',SHADER)
  self.p32(SHADER+0x3ec,1234)
  # Synthetic compile-result locations, not glGetUniformLocation or real program.
  for index in range(24):self.p32(SHADER+8+28*index,0xffffffff)
  for index in (1,2,3,4,5,6,7):self.p32(SHADER+8+28*index,1000+index)
  for index in range(4):self.p32(SHADER+0x2a8+76*index,0xffffffff)
  self.u.mem_write(EMU,bytes(32));self.p64(EMU,SHADER)
  for name in ('_Z22GetCurrentObjectMatrixv','_Z20GetCurrentViewMatrixv','_Z26GetCurrentProjectionMatrixv'):
   matrix=self.call(name);self.u.mem_write(matrix,struct.pack('<16f',*(1. if n in (0,5,10,15)else 0. for n in range(16))))
 def frame(self,lights,area,sun,quality):
  self.setup(lights,area,sun,quality);self.call(b.GEN,b.POINT,b.SCALAR,b.energy.ENTITY)
  self.call(b.GLOBAL,1);self.call(b.FLAGS,1);flags=self.word(self.symbol('curShaderStateFlags'))
  self.p32(EMU+0xc,flags)
  selected=min((int(sun)+self.word(self.symbol('NumExtraDirLightsInWorld'))),3 if quality else 2)
  ptrs=[self.call('_Z14GetLightByType12EmuLightTypej',0,n)for n in range(selected)]
  expected={}
  for n,p in enumerate(ptrs):
   color=self.floats(p+0x14,3);direction=self.floats(p+0x34,3)
   first=1 if n==0 else 4 if n==1 else 6
   expected[first]=color;expected[first+1]=direction
   if n==0:expected[3]=[-.2*v for v in direction]
  return flags,ptrs,expected
 def snapshot(self,force):
  self.call(SELECT,EMU,int(force));start=self.qword(QUEUE+0x418)
  self.call(RQSELECT,SHADER);end=self.qword(QUEUE+0x418)
  assert end>start and end-start<4096
  return start,end,bytes(self.u.mem_read(start,end-start))

def position(pos,rgb):
 l=b.energy.light(rgb=rgb);l['position']=list(pos);return l
LIGHTS=[position((3,4,0),(.2,.1,.08)),position((-4,0,3),(.4,.25,.1)),position((0,3,4),(.9,.6,.3))]

def main():
 target=OUT/'uniform-queue-proof.json';assert not target.exists()
 data=zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk').read('lib/arm64-v8a/libGame.so')
 assert sha(data)=='89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'
 vm=VM(data);vm.setup([],0,False,3);vm.queue_setup();rows=[];driver={}
 stages=[('initial-sun-three-Q3',LIGHTS,1,True,3,True,True),
  ('unchanged-select',None,1,True,3,False,False),
  ('updated-attenuation',[position((6,8,0),(.2,.1,.08)),*LIGHTS[1:]],1,True,3,False,False),
  ('extras-removed',[],1,True,3,False,False),
  ('sun-removed-three-extras',LIGHTS,1,False,3,False,False),
  ('quality0-truncation',LIGHTS,1,True,0,False,False),
  ('all-removed',[],1,False,3,False,False)]
 try:
  for label,lights,area,sun,quality,force,poison in stages:
   if lights is not None:flags,ptrs,expected=vm.frame(lights,area,sun,quality)
   vm.GL=[];start,end,payload=vm.snapshot(force)
   assert not vm.GL,'Threaded fixture must enqueue before consumer GL boundary'
   restored=[]
   if poison:
    for index in range(8):
     p=vm.symbol('EmulatorLights')+108*index;restored.append((p,bytes(vm.u.mem_read(p,108))));vm.u.mem_write(p,bytes([0xa5])*108)
    for index in (1,2,3,4,5,6,7):
     p=SHADER+0x10+28*index;restored.append((p,bytes(vm.u.mem_read(p,16))));vm.u.mem_write(p,struct.pack('<4f',99,98,97,96))
    assert bytes(vm.u.mem_read(start,end-start))==payload
   vm.call(PROCESS,QUEUE)
   for p,raw in restored:vm.u.mem_write(p,raw)
   updates=[]
   for event in vm.GL:
    if event['API']=='glUniform3fv' and 1000<event['args'][0]<=1007:
     index=event['args'][0]-1000;driver[index]=event['values'];updates.append(index)
     assert int(event['payloadAddress'],16)>=RING and int(event['payloadAddress'],16)<RING+1024*1024
   for index,value in expected.items():assert b.vector_near(driver[index],value),(label,'driver snapshot',index,driver.get(index),value)
   if label=='unchanged-select':assert not updates,(label,updates)
   if label=='all-removed':assert not updates and flags&0xe000==0
   rows.append({'name':label,'nativeFlags':hex(flags),'selectedEmuPointers':[hex(p)for p in ptrs],
    'selectedUniformOracle':expected,'nativeGLBoundaryEvents':vm.GL,'uniformIdsUpdated':updates,
    'queuedBytes':end-start,'queuedSHA256':sha(payload),'sourceAndCachePoisonAfterEnqueue':poison,
    'previousUnusedUniformStateRetainedButFlagsExcludeIt':label in ('extras-removed','quality0-truncation','all-removed'),
    'passed':True})
   print(label,'PASS bytes',end-start,'updated',updates,flush=True)
 except Exception as error:
  (OUT/'uniform-attempt-failure.json').write_text(json.dumps({'status':'failed','stage':label,'error':str(error),'completed':rows,
   'PC':hex(vm.u.reg_read(arm.UC_ARM64_REG_PC)),'recentPC':vm.tail,'GL':vm.GL,'calls':vm.calls},indent=2)+'\n','utf8')
  raise
 report={'schema':'rrp-native-produced-light-uniform-queue-handoff-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),
  'scope':'Same produced native RW/Emu lights pass actual EmuShader::Select, native ES2Shader cache/Select, threaded RQ snapshot and actual native consumer into recorded GL uniform API boundaries.',
  'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in (Path(__file__).resolve(),OUT/'probe_handoff.py',OUT/'inspect_uniforms.py')},
  'artifactBinding':{'frozenRWProof':bind(OUT/'handoff-proof.json'),'nativeUniformSlices':bind(OUT/'uniform-native-slices.json')},
  'GameSHA256':sha(data),'cases':rows,'caseCount':len(rows),'VMMapBytes':0x4000000,'singleVMReused':True,
  'actualNativeUniformQueueTransportExecuted':True,'actualGLDriverExecuted':False,'actualGame':False,'hooksInstalled':0,
  'explicitAdditionalStubs':['malloc returns one bounded1MiB queue ring','OS mutex create/obtain/release, low-spec setting and RQ_CheckThread controlled single-thread model',
   'memcmp/memcpy/memmove/memset preserve bounded byte semantics, at most4096bytes per call',
   '__cxa_guard acquire/release use controlled single-thread guard bytes','glUseProgram/glUniform*/glVertexAttrib API boundaries record arguments, never call a driver'],
  'controlledMetadata':['Native ES2Shader constructor/vtable execute; shader program1234 and uniform locations1001..1007 are synthetic compile-result metadata.',
   'EmuShader flags are set from actual native ReevaluateLightingFlags; AssignShader/program compilation/lifetime are not executed.'],
  'limits':['Extends, does not overwrite, frozen14case source proof. Its identity-root RW synchronization and quality-control stubs remain.',
   'Native queued payload value copies and recorded consumer arguments are proved; no EGL/driver/Android/Game frame or concurrent ownership proof.',
   'Removed/truncated light uniform values can remain cached; their current native flags exclude them. This is not a claim that the driver receives explicit zero/reset for every removed slot.',
   'No live shader program selection/compilation, resource deletion, GL context reset, texture rendering, phone or FPS proof.']}
 target.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'status':'passed','report':bind(target),'cases':len(rows)}),flush=True)

if __name__=='__main__':main()
