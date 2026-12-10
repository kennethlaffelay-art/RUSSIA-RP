"""Bounded A64 static GOT-reference snippets, not a live frame observation."""
from pathlib import Path
import hashlib,importlib.util,json,re,struct,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];HELPER=W/'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py';spec=importlib.util.spec_from_file_location('rrp_RO_count_ref',HELPER);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 paths=[R/'native-inventory.json',R/'camera-matrix-frame.json',R/'selected-global-joins.json'];docs=[json.loads(p.read_bytes())for p in paths];raw=(W/'work/interior-native-audit/arm64-v8a/libGame.so').read_bytes();e=base.audit.ELF(raw);slots=set()
 for s in e.sections:
  if s['type']!=4:continue
  for off in range(s['offset'],s['offset']+s['size'],s['entsize']):
   address,info=struct.unpack_from('<QQ',raw,off)
   if e.symbols[info>>32]['name']=='_ZN12CPointLights9NumLightsE':slots.add(address)
 functions={};functions.update(docs[0]['ABIs']['arm64-v8a']['selectedFreshStaticFunctions']);functions.update(docs[1]['ABIs']['arm64-v8a']['selectedNewFunctions']);functions.update(docs[2]['ABIs']['arm64-v8a']['additionalStaticFunctions']);refs=[]
 for name,f in functions.items():
  a=f['disassembly']
  for j,(first,second)in enumerate(zip(a,a[1:])):
   if first['op']!='adrp'or second['op']!='ldr':continue
   p=re.search(r'#(0x[0-9a-f]+)',first['args']);q=re.search(r'#(0x[0-9a-f]+)',second['args'])
   if not p or not q or int(p.group(1),16)+int(q.group(1),16)not in slots:continue
   pointer=second['args'].split(',')[0];window=a[j+2:j+10];zero=[x for x in window if x['op']=='str'and x['args']=='wzr, ['+pointer+']'];refs.append({'function':name,'referencePC':first['address'],'GOTSlot':hex(int(p.group(1),16)+int(q.group(1),16)),'pointerRegister':pointer,'following8Instructions':window,'candidateZeroStorePCs':[x['address']for x in zero],'notSSAOrControlFlowProven':True})
 out={'schema':'bounded-A64-static-NumLights-GOT-snippets-v1','sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in[Path(__file__),*paths]},'nativeExternalSHA256':sha(raw),'functionsInspected':len(functions),'references':refs,'runtimeMemoryRead':False,'GameCodeExecuted':False,'staticSnippetsNotFullRegisterLivenessProof':True};target=R/'count-reference-snippets.json';assert not target.exists();target.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'SHA256':sha(target.read_bytes()),'references':[(x['function'],x['candidateZeroStorePCs'])for x in refs]}))
if __name__=='__main__':main()
