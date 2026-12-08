"""Read-only exact Game ELF call/relocation research. No installed observers."""
from pathlib import Path
import bisect,hashlib,importlib.util,json,re,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
sys.path.insert(0,str(WS/'work/scene-upgrade-20261206/native-research'))
import audit_shadows as audit
spec=importlib.util.spec_from_file_location('rrp_readonly_shadow_consumer',WS/'work/render-upgrade-20261207/shadows/prove_consumer.py')
consumer=importlib.util.module_from_spec(spec);spec.loader.exec_module(consumer)
ADD='_ZN12CPointLights8AddLightEh7CVectorS0_ffffhbP7CEntity'
NAMES=[ADD,'_ZN12CPointLights4InitEv','_ZN12CPointLights29GenerateLightsAffectingObjectEPK7CVectorPfP7CEntity',
 '_ZN8CVehicle15DoHeadLightBeamEiR7CMatrixh','_ZN8CVehicle17DoHeadLightEffectEiR7CMatrixhh','_ZN8CVehicle21DoHeadLightReflectionER7CMatrixjhh',
 '_Z4IdlePvb','_Z11RenderSceneb','_ZN5CGame7ProcessEv','_ZN9CRenderer9PreRenderEv','_ZN8CVehicle15DoVehicleLightsER7CMatrixj',
 '_Z25RQ_Command_rqSelectShaderRPc','_Z24RQ_Command_rqDrawIndexedRPc','_Z27RQ_Command_rqDrawNonIndexedRPc']
APIS={ADD,'_ZN12CPointLights4InitEv','_ZN5CGame7ProcessEv','_ZN9CRenderer9PreRenderEv','glUseProgram','glUniform4fv','glUniform3fv','glDrawElements','glDrawArrays'}

def disassemble(elf,symbol):
 md=audit.capstone.Cs(audit.capstone.CS_ARCH_ARM64,audit.capstone.CS_MODE_ARM)if elf.bits==64 else audit.capstone.Cs(audit.capstone.CS_ARCH_ARM,audit.capstone.CS_MODE_THUMB)
 md.skipdata=True
 return [dict(address=f'0x{x.address:x}',op=x.mnemonic,args=x.op_str)for x in md.disasm(elf.bytes(symbol['address'],symbol['size']),symbol['address']&~1)]

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 apk=WS/'work/render-upgrade-20261207/build/published-download-qzngaort/RUSSIA-RP-2.3.0.apk'
 assert sha(apk.read_bytes())=='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
 report={'schema':'rrp-headlight-native-interface-research-v1','baseAPK_SHA256':sha(apk.read_bytes()),'nativeCodeLoaded':False,'hooksInstalled':False,'physicalGameFrameVerified':False,'abis':{}}
 with zipfile.ZipFile(apk)as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   data=z.read('lib/'+abi+'/libGame.so');elf=audit.ELF(data);relocations={};selected=[]
   for section in elf.sections:
    if section['type']not in(4,9):continue
    for offset in range(section['offset'],section['offset']+section['size'],section['entsize']):
     address,info=struct.unpack_from('<QQ'if elf.bits==64 else'<II',data,offset);index=info>>(32 if elf.bits==64 else 8)
     if index>=len(elf.symbols):continue
     name=elf.symbols[index]['name'];relocations[address]=name
     if name in APIS:selected.append({'name':name,'gotSlot':hex(address),'relocationType':info&((1<<(32 if elf.bits==64 else 8))-1),'section':section['name']})
   plt=next(s for s in elf.sections if s['name']=='.plt');targets={};allTargets={}
   for address in range(plt['address'],plt['address']+plt['size'],4 if elf.bits==32 else 16):
    found=consumer.imported_target(elf,address,relocations)
    if found:
     allTargets[address]=found
     if elf.bits==32 and address>=plt['address']+4 and elf.bytes(address-4,4)==bytes.fromhex('7847c046'):
      allTargets[address-4]={**found,'thumbVeneer':hex(address-4),'thumbVeneerBytes':'7847c046'}
    if found and found['symbol']in APIS:
     targets[address]=found
     if elf.bits==32 and address>=plt['address']+4 and elf.bytes(address-4,4)==bytes.fromhex('7847c046'):
      targets[address-4]={**found,'thumbVeneer':hex(address-4),'thumbVeneerBytes':'7847c046'}
   # Also detect direct local calls, not only preemptable PLT references.
   for name in(ADD,'_ZN12CPointLights4InitEv'):
    s=elf.by_name[name];targets[s['address']&~(1 if elf.bits==32 else 0)]={'symbol':name,'direct':True}
   functions={}
   for s in elf.symbols:
    if s['section']and s['type']==2 and s['size']:
     key=(s['address']&~(1 if elf.bits==32 else 0),s['size'])
     functions.setdefault(key,[]).append(s['name'])
   calls=[]
   for(start,size),names in sorted(functions.items()):
    try:asm=disassemble(elf,{'address':start,'size':size})
    except ValueError:continue
    for i,ins in enumerate(asm):
     if ins['op']not in('bl','blx','b','b.w')or not ins['args'].startswith('#0x'):continue
     target=int(ins['args'][1:],16);found=targets.get(target)
     if found:calls.append({'callerSymbols':names,'callPC':ins['address'],**found,'precedingInstructions':asm[max(0,i-18):i]})
   wanted=NAMES+[s['name']for s in elf.symbols if s['section']and s['type']==2 and ('ES2Shader'in s['name']or'emuShader'in s['name'])and any(t in s['name']for t in('Select','Set','Apply','Use','Bind'))]
   symbols={}
   for name in dict.fromkeys(wanted):
    s=elf.by_name.get(name)
    if s and s['section']and s['size']:symbols[name]={**s,'disassembly':disassemble(elf,s)}
   report['abis'][abi]={'gameSHA256':sha(data),'relocations':selected,'PLTtargets':{hex(k):v for k,v in targets.items()},'calls':calls,'symbols':symbols,
    'numLightsSymbol':elf.by_name.get('_ZN12CPointLights9NumLightsE'),'aLightsSymbol':elf.by_name.get('_ZN12CPointLights7aLightsE')}
   idleCalls=[]
   for ins in symbols['_Z4IdlePvb']['disassembly']:
    if ins['op']in('bl','blx','b','b.w')and ins['args'].startswith('#0x'):
     target=allTargets.get(int(ins['args'][1:],16))
     if target:idleCalls.append({'pc':ins['address'],**target})
   report['abis'][abi]['idleResolvedCallSequence']=idleCalls
   print(json.dumps({'abi':abi,'selectedRelocations':len(selected),'calls':len(calls),'AddLightCallers':[c['callerSymbols']for c in calls if c['symbol']==ADD],'useProgramCallers':[c['callerSymbols']for c in calls if c['symbol']=='glUseProgram']}),flush=True)
 (ROOT/'native-interface-proof.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
