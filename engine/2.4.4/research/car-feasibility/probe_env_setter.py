"""Bounded exact Game CPU setter/reset. Only texture vtable callbacks are stubs."""
from pathlib import Path
import gc,hashlib,importlib.util,json,math,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;WS=OUT.parents[3]
p=WS/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py'
s=importlib.util.spec_from_file_location('rrp_car_vm_loader',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB,UC_HOOK_CODE
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
END=0x3f00000;STACK=0x3800000;TEXTURE=0x2000000;VTABLE=TEXTURE+0x100;ENABLE=END+0x2000;BIND=END+0x3000
def sha(b):return hashlib.sha256(b).hexdigest()
def fbits(f):return struct.unpack('<I',struct.pack('<f',f))[0]
def asfloat(i):return struct.unpack('<f',struct.pack('<I',i&0xffffffff))[0]
def one(abi,data):
 bits=64 if abi=='arm64-v8a' else 32
 u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if bits==64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0,0x4000000);e=m.load(u,data,0)
 if bits==32:u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000)
 ptr=lambda v:struct.pack('<Q'if bits==64 else'<I',v)
 u.mem_write(TEXTURE,ptr(VTABLE));u.mem_write(VTABLE+(0x30 if bits==64 else 0x18),ptr(ENABLE+(bits==32)));u.mem_write(VTABLE+(0x18 if bits==64 else 0xc),ptr(BIND+(bits==32)))
 calls=[]
 def hook(uc,pc,size,user):
  if pc==END:uc.emu_stop();return
  if pc in(ENABLE,BIND):
   regs=[getattr(a64,'UC_ARM64_REG_X'+str(i))if bits==64 else getattr(a32,'UC_ARM_REG_R'+str(i))for i in range(3)]
   calls.append({'callback':'enable'if pc==ENABLE else'bind','args':[uc.reg_read(r)for r in regs]})
   uc.reg_write(a64.UC_ARM64_REG_PC if bits==64 else a32.UC_ARM_REG_PC,uc.reg_read(a64.UC_ARM64_REG_X30 if bits==64 else a32.UC_ARM_REG_LR));return
  assert pc!=0x3f01000,'Unexpected unresolved native import'
 u.hook_add(UC_HOOK_CODE,hook)
 def invoke(name,value=None,mode=None):
  if bits==64:
   u.reg_write(a64.UC_ARM64_REG_SP,STACK);u.reg_write(a64.UC_ARM64_REG_X30,END)
   if value is not None:u.reg_write(a64.UC_ARM64_REG_X0,TEXTURE);u.reg_write(a64.UC_ARM64_REG_S0,fbits(value));u.reg_write(a64.UC_ARM64_REG_X1,mode)
  else:
   u.reg_write(a32.UC_ARM_REG_CPSR,0x30);u.reg_write(a32.UC_ARM_REG_SP,STACK);u.reg_write(a32.UC_ARM_REG_LR,END|1)
   if value is not None:u.reg_write(a32.UC_ARM_REG_R0,TEXTURE);u.reg_write(a32.UC_ARM_REG_R1,fbits(value));u.reg_write(a32.UC_ARM_REG_R2,mode)
  u.emu_start(e.by_name[name]['address'],END,count=10000)
 flags=e.by_name['curShaderStateFlags']['address'];rows=[]
 for mode in(0,1,2):
  for value in(-.25,0.,.1,.5,1.,2.):
   calls.clear();u.mem_write(flags,struct.pack('<I',0x2022));invoke('_Z13emu_SetEnvMapPvfi',value,mode)
   after=struct.unpack('<I',u.mem_read(flags,4))[0];expected=0x2022|({0:0x40,1:0x1000000}.get(mode,0));assert after==expected
   assert len(calls)==2 and calls[0]['callback']=='enable'and calls[0]['args'][:2]==[TEXTURE,1]and calls[1]['callback']=='bind'and calls[1]['args']==[TEXTURE,0,0],calls
   invoke('_Z24emu_GetEnvMapCoefficientv');actual=asfloat(u.reg_read(a64.UC_ARM64_REG_S0 if bits==64 else a32.UC_ARM_REG_R0))
   expectedCoefficient=(min(max(value,.01),.32)*1.4 if value!=0. else 0.) if mode==1 else value
   assert abs(actual-expectedCoefficient)<2e-7,(abi,mode,value,actual,expectedCoefficient)
   rows.append({'mode':mode,'input':value,'flags':hex(after),'coefficient':actual,'textureCallbacks':list(calls)})
   invoke('_Z15emu_ResetEnvMapv');reset=struct.unpack('<I',u.mem_read(flags,4))[0];assert reset==0x2022
 for r in rows:
  if r['mode']==1:assert math.isfinite(r['coefficient'])
 # Both env bits can coexist if the caller omits reset; this is intentionally a negative profile.
 u.mem_write(flags,struct.pack('<I',0x2022));invoke('_Z13emu_SetEnvMapPvfi',.5,0);invoke('_Z13emu_SetEnvMapPvfi',.5,1)
 both=struct.unpack('<I',u.mem_read(flags,4))[0];assert both==0x1002062
 return {'abi':abi,'GameSHA256':sha(data),'setter':e.by_name['_Z13emu_SetEnvMapPvfi'],'getter':e.by_name['_Z24emu_GetEnvMapCoefficientv'],'resetter':e.by_name['_Z15emu_ResetEnvMapv'],'nativeMode1Coefficient':'0 if input is0; otherwise clamp(input,.01,.32)*1.4','cases':rows,'missingResetBothBits':hex(both),'passed':True}
def main():
 result={'schema':'rrp-morning-env-setter-native-v1','memoryMapBytes':0x4000000,'loaderSHA256':sha(p.read_bytes()),'driverOrOSExecuted':False,'actualGameProcess':False,'nativeCodeLoadedOnHost':False,'textureVtableCallbacksStubbed':['enable(texture,1)','bind(texture,0,0)'],'shaderUniformQueueExecuted':False,'startupExecuted':False,'abis':[]}
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):result['abis'].append(one(abi,z.read('lib/'+abi+'/libGame.so')));gc.collect()
 result['passed']=True;(OUT/'env-setter-native-proof.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':True,'abis':[{k:v for k,v in x.items()if k in('abi','GameSHA256','missingResetBothBits')}for x in result['abis']],'coefficientMode1':[r for r in result['abis'][0]['cases']if r['mode']==1]},indent=2))
if __name__=='__main__':main()
