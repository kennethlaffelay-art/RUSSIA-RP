#include "material_transform.h"
#include "multi_transform.h"
#include "known_multi_profiles.h"
#include "skinned_multi_transform.h"
#include "known_skinned_multi_profiles.h"
#include "normal_adapter.h"
using namespace rrp::materials;
static Candidate baseline;
static const char* staticNames[]={"static-00","static-01","static-02","static-03","static-04","static-05","static-06","static-07","static-08","static-09","static-10","static-11","static-12","static-13","static-14","static-15","static-16","static-17","static-18","static-19"};
extern "C" __attribute__((visibility("default"))) unsigned CrossCount(){return 20+56;}
extern "C" __attribute__((visibility("default"))) unsigned CrossVaryings(){return baseline.varyingVectors;}
extern "C" __attribute__((visibility("default"))) const char* CrossName(unsigned i){return i<20?staticNames[i]:i<76?skinned_multi_detail::knownSkinPairs[i-20].name:nullptr;}
extern "C" __attribute__((visibility("default"))) unsigned CrossSelect(unsigned i){
 if(i>=76)return 0;const char* reason=nullptr;bool ok=false;
 if(i<20){const auto& p=multi_detail::knownPairs[i];ok=makeMultiDirectionalCandidate(p.vertex,p.fragment,8,baseline,reason);}
 else {const auto& p=skinned_multi_detail::knownSkinPairs[i-20];ok=makeSkinnedMultiDirectionalCandidate(p.vertex,p.fragment,8,baseline,reason);}
 return ok&&improveNormalMatrix(baseline)?3:0;
}
extern "C" __attribute__((visibility("default"))) const char* CrossSource(unsigned i,unsigned stage){
 if(i>=76)return nullptr;
 if(stage==2)return baseline.vertex.c_str();if(stage==3)return baseline.fragment.c_str();
 if(i<20){const auto& p=multi_detail::knownPairs[i];return stage==0?p.vertex:stage==1?p.fragment:nullptr;}
 const auto& p=skinned_multi_detail::knownSkinPairs[i-20];return stage==0?p.vertex:stage==1?p.fragment:nullptr;
}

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
