"""Exact packaged car classifier -> SetReflMap -> emu env state, synthetic RW."""
from pathlib import Path
import hashlib,importlib.util,json,math,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;WS=OUT.parents[3]
LOADER=WS/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py'
s=importlib.util.spec_from_file_location('rrp_car_role_vm',LOADER);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
END=0x3f00000;STACK=0x3800000;EMUTEX=0x2000000;VTABLE=0x2000100;MATERIAL=0x2001000;RWTEX=0x2001100;PLUGIN=0x2001200;LOD=0x2001300;RASTER=0x2002000;TEXLINK=0x2002100;ENABLE=END+0x2000;BIND=END+0x3000
def sha(b):return hashlib.sha256(b).hexdigest()
def ptr(x):return struct.pack('<Q',x)
def fbits(f):return struct.unpack('<I',struct.pack('<f',f))[0]
def main():
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:data=z.read('lib/arm64-v8a/libGame.so')
 assert sha(data)=='89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'
 u=m.Uc(m.UC_ARCH_ARM64,m.UC_MODE_ARM);u.mem_map(0,0x4000000);e=m.load(u,data,0)
 u.mem_write(EMUTEX,ptr(VTABLE));u.mem_write(VTABLE+0x30,ptr(ENABLE));u.mem_write(VTABLE+0x18,ptr(BIND))
 # These are explicit synthetic RW startup values, not recovered runtime state.
 u.mem_write(e.by_name['RasterExtOffset']['address'],struct.pack('<I',0))
 u.mem_write(e.by_name['_ZN8CMirrors10reflBufferE']['address'],ptr(RASTER));u.mem_write(RASTER+0x20,ptr(TEXLINK));u.mem_write(TEXLINK,ptr(EMUTEX))
 u.mem_write(MATERIAL,ptr(RWTEX));calls=[]
 def hook(uc,pc,size,user):
  if pc==END:uc.emu_stop();return
  if pc in(ENABLE,BIND):
   calls.append({'callback':'enable'if pc==ENABLE else'bind','arguments':[uc.reg_read(r)for r in(UC_ARM64_REG_X0,UC_ARM64_REG_X1,UC_ARM64_REG_X2)]})
   uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
  assert pc!=0x3f01000,'Unexpected unresolved native import'
 u.hook_add(UC_HOOK_CODE,hook)
 def call(pc,*args):
  u.reg_write(UC_ARM64_REG_SP,STACK);u.reg_write(UC_ARM64_REG_X30,END)
  for i,v in enumerate(args):u.reg_write(globals()['UC_ARM64_REG_X'+str(i)],v)
  u.emu_start(pc,END,count=100000);assert u.reg_read(UC_ARM64_REG_PC)==END;return u.reg_read(UC_ARM64_REG_X0)
 flags=e.by_name['curShaderStateFlags']['address'];rows=[]
 for name in('remapvehicle','chrome','glass','vehiclelights128','body','body_int'):
  for alpha in(255,128,20):
   for lod in(0.,1.):
    calls.clear();u.mem_write(RWTEX+0x20,bytes(64));u.mem_write(RWTEX+0x20,name.encode()+b'\0');u.mem_write(MATERIAL+8,bytes([255,255,255,alpha]));u.mem_write(PLUGIN,bytes(16));u.mem_write(LOD,struct.pack('<f',lod));u.mem_write(flags,struct.pack('<I',0x2022))
    accepted=call(0x810fac,MATERIAL,0,PLUGIN,LOD);after=struct.unpack('<I',u.mem_read(flags,4))[0]
    assert accepted in(0,1);assert bool(after&0x1000000)==bool(accepted)
    assert len(calls)==2*accepted
    call(e.by_name['_Z24emu_GetEnvMapCoefficientv']['address']);coefficient=struct.unpack('<f',struct.pack('<I',u.reg_read(UC_ARM64_REG_S0)))[0]
    assert math.isfinite(coefficient)
    if name=='vehiclelights128'or alpha==20:assert accepted==0
    if name in('remapvehicle','chrome','glass')and alpha>=22:assert accepted==1
    rows.append({'controlledDiffuseTextureName':name,'controlledMaterialAlpha':alpha,'controlledPluginShininessByte':0,'controlledCarLodLerp':lod,'classified':bool(accepted),'flags':hex(after),'envCoefficientIfClassified':coefficient if accepted else None,'textureCallbacks':list(calls)})
 result={'schema':'rrp-packaged-car-reflection-classifier-native-v1','GameSHA256':sha(data),'classifierNativePC':'0x810fac','classifierInExecutablePTLoad':True,'classifierInSectionTable':False,'memoryMapBytes':0x4000000,'typedFlow':['packaged classifier','SetReflMap(float)','emu_SetEnvMap(mode1)','curShaderStateFlags bit24 and native coefficient'],'sourceSHA256':sha(Path(__file__).read_bytes()),'loaderSHA256':sha(LOADER.read_bytes()),'passed':True,'caseCount':len(rows),'cases':rows,'explicitSyntheticStartup':['RasterExtOffset=0','CMirrors::reflBuffer[0] points to synthetic raster/texture chain','RwMaterial alpha and texture-name bytes','optional atomic/frame pointer=null','env plugin shininess byte=0','carLodLerp=0 or1'],'stubs':['native reflection texture vtable enable/bind callbacks only'],'fullCarCallbackExecuted':False,'MPHookInstallationOrStartupExecuted':False,'concreteProductionMeshPartObserved':False,'uniformQueueExecuted':False,'GLExecuted':False,'AndroidGameExecuted':False}
 (OUT/'car-classifier-native-proof.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':True,'cases':len(rows),'classified':sum(r['classified']for r in rows),'first':rows[0]},indent=2))
if __name__=='__main__':main()
