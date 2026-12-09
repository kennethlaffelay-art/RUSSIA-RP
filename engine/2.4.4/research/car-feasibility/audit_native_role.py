"""Read-only exact ELF reflection role/setter inventory; no hooks installed."""
from pathlib import Path
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent; WS=OUT.parents[3]
spec=importlib.util.spec_from_file_location('rrp_car_audit',WS/'work/scene-upgrade-20261206/native-research/audit_shadows.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
def sha(b):return hashlib.sha256(b).hexdigest()
class ELFWithLoadRanges(a.ELF):
 def bytes(self,address,size):
  try:return super().bytes(address,size)
  except ValueError:
   address&=~1 if self.bits==32 else -1
   phoff=struct.unpack_from('<Q'if self.bits==64 else'<I',self.data,32 if self.bits==64 else 28)[0]
   width,count=struct.unpack_from('<HH',self.data,54 if self.bits==64 else 42)
   for i in range(count):
    row=struct.unpack_from('<IIQQQQQQ'if self.bits==64 else'<IIIIIIII',self.data,phoff+i*width)
    typ,offset,va,fs=(row[0],row[2],row[3],row[5])if self.bits==64 else(row[0],row[1],row[2],row[4])
    if typ==1 and va<=address and address+size<=va+fs:return self.data[offset+address-va:offset+address-va+size]
   raise
def main():
 result={'schema':'rrp-morning-native-reflection-role-v1','executedNativeCode':False,'GLExecuted':False,'libraries':[]}
 for abi in ('arm64-v8a','armeabi-v7a'):
  with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:data=z.read(f'lib/{abi}/libGame.so')
  e=ELFWithLoadRanges(data);plt=next(s for s in e.sections if s['name']=='.plt');rel=next(s for s in e.sections if s['name'] in ('.rela.plt','.rel.plt'));table={}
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
   for pc,length in((0x810ea0,52),(0x810ed4,36),(0x810fac,592),(0x8111fc,108)):
    patched.append({'address':hex(pc),'fileBackedByPTLoad':True,'sectionTableCovered':False,'boundedSliceBytes':length,'assembly':a.disassemble(e,{'address':pc,'size':length})})
  extra={}
  if e.bits==64:
   extra={'appendedClassifierStrings':{hex(pc):e.bytes(pc,256).split(b'\0')[0].decode('ascii')for pc in(0x811270,0x811304,0x81132e,0x811346,0x81137d,0x8113c3,0x8113e8)},'callee574218':[s for s in e.symbols if s['address']==0x574218]}
  result['libraries'].append({'abi':abi,'sha256':sha(data),'functions':funcs,'packagedPatchFragments':patched,**extra})
 (OUT/'native-role-proof.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({x['abi']:{n:{'address':hex(f['symbol']['address']),'size':f['symbol']['size'],'calls':f['calls']}for n,f in x['functions'].items()}for x in result['libraries']},indent=2))
if __name__=='__main__':main()
