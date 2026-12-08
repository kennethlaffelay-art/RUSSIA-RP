"""Conservative whole-text references to exact queue GOT/global addresses.
Canonical AArch64 ADRP/ADR/ADD/LDR and Thumb literal/ADD-PC/LDR forms only.
No assertion that arbitrary indirect/TLS/foreign pointer paths are absent.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
spec=importlib.util.spec_from_file_location('rrp_queue_refs',R/'audit_reuse.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
a=base.b.audit
def norm(r):return 'x'+r[1:]if r.startswith('w')and r[1:].isdigit()else r
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-world-next-canonical-queue-reference-scan-v1','wholeProgramPointerProof':False,'installedHooks':0,'ABIs':{}}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libGame.so');e=a.ELF(raw);got=0x84d190 if e.bits==64 else 0x6778ac;globaladdr=e.by_name['renderQueue']['address'];wanted=(got,globaladdr)
   text=next(s for s in e.sections if s['name']=='.text');blob=raw[text['offset']:text['offset']+text['size']]
   md=a.capstone.Cs(a.capstone.CS_ARCH_ARM64,a.capstone.CS_MODE_ARM)if e.bits==64 else a.capstone.Cs(a.capstone.CS_ARCH_ARM,a.capstone.CS_MODE_THUMB);md.detail=True
   funcs=[s for s in e.symbols if s['section']and s['type']==2 and s['size']];refs={};candidateAnchors=0
   for off in range(0,len(blob)-40,4 if e.bits==64 else 2):
    pc=text['address']+off;word=struct.unpack_from('<I',blob,off)[0]
    if e.bits==64:
     kind=word&0x9f000000
     if kind not in(0x90000000,0x10000000):continue
     imm=((word>>5)&0x7ffff)<<2|((word>>29)&3)
     if imm&(1<<20):imm-=1<<21
     address=((pc&~0xfff)+(imm<<12))if kind==0x90000000 else pc+imm
     if not any((address&~0xfff)==(t&~0xfff)for t in wanted):continue
    else:
     h1,h2=struct.unpack_from('<HH',blob,off);literal=None
     if h1&0xf800==0x4800:literal=((pc+4)&~3)+(h1&255)*4
     elif h1 in(0xf8df,0xf85f):literal=((pc+4)&~3)+(1 if h1==0xf8df else-1)*(h2&0xfff)
     if literal is None:continue
     try:value=struct.unpack('<I',e.bytes(literal,4))[0]
     except ValueError:continue
     if not(value in wanted or any(0<=t-value-pc-4<=36 for t in wanted)):continue
    candidateAnchors+=1;state={};window=[]
    for ins in md.disasm(blob[off:off+40],pc):
     op=ins.mnemonic;ops=ins.operands;sets={};at=ins.address
     window.append({'pc':hex(at),'op':op,'args':ins.op_str})
     def reg(o):
      name=norm(ins.reg_name(o.reg));return at+4 if name=='pc'else state.get(name)
     def value(o):return reg(o)if o.type==a.capstone.CS_OP_REG else o.imm if o.type==a.capstone.CS_OP_IMM else None
     if ops and ops[0].type==a.capstone.CS_OP_REG:
      dest=norm(ins.reg_name(ops[0].reg));v=None
      if op in('adrp','adr')and ops[1].type==a.capstone.CS_OP_IMM:v=ops[1].imm
      elif op.startswith('mov')and len(ops)==2:v=value(ops[1])
      elif op.startswith('add')and len(ops)in(2,3):
       left=state.get(dest)if len(ops)==2 else value(ops[1]);right=value(ops[-1])
       if left is not None and right is not None:v=left+right
      elif op.startswith('ldr'):
       mem=next((k for k in ops if k.type==a.capstone.CS_OP_MEM),None)
       if mem:
        n=norm(ins.reg_name(mem.mem.base));p=((at+4)&~3)if n=='pc'else state.get(n)
        if p is not None:
         address=p+mem.mem.disp
         if address in wanted:
          owners=sorted({s['name']for s in funcs if(s['address']&~1)<=at<(s['address']&~1)+s['size']})
          refs[at]={'pc':hex(at),'addressLoaded':hex(address),'kind':'queue-GOT-load'if address==got else'direct-queue-global-load','owners':owners,'canonicalWindow':list(window)}
         if address==got:v=globaladdr
         else:
          try:v=int.from_bytes(e.bytes(address,8 if e.bits==64 and ins.reg_name(ops[0].reg).startswith('x')else 4),'little')
          except ValueError:pass
      sets[dest]=v
     try:_,writes=ins.regs_access()
     except Exception:writes=[]
     for r in writes:state.pop(norm(ins.reg_name(r)),None)
     for r,v in sets.items():
      if v is not None:state[r]=v
     if op.startswith(('bl','blr','b.'))or op in('b','b.w','bx','ret'):break
   rows=[refs[p]for p in sorted(refs)];out['ABIs'][abi]={'GameSHA256':sha(raw),'textBytesScanned':len(blob),'candidateAnchors':candidateAnchors,'canonicalRefs':rows,'unownedCanonicalRefs':[r for r in rows if not r['owners']]}
   print(json.dumps({'abi':abi,'canonicalRefs':len(rows),'unownedRefs':sum(not r['owners']for r in rows),'ownerFunctions':len({n for r in rows for n in r['owners']})}),flush=True)
 out['sourceSHA256']=sha(Path(__file__).read_bytes());(R/'canonical-queue-refs.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
