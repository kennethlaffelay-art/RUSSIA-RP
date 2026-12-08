"""Conservative native field-offset writer candidates across every ELF function.
Matching offsets alone do NOT prove a queue pointer. Literal pools may produce
false positives; all candidates are retained, never silently classified safe.
"""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
spec=importlib.util.spec_from_file_location('rrp_reuse_inventory',R/'audit_reuse.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
a=base.b.audit
FIELDS={'arm64-v8a':{0x3e8:'mode',0x3e9:'mutexEnabled',0x3f8:'base',0x400:'end',0x408:'read',0x410:'flush',0x411:'finish',0x418:'head',0x420:'write',0x428:'lastOpcode'},'armeabi-v7a':{0x258:'mode',0x259:'mutexEnabled',0x260:'base',0x264:'end',0x268:'read',0x26c:'flush',0x26d:'finish',0x270:'head',0x274:'write',0x278:'lastOpcode'}}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-world-next-conservative-writer-scan-v1','completeQueueWriteCoverageProven':False,'offsetMatchIsNotPointerProof':True,'ABIs':{}}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi,fields in FIELDS.items():
   raw=z.read('lib/'+abi+'/libGame.so');e=a.ELF(raw)
   md=a.capstone.Cs(a.capstone.CS_ARCH_ARM64,a.capstone.CS_MODE_ARM)if e.bits==64 else a.capstone.Cs(a.capstone.CS_ARCH_ARM,a.capstone.CS_MODE_THUMB);md.detail=True;md.skipdata=True
   unique={}
   for s in e.symbols:
    if s['section']and s['type']==2 and s['size']:unique.setdefault((s['address'],s['size']),[]).append(s['name'])
   candidates=[];count=0
   for (address,size),names in sorted(unique.items()):
    ins=list(md.disasm(e.bytes(address,size),address&~(1 if e.bits==32 else 0)));count+=len(ins)
    for i,x in enumerate(ins):
     if x.id==0:continue
     stores=x.mnemonic.startswith(('str','stp','stl','strex','stm'))
     adds=x.mnemonic.startswith('add')
     matches=[]
     for op in x.operands:
      if stores and op.type==a.capstone.CS_OP_MEM and op.mem.disp in fields and x.reg_name(op.mem.base)not in('sp','wsp'):
       matches.append({'kind':'direct-offset-store','offset':hex(op.mem.disp),'fieldCandidate':fields[op.mem.disp],'baseRegister':x.reg_name(op.mem.base)})
      if adds and op.type==a.capstone.CS_OP_IMM and op.imm in fields:
       matches.append({'kind':'computed-field-address','offset':hex(op.imm),'fieldCandidate':fields[op.imm]})
     if matches:
      window=ins[max(0,i-5):min(len(ins),i+5)]
      candidates.append({'functionNames':names,'functionAddress':hex(address),'functionBytes':size,'pc':hex(x.address),'instruction':x.mnemonic+' '+x.op_str,'matches':matches,'window':[{'pc':hex(k.address),'op':k.mnemonic,'args':k.op_str}for k in window]})
   out['ABIs'][abi]={'GameSHA256':sha(raw),'uniqueELFFunctionRanges':len(unique),'instructionsScanned':count,'candidateInstructions':len(candidates),'candidateFunctionRanges':len({c['functionAddress']for c in candidates}),'candidates':candidates}
   print(json.dumps({k:v for k,v in out['ABIs'][abi].items()if k!='candidates'}|{'abi':abi}),flush=True)
 out['sourceSHA256']=sha(Path(__file__).read_bytes())
 (R/'field-writer-candidates.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
