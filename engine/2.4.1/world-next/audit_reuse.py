"""Read-only queue lifecycle/write-path inventory of the exact shipped Game ELF.
No native hooks, network, production writes, renderer calls or private data.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
spec=importlib.util.spec_from_file_location('rrp_reuse_boundary',W/'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def main():
 out={'schema':'rrp-world-next-native-reuse-inventory-v1','installedHooks':0,'productionBridgeEnabled':False,'completeCoverageClaimed':False,'ABIs':{}}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libGame.so');e=b.audit.ELF(raw)
   names=sorted({s['name']for s in e.symbols if s['section']and s['type']==2 and s['size']and('RenderQueue' in s['name']or s['name']=='_Z14GraphicsThreadPv' or ('RQ' in s['name']and 'RQ_Command_'not in s['name']and s['size']<8192))})
   e,report=b.inventory(raw,names)
   producers=sorted({s['name']for s in e.symbols if s['section']and s['type']==2 and s['size']and s['name'].startswith('_ZN')and 'RQ' in s['name']})
   got=[]
   for section in e.sections:
    if section['type']not in(4,9):continue
    for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
     dest,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',raw,off);idx=info>>(32 if e.bits==64 else 8)
     name=e.symbols[idx]['name']
     if name in('renderQueue','GraphicsThread','GraphicsFlushSemaphore','GraphicsFinishSemaphore'):got.append({'name':name,'slot':hex(dest),'target':hex(e.symbols[idx]['address'])})
   report.update(queueGlobalGOT=got,exportedRQMethods=producers)
   out['ABIs'][abi]=report
   print(json.dumps({'abi':abi,'lifecycleFunctions':[{'name':n,'address':hex(e.by_name[n]['address']),'size':e.by_name[n]['size']}for n in names],'rqMethods':len(producers),'queueGOT':got}),flush=True)
 out['sourceSHA256']=sha(Path(__file__).read_bytes())
 (R/'reuse-inventory.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
