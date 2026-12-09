"""Bounded read-only lighting callback inventory of pinned packaged Game."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
p=W/'work/scene-upgrade-20261206/native-research/audit_shadows.py'
s=importlib.util.spec_from_file_location('world_geometry_elf',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
import capstone
NAMES=('_Z40_rxOpenGLDefaultAllInOneAtomicLightingCBPv','_Z33_rwOpenGLLightsGlobalLightsEnable11RpLightFlag','_Z31_rwOpenGLLightsLocalLightEnablePK7RpLight','_ZN9EmuShader23ReevaluateLightingFlagsEb','_Z21_rwOpenGLLightsEnablei','_Z32_rxOpenGLDefaultAllInOneRenderCBP10RwResEntryPvhj','_Z36_rwOpenGLLightsSetMaterialPropertiesPK10RpMaterialj','_Z34_rxOpenGLDefaultAtomicAllInOneNodeP14RxPipelineNodePK19RxPipelineNodeParam','_Z42_rxOpenGLAllInOneAtomicInstanceVertexArrayP24RxOpenGLMeshInstanceDataPK8RpAtomicPK10RpGeometry14RpGeometryFlagiiPhP6RwRGBASA_','_ZN23CCustomBuildingPipeline18CustomPipeRenderCBEP10RwResEntryPvhj','_ZN25CCustomBuildingDNPipeline18CustomPipeRenderCBEP10RwResEntryPvhj')
NAMES+=('_Z12emu_glEnablej','_Z13emu_glDisablej','_Z16emu_glMaterialfvjjPKf','_Z20emu_ArraysDrawStoredyj','_Z22emu_ArraysVertexAttribjijhi','_Z21emu_ArraysDrawCurrentj')
NAMES+=('_ZN10ArrayState4DrawEj','_ZN10ArrayState13DrawWithIndexEPS_jjj','_ZN24RxOpenGLMeshInstanceData10DrawStoredEv')
NAMES+=('_ZN10ArrayState14SetupDrawStateEv','_ZN10ArrayState16SetupVertexStateEPS_b')
NAMES+=('_ZN9EmuShader12AssignShaderEb',)
NAMES+=('_ZN9EmuShader19EvaluateRenderFlagsEv','_ZN25CCustomBuildingDNPipeline20CustomPipeInstanceCBEPvP24RxOpenGLMeshInstanceDataii','_ZN24CCustomCarEnvMapPipeline20CustomPipeInstanceCBEPvP24RxOpenGLMeshInstanceDataii')
PINS={'arm64-v8a':'89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942','armeabi-v7a':'f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17'}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 rows=[]
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in PINS.items():
   raw=z.read('lib/'+abi+'/libGame.so');assert sha(raw)==pin;e=m.ELF(raw);symbols=[]
   helper=W/'work/render-upgrade-20261207/shadows/prove_consumer.py';sp=importlib.util.spec_from_file_location('world_geometry_plt',helper);plt=importlib.util.module_from_spec(sp);sp.loader.exec_module(plt)
   reloc={}
   for section in e.sections:
    if section['type']not in(4,9):continue
    for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
     address,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',raw,off);index=info>>(32 if e.bits==64 else 8)
     if index<len(e.symbols):reloc[address]=e.symbols[index]['name']
   for name in NAMES:
    if name not in e.by_name:
     symbols.append({'name':name,'unavailableWithThisExactMangledABI':True});continue
    v=dict(e.by_name[name]);md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)if e.bits==64 else capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB if v['address']&1 else capstone.CS_MODE_ARM)
    v['bodySHA256']=sha(e.bytes(v['address'],v['size']));v['instructions']=[{'address':hex(i.address),'mnemonic':i.mnemonic,'operands':i.op_str}for i in md.disasm(e.bytes(v['address'],v['size']),v['address']&~1)]
    for i in v['instructions']:
     if i['mnemonic']in('bl','blx','b','b.w')and i['operands'].startswith('#0x'):
      target=int(i['operands'][1:],16)
      if e.bits==32 and e.bytes(target,4)==bytes.fromhex('7847c046'):target+=4
      in_plt=any(section['name']=='.plt'and section['address']<=target<section['address']+section['size']for section in e.sections)
      imported=plt.imported_target(e,target,reloc)if in_plt else None
      if imported:i['importedTarget']=imported
    symbols.append(v)
   rows.append({'abi':abi,'GameSHA256':pin,'GameBytes':len(raw),'symbols':symbols})
 report={'schema':'rrp-world-lighting-native-inventory-v1','libraries':rows,'sourceSHA256':{str(Path(__file__).relative_to(W)).replace('\\','/'):sha(Path(__file__).read_bytes()),str(p.relative_to(W)).replace('\\','/'):sha(p.read_bytes())},'actualGame':False,'hooksInstalled':0}
 target=OUT/'native-inventory.json';target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'libraries':len(rows)}))
if __name__=='__main__':main()
