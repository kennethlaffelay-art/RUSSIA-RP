// Test-only ARM probe. No JNI/GLES/runtime hooks are exported or installed.
#include "baseline_probe.cpp"
#include "secondary_specular.h"
static rrp::materials::Candidate secondary;
static const char* secondaryReason="not-run";
static bool untouched;
extern "C" __attribute__((visibility("default"))) unsigned SecondarySelect(unsigned index,unsigned mode){
 if(CrossSelect(index)!=3)return 99;
 auto input=baseline;bool highp=true;
 switch(mode){case 1:highp=false;break;case 2:input.fragment+=" ";break;
  case 3:input.vertex+=" ";break;case 4:input.fragment="void main(){gl_FragColor=vec4(1.);}";break;
  case 5:input.varyingVectors++;break;case 6:input.fragment.push_back('\0');break;
  case 7:input.fragment=std::string(65537,'x');break;default:break;}
 secondary={"unchanged-vertex","unchanged-fragment",999};
 bool ok=rrp::materials::makeSecondarySpecularCandidate(input,highp,secondary,secondaryReason);
 untouched=secondary.vertex=="unchanged-vertex"&&secondary.fragment=="unchanged-fragment"&&secondary.varyingVectors==999;
 return ok?1:0;
}
extern "C" __attribute__((visibility("default"))) const char* SecondarySource(unsigned stage){return stage==0?secondary.vertex.c_str():stage==1?secondary.fragment.c_str():nullptr;}
extern "C" __attribute__((visibility("default"))) const char* SecondaryReason(){return secondaryReason;}
extern "C" __attribute__((visibility("default"))) unsigned SecondaryUntouched(){return untouched;}
extern "C" __attribute__((visibility("default"))) unsigned SecondaryVaryings(){return secondary.varyingVectors;}
