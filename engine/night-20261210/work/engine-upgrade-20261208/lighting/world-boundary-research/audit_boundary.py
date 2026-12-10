"""Read-only CPU/GPU queue and HUD ordering evidence, no installed hooks."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
sys.path.insert(0,str(WS/'work/scene-upgrade-20261206/native-research'))
import audit_shadows as audit
spec=importlib.util.spec_from_file_location('rrp_boundary_consumer',WS/'work/render-upgrade-20261207/shadows/prove_consumer.py')
consumer=importlib.util.module_from_spec(spec);spec.loader.exec_module(consumer)
MOTION='_ZN7CCamera16RenderMotionBlurEv'

def sha(b):return hashlib.sha256(b).hexdigest()
def asm(e,s):
 md=audit.capstone.Cs(audit.capstone.CS_ARCH_ARM64,audit.capstone.CS_MODE_ARM)if e.bits==64 else audit.capstone.Cs(audit.capstone.CS_ARCH_ARM,audit.capstone.CS_MODE_THUMB);md.skipdata=True
 return [dict(address=hex(x.address),op=x.mnemonic,args=x.op_str)for x in md.disasm(e.bytes(s['address'],s['size']),s['address']&~1)]

def inventory(data,names):
 e=audit.ELF(data);relocations={};selected=[]
 for sec in e.sections:
  if sec['type']not in(4,9):continue
  for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
   address,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',data,off);idx=info>>(32 if e.bits==64 else 8)
   if idx>=len(e.symbols):continue
   name=e.symbols[idx]['name'];relocations[address]=name
   if name==MOTION:selected.append({'symbol':name,'gotSlot':hex(address),'section':sec['name'],'type':info&((1<<(32 if e.bits==64 else 8))-1)})
 targets={};plt=next(s for s in e.sections if s['name']=='.plt')
 for address in range(plt['address'],plt['address']+plt['size'],16 if e.bits==64 else 4):
  target=consumer.imported_target(e,address,relocations)
  if target:
   targets[address]=target
   if e.bits==32 and address>=plt['address']+4 and e.bytes(address-4,4)==bytes.fromhex('7847c046'):targets[address-4]={**target,'thumbVeneer':hex(address-4)}
 for s in e.symbols:
  if s['section']and s['type']==2 and s['size']:targets.setdefault(s['address']&~(1 if e.bits==32 else 0),{'symbol':s['name'],'direct':True})
 functions={}
 for name in names:
  s=e.by_name.get(name)
  if not s or not s['section']or not s['size']:continue
  instructions=asm(e,s);calls=[]
  for i,ins in enumerate(instructions):
   if ins['op']in('bl','blx','b','b.w')and ins['args'].startswith('#0x'):
    target=targets.get(int(ins['args'][1:],16))
    if target:calls.append({'pc':ins['address'],**target,'precedingInstructions':instructions[max(0,i-8):i]})
   elif ins['op']in('blr',)or(ins['op']=='blx'and not ins['args'].startswith('#')):calls.append({'pc':ins['address'],'indirectRegister':ins['args'],'precedingInstructions':instructions[max(0,i-8):i]})
  functions[name]={**s,'disassembly':instructions,'calls':calls}
 return e,{'sha256':sha(data),'motionBlurRelocations':selected,'functions':functions}

def main():
 apk=WS/'work/render-upgrade-20261207/build/published-download-qzngaort/RUSSIA-RP-2.3.0.apk';assert sha(apk.read_bytes())=='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
 report={'schema':'rrp-world-hud-cpu-boundary-research-v1','baseAPK_SHA256':sha(apk.read_bytes()),'hooksInstalled':False,'nativeCodeLoaded':False,'physicalGLStageProven':False,'abis':{}}
 with zipfile.ZipFile(apk)as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   g=z.read('lib/'+abi+'/libGame.so');mp=z.read('lib/'+abi+'/libmultiplayer.so');pe=audit.ELF(mp)
   guiNames=[s['name']for s in pe.symbols if s['section']and s['type']==2 and any(t in s['name']for t in ('ImGui_ImplRenderWare','CGUI6Render','GUI6Render','Render2dStuff_hook','_ZN2UI6renderEv','_ZN2UI8drawListEv'))]
   ge,game=inventory(g,['_Z4IdlePvb',MOTION,'_Z13Render2dStuffv','_ZN11RenderQueue5FlushEv','_ZN11RenderQueue6FinishEv','_ZN11RenderQueue7ProcessEv'])
   pe,multi=inventory(mp,['_Z18Render2dStuff_hookv','_Z19InstallSpecialHooksv',*guiNames])
   idle=game['functions']['_Z4IdlePvb'];motion=[c for c in idle['calls']if c.get('symbol')==MOTION]
   assert len(motion)==1,(abi,motion)
   c=motion[0];pc=int(c['pc'],16);call=next(i for i in idle['disassembly']if int(i['address'],16)==pc);nextInsn=next(i for i in idle['disassembly']if int(i['address'],16)>pc)
   row={'game':game,'multiplayer':multi,'motionBlurGate':{'prototype':'void CCamera::RenderMotionBlur(); C++ this-only => void(*)(void*)',
    'callerSymbol':'_Z4IdlePvb','callPC':c['pc'],'callInstruction':call,'returnPCCodePointer':nextInsn['address'],'followingInstructions':[i for i in idle['disassembly']if pc<int(i['address'],16)<=pc+32],
    'singleCallPerIdlePath':True,'CPUProducerOnly':True,'physicalGLESWorldFBOAndOrderingProven':False},'GUIEntrypoints':guiNames}
   wantedData=('Render2dStuff','pUI','_ZTV2UI')
   row['MPUIDataSymbols']={name:pe.by_name.get(name)for name in wantedData}
   symbolSlots=[]
   for section in pe.sections:
    if section['type']not in(4,9):continue
    for offset in range(section['offset'],section['offset']+section['size'],section['entsize']):
     address,info=struct.unpack_from('<QQ'if pe.bits==64 else'<II',mp,offset);index=info>>(32 if pe.bits==64 else 8)
     if index<len(pe.symbols)and pe.symbols[index]['name']in wantedData:symbolSlots.append({'slot':hex(address),'symbol':pe.symbols[index]['name']})
   row['MPUIDataRelocations']=symbolSlots
   report['abis'][abi]=row
   print(json.dumps({'abi':abi,'motionBlurGate':row['motionBlurGate'],'GUIEntrypoints':guiNames}),flush=True)
 report['conclusions']={'nativeMotionCallbackCPUOnly':True,'nativeHUDCalledLaterInIdle':True,'MP2DHookLocated':True,
  'queueFlushAndCurrentContextRequiredForPhysicalStage':True,'allMPGUIBeforeOrAfterBoundaryProven':False,'completeWorldHUDSeparationClaimPermitted':False}
 (ROOT/'boundary-proof.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
