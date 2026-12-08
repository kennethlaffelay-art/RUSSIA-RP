"""Derive an unnamed queue writer entry from three exact exported tail branches.
The body is read-only disassembly/register-chain evidence, not a detour target.
"""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
spec=importlib.util.spec_from_file_location('rrp_anonymous_writer',R/'classify_writers.py');writer=importlib.util.module_from_spec(spec);spec.loader.exec_module(writer)
base=writer.scan.base;a=writer.a
WRAPPERS=['_Z27_rwOpenGLRasterRenderScaledPvS_i','_Z21_rwOpenGLRasterRenderPvS_i','_Z25_rwOpenGLRasterRenderFastPvS_i']
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-world-next-anonymous-raster-queue-writer-v1','installedHooks':0,'actualGameProcess':False,'ABIs':{}}
 calls=json.loads((R/'lifecycle-direct-calls.json').read_text('utf8'))
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libGame.so');e,r=base.b.inventory(raw,WRAPPERS);branches=[]
   for name in WRAPPERS:
    ins=r['functions'][name]['disassembly'];last=ins[-1]
    assert last['op']in('b','b.w')and last['args'].startswith('#0x')
    branches.append({'wrapper':name,'pc':last['address'],'entry':last['args'][1:],'instruction':last})
   entries={int(b['entry'],16)for b in branches};assert len(entries)==1;entry=entries.pop()
   end=e.by_name['_Z21_rwOpenGLRasterRenderPvS_i']['address']&~1;assert entry<end
   sym={'name':'anonymous_body_reached_by_three_exported_raster_tail_branches','address':entry|(0 if e.bits==64 else 1),'size':end-entry}
   dis=base.b.asm(e,sym);got=0x84d190 if e.bits==64 else 0x6778ac
   stores=writer.classify(e,sym,got,e.by_name['renderQueue']['address'],writer.scan.FIELDS[abi])
   assert stores and all(w['field']in('head','write','lastOpcode')for w in stores)
   targets={int(p,16):n for p,n in calls['ABIs'][abi]['targets'].items()};reached=[]
   for ins in dis:
    if not ins['op'].startswith('b')or not ins['args'].startswith('#0x'):continue
    target=int(ins['args'][1:],16)&~1
    if target in targets:reached.append({'pc':ins['address'],'symbol':targets[target],'instruction':ins})
   unresolved=[c for c in calls['ABIs'][abi]['calls']if not c['matchesExportedFunctionInstructionBoundary']]
   resolved=[c for c in unresolved if any(c['pc']==k['pc']and c['symbol']==k['symbol']for k in reached)]
   assert len(resolved)==(0 if e.bits==64 else 6)
   out['ABIs'][abi]={'GameSHA256':sha(raw),'entryDerivation':branches,'bodyEntry':hex(entry),'upperBoundFromNextExportedWrapper':hex(end),'bodyBytes':end-entry,'disassembly':dis,'localQueueWriteChains':stores,'lifecycleCallsInBody':reached,'resolvesPreviouslyUnprovenCallPCs':resolved,'noRewindStoreInLocallyTrackedBody':True,'limitation':'The whole body range includes a Thumb literal pool where applicable. Register chains and callsites are evidence; no live lifetime/GL/ABI detour claim.'}
   print(json.dumps({'abi':abi,'bodyEntry':hex(entry),'bodyBytes':end-entry,'queueWrites':len(stores),'resolvedCallPCs':len(resolved)}),flush=True)
 out['sourceSHA256']=sha(Path(__file__).read_bytes());(R/'anonymous-raster-helper-proof.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
