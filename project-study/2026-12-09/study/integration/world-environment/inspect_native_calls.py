"""Bounded passive ARM64 world-state call/global-reference evidence.
Only trusted host llvm-objdump runs. Raw disassembly/addresses stay in RAM.
Linear reference observations do not constitute executed control flow.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,re,struct,subprocess,sys
sys.dont_write_bytecode=True
from elf_view import ELFView
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
OBJ=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/llvm-objdump.exe')
FUNCTIONS={
 'libmultiplayer.so':['_Z9WorldTimeP13RPCParameters','_Z9SetTimeExP13RPCParameters','_Z7WeatherP13RPCParameters',
 '_ZN5CGame12SetWorldTimeEii','_ZN5CGame12GetWorldTimeEPiS0_',
 '_ZN5CGame15SetWorldWeatherEi','_ZN5CGame11EnableClockEb','_ZN6CClock11InjectHooksEv',
 '_ZN8CWeather11InjectHooksEv','_ZN10CTimeCycle11InjectHooksEv','_ZN7CSkyBox19UpdateFromGameClockEv',
 '_ZN8CNetGame7ProcessEv'],
 'libGame.so':['_ZN8CWeather12ForceWeatherEs','_ZN8CWeather15ForceWeatherNowEs','_ZN6CClock12SetGameClockEhhh',
 '_ZN6CClock6UpdateEv','_ZN10CTimeCycle6UpdateEv','_ZN10CTimeCycle19CalcColoursForPointE7CVectorP10CColourSet']}
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 b=p.read_bytes()
 try: name=p.relative_to(WS).as_posix()
 except ValueError: name=str(p)
 return {'path':name,'bytes':len(b),'sha256':sha(b)}
def reg(s):return 'x'+s[1:] if re.fullmatch('[xw][0-9]+',s) else s
def integer(s):
 m=re.fullmatch(r'#?(-?(?:0x[0-9a-f]+|[0-9]+))',s.strip())
 return int(m.group(1),0) if m else None
def observations(instructions,view,game):
 regs={}; events=[]; calls=[]
 # Parameter labels are deliberately generic; consumers identify function signature separately.
 for i in range(8):regs['x'+str(i)]=('argument',i)
 def address_name(value):
  if value[0]=='game_address':
   va=value[1]
   matches=[s for s in game.symbols if s['section'] and s['value']<=va<s['value']+max(1,s['size'])]
   if matches:
    best=min(matches,key=lambda s:(s['value']!=va,s['size']))
    return best['name']
  if value[0]=='symbol_pointer':return value[1]
  return None
 def memory(operand):
  m=re.fullmatch(r'\[([xw][0-9]+)(?:,\s*([^\]]+))?\]',operand.strip())
  if not m:return None
  base=regs.get(reg(m.group(1)));part=(m.group(2)or'0').strip();delta=integer(part)
  if delta is None:
   rr=regs.get(reg(part));delta=rr[1] if rr and rr[0]=='constant' else None
  if base is None or delta is None:return None
  if base[0] in ('constant_address','game_address'):return(base[0],base[1]+delta)
  if base[0]=='symbol_pointer' and delta==0:return base
  if base[0]=='argument':return('object_member',base[1],delta)
  return None
 for index,(mnemonic,operand) in enumerate(instructions):
  # Comments are omitted before parsing. Do not retain source PC or numeric targets.
  parts=[p.strip() for p in operand.split(',')]
  if mnemonic in ('adrp','adr') and len(parts)>=2:
   m=re.match(r'(0x[0-9a-f]+)',parts[1]);
   if m:regs[reg(parts[0])]=('constant_address',int(m.group(1),16))
  elif mnemonic in ('mov','movk') and len(parts)>=2:
   dest=reg(parts[0]);value=integer(parts[1])
   if value is not None:
    if mnemonic=='movk':
     shift=0
     if len(parts)>2:
      sm=re.search(r'lsl\s+#([0-9]+)',parts[2]);shift=int(sm.group(1)) if sm else 0
     old=regs.get(dest);base=old[1] if old and old[0]=='constant' else 0
     value=(base & ~(65535<<shift)) | (value<<shift)
    regs[dest]=('constant',value)
   elif mnemonic=='mov':
    if reg(parts[1]) in regs:regs[dest]=regs[reg(parts[1])]
    else:regs.pop(dest,None)
  elif mnemonic=='add' and len(parts)>=3:
   source=regs.get(reg(parts[1]));value=integer(parts[2])
   if value is None:
    r=regs.get(reg(parts[2]));value=r[1] if r and r[0]=='constant' else None
   if value is not None and len(parts)>3:
    sm=re.search(r'lsl\s+#([0-9]+)',parts[3]);value<<=int(sm.group(1)) if sm else 0
   if source and value is not None and source[0] in ('constant_address','game_address'):
    regs[reg(parts[0])]=(source[0],source[1]+value)
   else:regs.pop(reg(parts[0]),None)
  elif mnemonic in ('ldr','ldrb','ldrh','ldrsb','ldrsh'):
   m=re.match(r'([^,]+),\s*(\[[^\]]+\])',operand)
   if not m:continue
   dest=reg(m.group(1));location=memory(m.group(2));value=None
   if location:
    if location[0]=='constant_address':
     relocation=view.relocations.get(location[1])
     if relocation and relocation['symbol']:
      value=('symbol_pointer',relocation['symbol']);events.append({'instruction':index,'operation':'GOT_reference','symbol':relocation['symbol']})
    elif location[0]=='symbol_pointer':
     if location[1] in ('g_libGTASA','g_libGame','g_libGameSo'):value=('game_address',0)
     events.append({'instruction':index,'operation':'read_symbol_storage','symbol':location[1],'widthBytes':{'ldrb':1,'ldrh':2,'ldrsb':1,'ldrsh':2}.get(mnemonic,8 if m.group(1).startswith('x')else 4)})
    elif location[0]=='game_address':
     name=address_name(location)
     if name:events.append({'instruction':index,'operation':'read_Game_symbol','symbol':name,'widthBytes':{'ldrb':1,'ldrh':2,'ldrsb':1,'ldrsh':2}.get(mnemonic,8 if m.group(1).startswith('x')else 4)})
    elif location[0]=='object_member':
     events.append({'instruction':index,'operation':'read_object_member','argumentBase':location[1],
       'memberFingerprint':sha(str(location[1:]).encode()),'widthBytes':{'ldrb':1,'ldrh':2,'ldrsb':1,'ldrsh':2}.get(mnemonic,8 if m.group(1).startswith('x')else 4)})
   if value:regs[dest]=value
   else:regs.pop(dest,None)
  elif mnemonic in ('str','strb','strh'):
   m=re.match(r'([^,]+),\s*(\[[^\]]+\])',operand)
   if not m:continue
   location=memory(m.group(2));source=regs.get(reg(m.group(1)))
   if location:
    name=address_name(location)
    if name:events.append({'instruction':index,'operation':'write_named_storage','symbol':name,
      'widthBytes':{'strb':1,'strh':2}.get(mnemonic,8 if m.group(1).startswith('x')else 4),
      'sourceArgument':source[1] if source and source[0]=='argument'else None})
    elif location[0]=='object_member':events.append({'instruction':index,'operation':'write_object_member',
      'argumentBase':location[1],'memberFingerprint':sha(str(location[1:]).encode()),
      'widthBytes':{'strb':1,'strh':2}.get(mnemonic,8 if m.group(1).startswith('x')else 4)})
  if mnemonic in ('bl','b'):
   m=re.search(r'<([^>]+)>',operand)
   if m:
    rawlabel=m.group(1); anchored=bool(re.search(r'\+0x[0-9a-f]+$',rawlabel)); label=re.sub(r'\+0x[0-9a-f]+$','',rawlabel)
    calls.append({'instruction':index,'kind':'direct_call' if mnemonic=='bl'else'tail_or_branch',
      'symbol':label,'labelIsExactSymbol':not anchored,'relativeOffsetRedacted':anchored,
      'classification':'nearest_symbol_anchor_actual_target_unqualified' if anchored else'exact_named_symbol_label'})
  if mnemonic=='blr':
   value=regs.get(reg(operand.strip()))
   if value:
    name=address_name(value)
    if name:calls.append({'instruction':index,'kind':'resolved_Game_relative_call','symbol':name,'labelIsExactSymbol':True,
                          'classification':'calculated_relative_target_matches_Game_symbol'})
  if mnemonic in ('bl','blr'):
   for i in range(19):regs.pop('x'+str(i),None)
 return events,calls
def main():
 inventory=json.loads((OUT/'native-inventory.json').read_text('utf8'));pins={Path(r['path']).name:r for r in inventory['libraries'] if '/arm64-' in r['APKMember']}
 views={};paths={}
 for name,pin in pins.items():
  p=WS/pin['path'];data=p.read_bytes();assert (len(data),sha(data))==(pin['bytes'],pin['sha256']);views[name]=ELFView(data);paths[name]=p
 rows=[]
 for lib,names in FUNCTIONS.items():
  view=views[lib]
  for name in names:
   if name not in view.by_name:continue
   s=view.by_name[name];assert s['type']==2 and 0<s['size']<=16384
   result=subprocess.run([str(OBJ),'-d','--no-show-raw-insn','--demangle','--start-address='+str(s['value']),
     '--stop-address='+str(s['value']+s['size']),str(paths[lib])],capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW)
   assert result.returncode==0
   instructions=[]
   for line in result.stdout.splitlines():
    m=re.match(r'\s*[0-9a-f]+:\s+([a-z0-9.]+)\s*(.*)',line)
    if m:instructions.append((m.group(1),m.group(2).split('//',1)[0].strip()))
   assert len(instructions)==s['size']//4
   events,calls=observations(instructions,view,views['libGame.so'])
   rows.append({'library':lib,'symbol':name,'bodyBytes':s['size'],'bodySHA256':sha(view.symbol_bytes(name)),
      'instructionsDecoded':len(instructions),'conditionalBranches':sum(op.startswith(('b.','cb','tb')) for op,_ in instructions),
      'linearReferenceObservations':events,'namedCalls':calls,
      'branchConditionsExecuted':False,'rawDisassemblySaved':False,'addressesSaved':False})
 output={'schema':'rrp-world-environment-passive-arm64-consumers-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'bounded_static_recipes_not_executed_paths','tool':dict(bind(OBJ),path=str(OBJ)),
  'parser':bind(OUT/'elf_view.py'),'inputs':[{k:r[k] for k in ('path','APKMember','bytes','sha256','ELFbits','machine')} for r in pins.values()],'functions':rows,
  'limits':['Only trusted host disassembler executed; project Game/MP, callbacks, AMX, VM/emulator/GPU and network not executed.',
    'Linear symbolic observations are not a full CFG/dataflow proof. Branches/indirect calls may invalidate inferred registers; qualify individual claims separately.',
    'Named GOT/relative targets do not establish active registration, native alias ownership or current phone rendering path.',
    'Raw disassembly, absolute addresses and numeric Game offsets are not published.']}
 (OUT/'native-consumers-arm64.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'functions':len(rows),'totalBytes':sum(r['bodyBytes'] for r in rows),
   'namedCalls':sum(len(r['namedCalls']) for r in rows),'GameOrVMExecuted':False}))
if __name__=='__main__':main()
