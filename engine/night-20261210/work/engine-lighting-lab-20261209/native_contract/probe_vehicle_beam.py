"""Bounded pinned Game caller/producer/raw-record/Generate contract, no hooks.

Only the existing three RenderWare update/color boundaries are stubs. Caller
prefix/suffix entry state is synthetic; full vehicle/light/scene decisions are
not executed. Historical38energy scenarios are referenced, not rerun here.
"""
from pathlib import Path
from datetime import datetime,timezone
import gc,hashlib,importlib.util,json,math,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;W=ROOT.parents[1]
LOADER=W/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py'
s=importlib.util.spec_from_file_location('rrp_v4_native_loader',LOADER);native=importlib.util.module_from_spec(s);s.loader.exec_module(native)
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB,UC_HOOK_CODE
import unicorn.arm64_const as arm64
import unicorn.arm_const as arm32
ADD='_ZN12CPointLights8AddLightEh7CVectorS0_ffffhbP7CEntity';GEN='_ZN12CPointLights29GenerateLightsAffectingObjectEPK7CVectorPfP7CEntity';LIGHTS='_ZN8CVehicle15DoVehicleLightsER7CMatrixj';PRE='_ZN11CAutomobile9PreRenderEv'
END=0x3f00000;STACK=0x3800000;ENTITY=0x3000000;MATRIX=0x3010000;CAMATRIX=0x3020000;POINT=0x3040000;TOTAL=0x3041000
PINS={'arm64-v8a':'89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942','armeabi-v7a':'f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17'}
def sha(b):return hashlib.sha256(b).hexdigest()
def near(a,b):return abs(a-b)<=max(4.e-6,abs(b)*4.e-6)
def unit(v):
 n=math.sqrt(sum(x*x for x in v));return [x/n for x in v]
CASES=[
 {'name':'front-axis-forward','axis':[0,1,0],'offset':[0,10,0]},
 {'name':'rotated-forward-x','axis':[1,0,0],'offset':[10,0,0]},
 {'name':'rotated-forward-3D','axis':[.6,0,.8],'offset':[6,0,8]},
 {'name':'right45','axis':[0,1,0],'offset':[math.sqrt(.5)*10,math.sqrt(.5)*10,0]},
 {'name':'left45','axis':[0,1,0],'offset':[-math.sqrt(.5)*10,math.sqrt(.5)*10,0]},
 {'name':'native-outer-cos05','axis':[math.sqrt(.75),.5,0],'offset':[0,10,0]},
 {'name':'just-inside-native-cone','axis':[math.sqrt(1-.5001**2),.5001,0],'offset':[0,10,0]},
 {'name':'just-outside-native-cone','axis':[math.sqrt(1-.4999**2),.4999,0],'offset':[0,10,0]},
 {'name':'cosine075','axis':[math.sqrt(1-.75**2),.75,0],'offset':[0,10,0]},
 {'name':'cosine09','axis':[math.sqrt(1-.9**2),.9,0],'offset':[0,10,0]},
 {'name':'behind-beam','axis':[0,1,0],'offset':[0,-10,0]},
 {'name':'near-radius','axis':[0,1,0],'offset':[0,19,0]},
 {'name':'at-radius','axis':[0,1,0],'offset':[0,20,0]},
 {'name':'outside-radius','axis':[0,1,0],'offset':[0,21,0]},
 {'name':'near-source','axis':[0,1,0],'offset':[0,2,0]},
 {'name':'coincident-source','axis':[0,1,0],'offset':[0,0,0]},
 {'name':'translated-world','axis':[.6,.8,0],'offset':[6,8,0],'source':[1000,-750,60]},
 {'name':'camera-position-change','axis':[0,1,0],'offset':[0,10,0],'cameraOffset':[3,4,0]},
 {'name':'camera-rotation-no-axis-change','axis':[0,1,0],'offset':[0,10,0],'cameraMatrix':True},
 {'name':'camera-fade30','axis':[0,1,0],'offset':[0,10,0],'cameraOffset':[0,0,30]},
 {'name':'camera-cull35','axis':[0,1,0],'offset':[0,10,0],'cameraOffset':[0,0,35]},
 {'name':'nonunit-axis-not-normalized-native','axis':[0,2,0],'offset':[0,10,0]},
 {'name':'NULL-owner-equals-NULL-target-bypass','axis':[0,1,0],'offset':[0,-10,0],'target':0},
]
class VM:
 def __init__(self,raw,abi):
  self.abi=abi;self.is64=abi=='arm64-v8a';self.bits=64 if self.is64 else 32;self.u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if self.is64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB);self.u.mem_map(0,0x4000000);self.e=native.load(self.u,raw,0)
  self.regs=arm64 if self.is64 else arm32;self.LR=arm64.UC_ARM64_REG_X30 if self.is64 else arm32.UC_ARM_REG_LR;self.PC=arm64.UC_ARM64_REG_PC if self.is64 else arm32.UC_ARM_REG_PC;self.SP=arm64.UC_ARM64_REG_SP if self.is64 else arm32.UC_ARM_REG_SP
  if not self.is64:self.u.reg_write(arm32.UC_ARM_REG_C1_C0_2,0xf<<20);self.u.reg_write(arm32.UC_ARM_REG_FPEXC,0x40000000)
  self.camera=self.e.by_name['TheCamera']['address'];self.array=self.e.by_name['_ZN12CPointLights7aLightsE']['address'];self.counter=self.e.by_name['_ZN12CPointLights9NumLightsE']['address'];self.size=56 if self.is64 else 48;assert self.e.by_name['_ZN12CPointLights7aLightsE']['size']==self.size*32
  self.ptr='<Q'if self.is64 else'<I';self.width=8 if self.is64 else 4;self.phase='setup';self.colors={};self.events=[];self.addCalls=0;self.caller=None
  self.stubs={self.e.by_name[n]['address']&~1:n for n in('_Z15RpLightSetColorP7RpLightPK10RwRGBAReal','_Z14RwMatrixUpdateP11RwMatrixTag','_Z20RwFrameUpdateObjectsP7RwFrame')};self.u.hook_add(UC_HOOK_CODE,self.hook)
 def reg(self,n):return getattr(self.regs,('UC_ARM64_REG_X'if self.is64 else'UC_ARM_REG_R')+str(n))
 def putptr(self,p,v):self.u.mem_write(p,struct.pack(self.ptr,v))
 def hook(self,u,pc,size,user):
  if pc==0x3f01000 or pc==0:raise AssertionError(('unmodeled boundary',self.abi,self.phase,hex(pc)))
  if pc==(self.e.by_name[LIGHTS]['address']&~1)and self.phase=='caller-prefix':
   self.caller={'self':u.reg_read(self.reg(0)),'CMatrixArgument':u.reg_read(self.reg(1)),'flags':u.reg_read(self.reg(2)),'nativeLR':hex(u.reg_read(self.LR))};u.emu_stop();return
  if pc==(self.e.by_name[ADD]['address']&~1):self.addCalls+=1
  if pc not in self.stubs:return
  name=self.stubs[pc]
  if name.startswith('_Z15RpLightSetColor'):
   p=u.reg_read(self.reg(0));self.colors[p]=list(struct.unpack('<3f',bytes(u.mem_read(u.reg_read(self.reg(1)),12))))
  self.events.append(name);u.reg_write(self.PC,u.reg_read(self.LR))
 def prepare_regs(self):
  if not self.is64:self.u.reg_write(arm32.UC_ARM_REG_CPSR,0x30)
  self.u.reg_write(self.SP,STACK);self.u.reg_write(self.LR,END|int(not self.is64))
 def execute(self,start,stop=END,count=20000):
  self.u.emu_start(start|int(not self.is64),stop,count=count);assert self.u.reg_read(self.PC)==stop,(self.abi,self.phase,hex(self.u.reg_read(self.PC)))
 def call(self,name,*args):
  self.prepare_regs()
  for i,v in enumerate(args):self.u.reg_write(self.reg(i),v)
  self.execute(self.e.by_name[name]['address']&~1)
 def caller_probe(self):
  self.phase='caller-prefix';self.u.mem_write(ENTITY,bytes(0x100));self.u.mem_write(STACK,bytes(0x100));self.putptr(ENTITY+(0x18 if self.is64 else 0x14),MATRIX);self.prepare_regs()
  if self.is64:self.u.reg_write(arm64.UC_ARM64_REG_X19,ENTITY);start=0x67b284
  else:self.u.mem_write(ENTITY+0x26,struct.pack('<h',411));self.putptr(STACK+0x60,ENTITY);start=0x55aa22
  self.u.emu_start(start|int(not self.is64),END,count=100);assert self.caller and self.caller['self']==ENTITY and self.caller['CMatrixArgument']==MATRIX and self.caller['flags']==3
  return self.caller
 def run(self,case):
  u=self.u;source=case.get('source',[100,200,30]);axis=case['axis'];camera=[a+b for a,b in zip(source,case.get('cameraOffset',[0,0,0]))]
  u.mem_write(ENTITY,bytes(0x100));u.mem_write(MATRIX,bytes(0x50));u.mem_write(CAMATRIX,bytes(0x50));u.mem_write(self.camera,bytes(0x40));u.mem_write(STACK,bytes(0x100));u.mem_write(self.counter,bytes(4));u.mem_write(self.array,bytes(self.size*32))
  self.putptr(ENTITY+(0x18 if self.is64 else 0x14),MATRIX);u.mem_write(ENTITY+(8 if self.is64 else 4),struct.pack('<3f',*source));u.mem_write(MATRIX+0x30,struct.pack('<3f',*source));u.mem_write(MATRIX+0x10,struct.pack('<3f',*axis))
  u.mem_write(self.camera+(8 if self.is64 else 4),struct.pack('<3f',*camera))
  if case.get('cameraMatrix'):
   self.putptr(self.camera+(0x18 if self.is64 else 0x14),CAMATRIX);u.mem_write(CAMATRIX+0x30,struct.pack('<3f',*camera));u.mem_write(CAMATRIX+0x10,struct.pack('<3f',1,0,0))
  self.phase='vehicle-front-suffix';self.addCalls=0;self.prepare_regs()
  if self.is64:u.reg_write(arm64.UC_ARM64_REG_X19,ENTITY);u.reg_write(arm64.UC_ARM64_REG_X20,MATRIX);start,stop=0x6b5664,0x6b5708
  else:u.reg_write(arm32.UC_ARM_REG_R4,ENTITY);self.putptr(STACK+0x40,MATRIX);start,stop=0x5915f2,0x5916ae
  self.execute(start,stop);assert self.addCalls==1;count=struct.unpack('<I',bytes(u.mem_read(self.counter,4)))[0]
  camDistance=math.dist(source,camera);accepted=camDistance<35;assert count==int(accepted)
  raw=None
  if accepted:
   b=bytes(u.mem_read(self.array,self.size));v=struct.unpack_from('<10f',b);owner=struct.unpack_from(self.ptr,b,40)[0];kind=b[48 if self.is64 else 44];fade=1. if camDistance<26.25 else 1.-4*(camDistance/35.-.75)
   assert all(near(a,b)for a,b in zip(v[:3],source))and all(near(a,b)for a,b in zip(v[3:6],axis))and v[6]==20 and owner==0 and kind==1 and all(near(c,fade)for c in v[7:])
   raw={'position':list(v[:3]),'beamDirection':list(v[3:6]),'radius':v[6],'RGB':list(v[7:]),'owner':owner,'kind':kind,'recordBytes':b.hex(),'cameraFade':fade}
  self.colors={};self.events=[];self.phase='native-Generate'
  self.putptr(self.e.by_name['Scene']['address'],0x3300000);u.mem_write(self.e.by_name['_ZN5CGame8currAreaE']['address'],bytes(4));u.mem_write(self.e.by_name['NumExtraDirLightsInWorld']['address'],bytes(4));u.mem_write(self.e.by_name['LightStrengths']['address'],bytes(12))
  lights=[0x3100000+n*0x100 for n in range(3)];frames=[0x3200000+n*0x200 for n in range(3)]
  for n,(lp,fp)in enumerate(zip(lights,frames)):
   u.mem_write(lp,bytes(0x80));u.mem_write(fp,bytes(0x100));self.putptr(lp+(8 if self.is64 else 4),fp);self.putptr(self.e.by_name['pExtraDirectionals']['address']+n*self.width,lp)
  point=[a+b for a,b in zip(source,case['offset'])];u.mem_write(POINT,struct.pack('<3f',*point));u.mem_write(TOTAL,struct.pack('<f',.125));target=case.get('target',0x3050000);self.call(GEN,POINT,TOTAL,target)
  total=struct.unpack('<f',bytes(u.mem_read(TOTAL,4)))[0];selected=struct.unpack('<I',bytes(u.mem_read(self.e.by_name['NumExtraDirLightsInWorld']['address'],4)))[0];expectedTotal=.125;power=0.;cone=None;direction=None
  if raw:
   actualPoint=struct.unpack('<3f',bytes(u.mem_read(POINT,12)));toward=[a-b for a,b in zip(raw['position'],actualPoint)];distance=math.sqrt(sum(x*x for x in toward))
   if distance<raw['radius']and all(abs(x)<raw['radius']for x in toward):
    q=distance/raw['radius'];expectedTotal+=(1-q)*sum(raw['RGB'])/3
    if distance:
     direction=[x/distance for x in toward];cone=1. if raw['owner']==target else max(2*(-.5-sum(a*b for a,b in zip(direction,raw['beamDirection']))),0);power=(1-q)**2*cone
  assert near(total,expectedTotal)and selected==int(power>0),(self.abi,case['name'],total,expectedTotal,selected,power)
  actualRGB=None;frameAt=None
  if selected:
   actualRGB=self.colors[lights[0]];frameAt=list(struct.unpack('<3f',bytes(u.mem_read(frames[0]+(0x40 if self.is64 else 0x30),12))))
   assert all(near(a,power*b)for a,b in zip(actualRGB,raw['RGB']))and all(near(a,-b)for a,b in zip(frameAt,direction))
  return {'name':case['name'],'input':case,'cameraPosition':camera,'rawRecordBeforeObjectAttenuation':raw,'targetEntity':target,'nativeScalarLighting':total,'analyticScalar':expectedTotal,'nativeSelectedCount':selected,'nativeDirectionalRGB':actualRGB,'nativeRWFrameAtDirection':frameAt,'nativeConeFactor':cone,'nativeRadialTimesCone':power,'RenderWareBoundaries':self.events,'passed':True}
def main():
 spot=ROOT/'spot-prototype-v4-manifest.json';spotRaw=spot.read_bytes();old=W/'work/engine-upgrade-20261208/lighting/headlight-energy-research/energy-vm-proof.json';oldRaw=old.read_bytes();oldProof=json.loads(oldRaw);assert oldProof['passed']and sum(v['caseCount']for v in oldProof['ABIs'].values())==38
 result={'schema':'rrp-native-kind1-vehicle-beam-contract-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-bounded-producer-and-raw-record-contract-OFF','spotManifestSHA256':sha(spotRaw),'historical38GenerateCases':{'path':old.relative_to(W).as_posix(),'sha256':sha(oldRaw),'rerun':False},'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in(Path(__file__),LOADER,ROOT/'AGENTS.md')},'ABIs':{},'actualGame':False,'GLDriver':False,'hooksInstalled':0,'MPStartupOrPatchesExecuted':False,'VMMapBytes':0x4000000,'externalStubs':['RpLightSetColor','RwMatrixUpdate','RwFrameUpdateObjects'],'limits':['CAutomobile caller slice and selected vehicle-light suffix start from explicitly synthetic valid entry state; full vehicle visibility/day/state decisions and matrix allocation are not run.','Only the pinned Game native branch is qualified; existing MP/startup/foreign native patches could affect a live route and are not executed.','Front source is entity translation and one shared forward axis, not proof of two lamp dummy positions or all vehicle/light types.','Native world units mean shared CMatrix/source/object/camera coordinates, not an independently calibrated physical metre.','New4V4spot uniforms still have no native IDs/cache/queue transport or per-object lifetime/ownership proof.']}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.4.apk')as z:
  for abi,pin in PINS.items():
   data=z.read('lib/'+abi+'/libGame.so');assert sha(data)==pin==oldProof['ABIs'][abi]['GameSHA256'];vm=VM(data,abi);caller=vm.caller_probe();rows=[vm.run(c)for c in CASES]
   result['ABIs'][abi]={'GameSHA256':pin,'callerPrefix':caller,'recordLayout':{'stride':vm.size,'positionOffset':0,'beamDirectionOffset':12,'radiusOffset':24,'RGBOffset':28,'ownerOffset':40,'ownerPointerBytes':vm.width,'kindOffset':48 if vm.is64 else 44,'explicitAngleFieldsObserved':False},'caseCount':len(rows),'cases':rows,'nativeBodies':{n:{'address':hex(vm.e.by_name[n]['address']),'bytes':vm.e.by_name[n]['size'],'sha256':sha(vm.e.bytes(vm.e.by_name[n]['address'],vm.e.by_name[n]['size']))}for n in(ADD,GEN,LIGHTS,PRE)},'passed':True};del vm;gc.collect()
 result['caseCount']=sum(v['caseCount']for v in result['ABIs'].values());result['passed']=True;assert spot.read_bytes()==spotRaw
 p=OUT/'vehicle-beam-contract.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':True,'nativeCases':result['caseCount'],'ABIs':2,'reportSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
