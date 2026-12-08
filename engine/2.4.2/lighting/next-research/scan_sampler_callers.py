"""Read-only bounded exact direct callsites; no whole-program write closure claim."""
from pathlib import Path
import bisect,hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
spec=importlib.util.spec_from_file_location('rrp_sampler_caller_base',OLD/'lighting/world-boundary-research/audit_boundary.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
WANTED={'_ZN9RQTexture8SetAnisoE11RQAnisoMode','_Z10CheckAnisov','_Z25RQ_Command_rqTextureAnisoRPc'}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-evening-native-sampler-direct-caller-scan-v1','installedHooks':0,'productionModified':False,'ABIs':{}}
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.1.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   data=z.read('lib/'+abi+'/libGame.so');e=base.audit.ELF(data);relocations={}
   for section in e.sections:
    if section['type']not in(4,9):continue
    for offset in range(section['offset'],section['offset']+section['size'],section['entsize']):
     slot,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',data,offset);index=info>>(32 if e.bits==64 else 8)
     if index<len(e.symbols):relocations[slot]=e.symbols[index]['name']
   targets={s['address']&~1:s['name']for s in e.symbols if s['name']in WANTED and s['section']}
   plt=next(s for s in e.sections if s['name']=='.plt')
   for addr in range(plt['address'],plt['address']+plt['size'],16 if e.bits==64 else 4):
    target=base.consumer.imported_target(e,addr,relocations)
    if target and target['symbol']in WANTED:
     targets[addr]=target['symbol']
     if e.bits==32 and addr>=plt['address']+4 and e.bytes(addr-4,4)==bytes.fromhex('7847c046'):targets[addr-4]=target['symbol']
   funcs=sorted([s for s in e.symbols if s['type']==2 and s['section']and s['size']],key=lambda s:s['address']&~1);addresses=[s['address']&~1 for s in funcs]
   text=next(s for s in e.sections if s['name']=='.text');md=base.audit.capstone.Cs(base.audit.capstone.CS_ARCH_ARM64,base.audit.capstone.CS_MODE_ARM)if e.bits==64 else base.audit.capstone.Cs(base.audit.capstone.CS_ARCH_ARM,base.audit.capstone.CS_MODE_THUMB);md.skipdata=True
   calls=[];parents={}
   for ins in md.disasm(e.bytes(text['address'],text['size']),text['address']):
    if ins.mnemonic not in('b','bl','blx','b.w')or not ins.op_str.startswith('#0x'):continue
    target=int(ins.op_str[1:],16)&~1
    if target not in targets:continue
    idx=bisect.bisect_right(addresses,ins.address)-1;parent=funcs[idx]if idx>=0 else None
    if parent and ins.address>=(parent['address']&~1)+parent['size']:parent=None
    row={'pc':hex(ins.address),'target':targets[target],'instruction':ins.mnemonic+' '+ins.op_str,'exportedParent':parent['name']if parent else None}
    if parent:
     dis=parents.setdefault(parent['name'],base.asm(e,parent));i=next((i for i,v in enumerate(dis)if int(v['address'],16)==ins.address and v['op']==ins.mnemonic and v['args']==ins.op_str),None)
     row['validatedExportedInstructionBoundary']=i is not None
     if i is not None:row['precedingInstructions']=dis[max(i-8,0):i]
    calls.append(row)
   out['ABIs'][abi]={'GameSHA256':sha(data),'directTargetMap':{hex(k):v for k,v in targets.items()},'directCalls':calls,'parentFunctions':{n:{'symbol':e.by_name[n],'disassembly':d}for n,d in parents.items()},'AnisoAvailableSymbol':e.by_name['AnisoAvailable'],'RQCapsSymbol':e.by_name['RQCaps']}
   print(json.dumps({'abi':abi,'calls':[{k:v for k,v in c.items()if k!='precedingInstructions'}for c in calls]}),flush=True)
 out['limits']=['Only exact direct immediate branch targets are scanned; indirect vtable/function-pointer calls, dynamic writes and interposition are not closed.','Anonymous regions remain unclassified, not guessed from a preceding exported symbol.']
 (ROOT/'sampler-direct-callers.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
