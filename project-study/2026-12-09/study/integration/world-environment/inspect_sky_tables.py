"""Bounded initial sky tables and static Process references in exact arm64 MP.
No RenderDome blend/depth analysis, asset loading, native/VM/GPU or cache edits.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,subprocess,sys,zipfile
sys.dont_write_bytecode=True
from elf_view import ELFView
from inspect_native_calls import OBJ,observations
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def string_at(view,address):
 out=bytearray()
 for delta in range(256):
  b=view.at(address+delta,1)
  if b is None:return None
  if b==b'\0':
   try:s=out.decode('ascii')
   except UnicodeDecodeError:return None
   return s if s and re.fullmatch(r'[A-Za-z0-9_./\\ -]+',s) else None
  out.extend(b)
 return None
def pointer_string(view,location):
 rel=view.relocations.get(location)
 if rel and rel['symbol']:
  s=view.by_name.get(rel['symbol']);address=s['value']+(rel['addend'] or 0) if s and s['section'] else None
 elif rel and rel['addend'] is not None:address=rel['addend']
 else:
  raw=view.at(location,8);address=struct.unpack('<Q',raw)[0] if raw else None
 return string_at(view,address) if address is not None else None
def main():
 inv=json.loads((OUT/'native-inventory.json').read_text('utf8'));pins={Path(x['path']).name:x for x in inv['libraries'] if '/arm64-' in x['APKMember']};views={};paths={}
 for name,pin in pins.items():
  p=WS/pin['path'];data=p.read_bytes();assert (len(data),sha(data))==(pin['bytes'],pin['sha256']);views[name]=ELFView(data);paths[name]=p
 view=views['libmultiplayer.so'];tables=[]
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk') as z:blob=z.read('assets/unified/source-plan.json')
 assert sha(blob)=='4f70e31f020594225f9b05e486ef04e076ebb24e639490dac8d7550dabffd522';plan=json.loads(blob);index={x['path'].lower():x for x in plan['files']}
 for leaf in ('SKY_MODELS','SKY_MODELS_BLUR','SKY_TEXTURES'):
  name='_ZN7CSkyBox'+str(len(leaf))+leaf+'E';s=view.by_name[name];assert s['size']==32
  names=[pointer_string(view,s['value']+8*i) for i in range(4)];rows=[]
  for i,text in enumerate(names):
   projected=index.get((text or '').replace('\\','/').lower());candidates=[x for x in plan['files'] if text and Path(x['path']).stem.lower()==text.lower()]
   rows.append({'slot':i,'configuredString':text,'exactStringPathMatch':projected['path'] if projected else None,'sourcePlanStemCandidates':[{'path':x['path'],'sha256':x['sha256']} for x in candidates],'loaderResolutionProven':False})
  tables.append({'symbol':name,'bodyBytes':s['size'],'rawTableSHA256':sha(view.symbol_bytes(name)),'slots':rows})
 state=[]
 for leaf in ('m_bAutoTimeOfDay','ms_bEnabled','m_iSkyType','m_fSkyMixCoef'):
  name='_ZN7CSkyBox'+str(len(leaf))+leaf+'E';s=view.by_name[name];b=view.symbol_bytes(name);assert s['size'] in (1,4)
  state.append({'symbol':name,'bytes':s['size'],'initialValueFromELF':struct.unpack('<f' if leaf=='m_fSkyMixCoef' else '<I',b)[0] if len(b)==4 else b[0],'liveBindingProven':False})
 names=['_ZN7CSkyBox7ProcessEb','_ZN7CSkyBox12EnsureAssetsEv'];functions=[]
 for name in names:
  s=view.by_name[name];assert 0<s['size']<=2048
  result=subprocess.run([str(OBJ),'-d','--no-show-raw-insn','--demangle','--start-address='+str(s['value']),'--stop-address='+str(s['value']+s['size']),str(paths['libmultiplayer.so'])],capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW);assert result.returncode==0
  ins=[]
  for line in result.stdout.splitlines():
   m=re.match(r'\s*[0-9a-f]+:\s+([a-z0-9.]+)\s*(.*)',line)
   if m:ins.append((m.group(1),m.group(2).split('//',1)[0].strip()))
  assert len(ins)==s['size']//4
  events,calls=observations(ins,view,views['libGame.so'])
  functions.append({'symbol':name,'bodyBytes':s['size'],'bodySHA256':sha(view.symbol_bytes(name)),'selectedSymbolReferences':sorted({x['symbol'] for x in events if x.get('symbol','').startswith(('_ZN7CSkyBox','_ZN10CTimeCycle','_ZN6CClock'))}),'exactNamedCalls':[x for x in calls if x['labelIsExactSymbol']],'unqualifiedNearestSymbolAnchors':sum(not x['labelIsExactSymbol'] for x in calls)})
 helperCall=any('UpdateFromGameClock' in c['symbol'] for c in functions[0]['exactNamedCalls'])
 result={'schema':'rrp-world-environment-sky-initial-tables-and-Process-references-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'static_initial_asset_strings_not_phone_load','memberSHA256':pins['libmultiplayer.so']['sha256'],'sourcePlanSHA256':sha(blob),'initialPointerTables':tables,'initialStateFromELF':state,'functions':functions,'exactNamedProcessToClockHelperCallObserved':helperCall,'limits':['ELF initial weak-symbol values and configured strings are not live global binding or phone state.','Matching a source-plan path establishes intended cache bytes, not actual file/texture resolution or GPU asset load.','Static Process call/reference evidence does not establish entrypoint scheduling, active auto-time setting or an observed rendered frame.','Absence of an exact named helper call here does not exclude inlined/indirect logic; no such equivalence is inferred.','Only arm64 tables/ordinary consumer references qualified; no RenderDome blend/depth or full sky shader analysis.','No raw instructions, numeric code addresses, storage operands, clock-control caller, native/VM/GPU/network or edits.']}
 (OUT/'sky-tables-and-process.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'tables':len(tables),'slots':sum(len(x['slots']) for x in tables),'sourcePlanStemCandidates':sum(len(x['sourcePlanStemCandidates']) for t in tables for x in t['slots']),'bodies':len(functions),'nativeExecuted':False}))
if __name__=='__main__':main()
