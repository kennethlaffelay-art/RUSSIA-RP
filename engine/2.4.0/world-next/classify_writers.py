"""Conservative local register-chain classification of writer candidates.
This is not whole-program SSA, indirect-call closure or a memory-race proof.
It retains unresolved candidates and never equates offset match with ownership.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
spec=importlib.util.spec_from_file_location('rrp_writer_scan',R/'scan_field_writers.py');scan=importlib.util.module_from_spec(spec);spec.loader.exec_module(scan)
a=scan.a
def norm(r):
 if r.startswith('w')and r[1:].isdigit():return 'x'+r[1:]
 return {'fp':'r11','ip':'r12','sb':'r9','sl':'r10'}.get(r,r)
def sha(b):return hashlib.sha256(b).hexdigest()
def classify(e,s,got,globaladdr,fields):
 md=a.capstone.Cs(a.capstone.CS_ARCH_ARM64,a.capstone.CS_MODE_ARM)if e.bits==64 else a.capstone.Cs(a.capstone.CS_ARCH_ARM,a.capstone.CS_MODE_THUMB);md.detail=True;md.skipdata=True
 state={};name=s['name'];results=[];chain=[]
 if 'RenderQueue' in name and not any(k in name for k in('Initialize','Kill')):state['x0'if e.bits==64 else'r0']=('queue',0)
 def reg(n,pc=0):
  n=norm(n)
  if n=='pc':return ('constant',pc+4)
  return state.get(n)
 def plus(v,d):return (v[0],v[1]+d)if v and v[0]in('constant','queue')else None
 for x in md.disasm(e.bytes(s['address'],s['size']),s['address']&~(1 if e.bits==32 else 0)):
  if not x.id:continue
  ops=x.operands;op=x.mnemonic;sets={};at=x.address
  try:_,writes=x.regs_access()
  except Exception:writes=[]
  get=lambda o:reg(x.reg_name(o.reg),at)if o.type==a.capstone.CS_OP_REG else('constant',o.imm)if o.type==a.capstone.CS_OP_IMM else None
  if op.startswith(('str','stp','stl','strex')):
   for operand in ops:
    if operand.type!=a.capstone.CS_OP_MEM:continue
    val=plus(reg(x.reg_name(operand.mem.base),at),operand.mem.disp)
    if val and val[0]=='queue'and val[1]in fields:
     results.append({'pc':hex(at),'instruction':op+' '+x.op_str,'fieldOffset':hex(val[1]),'field':fields[val[1]],'pointerChain':chain[-10:]})
  if ops and ops[0].type==a.capstone.CS_OP_REG:
   dest=norm(x.reg_name(ops[0].reg));value=None
   if op in('adrp','adr')and len(ops)>1 and ops[1].type==a.capstone.CS_OP_IMM:value=('constant',ops[1].imm if e.bits==64 or op=='adrp'else((at+4)&~3)+ops[1].imm)
   elif op.startswith(('mov','orr'))and len(ops)==2:
    value=get(ops[1])
    if op=='movt'and value and state.get(dest,('x',0))[0]=='constant':value=('constant',(state[dest][1]&0xffff)|(value[1]<<16))
   elif op.startswith(('add','sub'))and len(ops)in(2,3):
    left=state.get(dest)if len(ops)==2 else get(ops[1]);right=get(ops[-1])
    if right and right[0]=='constant':value=plus(left,right[1]*(-1 if op.startswith('sub') else 1))
   elif op.startswith('ldr'):
    mem=next((k for k in ops if k.type==a.capstone.CS_OP_MEM),None)
    if mem:
     base=reg(x.reg_name(mem.mem.base),at)
     if x.reg_name(mem.mem.base)=='pc':base=('constant',(at+4)&~3)
     address=plus(base,mem.mem.disp)
     if address and address[0]=='constant':
      address=address[1]
      if address==got:value=('constant',globaladdr)
      elif address==globaladdr:value=('queue',0)
      else:
       try:value=('constant',int.from_bytes(e.bytes(address,8 if e.bits==64 and x.reg_name(ops[0].reg).startswith('x') else 4),'little'))
       except ValueError:pass
   sets[dest]=value
  for r in writes:state.pop(norm(x.reg_name(r)),None)
  for r,v in sets.items():
   if v is not None:state[r]=v
  if op.startswith(('bl','blr')):
   for n in(['x'+str(i)for i in range(19)]if e.bits==64 else['r0','r1','r2','r3','r12']):state.pop(n,None)
  if any(v and v[0]=='queue'for v in sets.values())or any(v==('constant',globaladdr)for v in sets.values()):chain.append({'pc':hex(at),'instruction':op+' '+x.op_str,'values':{k:list(v)for k,v in sets.items()if v is not None}})
 return results
def main():
 source=json.loads((R/'field-writer-candidates.json').read_text('utf8'));out={'schema':'rrp-world-next-local-queue-writer-chains-v1','wholeProgramProof':False,'linearRegisterChainsOnly':True,'ABIs':{}}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi,old in source['ABIs'].items():
   raw=z.read('lib/'+abi+'/libGame.so');e=a.ELF(raw);got=0x84d190 if e.bits==64 else 0x6778ac;globaladdr=e.by_name['renderQueue']['address'];rows=[];unresolved=[]
   addresses=sorted({int(c['functionAddress'],16)for c in old['candidates']})
   for addr in addresses:
    s=next(s for s in e.symbols if s['address']==addr and s['type']==2 and s['size'])
    writes=classify(e,s,got,globaladdr,scan.FIELDS[abi])
    if writes:rows.append({'name':s['name'],'address':hex(addr),'size':s['size'],'writes':writes})
    else:unresolved.append({'name':s['name'],'address':hex(addr),'size':s['size']})
   text=next(s for s in e.sections if s['name']=='.text');ranges=sorted((max(text['address'],s['address']&~1),min(text['address']+text['size'],(s['address']&~1)+s['size']))for s in e.symbols if s['section']and s['type']==2 and s['size']and text['address']<=s['address']<text['address']+text['size'])
   covered=0;end=text['address']
   for lo,hi in ranges:
    if hi>end:covered+=hi-max(end,lo);end=hi
   out['ABIs'][abi]={'GameSHA256':sha(raw),'queueGOT':hex(got),'queueGlobal':hex(globaladdr),'locallyTrackedWriterFunctions':rows,'unresolvedOffsetCandidateFunctions':unresolved,'dynsymTextCoverageBytes':covered,'textBytes':text['size'],'uncoveredTextBytes':text['size']-covered}
   print(json.dumps({'abi':abi,'trackedWriterFunctions':len(rows),'unresolvedOffsetCandidates':len(unresolved),'uncoveredTextBytes':text['size']-covered,'trackedNames':[r['name']for r in rows]}),flush=True)
 out['sourceSHA256']=sha(Path(__file__).read_bytes());(R/'local-writer-chains.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
