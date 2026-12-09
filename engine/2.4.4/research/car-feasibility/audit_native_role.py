"""Read-only exact ELF reflection role/setter inventory; no hooks installed."""
from pathlib import Path
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent; WS=OUT.parents[3]
spec=importlib.util.spec_from_file_location('rrp_car_audit',WS/'work/scene-upgrade-20261206/native-research/audit_shadows.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 result={'schema':'rrp-morning-native-reflection-role-v1','executedNativeCode':False,'GLExecuted':False,'libraries':[]}
 for abi in ('arm64-v8a','armeabi-v7a'):
  with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:data=z.read(f'lib/{abi}/libGame.so')
  e=a.ELF(data);plt=next(s for s in e.sections if s['name']=='.plt');rel=next(s for s in e.sections if s['name'] in ('.rela.plt','.rel.plt'));table={}
  for i,o in enumerate(range(rel['offset'],rel['offset']+rel['size'],rel['entsize'])):
   if e.bits==64:slot,info,_=struct.unpack_from('<QQq',data,o);idx=info>>32;pc=plt['address']+32+16*i
   else:slot,info=struct.unpack_from('<II',data,o);idx=info>>8;pc=plt['address']+20+12*i
   table[pc]={'name':e.symbols[idx]['name'],'slot':hex(slot)}
  names=('_Z10SetReflMapf','_Z16SetEnvMapTextureP9RwTexturefff5RwV2d','_Z11ResetEnvMapv','_Z13emu_SetEnvMapPvfi','_Z15emu_ResetEnvMapv')
  funcs={}
  for n in names:
   if n in e.by_name:
    s=e.by_name[n];lines=a.disassemble(e,s);funcs[n]={'symbol':s,'assembly':lines,'calls':[{**l,'callee':table.get(int(l['args'][1:],16))}for l in lines if l['op']in('bl','b')and l['args'].startswith('#')]}
  patched=[]
  if e.bits==64:
   for pc in(0x810ea0,0x810ed4):
    try:patched.append({'address':hex(pc),'assembly':a.disassemble(e,{'address':pc,'size':52})})
    except ValueError:patched.append({'address':hex(pc),'fileBacked':False,'scope':'Runtime trampoline contents not present in ELF section bytes; do not infer executed path.'})
  result['libraries'].append({'abi':abi,'sha256':sha(data),'functions':funcs,'packagedPatchFragments':patched})
 (OUT/'native-role-proof.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({x['abi']:{n:{'address':hex(f['symbol']['address']),'size':f['symbol']['size'],'calls':f['calls']}for n,f in x['functions'].items()}for x in result['libraries']},indent=2))
if __name__=='__main__':main()
