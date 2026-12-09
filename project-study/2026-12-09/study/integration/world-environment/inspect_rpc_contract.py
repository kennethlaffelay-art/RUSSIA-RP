"""Passive valid-payload time/weather RPC contract, no transport or Game calls.
Only ordinary WorldTime/SetTimeEx/Weather paths. Clock-control caller excluded.
All field offsets and raw instructions remain transient RAM.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess,sys
sys.dont_write_bytecode=True
from elf_view import ELFView
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
OBJ=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/llvm-objdump.exe')
NAMES=['_Z9WorldTimeP13RPCParameters','_Z9SetTimeExP13RPCParameters','_Z7WeatherP13RPCParameters','_ZN8CNetGame7ProcessEv']
def sha(b):return hashlib.sha256(b).hexdigest()
def r(s):return 'x'+s[1:] if re.fullmatch('[xw][0-9]+',s)else s
def number(s):
 m=re.fullmatch(r'#?(-?(?:0x[0-9a-f]+|[0-9]+))',s.strip());return int(m.group(1),0)if m else None
def analyze(ins,view,is_process=False):
 regs={'sp':('stack',0)};stack={};reads=[];stores=[];loads=[];calls=[]
 regs['x0']=('object','NetGame',()) if is_process else('argument',0)
 def mem(text):
  m=re.fullmatch(r'\[([a-z0-9]+)(?:,\s*([^\]]+))?\]',text)
  if not m:return None
  base=regs.get(r(m.group(1)));delta=number(m.group(2)or'0')
  if base is None or delta is None:return None
  if base[0]in('address','stack'):return(base[0],base[1]+delta)
  if base[0]=='symbol' and delta==0:return base
  if base[0]=='object':return('field',base[1],base[2]+(delta,))
  return None
 for ordinal,(op,args) in enumerate(ins):
  parts=[p.strip()for p in args.split(',')]
  if op in('adrp','adr'):
   m=re.match(r'(0x[0-9a-f]+)',parts[1]);
   if m:regs[r(parts[0])]=('address',int(m.group(1),16))
  elif op=='mov' and len(parts)>=2:
   v=number(parts[1]);source=regs.get(r(parts[1]));dest=r(parts[0])
   if v is not None:regs[dest]=('constant',v)
   elif source is not None:regs[dest]=source
   else:regs.pop(dest,None)
  elif op=='add' and len(parts)>=3:
   base=regs.get(r(parts[1]));delta=number(parts[2])
   if base and delta is not None and base[0]in('address','stack'):regs[r(parts[0])]=(base[0],base[1]+delta)
   else:regs.pop(r(parts[0]),None)
  elif op in('ldr','ldrb','ldrh'):
   m=re.match(r'([^,]+),\s*(\[[^\]]+\])',args)
   if not m:continue
   dest=r(m.group(1));loc=mem(m.group(2));value=None
   if loc:
    if loc[0]=='address':
     rel=view.relocations.get(loc[1]);value=('symbol',rel['symbol'])if rel and rel['symbol']else None
    elif loc[0]=='symbol':
     if loc[1]in('pNetGame','pGame'):value=('object','NetGame'if loc[1]=='pNetGame'else'Game',())
    elif loc[0]=='field':
     if m.group(1).startswith('x'):value=('object',loc[1],loc[2])
     else:
      value=('field_value',loc[1],loc[2]);loads.append({'at':ordinal,'field':(loc[1],loc[2]),'width':1 if op=='ldrb'else 2 if op=='ldrh'else 4,'register':dest})
    elif loc[0]=='stack':value=stack.get(loc[1])
   if value:regs[dest]=value
   else:regs.pop(dest,None)
  elif op in('strb','strh','str'):
   m=re.match(r'([^,]+),\s*(\[[^\]]+\])',args)
   if not m:continue
   loc=mem(m.group(2));value=regs.get(r(m.group(1)));width=1 if op=='strb'else 2 if op=='strh'else 8 if m.group(1).startswith('x')else 4
   if loc and loc[0]=='stack':stack[loc[1]]=value
   if loc and loc[0]=='field':stores.append({'at':ordinal,'field':(loc[1],loc[2]),'width':width,'value':value})
  if op=='bl':
   named=re.search(r'<([^>]+)>',args);target=named.group(1)if named else None
   if target=='_ZN6RakNet9BitStream8ReadBitsEPhib@plt':
    width=regs.get('x2');aligned=regs.get('x3');dest=regs.get('x1')
    assert width and width[0]=='constant' and aligned and aligned[0]=='constant' and dest and dest[0]=='stack'
    read={'bits':width[1],'rightAligned':bool(aligned[1]),'ordinal':len(reads)};reads.append(read)
    stack[dest[1]]=('payload_read',read['ordinal'],read['bits'])
   if target and target.endswith('@plt'):
    calls.append({'at':ordinal,'target':target,'arguments':{key:regs.get(key)for key in('x0','x1','x2')}})
   for i in range(19):regs.pop('x'+str(i),None)
 return {'reads':reads,'stores':stores,'loads':loads,'calls':calls}
def main():
 inv=json.loads((OUT/'native-inventory.json').read_text('utf8'));pin=next(r for r in inv['libraries']if r['APKMember']=='lib/arm64-v8a/libmultiplayer.so')
 p=WS/pin['path'];data=p.read_bytes();assert sha(data)==pin['sha256'];view=ELFView(data);decoded={};bodies={}
 for name in NAMES:
  s=view.by_name[name];assert 0<s['size']<=4096
  proc=subprocess.run([str(OBJ),'-d','--no-show-raw-insn','--demangle','--start-address='+str(s['value']),
      '--stop-address='+str(s['value']+s['size']),str(p)],capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW);assert proc.returncode==0
  ins=[]
  for line in proc.stdout.splitlines():
   m=re.match(r'\s*[0-9a-f]+:\s+([a-z0-9.]+)\s*(.*)',line)
   if m:ins.append((m.group(1),m.group(2).split('//',1)[0].strip()))
  assert len(ins)==s['size']//4
  decoded[name]=analyze(ins,view,'CNetGame' in name);bodies[name]={'symbol':name,'bodyBytes':s['size'],'bodySHA256':sha(view.symbol_bytes(name))}
 world=decoded[NAMES[0]];personal=decoded[NAMES[1]];weather=decoded[NAMES[2]];process=decoded[NAMES[3]]
 assert [r['bits']for r in world['reads']]==[8] and [r['bits']for r in personal['reads']]==[8,8] and [r['bits']for r in weather['reads']]==[8]
 def payload_stores(result):return[r for r in result['stores']if r['value'] and r['value'][0]=='payload_read']
 ws=payload_stores(world);ps=payload_stores(personal);we=payload_stores(weather)
 assert len(ws)==1 and len(ps)==2 and len(we)==1 and all(r['width']==1 for r in ws+ps+we)
 hour=ws[0]['field'];assert next(s['field']for s in ps if s['value'][1]==0)==hour
 minute=next(s['field']for s in ps if s['value'][1]==1);weatherfield=we[0]['field']
 call=next(c for c in personal['calls']if c['target']=='_ZN5CGame12SetWorldTimeEii@plt')
 assert call['arguments']['x1']==('payload_read',0,8)and call['arguments']['x2']==('payload_read',1,8)
 processcall=next(c for c in process['calls']if c['target']=='_ZN5CGame12SetWorldTimeEii@plt')
 assert processcall['arguments']['x1']==('field_value',*hour)and processcall['arguments']['x2']==('field_value',*minute)
 assert next(c for c in weather['calls']if c['target']=='_ZN5CGame15SetWorldWeatherEi@plt')['arguments']['x1']==('payload_read',0,8)
 rows=[{'RPC':94,'handler':'WorldTime','validPayloadFields':['u8 hour'],'bitReadWidths':[8],
        'writes':['NetSettings.hour:u8'],'immediateGameSetterObserved':False},
       {'RPC':29,'handler':'SetTimeEx','validPayloadFields':['u8 hour','u8 minute'],'bitReadWidths':[8,8],
        'writes':['Game time through CGame setter','NetSettings.hour:u8','NetSettings.minute:u8'],
        'immediateGameSetterObserved':True,'argumentOrderConfirmed':['hour','minute']},
       {'RPC':152,'handler':'Weather','validPayloadFields':['u8 weather'],'bitReadWidths':[8],
        'writes':['NetSettings.weather:u8','Game weather through CGame setter'],'immediateGameSetterObserved':True}]
 result={'schema':'rrp-world-environment-passive-RPC-contract-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'static_valid_payload_recipe_only','memberSHA256':pin['sha256'],'bodies':list(bodies.values()),'RPCs':rows,
  'cacheOwnership':{'owner':'CNetGame referenced settings object','hourMinuteWeatherAreSeparateU8Fields':len({hour,minute,weatherfield})==3,
     'WorldTimeAndSetTimeExShareHourCache':True,'ProcessReadsSameHourMinuteCacheForCGameSetter':True,
     'ProcessClockHoldBranchSeenSeparately':True,'runtimeInvocationOrNativeBindingProven':False},
  'limits':['Only valid one/two-byte payload semantics traced statically; no traffic, malformed payload tests, Game/VM/native or player commands.',
    'RPC numbers are dispatcher identifiers, not a claim that raw transport packet byte0 equals that number.',
    'Source/registration/frame scheduling and actual phone path are separate evidence; this is not end-to-end network execution.',
    'Clock-control caller, storage offsets and defensive ABI concern details intentionally excluded.']}
 (OUT/'rpc-contract.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
 print(json.dumps({'RPCs':len(rows),'payloadReadWidths':[[8],[8,8],[8]],'sharedCacheIdentityMatched':True,'nativeOrNetworkExecuted':False}))
if __name__=='__main__':main()
