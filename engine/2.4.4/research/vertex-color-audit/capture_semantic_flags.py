"""Controlled bit probes; geometry flags are not assumed shader flags."""
from pathlib import Path
from datetime import datetime,timezone
import ast,gc,hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1];A=R/'research/graphics-audit';P=R/'validation/matte-independent'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 path=A/'capture_matte_profiles.py';source=path.read_text('utf8');s=importlib.util.spec_from_file_location('semantic_capture_origin',path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='main');body=ast.get_source_segment(source,node);body=body[:body.index(" captured=OUT/'captured'")]
 body=body.replace('def main():','def prepare():',1)+'\n return builder,rewrite\n';ns=dict(vars(m));ns['OUT']=OUT;exec(compile(body,str(OUT/'prepare-semantic-native-capture'),'exec'),ns);builder,rewrite=ns['prepare']()
 s=importlib.util.spec_from_file_location('semantic_matte_probe',P/'extract_and_check.py');probe=importlib.util.module_from_spec(s);s.loader.exec_module(probe);call,cstring,metrics,u,hook=probe.make_vm()
 from unicorn.arm64_const import UC_ARM64_REG_X2,UC_ARM64_REG_X3,UC_ARM64_REG_X4
 rows=[];baseline={}
 for flags in(0x2022,0x2032,0x2023,0x202a,0x203a,0x2020,0x2030,0x2012):
  v,_=builder['capture']('vertex',flags,3);gc.collect();f,_=builder['capture']('fragment',flags,3);gc.collect();final,allocations=rewrite['capture'](v,f,3);gc.collect();stages={}
  for st,text in final.items():
   target=OUT/f'semantic-{flags:04x}-q3.{st}.glsl';assert not target.exists();target.write_bytes(text.encode());stages[st]=bind(target)
  vb=final['vertex'].encode();fb=final['fragment'].encode();u.mem_write(0x1a00000,vb+b'\0');u.mem_write(0x1a20000,fb+b'\0');u.reg_write(UC_ARM64_REG_X2,0x1a20000);u.reg_write(UC_ARM64_REG_X3,len(fb));u.reg_write(UC_ARM64_REG_X4,8)
  ptr=call('MatteProbe',0x1a00000,len(vb));val=struct.unpack('<6Q4I',bytes(u.mem_read(ptr,64)))
  pair={k:d['sha256']for k,d in stages.items()}
  if flags==0x2022:baseline=pair
  rows.append({'flags':hex(flags),'GameQuality':3,'MPSetting':3,'stages':stages,'equals2022':pair==baseline,'MatteReady':bool(val[6]),'normalApplied':bool(val[7]),'outputUnchangedOnReject':bool(val[8]),'source':final})
  print(hex(flags),'equal',pair==baseline,'matte',bool(val[6]),flush=True)
 report={'schema':'rrp-native-bit-semantics-research-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'captured','profiles':rows,'sourceBinding':{p.relative_to(W).as_posix():sha(p)for p in(Path(__file__),path,P/'extract_and_check.py')},'actualGame':False,'actualGPU':False,'limits':['Controlled native source-building and rewrite only; no assertion about actual model shader assignment.','0x10 shader bit may be ignored under lighting; RWGeometry PRELIT=8 is a different namespace.','This research does not alter runtime or the qualified96-profile inventory.']}
 target=OUT/'native-bit-semantics.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps(bind(target)),flush=True)
if __name__=='__main__':main()
