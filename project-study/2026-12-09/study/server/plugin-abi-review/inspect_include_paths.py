"""Literal include-path candidates only, not a preprocessor or ordered resolution proof.
No source bodies/macros/connection values retained. No compiler/server/AMX executed.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
SERVER=W/'work/resource-import-20261207/shop-restore/purchase-review/final-services-server'
LOCK=W/'work/resource-import-20261207/shop-restore/purchase-review/final-service-handoff-lock.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(1024**2):h.update(b)
 return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':h.hexdigest()}
def main():
 assert bind(LOCK)['sha256']=='2ff573802e6bc9c16ef33b70fb241a9c55fbc1c1de5a243a6d7031a158925f01'
 pins={r['path']:r['sha256']for r in json.loads(LOCK.read_text('utf8'))['sourcePins']}
 fold={k.casefold():k for k in pins};assert len(fold)==len(pins)
 compile_cwd=SERVER/'gamemodes';include_arg=SERVER/'pawno/include'
 compiler_inc=W/'work/compiler/pawnc-3.10.10-windows/include'
 queue=['gamemodes/reBR.pwn'];seen=set();nodes=[];edges=[]
 def resolve(caller,token,delimiter):
  # sc2.c v3.10.10:131,209-251,330-334 supplies search roots and suffixes.
  # Macro/guard execution and compiler implicit path initialization remain unmodeled.
  roots=[]if delimiter=='<'else[('compiler-cwd',compile_cwd),('including-file-parent',caller.parent)]
  roots.append(('-i../pawno/include',include_arg))
  found={};outside=[]
  for reason,root in roots:
   p=(root/token).resolve()
   try:rel=p.relative_to(SERVER.resolve()).as_posix()
   except ValueError:outside.append(reason);continue
   for name in [rel+ext for ext in ('','.inc','.p','.pawn')]:
    actual=fold.get(name.casefold())
    if actual:
     row=found.setdefault(actual,{'path':actual,'candidateRootReasons':[],'caseDifference':actual!=name})
     row['candidateRootReasons'].append(reason)
  external=[]
  # Only inventory known compiler standard include candidates; do not recurse outside frozen tree.
  if '/'not in token and '\\'not in token and '..'not in token:
   for name in [token+ext for ext in ('','.inc','.p','.pawn')]:
    p=compiler_inc/name
    if p.is_file():external.append(bind(p))
  return list(found.values()),external,outside
 while queue:
  rel=queue.pop(0)
  if rel in seen:continue
  seen.add(rel);p=SERVER/rel;record=bind(p);assert record['sha256']==pins[rel]
  nodes.append({**record,'sourcePinVerified':True});depth=0;in_block=False
  with p.open('r',encoding='cp1251')as f:
   for line_number,line in enumerate(f,1):
    cleaned=[];i=0;quote=None
    while i<len(line):
     if in_block:
      end=line.find('*/',i)
      if end<0:break
      in_block=False;i=end+2;continue
     if quote:
      cleaned.append(line[i])
      if line[i]in ('^','\\')and i+1<len(line):cleaned.append(line[i+1]);i+=2;continue
      if line[i]==quote:quote=None
      i+=1;continue
     if line.startswith('//',i):break
     if line.startswith('/*',i):in_block=True;i+=2;continue
     if line[i]in ('"',"'"):quote=line[i]
     cleaned.append(line[i]);i+=1
    clean=''.join(cleaned)
    if re.match(r'^\s*#\s*(if|ifdef|ifndef)\b',clean):depth+=1
    elif re.match(r'^\s*#\s*endif\b',clean):depth=max(0,depth-1)
    m=re.match(r'^\s*#\s*(include|tryinclude)\s*([<"])([^>"\r\n]+)[>"]',clean)
    if not m:continue
    token=m[3].strip();assert len(token)<250
    candidates,external,outside=resolve(p,token,m[2])
    edge={'includingPath':rel,'line':line_number,'directive':m[1],'delimiter':m[2],'token':token,
      'syntacticConditionalDepth':depth,'frozenCandidates':candidates,'knownCompilerIncludeCandidates':external,
      'excludedOutsideFrozenRoots':outside}
    edges.append(edge)
    for row in candidates:
     if row['path']not in seen:queue.append(row['path'])
 ambiguous=[e for e in edges if len(e['frozenCandidates'])+len(e['knownCompilerIncludeCandidates'])>1]
 missing=[e for e in edges if not e['frozenCandidates']and not e['knownCompilerIncludeCandidates']]
 result={'schema':'rrp-literal-include-candidate-graph-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'candidate_paths_only_not_preprocessor_closure','script':bind(Path(__file__)),'sourceLock':bind(LOCK),
  'rootTranslationUnit':'gamemodes/reBR.pwn','compilerCWD':'gamemodes','explicitIncludeArgument':'-i../pawno/include',
  'knownCompilerIncludeDirectoryExists':compiler_inc.is_dir(),'nodes':nodes,'edges':edges,
  'searchRuleSource':{'version':'v3.10.10','sc2GitBlobSHA':'62aa12b5b80cbc541067f3d4ef806d7425ce6cb4',
   'url':'https://github.com/pawn-lang/compiler/blob/v3.10.10/source/compiler/sc2.c#L129',
   'extensionOrder':['','.inc','.p','.pawn'],'quoteRoots':'cwd, including-file parent, include paths','angleRoots':'include paths only',
   'claim':'Version-specific source rule; graph still does not evaluate preprocessing or certify the effective complete include-path list.'},
  'candidateAmbiguities':ambiguous,'noCandidateAtExaminedRoots':missing,
  'frozenLockEntriesNotLexicallyReached':sorted(set(pins)-seen),
  'limits':['All literal includes are inventoried across conditional branches; directives/guards/macros/#endinput are not evaluated.',
    'Known delimiter/root rules follow sc2.c v3.10.10. Full effective include-path list, guards/macros and their execution order are not certified.',
    'Compiler implicit/default prefix includes, macros constructing include tokens and runtime file/SQL/map dependencies are outside scope.',
    'Only frozen source files followed. Outside-root paths are excluded and known compiler include files inventoried without recursion.',
    'Case differences are lexical diagnostics against frozen lock paths on Windows, not proof Linux compilation succeeds.',
    'No source body, macro value, DB credential or player record retained. No compiler/AMX/SO/server run or production access.']}
 target=OUT/'include-path-candidates.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'report':bind(target),'nodes':len(nodes),'edges':len(edges),'ambiguous':len(ambiguous),'noCandidate':len(missing),'noCandidateTokens':[e['token']for e in missing]},ensure_ascii=True))
if __name__=='__main__':main()
