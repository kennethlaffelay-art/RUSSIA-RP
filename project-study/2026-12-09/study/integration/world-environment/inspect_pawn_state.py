"""Sanitized weather/time call inventory in pinned compile-unit/include candidates.
Never publishes raw PWN bodies, strings, DB settings or player records.
"""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json, re
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
GRAPH = WS/'work/project-study-20261209/study/server/plugin-abi-review/include-path-candidates.json'
LOCK = WS/'work/resource-import-20261207/shop-restore/purchase-review/final-service-handoff-lock.json'
APIS = ('SetWorldTime','SetPlayerTime','SetWeather','SetPlayerWeather','TogglePlayerClock','GetWorldTime','GetPlayerTime','GetPlayerWeather')
def sha(b): return hashlib.sha256(b).hexdigest()
def bind(p):
 b = p.read_bytes(); return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def sanitize(text):
 out = list(text); i = 0; state = 'code'
 while i < len(text):
  ch = text[i]; pair = text[i:i+2]
  if state == 'code':
   if pair == '//': out[i:i+2] = '  '; i += 2; state = 'line'; continue
   if pair == '/*': out[i:i+2] = '  '; i += 2; state = 'block'; continue
   if ch == '"': out[i] = ' '; state = 'string'
  elif state == 'line':
   if ch == '\n': state = 'code'
   else: out[i] = ' '
  elif state == 'block':
   if pair == '*/': out[i:i+2] = '  '; i += 2; state = 'code'; continue
   if ch != '\n': out[i] = ' '
  elif state == 'string':
   if ch in ('\\','^') and i+1 < len(text):
    out[i] = ' '; i += 1
    if text[i] != '\n': out[i] = ' '
   elif ch == '"': out[i] = ' '; state = 'code'
   elif ch != '\n': out[i] = ' '
  i += 1
 return ''.join(out)
def scan(path, text):
 clean = sanitize(text); lines = clean.splitlines(); scopes = []; depth = 0; function = None; history = []
 conditions = []; perline_conditions = []
 for line in lines:
  stripped = line.strip()
  if stripped.startswith(('#if ','#if\t','#ifdef ','#ifndef ')): conditions.append(stripped)
  elif stripped.startswith('#else') and conditions: conditions[-1] = 'ELSE '+conditions[-1]
  elif stripped.startswith('#elseif') and conditions: conditions[-1] = stripped
  perline_conditions.append(list(conditions))
  if stripped.startswith('#endif') and conditions: conditions.pop()
  if depth == 0 and '{' in line:
   signature = ' '.join((history+[line.split('{',1)[0]])[-8:])
   m = re.search(r'((?:CMD:)?[A-Za-z_]\w*)\s*\([^{};]*\)\s*$',signature)
   function = m.group(1) if m else None
  scopes.append(function)
  depth += line.count('{')-line.count('}')
  if depth == 0: function = None
  history.append(line)
  if len(history)>8: history.pop(0)
 calls = []
 for m in re.finditer(r'\b('+ '|'.join(APIS)+r')\s*\(',clean):
  p = m.end(); nesting = 1
  while p < len(clean) and nesting:
   nesting += (clean[p]=='(')-(clean[p]==')'); p += 1
  if nesting: continue
  number = clean.count('\n',0,m.start())+1
  before = clean[clean.rfind('\n',0,m.start())+1:m.start()]
  declaration = bool(re.search(r'\bnative\b',before))
  calls.append({'path':path,'line':number,'API':m.group(1),'arguments':re.sub(r'\s+',' ',clean[m.end():p-1]).strip(),
    'lexicalFunction':scopes[number-1], 'kind':'native_declaration' if declaration else 'syntactic_call',
    'syntacticConditions':perline_conditions[number-1]})
 aliases = [{'path':path,'line':i,'directive':line.strip()} for i,line in enumerate(lines,1)
   if line.lstrip().startswith(('#define','#undef')) and any(re.search(r'\b'+api+r'\b',line) for api in APIS)]
 weather_defines = [{'path':path,'line':i,'directive':line.strip()} for i,line in enumerate(lines,1)
   if line.lstrip().startswith(('#define','#undef','#if')) and 'RAND_WEATHER' in line]
 # Record only sanitized clock/reset locals within functions that own relevant API calls.
 owners = {r['lexicalFunction'] for r in calls if r['kind']=='syntactic_call'}
 context = [{'path':path,'line':i,'lexicalFunction':scopes[i-1],'sanitizedCode':line.strip()}
  for i,line in enumerate(lines,1) if scopes[i-1] in owners and re.search(r'\b(gettime|OnPlayersWorldTimeInit|pogoda|SetRandomWeather|g_last_m_timer_time|hour|minute|times)\b',line)
   and line.strip() and not re.search(r'\b(mysql|format|Send|LOG_|accounts)\b',line,re.I)]
 return calls,aliases,weather_defines,context
def main():
 graph = json.loads(GRAPH.read_text('utf8')); lock = json.loads(LOCK.read_text('utf8'))
 assert lock['main']['path']=='gamemodes/reBR.pwn' and lock['main']['sha256']=='70009a2b7bc99c2e0e25faaca3577f43cf5ddbc14f7e9206f0f2a7ed0e7824ba'
 calls = []; aliases = []; defines = []; context = []; inputs = []
 for node in graph['nodes']:
  p = WS/node['path']; b = p.read_bytes(); assert sha(b)==node['sha256']
  inputs.append({'path':node['path'],'bytes':len(b),'sha256':sha(b)})
  c,a,d,x = scan(node['path'],b.decode('cp1251')); calls.extend(c); aliases.extend(a); defines.extend(d); context.extend(x)
 amx = json.loads((WS/'work/project-study-20261209/study/server/plugin-abi-review/abi-evidence.json').read_text('utf8'))
 result = {'schema':'rrp-world-environment-Pawn-call-inventory-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'pinned_static_sanitized','rootCompileUnit':lock['main'],'sourceLock':bind(LOCK),'includeGraph':bind(GRAPH),
  'inputs':inputs,'calls':calls,'API_lexical_aliases':aliases,'RAND_WEATHER_preprocessor_sites':defines,
  'sanitizedOwnerClockContext':context,'targetAMXNativeImports':[s for s in amx['currentAMX']['natives'] if s in APIS or s=='gettime'],
  'summary':{'filesScanned':len(inputs),'syntacticCalls':sum(r['kind']=='syntactic_call' for r in calls),
   'callHistogram':dict(collections.Counter(r['API'] for r in calls if r['kind']=='syntactic_call')),
   'nativeDeclarations':sum(r['kind']=='native_declaration' for r in calls),'aliases':len(aliases)},
  'limits':['Lexically reachable include candidates reused from pinned compiler-path study; not a new preprocess/build or runtime trace.',
   'Comments/string contents removed before API inventory; unrelated PWN source bodies and DB data/settings not published.',
   'Control-flow execution, timer cadence and callback/lifetime behavior require separately stated source evidence; syntactic occurrence is not invocation.',
   'No AMX/native/Game execution, commands to players, production/network/FTP/SQL or source modification.']}
 (OUT/'pawn-state-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(result['summary']))
if __name__ == '__main__': main()
