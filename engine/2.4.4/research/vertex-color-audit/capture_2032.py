"""One excluded native vertex-color profile; no runtime/header modification."""
from pathlib import Path
from datetime import datetime,timezone
import ast,gc,hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
A=R/'research/graphics-audit';P=R/'validation/matte-independent'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def bind(path):return {'path':path.relative_to(W).as_posix(),'sha256':sha(path),'bytes':path.stat().st_size}
def main():
 path=A/'capture_matte_profiles.py';source=path.read_text('utf8')
 s=importlib.util.spec_from_file_location('vertex_capture_origin',path);module=importlib.util.module_from_spec(s);s.loader.exec_module(module)
 node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='main')
 body=ast.get_source_segment(source,node);body=body[:body.index(" captured=OUT/'captured'")]
 body=body.replace('def main():','def prepare():',1)+'\n return builder,rewrite\n'
 ns=dict(vars(module));ns['OUT']=OUT;exec(compile(body,str(OUT/'prepare-readonly-capture'),'exec'),ns)
 builder,rewrite=ns['prepare']();v,_=builder['capture']('vertex',0x2032,3);gc.collect();f,_=builder['capture']('fragment',0x2032,3);gc.collect()
 final,allocations=rewrite['capture'](v,f,3);gc.collect();stages={}
 for stage,text in final.items():
  output=OUT/('0x2032-q3.'+stage+'.glsl');assert not output.exists()
  with output.open('x',encoding='utf8',newline='\n')as out:out.write(text)
  stages[stage]=bind(output)
 # Check that the selected initial matte component intentionally rejects it.
 s=importlib.util.spec_from_file_location('matte_reject_probe',P/'extract_and_check.py');probe=importlib.util.module_from_spec(s);s.loader.exec_module(probe)
 call,cstring,metrics,u,hook=probe.make_vm()
 from unicorn.arm64_const import UC_ARM64_REG_X2,UC_ARM64_REG_X3,UC_ARM64_REG_X4
 vb=final['vertex'].encode();fb=final['fragment'].encode();u.mem_write(0x1a00000,vb+b'\0');u.mem_write(0x1a20000,fb+b'\0')
 u.reg_write(UC_ARM64_REG_X2,0x1a20000);u.reg_write(UC_ARM64_REG_X3,len(fb));u.reg_write(UC_ARM64_REG_X4,8)
 ptr=call('MatteProbe',0x1a00000,len(vb));values=struct.unpack('<6Q4I',bytes(u.mem_read(ptr,64)))
 assert values[6]==0 and values[8]==1
 report={'schema':'rrp-native2032-vertex-color-research-capture-v1','status':'captured-and-intentionally-rejected',
  'createdUTC':datetime.now(timezone.utc).isoformat(),'flags':'0x2032','MPSettingControlled':3,'GameQualityControlled':3,
  'stages':stages,'gameRewriterAllocations':allocations,'currentMatteCandidateRejected':True,'outputCandidateUnchanged':True,
  'sourceBinding':{path.relative_to(W).as_posix():sha(path),Path(__file__).resolve().relative_to(W).as_posix():sha(Path(__file__)),(P/'extract_and_check.py').relative_to(W).as_posix():sha(P/'extract_and_check.py')},
  'limits':['Controlled exact native family, not a claim about actual world shader assignment or frequency.','No renderer/runtime/header/GPU change; vertex-color support remains outside initial matte component.']}
 target=OUT/'native2032-capture.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'report':bind(target),'vertexSource':final['vertex']}),flush=True)
if __name__=='__main__':main()
