"""Current-pinned passive world environment ELF inventory; no .so execution."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,sys
sys.dont_write_bytecode=True
from elf_view import ELFView
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
PATTERN=re.compile(r'Weather|WorldTime|Clock|TimeCycle|SetTime|SetPlayerTime|RPC_.*Time')
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 cp=WS/'work/project-study-20261209/study/cache/evidence.json';cache=json.loads(cp.read_text('utf8'));libraries=[]
 for abi,pins in cache['nativeLibraries'].items():
  for lib,pin in pins.items():
   p=WS/'work/interior-native-audit'/abi/lib;b=p.read_bytes();assert (len(b),sha(b))==(pin['bytes'],pin['sha256'])
   view=ELFView(b); selected=[]
   for s in view.symbols:
    if not PATTERN.search(s['name']):continue
    row={'name':s['name'],'defined':bool(s['section']),'type':s['type'],'binding':s['binding'],'bytes':s['size']}
    if s['name'].startswith('RPC_') and s['section'] and s['size']==4:
     row['initialU32FromPinnedELFData']=struct.unpack('<I',view.symbol_bytes(s['name']))[0]
    selected.append(row)
   libraries.append({'path':p.relative_to(WS).as_posix(),'APKMember':f'lib/{abi}/{lib}',
     'bytes':len(b),'sha256':sha(b),'currentMemberPinMatched':True,'ELFbits':view.bits,'machine':view.machine,'symbols':selected})
 result={'schema':'rrp-world-environment-current-native-inventory-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'passive_current_pinned_symbols','cacheEvidence':bind(cp),'APK':dict(cache['APK'],wholeAPKHashInherited=True),
  'ELFParser':bind(OUT/'elf_view.py'),'libraries':libraries,
  'limits':['Project .so read as existing file data only; no native library load, Game/VM/emulator/GPU or network action.',
   'Symbol or initial RPC constant existence alone does not establish registration, invocation, current phone path or shader state ownership.',
   'Whole APK hash inherited from cache evidence; each local Game/MP member-sized copy freshly matches its pinned APK member hash.',
   'Initial file bytes are not current process memory; zero-initialized gameplay globals are not observed live state.']}
 (OUT/'native-inventory.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'libraries':len(libraries),'RPCconstants':[{ 'member':r['APKMember'],
   'constants':{s['name']:s['initialU32FromPinnedELFData'] for s in r['symbols'] if 'initialU32FromPinnedELFData' in s}} for r in libraries if r['APKMember'].endswith('libmultiplayer.so')]}))
if __name__=='__main__':main()
