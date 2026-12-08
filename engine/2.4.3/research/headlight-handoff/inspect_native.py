from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
helper=W/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py'
s=importlib.util.spec_from_file_location('handoff_native_base',helper);base=importlib.util.module_from_spec(s);s.loader.exec_module(base)

def main():
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:data=z.read('lib/arm64-v8a/libGame.so')
 assert hashlib.sha256(data).hexdigest()=='89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'
 from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM
 u=Uc(UC_ARCH_ARM64,UC_MODE_ARM);u.mem_map(0,0x4000000);e=base.load(u,data,0)
 names=['_Z13RwFrameGetLTMP7RwFrame','_Z22GetCurrentObjectMatrixv','_Z12emu_glEnablej','_Z13emu_glDisablej','_Z12emu_glLightfjjf']
 functions={n:{'symbol':e.by_name[n],'disassembly':base.disassemble(e,e.by_name[n])}for n in names}
 slots={}
 for address in(0x84f318,0x850760,0x84f108,0x84ece8,0x89b310,0x84c288):
  value=struct.unpack('<Q',bytes(u.mem_read(address,8)))[0]
  slots[hex(address)]={'value':hex(value),'symbols':[s['name']for s in e.symbols if s['section']and s['address']==value]}
 report={'GameSHA256':hashlib.sha256(data).hexdigest(),'functions':functions,'loadedRelocatedPointers':slots,'VMMapBytes':0x4000000}
 (OUT/'native-slices.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 for n,f in functions.items():
  print(n,hex(f['symbol']['address']),f['symbol']['size'])
  for row in f['disassembly']:print(row['address'],row['op'],row['args'])
 print(json.dumps(slots,indent=2))
if __name__=='__main__':main()
