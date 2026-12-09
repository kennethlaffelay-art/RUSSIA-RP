#include "../../lighting/car-next/car_transform.h"
#include "../../lighting/car-next/known_car_profiles.h"
#include "../../normal_math/normal_adapter.h"
// These declarations are identical to the separately pinned243 headers.
namespace rrp::materials {
bool makeGradientCandidate(const std::string&,const std::string&,unsigned,Candidate&,const char*&);
bool makeSkinnedMultiDirectionalCandidate(const std::string&,const std::string&,unsigned,Candidate&,const char*&);
bool makeMultiDirectionalCandidate(const std::string&,const std::string&,unsigned,Candidate&,const char*&);
bool makeSkinLightingCandidate(const std::string&,const std::string&,unsigned,Candidate&,const char*&);
bool makeLightingCandidate(const std::string&,const std::string&,unsigned,Candidate&,const char*&);
}
using namespace rrp::materials;
static unsigned capQueries{};
static bool gradientDerivativesInCurrentContext(){++capQueries;return false;}
struct State{std::string beforeVertex,beforeFragment;Candidate after;unsigned result{};};
static State& state(){static State instance;return instance;}
extern "C" __attribute__((visibility("default"))) unsigned PreviewSelection(){
 static_assert(car_detail::knownPairs[19].flags==0x100e022&&car_detail::knownPairs[19].quality==3,"Wrong captured car family");
 auto& s=state();const auto& source=car_detail::knownPairs[19];
 const std::string vs=source.vertex,fs=source.fragment;const int maximum=8;
 Candidate candidate;const char* gradientReason=nullptr;const char* skinnedMultiReason=nullptr;const char* multiReason=nullptr;const char* skinReason=nullptr;const char* lightingReason=nullptr;const char* environmentReason=nullptr;
 // Exact243 selection expression; build script compares these bytes.
 const bool ready=maximum>0&&(
            (makeGradientCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,gradientReason)&&gradientDerivativesInCurrentContext())||
            makeSkinnedMultiDirectionalCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,skinnedMultiReason)||
            makeMultiDirectionalCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,multiReason)||
            makeSkinLightingCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,skinReason)||
            makeLightingCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,lightingReason)||
            makeCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,environmentReason));
 // END_BASELINE_SELECTION
 s.beforeVertex=ready?candidate.vertex:vs;s.beforeFragment=ready?candidate.fragment:fs;
 const char* reason=nullptr;const bool improved=makeCarReflectionCandidate(vs,fs,8,s.after,reason);
 const bool normal=improved&&improveNormalMatrix(s.after);
 s.result=unsigned(ready)|(unsigned(improved)<<1)|(unsigned(normal)<<2);return s.result;
}
extern "C" __attribute__((visibility("default"))) const char* PreviewSource(unsigned index){
 auto& s=state();
 switch(index){
 case 0:return s.beforeVertex.c_str();
 case 1:return s.beforeFragment.c_str();
 case 2:return s.after.vertex.c_str();
 case 3:return s.after.fragment.c_str();
 default:return nullptr;
 }
}
extern "C" __attribute__((visibility("default"))) unsigned PreviewCapQueries(){return capQueries;}
