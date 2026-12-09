"""Passive ordinary time/weather registration references; never executes Game/MP.
Only selected ordinary RPC identifier/handler pairs are retained. No clock-control
caller body, storage operand, raw disassembly or code address is exported.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess,sys
sys.dont_write_bytecode=True
from elf_view import ELFView
from inspect_native_calls import observations,OBJ,reg,integer
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
PAIRS={'RPC_WorldTime':'_Z9WorldTimeP13RPCParameters','RPC_SetTimeEx':'_Z9SetTimeExP13RPCParameters','RPC_Weather':'_Z7WeatherP13RPCParameters'}
FUNCTIONS=['_Z12RegisterRPCsP18RakClientInterface','_Z18RegisterScriptRPCsP18RakClientInterface','_Z8InitGameP13RPCParameters','_ZN8CNetGameC1EPKciS1_S1_','_ZN5CGameC2Ev']
def sha(b):return hashlib.sha256(b).hexdigest()
def labels_at_calls(ins,view):
 regs={};found=[];symbols={s['value']:s['name'] for s in view.symbols if s['name'] and s['section']}
 def atom(value):
  if value is None:return None
  if value[0]=='label':return value[1]
  if value[0]=='address':return symbols.get(value[1])
  return None
 for op,args in ins:
  ps=[p.strip() for p in args.split(',')]
  if op in ('adrp','adr'):
   m=re.match(r'(0x[0-9a-f]+)',ps[1]);regs[reg(ps[0])]=('address',int(m.group(1),16)) if m else None
  elif op=='add' and len(ps)>2:
   src=regs.get(reg(ps[1]));n=integer(ps[2]);regs[reg(ps[0])]=('address',src[1]+n) if src and src[0]=='address' and n is not None else None
  elif op=='mov' and len(ps)>1:regs[reg(ps[0])]=regs.get(reg(ps[1]))
  elif op.startswith('ldr'):
   m=re.match(r'([^,]+),\s*\[([^,\]]+)(?:,\s*([^\]]+))?\]',args)
   if m:
    dest=reg(m.group(1));base=regs.get(reg(m.group(2)));delta=integer(m.group(3) or '0');value=None
    if base and base[0]=='address' and delta is not None:
     reloc=view.relocations.get(base[1]+delta)
     if reloc and reloc['symbol']:value=('label',reloc['symbol'])
    regs[dest]=value
  if op in ('bl','blr'):
   rid=atom(regs.get('x1'));handler=atom(regs.get('x2'))
   if rid in PAIRS and handler==PAIRS[rid]:found.append({'RPCIdentifierSymbol':rid,'handler':handler,'argumentPairObservedAtIndirectCall':op=='blr'})
   for i in range(19):regs.pop('x'+str(i),None)
 return found
def main():
 inv=json.loads((OUT/'native-inventory.json').read_text('utf8'));pins={Path(x['path']).name:x for x in inv['libraries'] if '/arm64-' in x['APKMember']}
 views={};paths={}
 for name,pin in pins.items():
  p=WS/pin['path'];data=p.read_bytes();assert (len(data),sha(data))==(pin['bytes'],pin['sha256']);views[name]=ELFView(data);paths[name]=p
 view=views['libmultiplayer.so'];rows=[]
 for name in FUNCTIONS:
  s=view.by_name[name];assert 0<s['size']<=8192
  r=subprocess.run([str(OBJ),'-d','--no-show-raw-insn','--demangle','--start-address='+str(s['value']),'--stop-address='+str(s['value']+s['size']),str(paths['libmultiplayer.so'])],capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0
  ins=[]
  for line in r.stdout.splitlines():
   m=re.match(r'\s*[0-9a-f]+:\s+([a-z0-9.]+)\s*(.*)',line)
   if m:ins.append((m.group(1),m.group(2).split('//',1)[0].strip()))
  assert len(ins)==s['size']//4
  events,calls=observations(ins,view,views['libGame.so'])
  wanted=set(PAIRS)|set(PAIRS.values())|{'_ZN5CGame12SetWorldTimeEii','_ZN5CGame15SetWorldWeatherEi','_ZN8CNetGame14InitGameLogicEv','_ZN5CGame11EnableClockEb'}
  rows.append({'symbol':name,'bodyBytes':s['size'],'bodySHA256':sha(view.symbol_bytes(name)),'instructionsDecoded':len(ins),'ordinaryRPCRegistrationPairs':labels_at_calls(ins,view),'relevantSymbolReferences':sorted({x['symbol'] for x in events if x.get('symbol') in wanted}),'relevantExactNamedCalls':[x for x in calls if x['labelIsExactSymbol'] and x['symbol'].removesuffix('@plt') in wanted]})
 out={'schema':'rrp-world-environment-passive-registration-reference-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'static_selected_registration_arguments_not_live_registration','memberSHA256':pins['libmultiplayer.so']['sha256'],'functions':rows,'limits':['Only ordinary RPC94/29/152 arguments are exported; generic bootstrap consumers are bounded reference evidence.','Linear register provenance is not full CFG or end-to-end entrypoint/phone execution proof.','InitGame invocation, server serializer and rendered frame are not observed.','No raw instructions, code addresses, storage operands, clock-control caller body, Game/VM/network execution or edits.']}
 (OUT/'registration-reference.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'bodies':len(rows),'bytes':sum(x['bodyBytes'] for x in rows),'ordinaryPairs':sum(len(x['ordinaryRPCRegistrationPairs']) for x in rows),'nativeExecuted':False}))
if __name__=='__main__':main()
