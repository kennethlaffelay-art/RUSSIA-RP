"""Resolve selected FILE relocation references only; no live memory access."""
from pathlib import Path
import hashlib,importlib.util,json,re,struct,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];HELPER=W/'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py';spec=importlib.util.spec_from_file_location('rrp_RO_file_globals',HELPER);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'native-selected-FILE-relocation-join-v1','runtimeMemoryRead':False,'GameCodeExecuted':False,'ABIs':{}}
 for abi in('arm64-v8a','armeabi-v7a'):
  raw=(W/'work/interior-native-audit'/abi/'libGame.so').read_bytes();e=base.audit.ELF(raw);rels={}
  for s in e.sections:
   if s['type']not in(4,9):continue
   for off in range(s['offset'],s['offset']+s['size'],s['entsize']):
    address,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',raw,off);index=info>>(32 if e.bits==64 else 8)
    if index<len(e.symbols):rels[address]=e.symbols[index]
  getter=e.by_name['_Z21emu_GetCameraPositionv'];asm=base.asm(e,getter);start=getter['address']&~1
  if e.bits==64:
   page=int(re.search(r'#(0x[0-9a-f]+)',asm[0]['args']).group(1),16);offset=int(re.search(r'#(0x[0-9a-f]+)',asm[1]['args']).group(1),16);slot=page+offset
  else:
   literal=struct.unpack('<I',e.bytes(start+8,4))[0];slot=start+6+literal;assert asm[0]['op']=='ldr'and asm[1]['op']=='add'and asm[2]['op']=='ldr'and asm[3]['op']=='bx'
  resolved=rels[slot];assert resolved['name']=='emu_cameraPosition'and resolved['size']==12 and resolved['address']!=e.by_name['TheCamera']['address']
  names=['_Z21emu_SetCameraPositionPf','_Z18emu_glLoadIdentityv','_ZN6CTimer6UpdateEv','_ZN6CWorld7ProcessEv'];_,inv=base.inventory(raw,names)
  init=e.by_name['_ZN12CPointLights4InitEv'];initRefs=[]
  if e.bits==64:
   instructions=base.asm(e,init)
   for first,second in zip(instructions,instructions[1:]):
    if first['op']=='adrp'and second['op']=='ldr':
     a=re.search(r'#(0x[0-9a-f]+)',first['args']);b=re.search(r'#(0x[0-9a-f]+)',second['args'])
     if a and b and int(a.group(1),16)+int(b.group(1),16)in rels:initRefs.append(rels[int(a.group(1),16)+int(b.group(1),16)]['name'])
   assert set(initRefs)=={'_ZN12CPointLights15aCachedMapReadsE','_ZN12CPointLights21aCachedMapReadResultsE','_ZN12CPointLights15NextCachedValueE'}
  out['ABIs'][abi]={'GameSHA256':sha(raw),'cameraGetterGOTSlot':hex(slot),'resolvedCameraStorage':resolved,'TheCameraDifferentExportedObject':e.by_name['TheCamera'],'cameraGetterThumbLiteralPoolNotInstructions':e.bits==32,'InitA64CacheOnlyRelocations':initRefs,'additionalStaticFunctions':inv['functions'],'numLightsResetWriterStillUnproven':True}
 out['sourceBinding']={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(Path(__file__),HELPER,R/'native-inventory.json',R/'camera-matrix-frame.json')};target=R/'selected-global-joins.json';assert not target.exists();target.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'SHA256':sha(target.read_bytes()),'ABIs':{a:{'CameraStorage':v['resolvedCameraStorage'],'extraFunctions':len(v['additionalStaticFunctions'])}for a,v in out['ABIs'].items()}}))
if __name__=='__main__':main()
