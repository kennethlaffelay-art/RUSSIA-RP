"""Read-only initial prerequisite inventory for lean recovery owner."""
from pathlib import Path
import ast,hashlib,json,re
OUT=Path(__file__).resolve().parent;G=OUT.parents[1];W=G.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 union={}
 for p in (G/'validation/qualification').glob('*qualification.json'):
  j=json.loads(p.read_bytes());union.update(j.get('sourceBinding',{}))
  union.update({v['path']:v['sha256']for v in j.get('artifactBinding',{}).values()if isinstance(v,dict)and'path'in v and'sha256'in v})
 print('OTHER',json.dumps([x for x in union if not x.startswith(('work/engine-perf-20261209/','work/engine-graphics-20261209/'))]))
 proposed={};records=[]
 for name in sorted(union):
  if not name.startswith('work/engine-graphics-20261209/')or not name.endswith('.py'):continue
  p=W/name;t=ast.parse(p.read_text());imports=[ast.unparse(n)for n in ast.walk(t)if isinstance(n,(ast.Import,ast.ImportFrom))];literals=sorted({n.value for n in ast.walk(t)if isinstance(n,ast.Constant)and isinstance(n.value,str)and(n.value.endswith(('.py','.json','.dll'))or n.value.startswith('work/'))})
  records.append({'path':name,'imports':imports,'pathLiterals':literals})
 print(json.dumps(records,indent=2))
 for name in union:
  p=W/name
  if p.suffix not in('.cpp','.h','.inc'):continue
  for include in re.findall(r'^\s*#include\s+"([^"\n]+)"',p.read_text(),re.M):
   choices=[p.parent/include,*[W/('work/'+stage+'/materials')/include for stage in('engine-perf-20261209','engine-graphics-20261209')]]
   q=next((x.resolve()for x in choices if x.is_file()),None)
   if q is None:proposed[(name,include)]='UNRESOLVED'
   elif q.is_relative_to(W)and q.relative_to(W).as_posix()not in union:proposed[(name,include)]=q.relative_to(W).as_posix()
 print('CPP_MISSING',json.dumps([{'from':a,'include':b,'resolved':v}for(a,b),v in proposed.items()],indent=2))
if __name__=='__main__':main()
