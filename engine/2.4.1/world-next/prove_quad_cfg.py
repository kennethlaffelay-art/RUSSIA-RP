"""Finite intraprocedural control-flow evidence for native ALT copy emission.
Does not execute the GL callee chain or prove its live packet/GPU count.
"""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parent;W=R.parents[2]
INPUT=W/'work/engine-upgrade-20261208/world/queue-interface-proof.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 source=json.loads(INPUT.read_text('utf8'));out={'schema':'rrp-world-next-alt-copy-intraprocedural-cfg-v1','installedHooks':0,'actualNativeDrawCountProven':False,'ABIs':{}}
 for abi,row in source['abis'].items():
  fn=row['functions']['_Z24emu_FlushAltRenderTargetv'];ins=fn['disassembly'];nodes={int(x['address'],16):x for x in ins};addresses=sorted(nodes);nextpc={a:b for a,b in zip(addresses,addresses[1:])};graph={}
  for pc,x in nodes.items():
   op=x['op'];args=x['args'];succ=[];ret=op=='ret'or(op.startswith('pop')and'pc'in args)or(op=='bx'and args=='lr')
   iscall=op.startswith(('bl','blr'))and op not in('ble','bls','blt','blo')
   match=re.search(r'#0x([0-9a-f]+)$',args);target=int(match.group(1),16)if match else None
   unconditional=op in('b','b.w')
   conditional=(op.startswith('b')or op.startswith(('cb','tb'))or(op.startswith('pop')and'pc'in args))and not iscall and not ret and not unconditional
   # Thumb conditional POP may return OR fall through. It does not jump back.
   if ret:
    if op not in('ret','pop','pop.w','bx')and pc in nextpc:succ.append(nextpc[pc])
   elif unconditional:
    if target in nodes:succ.append(target)
   elif conditional:
    if target in nodes:succ.append(target)
    if pc in nextpc:succ.append(nextpc[pc])
   elif pc in nextpc:succ.append(nextpc[pc])
   graph[pc]=succ
  entry=fn['address']&~1;reachable=set();pending=[entry]
  while pending:
   pc=pending.pop()
   if pc in reachable:continue
   reachable.add(pc);pending.extend(graph[pc])
  calls=fn['calls'];pick=lambda name:[int(c['pc'],16)for c in calls if c.get('symbol')==name and int(c['pc'],16)in reachable]
  begins=pick('_Z11emu_glBeginj');ends=pick('_Z9emu_glEndv');vertices=pick('_Z14emu_glVertex3ffff');assert len(begins)==len(ends)==1 and len(vertices)==4
  # A node is cyclic iff a successor can reach it again. The graph is tiny.
  def cyclic(origin):
   todo=list(graph[origin]);seen=set()
   while todo:
    pc=todo.pop()
    if pc==origin:return True
    if pc not in seen:seen.add(pc);todo.extend(graph[pc])
   return False
  assert not any(cyclic(pc)for pc in begins+ends+vertices)
  predecessors={p:set()for p in reachable}
  for p in reachable:
   for q in graph[p]:
    if q in reachable:predecessors[q].add(p)
  dom={p:({p}if p==entry else set(reachable))for p in reachable};changed=True
  while changed:
   changed=False
   for p in sorted(reachable-{entry}):
    d={p}|set.intersection(*(dom[q]for q in predecessors[p]))if predecessors[p]else{p}
    if d!=dom[p]:dom[p]=d;changed=True
  assert begins[0]in dom[ends[0]]and all(p in dom[ends[0]]for p in vertices)
  out['ABIs'][abi]={'GameSHA256':row['sha256'],'reachableInstructions':len(reachable),'beginCallPC':hex(begins[0]),'endCallPC':hex(ends[0]),'vertexCallPCs':[hex(p)for p in vertices],'beginAndFourVerticesDominateEnd':True,'copyCallsitesAreOutsideAllLocalCFGCycles':True,'atMostOneBeginEndSiteExecutionPerNonReentrantInvocation':True,'limitation':'Intraprocedural Game CFG only. Callee reentrancy, emu_glEndInternal packet generation, MP redirection and live GL/FBO source/target are separate obligations.'}
  print(json.dumps({'abi':abi,'reachableInstructions':len(reachable),'uniqueAcyclicQuadEmissionSite':True}),flush=True)
 out['inputSHA256']=sha(INPUT.read_bytes());out['sourceSHA256']=sha(Path(__file__).read_bytes());(R/'alt-copy-cfg-proof.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
