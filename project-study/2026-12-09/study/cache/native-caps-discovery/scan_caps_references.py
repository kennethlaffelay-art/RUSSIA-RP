"""Conservative ARM64 direct RQCaps references and packaged ELF import inventory.
Not a whole-program alias analysis; records candidates and its exact limitations.
"""
from pathlib import Path
from datetime import datetime,timezone
import bisect,hashlib,importlib.util,json,re,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_caps_reference_base',OUT/'probe_caps.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
chain=base.chain
def sha(b):return hashlib.sha256(b).hexdigest()

def direct64(e,data):
 cap=e.by_name['RQCaps']['address'];slots=set()
 for sec in e.sections:
  if sec['type']!=4:continue
  for off in range(sec['offset'],sec['offset']+sec['size'],24):
   dest,info,addend=struct.unpack_from('<QQq',data,off)
   if e.symbols[info>>32]['name']=='RQCaps':slots.add(dest)
 functions={r['address']:r for r in e.symbols if r['section']and r['type']==2 and r['size']}
 starts=sorted(functions);md=chain.base.audit.capstone.Cs(chain.base.audit.capstone.CS_ARCH_ARM64,chain.base.audit.capstone.CS_MODE_ARM);md.skipdata=True
 text=next(r for r in e.sections if r['name']=='.text');regs={};current=None;refs=[]
 for ins in md.disasm(e.bytes(text['address'],text['size']),text['address']):
  i=bisect.bisect_right(starts,ins.address)-1
  if i<0:continue
  fn=functions[starts[i]]
  if ins.address>=fn['address']+fn['size']:continue
  if current!=fn['address']:regs={};current=fn['address']
  op,args=ins.mnemonic,ins.op_str
  mem=re.search(r'\[(x\d+)(?:, #(-?0x[0-9a-f]+|-?\d+))?\]',args)
  if mem and regs.get(mem[1])=='RQCaps':
   refs.append({'function':fn['name'],'functionAddress':hex(fn['address']),'pc':hex(ins.address),'operation':op,'operands':args,'offset':int(mem[2],0)if mem[2]else 0,'writesCandidate':op.startswith(('str','stp','stur'))})
  first=re.match(r'(x\d+|w\d+),',args)
  if op in('bl','blr'):
   for n in range(19):regs.pop('x'+str(n),None)
   continue
  if not first or op.startswith(('str','stp','stur','cmp','tst')):continue
  dest='x'+first[1][1:];old=regs.copy();regs.pop(dest,None)
  if op in('adr','adrp'):
   v=re.search(r'#(0x[0-9a-f]+)',args)
   if v:regs[dest]='RQCaps'if int(v[1],16)==cap else int(v[1],16)
  elif op=='mov':
   src=re.fullmatch(r'x\d+, (x\d+)',args)
   if src and src[1]in old:regs[dest]=old[src[1]]
  elif op=='add':
   m=re.fullmatch(r'x\d+, (x\d+), #(0x[0-9a-f]+|\d+)',args)
   if m and isinstance(old.get(m[1]),int):
    n=old[m[1]]+int(m[2],0);regs[dest]='RQCaps'if n==cap else n
  elif op=='ldr'and mem and isinstance(old.get(mem[1]),int):
   n=old[mem[1]]+(int(mem[2],0)if mem[2]else 0)
   if n in slots:regs[dest]='RQCaps'
 return {'method':'Linear per-symbol register propagation of ADRP/ADR/ADD/MOV and direct RQCaps GOT loads; call-clobber x0..x18. Candidate references only, no branch merge or alias proof.','RQCapsGOTSlots':[hex(n)for n in sorted(slots)],'references':refs,'candidateWriterFunctions':sorted({r['function']for r in refs if r['writesCandidate']}),'candidateWriteInstructions':[r for r in refs if r['writesCandidate']]}

def main():
 result={'schema':'rrp-native-capability-reference-inventory-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'nativeCodeExecutedByThisScript':False,'libraries':{},'ARM64DirectReferences':None}
 names={'RQCaps','_Z17CanVideoCardDoDXTv','_Z17RQ_Command_rqInitRPc'}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,expected in chain.capture.PINS.items():
   for lib in('libGame.so','libmultiplayer.so','libImmEmulatorJ.so','librrprender.so'):
    member='lib/'+abi+'/'+lib
    if member not in apk.namelist():continue
    data=apk.read(member);e=chain.base.audit.ELF(data)
    if lib=='libGame.so':assert sha(data)==expected
    rodata=next((sec for sec in e.sections if sec['name']=='.rodata'),None)
    raw=data[rodata['offset']:rodata['offset']+rodata['size']]if rodata else b''
    result['libraries'][member]={'bytes':len(data),'sha256':sha(data),'ELFClass':e.bits,'matchingELFSymbols':[r for r in e.symbols if r['name']in names],'exactRQCapsLiteralInROData':len(re.findall(b'(?:^|\x00)RQCaps\x00',raw))}
    if abi=='arm64-v8a'and lib=='libGame.so':result['ARM64DirectReferences']=direct64(e,data)
 result['limits']=['Conservative ARM64 direct-reference candidates only, not a proof that no indirect or patched writer exists. ARM32 is covered by actual initializer fixtures, not a full-text reference scan.','Import absence or no rodata symbol-name literal does not rule out hardcoded-offset writes, resolver obfuscation, hooks or external/native plugins.','No library is loaded into a target process, and no context/driver or Game runs.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT/'probe_caps.py')]
 p=OUT/'references-v1.json';p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'directReferenceCount':len(result['ARM64DirectReferences']['references']),'candidateWriters':result['ARM64DirectReferences']['candidateWriterFunctions'],'librarySymbolMatches':{k:[r['name']for r in v['matchingELFSymbols']]for k,v in result['libraries'].items()}}),flush=True)
if __name__=='__main__':main()
