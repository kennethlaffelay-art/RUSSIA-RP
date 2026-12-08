"""Conservative whole-.text direct branch/call inventory to queue lifecycle APIs.
ARM32 raw Thumb/ARM candidates in literal pools are retained as unproven.
Indirect pointers, dlsym and foreign modules are explicit gaps, not absent calls.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
spec=importlib.util.spec_from_file_location('rrp_lifecycle_calls',R/'audit_reuse.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
a=base.b.audit
NAMES=['_ZN11RenderQueue5ResetEv','_ZN11RenderQueue5FlushEv','_ZN11RenderQueue10InitializeEv','_ZN11RenderQueue4KillEv','_ZN11RenderQueue7ProcessEv','_ZN11RenderQueue6FinishEv','_ZN11RenderQueueC1Ev','_ZN11RenderQueueD1Ev']
ALIASES={'_ZN11RenderQueueC2Ev':'_ZN11RenderQueueC1Ev','_ZN11RenderQueueD2Ev':'_ZN11RenderQueueD1Ev'}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-world-next-direct-lifecycle-calls-v1','installedHooks':0,'allIndirectOrForeignPathsClosed':False,'ABIs':{}}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libGame.so');e=a.ELF(raw);slots={}
   for s in e.sections:
    if s['type']not in(4,9):continue
    for p in range(s['offset'],s['offset']+s['size'],s['entsize']):
     d,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',raw,p);slots[d]=e.symbols[info>>(32 if e.bits==64 else 8)]['name']
   targets={e.by_name[n]['address']&~1:n for n in NAMES};plt=next(s for s in e.sections if s['name']=='.plt')
   for p in range(plt['address'],plt['address']+plt['size'],16 if e.bits==64 else 4):
    t=base.b.consumer.imported_target(e,p,slots)
    if t and ALIASES.get(t['symbol'],t['symbol'])in NAMES:
     canonical=ALIASES.get(t['symbol'],t['symbol']);targets[p]=canonical
     if e.bits==32 and p>=plt['address']+4 and e.bytes(p-4,4)==bytes.fromhex('7847c046'):targets[p-4]=canonical
   functions=[s for s in e.symbols if s['section']and s['type']==2 and s['size']];proofpc={}
   def owners(pc):return sorted({s['name']for s in functions if(s['address']&~1)<=pc<(s['address']&~1)+s['size']})
   text=next(s for s in e.sections if s['name']=='.text');blob=raw[text['offset']:text['offset']+text['size']];rows=[]
   md=a.capstone.Cs(a.capstone.CS_ARCH_ARM,a.capstone.CS_MODE_THUMB)if e.bits==32 else None
   for off in range(0,len(blob)-4,4 if e.bits==64 else 2):
    pc=text['address']+off;word=struct.unpack_from('<I',blob,off)[0];candidate=[]
    if e.bits==64:
     if word&0x7c000000==0x14000000:
      delta=word&0x03ffffff
      if delta&0x02000000:delta-=1<<26
      candidate=[(pc+delta*4,'bl'if word&0x80000000 else'b','ARM64')]
    else:
     h=word&0xffff
     if h&0xf800 in(0xf000,0xe000):
      ins=next(iter(md.disasm(blob[off:off+4],pc)),None)
      if ins and ins.mnemonic.startswith(('b','bl'))and ins.op_str.startswith('#0x'):
       candidate.append((int(ins.op_str[1:],16)&~1,ins.mnemonic,'Thumb-raw-candidate'))
     if not(pc&3)and word&0x0e000000==0x0a000000:
      delta=word&0x00ffffff
      if delta&0x00800000:delta-=1<<24
      target=pc+8+delta*4
      if word>>28==15:target+=(word>>23)&2
      candidate.append((target&~1,'ARM-BL/B-candidate','ARM-raw-candidate'))
    for target,op,mode in candidate:
     if target not in targets:continue
     own=owners(pc);proven=e.bits==64
     if e.bits==32:
      for name in own:
       s=e.by_name[name];key=(s['address'],s['size'])
       if key not in proofpc:
        code=a.capstone.Cs(a.capstone.CS_ARCH_ARM,a.capstone.CS_MODE_THUMB if s['address']&1 else a.capstone.CS_MODE_ARM);proofpc[key]={i.address:(i.mnemonic,i.op_str)for i in code.disasm(e.bytes(s['address'],s['size']),s['address']&~1)}
       matched=proofpc[key].get(pc)
       if matched and matched[0].startswith(('b','bl'))and matched[1].startswith('#0x')and(int(matched[1][1:],16)&~1)==target:proven=True
     rows.append({'pc':hex(pc),'target':hex(target),'symbol':targets[target],'opcode':op,'executionMode':mode,'ownerFunctions':own,'matchesExportedFunctionInstructionBoundary':proven})
   out['ABIs'][abi]={'GameSHA256':sha(raw),'targets':{hex(p):n for p,n in sorted(targets.items())},'calls':rows,'counts':{n:sum(r['symbol']==n for r in rows)for n in NAMES},'provenInstructionCounts':{n:sum(r['symbol']==n and r['matchesExportedFunctionInstructionBoundary']for r in rows)for n in NAMES}}
   print(json.dumps({'abi':abi,'counts':out['ABIs'][abi]['counts'],'unprovenRawCandidates':sum(not r['matchesExportedFunctionInstructionBoundary']for r in rows)}),flush=True)
 out['sourceSHA256']=sha(Path(__file__).read_bytes());(R/'lifecycle-direct-calls.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
