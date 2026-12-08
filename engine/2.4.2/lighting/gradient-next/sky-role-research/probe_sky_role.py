"""Finite native sky/Im3D/emulator shader-flag probe, no runtime changes.
Rx bookkeeping, allocator, world/math boundaries are explicitly controlled.
No GL driver, OS threads, actual camera/player or native startup is executed.
"""
from pathlib import Path
import gc,hashlib,importlib.util,json,math,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[4];OLD=WS/'work/engine-upgrade-20261208'
spec=importlib.util.spec_from_file_location('rrp_sky_role_vm',OLD/'lighting/headlights/verify_native_abi.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from unicorn import UC_HOOK_CODE
END=0x3f00000;STACK=0x3800000;ENGINE=0x2000000;PARAMS=0x2200000;PED=0x2100000
OPEN='_Z11_rwIm3DOpenPvii';SKY='_ZN7CClouds14RenderSkyPolysEv';BUILD='_ZN8RQShader11BuildSourceEjPPKcS2_'
SET='_Z16RwRenderStateSet13RwRenderStatePv';DEVICE_SET='_Z23_rwOpenGLSetRenderState13RwRenderStatePv'
def sha(b):return hashlib.sha256(b).hexdigest()
class VM:
 def __init__(self,data,abi):
  self.is64=abi=='arm64-v8a';self.abi=abi
  self.u=base.Uc(base.UC_ARCH_ARM64,base.UC_MODE_ARM)if self.is64 else base.Uc(base.UC_ARCH_ARM,base.UC_MODE_THUMB)
  self.u.mem_map(0,0x4000000);self.e=base.load(self.u,data,0);self.ptr=8 if self.is64 else 4;self.fmt='<Q'if self.is64 else'<I'
  self.regs=[getattr(base.a64,'UC_ARM64_REG_X'+str(n))for n in range(8)]if self.is64 else[getattr(base.a32,'UC_ARM_REG_R'+str(n))for n in range(4)]
  self.lr=base.a64.UC_ARM64_REG_X30 if self.is64 else base.a32.UC_ARM_REG_LR;self.pc=base.a64.UC_ARM64_REG_PC if self.is64 else base.a32.UC_ARM_REG_PC;self.sp=base.a64.UC_ARM64_REG_SP if self.is64 else base.a32.UC_ARM_REG_SP
  if not self.is64:self.u.reg_write(base.a32.UC_ARM_REG_C1_C0_2,0xf<<20);self.u.reg_write(base.a32.UC_ARM_REG_FPEXC,0x40000000)
  self.heap=0x2800000;self.events=[];self.pipeline={};self.captured=None;self.boundaries={};self.relocations={}
  for s in self.e.symbols:
   if s['name']and s['section']:self.boundaries[s['address']&~1]=s['name']
  for section in self.e.sections:
   if section['type']not in(4,9):continue
   for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
    slot,info=struct.unpack_from('<QQ'if self.is64 else'<II',data,off);index=info>>(32 if self.is64 else 8)
    if index>=len(self.e.symbols):continue
    s=self.e.symbols[index];self.relocations[slot]=s['name']
    if not s['section']and s['name']:
     target=0x3e00000+index*16;self.boundaries[target]=s['name'];self.u.mem_write(slot,struct.pack(self.fmt,target))
  self.hookHandle=self.u.hook_add(UC_HOOK_CODE,self.hook)
 def pointer(self,p,v=None):
  if v is not None:self.u.mem_write(p,struct.pack(self.fmt,v))
  return struct.unpack(self.fmt,self.u.mem_read(p,self.ptr))[0]
 def alloc(self,n):
  assert 0<=n<=2*1024*1024,n
  p=self.heap;self.heap+=(max(n,16)+15)&~15;assert self.heap<0x3400000;self.u.mem_write(p,bytes(max(n,16)));return p
 def ret(self,v=0):self.u.reg_write(self.regs[0],v);self.u.reg_write(self.pc,self.u.reg_read(self.lr))
 def cstring(self,p):return bytes(self.u.mem_read(p,256)).split(b'\0')[0].decode('ascii')
 def hook(self,u,pc,size,user):
  if pc==END:u.emu_stop();return
  name=self.boundaries.get(pc);args=[u.reg_read(r)for r in self.regs];lr=u.reg_read(self.lr)
  if name==BUILD:
   self.captured=args[0]&0xffffffff;self.events.append({'boundary':name,'flags':hex(self.captured),'nativeLR':hex(lr)});u.emu_stop();return
  if name in(OPEN,SKY,'_ZN13CBrightLights23RenderOutGeometryBufferEv','_Z15RwIm3DTransformP18RxObjSpace3DVertexjP11RwMatrixTagj','_Z28RwIm3DRenderIndexedPrimitive15RwPrimitiveTypePti','_ZN9EmuShader12AssignShaderEb'):
   self.events.append({'native':name,'args':args[:4],'LR':hex(lr),'flags':hex(struct.unpack('<I',u.mem_read(self.e.by_name['curShaderStateFlags']['address'],4))[0])})
  if name==SET:self.events.append({'native':name,'state':args[0],'value':args[1],'LR':hex(lr)})
  if name=='_ZN13CBrightLights23RenderOutGeometryBufferEv':
   count=struct.unpack('<I',u.mem_read(self.e.by_name['TempBufferVerticesStored']['address'],4))[0];indices=struct.unpack('<I',u.mem_read(self.e.by_name['TempBufferIndicesStored']['address'],4))[0];assert 0<count<=100 and 0<indices<=150
   raw=bytes(u.mem_read(self.e.by_name['TempVertexBuffer']['address'],count*36));self.events.append({'nativeSkyBuffer':{'vertices':count,'indices':indices,'recordBytes':36,'sha256':sha(raw),'firstFour':[{'position':list(struct.unpack_from('<3f',raw,n*36)),'RGBA':list(raw[n*36+24:n*36+28])}for n in range(min(count,4))]}})
  if name=='_Z16RxPipelineCreatev':
   p=self.alloc(256);self.pipeline[p]={};self.events.append({'stub':name,'pipeline':hex(p)});self.ret(p)
  elif name=='_Z14RxPipelineLockP10RxPipeline':assert args[0]in self.pipeline;self.ret(args[0])
  elif name=='_Z23RxLockedPipeAddFragmentP10RxPipelinePjP16RxNodeDefinitionz':
   assert args[0]in self.pipeline and args[3]==0
   node=args[2];self.pipeline[args[0]]={'node':node,'body':self.pointer(node+self.ptr),'name':self.cstring(self.pointer(node))};self.events.append({'stub':name,'pipeline':hex(args[0]),**self.pipeline[args[0]]});self.ret(args[0])
  elif name=='_Z18RxLockedPipeUnlockP10RxPipeline':assert args[0]in self.pipeline;self.ret(args[0])
  elif name=='_Z17RxPipelineExecuteP10RxPipelinePvi':
   assert args[0]in self.pipeline,(name,args[:3])
   node=self.pipeline[args[0]];self.pointer(PARAMS,args[1]);self.events.append({'stub':name,'pipeline':hex(args[0]),'nativeNode':node['name'],'data':hex(args[1]),'reset':args[2]});u.reg_write(self.regs[0],0);u.reg_write(self.regs[1],PARAMS);u.reg_write(self.pc,node['body'])
  elif name in('malloc','_Znwm','_Znwj','_Znam','_Znaj'):
   self.events.append({'stub':name,'bytes':args[0]});self.ret(self.alloc(args[0]))
  elif name in('free','_ZdlPv','_ZdaPv'):self.events.append({'stub':name});self.ret()
  elif name=='memset':assert args[2]<=2*1024*1024;u.mem_write(args[0],bytes([args[1]&255])*args[2]);self.ret(args[0])
  elif name in('memcpy','memmove','__aeabi_memcpy','__aeabi_memcpy4','__aeabi_memcpy8'):assert args[2]<=2*1024*1024;u.mem_write(args[0],bytes(u.mem_read(args[1],args[2])));self.ret(args[0])
  elif name=='strchr':
   text=bytes(u.mem_read(args[0],65536)).split(b'\0')[0];assert len(text)<65536
   index=text.find(bytes([args[1]&255]));self.events.append({'stub':name,'char':args[1]&255,'inputBytes':len(text),'nativeLR':hex(lr)});self.ret(0 if index<0 else args[0]+index)
  elif name in('strcpy','strlen','strcmp','strncmp'):
   left=bytes(u.mem_read(args[0],65536)).split(b'\0')[0];assert len(left)<65536
   if name=='strcpy':
    right=bytes(u.mem_read(args[1],65536)).split(b'\0')[0];assert len(right)<65536;u.mem_write(args[0],right+b'\0');self.ret(args[0])
   elif name=='strlen':self.ret(len(left))
   else:
    right=bytes(u.mem_read(args[1],65536)).split(b'\0')[0];assert len(right)<65536
    if name=='strncmp':assert args[2]<=65536;left=left[:args[2]];right=right[:args[2]]
    self.ret((int(left>right)-int(left<right))&0xffffffff)
  elif name=='_Z13FindPlayerPedi':self.events.append({'stub':name,'playerID':args[0]});self.ret(PED)
  elif name in('_Z17FindPlayerVehicleib','_ZNK16CPedIntelligence11GetTaskSwimEv','_ZNK16CPedIntelligence14GetTaskJetPackEv'):self.events.append({'stub':name});self.ret(0)
  elif name in('sinf','cosf','sqrtf'):
   bits=u.reg_read(base.a64.UC_ARM64_REG_S0)if self.is64 else args[0];value=struct.unpack('<f',struct.pack('<I',bits))[0];result={'sinf':math.sin,'cosf':math.cos,'sqrtf':math.sqrt}[name](value);encoded=struct.unpack('<I',struct.pack('<f',result))[0];self.events.append({'stub':name,'input':value,'output':result})
   if self.is64:u.reg_write(base.a64.UC_ARM64_REG_S0,encoded)
   else:u.reg_write(self.regs[0],encoded)
   u.reg_write(self.pc,lr)
  elif name=='_Z22GetMobileEffectSettingv':self.events.append({'stub':name,'value':3});self.ret(3)
  elif name in('__aeabi_idiv','__aeabi_uidiv'):
   x,y=args[0]&0xffffffff,args[1]&0xffffffff
   if name=='__aeabi_idiv':x=struct.unpack('<i',struct.pack('<I',x))[0];y=struct.unpack('<i',struct.pack('<I',y))[0]
   assert y!=0;self.events.append({'stub':name,'args':[x,y]});self.ret(math.trunc(x/y)&0xffffffff)
  elif name=='_Z14OS_MutexCreatePKc':self.events.append({'stub':name});self.ret(0x3700000)
  elif name in('_Z14OS_MutexObtainPv','_Z15OS_MutexReleasePv'):self.events.append({'stub':name});self.ret(0)
  elif name=='_Z15IsLowSpecDevicev':self.events.append({'stub':name,'value':0});self.ret(0)
  elif name and not self.e.by_name.get(name,{}).get('section'):raise RuntimeError('Unmodeled import '+name+' PC='+hex(pc))
 def call(self,name,args):
  self.u.reg_write(self.sp,STACK);self.u.reg_write(self.lr,END|(0 if self.is64 else 1))
  for r,v in zip(self.regs,args):self.u.reg_write(r,v)
  self.u.emu_start(self.e.by_name[name]['address'],END,count=2000000)
  if self.captured is None:assert self.u.reg_read(self.pc)&~1==END,(name,hex(self.u.reg_read(self.pc)))
  return self.u.reg_read(self.regs[0])
 def setup(self,colorsInput,heading,matrixCamera=False):
  if self.is64:assert self.relocations.get(0x84e9b8)=='ShaderClosetInitialized'
  # Synthetic initialized-but-empty cache avoids unrelated default-file/GL
  # startup. The sky-specific flags and AssignShader reduction still run native.
  self.u.mem_write(self.e.by_name['ShaderClosetInitialized']['address'],b'\1')
  self.events.append({'controlledInput':'ShaderClosetInitialized=true; empty BSS shader hash table','nativeStartupNotExecuted':True})
  self.pointer(self.e.by_name['RwEngineInstance']['address'],ENGINE);self.pointer(ENGINE,1)
  # Wrapper callback offsets come from its exact load instructions:64+0x30,
  #32+0x20. The native OpenGL callback is an explicit controlled device model.
  self.pointer(ENGINE+(0x30 if self.is64 else 0x20),self.e.by_name[DEVICE_SET]['address'])
  queue=self.alloc(0x430 if self.is64 else 0x27c);self.call('_ZN11RenderQueueC1Ev',[queue]);self.pointer(self.e.by_name['renderQueue']['address'],queue)
  assert self.call(OPEN,[ENGINE,0x100,0x100])==ENGINE
  colors=self.e.by_name['_ZN10CTimeCycle16m_CurrentColoursE']['address'];self.u.mem_write(colors,bytes(220))
  for off,val in zip(range(0x24,0x30,2),colorsInput):self.u.mem_write(colors+off,struct.pack('<H',val))
  camera=self.e.by_name['TheCamera']['address'];self.u.mem_write(camera+(0x14 if self.is64 else 0x10),struct.pack('<f',heading))
  if matrixCamera:
   mat=0x2140000;self.pointer(camera+(0x18 if self.is64 else 0x14),mat)
   self.u.mem_write(mat,struct.pack('<4f',1,0,0,0)+struct.pack('<4f',1,1,0,0)+struct.pack('<4f',0,0,1,0)+struct.pack('<4f',100,200,30,0))
def main():
 out={'schema':'rrp-evening-native-sky-role-flag-vm-v1','installedHooks':0,'physicalGameFrameVerified':False,'GLDriverExecuted':False,'ABIs':{}}
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.1.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libGame.so');cases=[]
   for label,colors,heading,matrixCamera in(('blue-gradient',(16,32,64,64,96,128),0,False),('black-white',(0,0,0,255,255,255),.5,False),('flat',(64,96,128,64,96,128),-.8,False),('matrix-camera',(200,100,20,20,40,90),0,True)):
    vm=VM(raw,abi)
    try:
     vm.setup(colors,heading,matrixCamera);vm.call(SKY,[]);assert vm.captured==0x10,'Unexpected shader family '+str(vm.captured)
     buffers=[e['nativeSkyBuffer']for e in vm.events if'nativeSkyBuffer'in e];assert len(buffers)==1
     buf=buffers[0];assert buf['vertices']==20 and buf['indices']==30
     for n,v in enumerate(buf['firstFour']):
      assert all(math.isfinite(x)for x in v['position']);assert v['RGBA']==list(colors[:3]if n<2 else colors[3:])+[255]
     assert {p['name']for p in vm.pipeline.values()}=={'OpenGLImmInstance.csl','OpenGLSubmitNoLight.csl'}
     assert any(e.get('native')=='_Z15RwIm3DTransformP18RxObjSpace3DVertexjP11RwMatrixTagj'and e['args'][1]==20 and e['args'][2]==0 and e['args'][3]==1 for e in vm.events)
     assert any(e.get('native')=='_Z28RwIm3DRenderIndexedPrimitive15RwPrimitiveTypePti'and e['args'][0]==3 and e['args'][2]==30 for e in vm.events)
    except Exception as error:
     out['ABIs'][abi]={'GameSHA256':sha(raw),'completed':False,'case':label,'error':str(error),'PC':hex(vm.u.reg_read(vm.pc)),'events':vm.events};(ROOT/'sky-role-vm-progress.json').write_text(json.dumps(out,indent=2)+'\n');raise
    cases.append({'case':label,'controlledColors':colors,'controlledHeading':heading,'controlledMatrixCamera':matrixCamera,'completed':True,'shaderFlags':hex(vm.captured),'pipelineMap':{hex(p):n for p,n in vm.pipeline.items()},'events':vm.events});vm.u.hook_del(vm.hookHandle);del vm;gc.collect()
   out['ABIs'][abi]={'GameSHA256':sha(raw),'completed':True,'cases':cases};print(json.dumps({'abi':abi,'shaderFlags':'0x10','cases':len(cases)}),flush=True)
 out['passed']=True;out['cases']=8;out['sourceSHA256']=sha(Path(__file__).read_bytes())
 out['limits']=['Finite native CPU path with synthetic camera/TimeCycle/player inputs and selected native OpenGL-device callback; no actual Game startup or MP patch closure.','Rx allocation/lock/add/unlock and scheduler dispatch are explicit bookkeeping stubs; actual node getters, platform constructors, instance/submit bodies and shader flag calculation execute native.','Shader cache is explicitly initialized-but-empty to exclude unrelated default shader file/GL initialization.','Allocator, OS mutex boundaries, world query, sin/cos/sqrt, C memory/string helpers and ARM32 integer division are finite stubs.','Stops at native RQShader::BuildSource before any GL shader upload/draw, native worker, live thread or physical camera frame.']
 (ROOT/'sky-role-vm.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
