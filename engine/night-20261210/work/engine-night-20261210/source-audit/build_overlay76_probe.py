"""Compile unchanged overlay code against scopedV3 and regeneratedSHA table."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;W=R.parents[2];P=W/'work/engine-perf-20261209';D=R/'candidate-v3'
def sha(b):return hashlib.sha256(b).hexdigest()
EXTRA=r'''
#include "secondary_specular.h"
static Candidate overlay;
static const char* rejectionReason=nullptr;
extern "C" __attribute__((visibility("default"))) unsigned CrossOverlay(){return makeSecondarySpecularCandidate(baseline,true,overlay,rejectionReason)?1:0;}
extern "C" __attribute__((visibility("default"))) const char* CrossOverlaySource(unsigned stage){return stage?overlay.fragment.c_str():overlay.vertex.c_str();}
extern "C" __attribute__((visibility("default"))) unsigned CrossReject(unsigned mode){
 Candidate input=baseline,output;output.vertex="sentinel-v";output.fragment="sentinel-f";output.varyingVectors=77;
 bool highp=true;if(mode==0)highp=false;
 if(mode==1)input.vertex+='\n';
 if(mode==2)++input.varyingVectors;
 if(mode==3)input.fragment.push_back('\0');
 if(mode==4)input.vertex=std::string(65537,'v');
 if(mode==5)input=overlay;
 const bool ready=makeSecondarySpecularCandidate(input,highp,output,rejectionReason);
 const bool preserved=output.vertex=="sentinel-v"&&output.fragment=="sentinel-f"&&output.varyingVectors==77;
 return unsigned(ready)|(unsigned(preserved)<<1);
}
extern "C" __attribute__((visibility("default"))) const char* CrossRejectReason(){return rejectionReason;}
extern "C" __attribute__((visibility("default"))) unsigned NormalGate(unsigned mode){
 Candidate c;c.fragment="sentinel-fragment";c.varyingVectors=17;
 const std::string normal=mode==8?"vec3 WorldNormal=mat3(ObjMatrix)*(Normal*mat3(Btl));":"vec3 WorldNormal=mat3(ObjMatrix)*Normal;";
 c.vertex="varying vec3 rrpM_Test;void main(){"+normal+"}";
 if(mode==0)c.vertex+="//comment";
 if(mode==1)c.vertex.clear();
 if(mode==2)c.vertex=std::string(65537,'v');
 if(mode==3)c.vertex+="rrpS_";
 if(mode==4)c.vertex+="rrpN_";
 if(mode==5)c.vertex="varying vec3 rrpM_Test;void main(){vec3 WorldNormal=Normal;}";
 if(mode==6)c.vertex+="void other(){"+normal+"}";
 const std::string before=c.vertex;const bool ready=improveNormalMatrix(c);
 return unsigned(ready)|(unsigned(c.vertex==before)<<1)|(unsigned(c.fragment=="sentinel-fragment"&&c.varyingVectors==17)<<2);
}
'''
def main():
 out=R/'overlay-v3';out.mkdir(exist_ok=False);probe=out/'overlay76_probe.cpp';probe.write_bytes((R/'baseline76_probe.cpp').read_bytes()+EXTRA.encode())
 for name in('secondary_specular.cpp','secondary_specular.h','secondary_sha256.h'):p=out/name;p.write_bytes((P/'lighting/secondary-next'/name).read_bytes())
 (out/'secondary_profiles.h').write_bytes((D/'secondary_profiles.h').read_bytes());base=json.loads((D/'probe-build-report.json').read_bytes());args=base['compileArguments'][:];args[args.index(str(R/'baseline76_probe.cpp'))]=str(probe);args.insert(args.index('-Wl,--no-undefined'),str(out/'secondary_specular.cpp'));args.insert(args.index('-Wl,--no-undefined'),'-I'+str(out));args.insert(args.index('-Wl,--no-undefined'),'-I'+str(P/'materials'));lib=out/'car-probe.so';args[-1]=str(lib)
 files=[probe,*[out/n for n in('secondary_specular.cpp','secondary_specular.h','secondary_sha256.h','secondary_profiles.h')],Path(__file__)];pins={**base['sourceSHA256'],**{p.relative_to(W).as_posix():sha(p.read_bytes())for p in files}};r=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(out/'compile.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode();assert all(sha((W/n).read_bytes())==s for n,s in pins.items());report={**base,'schema':'rrp-scopedV3-overlay76-pure-probe-v1','sourceSHA256':pins,'probeSHA256':sha(lib.read_bytes()),'probeBytes':lib.stat().st_size,'compileArguments':args};p=out/'probe-build-report.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'probeSHA256':report['probeSHA256'],'bytes':lib.stat().st_size}))
if __name__=='__main__':main()
