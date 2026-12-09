"""One 64MiB ARM64 VM: native Generate -> RW world list -> EmuLight -> flags.
Only finite identity-root RW synchronization and quality setting are stubs.
No Game process, GL context, hooks, queue/uniform consumer or runtime edits.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,math,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
OLD=W/'work/engine-upgrade-20261208/lighting'
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);v=importlib.util.module_from_spec(s);s.loader.exec_module(v);return v
base=module('headlight_handoff_base',OLD/'headlights/verify_native_abi.py')
energy=module('headlight_handoff_oracle',OLD/'headlight-energy-research/verify_energy.py')
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE
import unicorn.arm64_const as arm

GEN=energy.GEN
REMOVE=energy.REMOVE
GLOBAL='_Z33_rwOpenGLLightsGlobalLightsEnable11RpLightFlag'
FLAGS='_ZN9EmuShader23ReevaluateLightingFlagsEb'
END=0x3f00000;STACK=0x3800000;POINT=0x3000000;SCALAR=0x3001000
ENGINE=0x3300000;WORLD=0x3310000;ENABLED=0x3320000
SUN=0x3108000;SUNFRAME=0x3208000
LIGHTS=[0x3100000+n*0x100 for n in range(3)]
FRAMES=[0x3200000+n*0x200 for n in range(3)]
SUNRGB=(.4,.3,.2)

def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}
def near(a,b):return abs(a-b)<=max(5e-6,abs(b)*5e-6)
def vector_near(actual,expected):return len(actual)==len(expected) and all(near(a,b)for a,b in zip(actual,expected))

CASES=[
 ('zero',[],0,False,3,1),
 ('point-quarter',[energy.light(5)],0,False,3,1),
 ('point-half',[energy.light(10)],0,False,3,1),
 ('point-threequarters',[energy.light(15)],0,False,3,1),
 ('at-origin',[energy.light(0)],0,False,3,1),
 ('beam-center',[energy.light(kind=1)],0,False,3,1),
 ('beam-away',[energy.light(kind=1,direction=(0,1,0))],0,False,3,1),
 ('beam-cone-boundary',[energy.light(kind=1,direction=(math.sqrt(.75),-.5,0))],0,False,3,1),
 ('outdoor-two-slot-selection',[energy.light(rgb=(.2,.1,.1)),energy.light(rgb=(.4,.2,.1)),energy.light(rgb=(.9,.6,.3))],0,False,3,1),
 ('indoor-three-slot-selection',[energy.light(rgb=(.2,.1,.1)),energy.light(rgb=(.4,.2,.1)),energy.light(rgb=(.9,.6,.3))],1,False,3,1),
 ('sun-plus-outdoor-two',[energy.light(rgb=(.3,.2,.1)),energy.light(rgb=(.8,.4,.2))],0,True,3,1),
 ('sun-plus-indoor-three-quality3',[energy.light(rgb=(.2,.1,.1)),energy.light(rgb=(.4,.2,.1)),energy.light(rgb=(.9,.6,.3))],1,True,3,1),
 ('sun-plus-indoor-three-quality0',[energy.light(rgb=(.2,.1,.1)),energy.light(rgb=(.4,.2,.1)),energy.light(rgb=(.9,.6,.3))],1,True,0,1),
 ('light-mask-zero',[energy.light(kind=1)],0,True,3,0)]

class VM:
 def __init__(self,data):
  self.u=Uc(UC_ARCH_ARM64,UC_MODE_ARM);self.u.mem_map(0,0x4000000);self.e=base.load(self.u,data,0)
  self.calls={};self.events=[];self.quality=3;self.tail=[]
  self.stubs={self.e.by_name[n]['address']:n for n in ('_Z14RwMatrixUpdateP11RwMatrixTag','_Z20RwFrameUpdateObjectsP7RwFrame','_Z22GetMobileEffectSettingv')}
  self.trace={self.e.by_name[n]['address']:n for n in (GEN,GLOBAL,FLAGS,'_Z13RpLightSetColorP7RpLightPK10RwRGBAReal') if n in self.e.by_name}
  for n in ('_Z15RpLightSetColorP7RpLightPK10RwRGBAReal','_Z13RwFrameGetLTMP7RwFrame','_Z13emu_glLightfvjjPKf','_Z12emu_glEnablej','_Z13emu_glDisablej','_Z8GetLightj','_Z22GetCurrentObjectMatrixv','_Z26AddAnExtraDirectionalLightP7RpWorldffffff'):
   self.trace[self.e.by_name[n]['address']]=n
  self.u.hook_add(UC_HOOK_CODE,self.hook)
 def qword(self,p):return struct.unpack('<Q',bytes(self.u.mem_read(p,8)))[0]
 def word(self,p):return struct.unpack('<I',bytes(self.u.mem_read(p,4)))[0]
 def p64(self,p,v):self.u.mem_write(p,struct.pack('<Q',v))
 def p32(self,p,v):self.u.mem_write(p,struct.pack('<I',v))
 def floats(self,p,n):return list(struct.unpack('<'+'f'*n,bytes(self.u.mem_read(p,n*4))))
 def symbol(self,n):return self.e.by_name[n]['address']
 def ret(self,value=0):self.u.reg_write(arm.UC_ARM64_REG_X0,value);self.u.reg_write(arm.UC_ARM64_REG_PC,self.u.reg_read(arm.UC_ARM64_REG_LR))
 def hook(self,u,pc,size,user):
  self.tail.append(hex(pc));self.tail=self.tail[-16:]
  assert pc!=0x3f01000,('Unexpected unresolved native external',hex(u.reg_read(arm.UC_ARM64_REG_LR)),self.tail)
  name=self.trace.get(pc)
  if name:
   self.calls[name]=self.calls.get(name,0)+1
   if name=='_Z13emu_glLightfvjjPKf':
    self.events.append({'native':'emu_glLightfv','slot':u.reg_read(arm.UC_ARM64_REG_X0)-0x4000,'parameter':hex(u.reg_read(arm.UC_ARM64_REG_X1)),
     'input':self.floats(u.reg_read(arm.UC_ARM64_REG_X2),4)})
  stub=self.stubs.get(pc)
  if stub=='_Z14RwMatrixUpdateP11RwMatrixTag':
   self.events.append({'stub':'RwMatrixUpdate','semantics':'Identity-root matrix flags left finite; no matrix arithmetic replaced.'});self.ret();return
  if stub=='_Z20RwFrameUpdateObjectsP7RwFrame':
   frame=u.reg_read(arm.UC_ARM64_REG_X0);assert frame in FRAMES+[SUNFRAME]
   self.u.mem_write(frame+0x60,bytes(self.u.mem_read(frame+0x20,64)))
   self.events.append({'stub':'RwFrameUpdateObjects','semantics':'Copy synthetic identity-root modelling matrix64bytes to LTM; no hierarchy/dirty-list/world execution.'});self.ret();return
  if stub=='_Z22GetMobileEffectSettingv':self.ret(self.quality);return
 def call(self,name,*args):
  self.u.mem_write(STACK-2048,bytes(4096));self.u.reg_write(arm.UC_ARM64_REG_SP,STACK)
  for n,value in enumerate(args):self.u.reg_write(getattr(arm,'UC_ARM64_REG_X'+str(n)),value)
  self.u.reg_write(arm.UC_ARM64_REG_LR,END)
  self.u.emu_start(self.symbol(name),END,count=200000)
  assert self.u.reg_read(arm.UC_ARM64_REG_PC)==END,('Instruction budget',name,self.tail)
  return self.u.reg_read(arm.UC_ARM64_REG_X0)
 def setup(self,lights,area,sun,quality):
  self.calls={};self.events=[];self.quality=quality
  self.p64(self.symbol('Scene'),WORLD);self.p64(self.symbol('RwEngineInstance'),ENGINE);self.p64(ENGINE+8,WORLD)
  # Native GetCurrentObjectMatrix remains executed, with its native stack index0.
  matrix=self.qword(0x84e140);self.u.mem_write(matrix,struct.pack('<16f',*(1. if n in (0,5,10,15)else 0. for n in range(16))))
  self.p32(matrix+0x220,0)
  self.p64(0x89b310,ENABLED);self.u.mem_write(ENABLED,bytes(32))
  self.u.mem_write(self.symbol('EmulatorLights'),bytes(8*108))
  self.p32(self.symbol('curShaderStateFlags'),0x62)
  self.p32(self.symbol('_ZN5CGame8currAreaE'),area);self.p32(self.symbol('NumExtraDirLightsInWorld'),0)
  self.u.mem_write(self.symbol('LightStrengths'),bytes(12))
  self.u.mem_write(self.symbol('_rwOpenGLOpaqueBlack'),struct.pack('<4f',0,0,0,1))
  all_lights=[SUN]+LIGHTS;frames=[SUNFRAME]+FRAMES
  for n,(light,frame)in enumerate(zip(all_lights,frames)):
   self.u.mem_write(light,bytes(0x100));self.u.mem_write(frame,bytes(0x200))
   self.u.mem_write(light+1,bytes([1]));self.p64(light+8,frame);self.p64(frame+0xc0,frame)
   rw=bytearray(64)
   for off,value in ((0,1.),(20,1.),(40,1.)):struct.pack_into('<f',rw,off,value)
   self.u.mem_write(frame+0x20,bytes(rw));self.u.mem_write(frame+0x60,bytes(rw))
   if n:
    self.p64(self.symbol('pExtraDirectionals')+(n-1)*8,light)
   else:
    self.u.mem_write(light+0x62,b'\1');self.u.mem_write(light+2,bytes([int(sun)]))
    self.u.mem_write(light+0x2c,struct.pack('<4f',*SUNRGB,1))
  sentinel=WORLD+0x60;links=[p+0x50 for p in all_lights]
  self.p64(sentinel,links[0]);self.p64(sentinel+8,links[-1])
  for n,link in enumerate(links):
   self.p64(link,links[n+1] if n+1<len(links)else sentinel)
   self.p64(link+8,links[n-1] if n else sentinel)
  array=self.e.by_name['_ZN12CPointLights7aLightsE'];assert array['size']==56*32
  self.u.mem_write(array['address'],bytes(array['size']));self.p32(self.symbol('_ZN12CPointLights9NumLightsE'),len(lights))
  for n,l in enumerate(lights):
   b=bytearray(56);struct.pack_into('<10f',b,0,*l['position'],*l['direction'],l['radius'],*l['rgb']);struct.pack_into('<Q',b,40,l['owner']);b[48]=l['kind']
   self.u.mem_write(array['address']+n*56,bytes(b))
  self.u.mem_write(POINT,bytes(12));self.u.mem_write(SCALAR,struct.pack('<f',.125))
 def emu(self,index):
  p=self.call('_Z8GetLightj',index)
  return {'index':index,'enabled':bool(bytes(self.u.mem_read(p,1))[0]),'dirty':bool(bytes(self.u.mem_read(p+1,1))[0]),
   'ambient':self.floats(p+4,4),'diffuse':self.floats(p+0x14,4),'position':self.floats(p+0x34,4),'spotCutoff':self.floats(p+0x58,1)[0]}

def main():
 target=OUT/'handoff-proof.json';assert not target.exists()
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:data=z.read('lib/arm64-v8a/libGame.so')
 assert sha(data)=='89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'
 vm=VM(data);rows=[]
 try:
  for label,lights,area,sun,quality,mask in CASES:
   vm.setup(lights,area,sun,quality)
   total,anti,slots=energy.oracle(lights,area)
   vm.call(GEN,POINT,SCALAR,energy.ENTITY)
   count=vm.word(vm.symbol('NumExtraDirLightsInWorld'));assert count==len(slots),(label,'generatedCount',count,slots)
   rw=[{'slot':n,'rgb':vm.floats(LIGHTS[n]+0x2c,3),'frameAt':vm.floats(FRAMES[n]+0x40,3)}for n in range(count)]
   for n,slot in enumerate(slots):
    assert vector_near(rw[n]['rgb'],slot['rgb']) and vector_near(rw[n]['frameAt'],slot['direction']),(label,'RW oracle',rw,slots)
   returned=vm.call(GLOBAL,mask)
   emu=[vm.emu(n)for n in range(8)];active=[v for v in emu if v['enabled']]
   expected_active=([0]if sun else[])+list(range(1,1+len(slots))) if mask else[]
   assert [v['index']for v in active]==expected_active,(label,'active',active,expected_active)
   for item in active:
    index=item['index'];rgb=SUNRGB if index==0 else slots[index-1]['rgb']
    direction=[0,0,-1] if index==0 else [-v for v in slots[index-1]['direction']]
    assert vector_near(item['diffuse'][:3],[1.5*v for v in rgb]),(label,'nativeDiffuseScale',item,rgb)
    assert vector_near(item['position'],direction+[0.]),(label,'nativeDirection',item,direction)
   vm.call(FLAGS,1);flags=vm.word(vm.symbol('curShaderStateFlags'))
   selected=expected_active[:(3 if quality>=1 else 2)]
   expected_flags=(0x2000 if len(selected)>=1 else 0)|(0x4000 if len(selected)>=2 else 0)|(0x8000 if len(selected)>=3 else 0)
   assert flags&0xe000==expected_flags,(label,'flags',hex(flags),hex(expected_flags))
   bytype=[vm.call('_Z14GetLightByType12EmuLightTypej',0,n)for n in range(len(selected))]
   assert bytype==[vm.symbol('EmulatorLights')+108*n for n in selected]
   events=list(vm.events);native_counts=dict(vm.calls)
   vm.call(REMOVE);vm.call(GLOBAL,mask);vm.call(FLAGS,1)
   after=[vm.emu(n)['index']for n in range(8)if vm.emu(n)['enabled']]
   assert after==([0]if sun and mask else[]),(label,'cleanup',after)
   rows.append({'name':label,'nativeGeneratedRWCount':count,'RW':rw,'activeEmuLights':active,
    'flags':hex(flags),'directionalMask':hex(expected_flags),'selectedNativeTypeIndexSlots':selected,
    'qualityControlled':quality,'areaControlled':area,'lightMask':mask,'nativeCalls':native_counts,
    'stubAndEmuInputEvents':events,'removeAndRewalkKeptOnlySun':True,'passed':True})
   print(label,'PASS RW',count,'Emu',len(active),'shader',len(selected),flush=True)
 except Exception as error:
  failure={'status':'failed','completedCases':rows,'currentCase':label,'error':str(error),
   'nativePC':hex(vm.u.reg_read(arm.UC_ARM64_REG_PC)),'recentPC':vm.tail,'events':vm.events,'nativeCalls':vm.calls}
  (OUT/'attempt-failure.json').write_text(json.dumps(failure,indent=2)+'\n','utf8')
  raise
 source={p.relative_to(W).as_posix():sha(p.read_bytes())for p in (Path(__file__).resolve(),OLD/'headlights/verify_native_abi.py',OLD/'headlight-energy-research/verify_energy.py')}
 report={'schema':'rrp-native-RW-world-to-EmuLight-handoff-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),
  'scope':'Actual ARM64 native Generate/AddExtra -> synthetic RW world directional list traversal -> emu_glLightfv/GetLight -> ReevaluateLightingFlags/type indices in one bounded VM.',
  'sourceBinding':source,'GameSHA256':sha(data),'GameEntrySource':'outputs/RUSSIA-RP-2.4.3.apk!lib/arm64-v8a/libGame.so',
  'artifactBinding':{'priorNativeStaticProof':bind(OLD/'headlight-energy-research/energy-static-proof.json'),'nativeSliceInspection':bind(OUT/'native-slices.json')},
  'cases':rows,'caseCount':len(rows),'VMMapBytes':0x4000000,'singleVMReused':True,'instructionBudgetPerCall':200000,
  'nativeBoundaryObserved':['GenerateLightsAffectingObject','AddAnExtraDirectionalLight','RpLightSetColor','_rwOpenGLLightsGlobalLightsEnable',
   'RwFrameGetLTM','GetCurrentObjectMatrix','emu_glLightfv','emu_glLightf','emu_glEnable/Disable','GetLight','ReevaluateLightingFlags','GetLightByType'],
  'explicitStubs':{'RwMatrixUpdate':'Finite identity-root update; native generated matrix components retained.',
   'RwFrameUpdateObjects':'Synthetic identity-root model-to-LTM64byte copy; no hierarchy/sync scheduler.',
   'GetMobileEffectSetting':'Controlled quality0 or3.'},
  'observations':['Native world list propagates selected RW RGB into EmuLight diffuse RGB with existing1.5 multiplier; direction is negated from RW frame at-vector and retains directional w=0.',
   'Outdoor2/indoor3 generated slots are distinct from final shader selection cap2/3; an enabled primary sun consumes one shader directional index.',
   'Zero distance/cone rejection/zero list mask and native Remove+rewalk controls suppress the expected extra active light transport.'],
  'actualGame':False,'hooksInstalled':0,'actualEGLGL':False,'actualUniformQueueTransport':False,'physicalPhone':False,
  'limits':['Synthetic RW world/engine/light/frame structures and identity object matrix are seeded; no live camera, world, hierarchy, LOS, lifetime or concurrency execution.',
   'One pinned ARM64 ABI only. Earlier isolated ARM32 proofs are not promoted to combined ARM32 coverage.',
   'This closes only the RW-world-to-EmuLight/flags boundary. EmuShader::Select, RQ uniform payload and GL uniform consumer are not executed here.',
   'No new light source, hook, APK/runtime change, physical driver behavior, image/FPS or true per-fragment positional cone claim.']}
 assert all(sha((W/p).read_bytes())==v for p,v in source.items())
 target.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'status':'passed','report':bind(target),'cases':len(rows)}),flush=True)

if __name__=='__main__':main()
