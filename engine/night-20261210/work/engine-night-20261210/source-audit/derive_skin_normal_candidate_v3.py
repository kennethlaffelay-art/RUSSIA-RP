"""Scope V2 helper insertion to skinned rules; preserve static shader bytes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2];P=W/'work/engine-perf-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=P/'normal_math/normal_adapter.cpp';raw=parent.read_bytes();assert sha(raw)=='8b584986be89736dc01aaaeb6cff9bb87cfa526ae798a09d15dc859ddbe2a1a4';v2=R/'candidate-v2/normal_adapter.cpp';old=v2.read_bytes();assert sha(old)=='1bdb09d88232cc896d4047749e38ca5582171a6d7f2352c775a8f979d1b7a27b';text=old.decode();helper=text[text.index('// Skin positions use row-vector Btl'):text.index(')GLSL";',text.index('// Skin positions use row-vector Btl'))]
 s=raw.decode();anchor=')GLSL";\nbool once';assert s.count(anchor)==1;s=s.replace(anchor,')GLSL";\nconstexpr const char* skinHelper=R"GLSL(\n'+helper+')GLSL";\nbool once')
 a='vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));';b='vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);';assert s.count(a)==1;s=s.replace(a,b)
 a='source.insert(main,helper);';assert s.count(a)==1;s=s.replace(a,'source.insert(main,rule.first.find("Btl")!=std::string::npos?std::string(helper)+skinHelper:std::string(helper));')
 out=R/'candidate-v3';out.mkdir(exist_ok=False);dest=out/'normal_adapter.cpp';dest.write_bytes(s.encode());(out/'normal_adapter.h').write_bytes((P/'normal_math/normal_adapter.h').read_bytes())
 report={'schema':'rrp-skinned-normal-candidate-v3-derivation-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'parent':{'path':parent.relative_to(W).as_posix(),'sha256':sha(raw)},'V2':{'path':v2.relative_to(W).as_posix(),'sha256':sha(old)},'candidate':{'path':dest.relative_to(W).as_posix(),'sha256':sha(dest.read_bytes()),'bytes':dest.stat().st_size},'deriverSHA256':sha(Path(__file__).read_bytes()),'reason':'V2math/helper unchanged; append newhelper only for matched Btl rule so static generatedvertex bytes stayexact.','runtimeChanged':False,'GLExecuted':False};p=R/'candidate-v3-derivation.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'candidateSHA256':sha(dest.read_bytes()),'reportSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
