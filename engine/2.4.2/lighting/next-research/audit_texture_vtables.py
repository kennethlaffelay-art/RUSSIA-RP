"""Read exact relocated texture vtables; no inferred object layout at runtime."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
spec=importlib.util.spec_from_file_location('rrp_sampler_vtable_base',OLD/'lighting/headlights/verify_native_abi.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-evening-texture-vtables-v1','installedHooks':0,'productionModified':False,'ABIs':{}}
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.1.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   data=z.read('lib/'+abi+'/libGame.so');is64=abi=='arm64-v8a';u=base.Uc(base.UC_ARCH_ARM64,base.UC_MODE_ARM)if is64 else base.Uc(base.UC_ARCH_ARM,base.UC_MODE_THUMB);u.mem_map(0,0x4000000);e=base.load(u,data,0);ptr=e.bits//8
   addresses={}
   for s in e.symbols:
    if s['section']and s['type']==2:addresses.setdefault(s['address']&~1,[]).append(s['name'])
   rows=[]
   for s in e.symbols:
    if not s['section']or not s['name'].startswith('_ZTV')or'Texture'not in s['name']or not s['size']:continue
    entries=[]
    for off in range(0,s['size'],ptr):
     value=struct.unpack('<Q'if is64 else'<I',u.mem_read(s['address']+off,ptr))[0]
     entries.append({'tableOffset':hex(off),'value':hex(value),'functionSymbols':addresses.get(value&~1,[]),'vptrMethodOffset':hex(off-2*ptr)if off>=2*ptr else None})
    rows.append({'symbol':s,'entries':entries})
   out['ABIs'][abi]={'GameSHA256':sha(data),'vtables':rows}
   print(json.dumps({'abi':abi,'vtables':[{'name':r['symbol']['name'],'methods':[{k:v for k,v in m.items()if k in('functionSymbols','vptrMethodOffset')}for m in r['entries']if any('Aniso'in n for n in m['functionSymbols'])]}for r in rows]}),flush=True)
 out['limits']=['Vtable association proves available method targets only; native callers may use indirect subclasses and startup-selected instances. No dynamic receiver, texture semantic class or full indirect call closure is established.']
 (ROOT/'texture-vtables.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
