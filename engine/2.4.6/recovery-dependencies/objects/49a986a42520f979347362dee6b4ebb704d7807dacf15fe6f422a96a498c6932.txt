#include "skin_transform.h"
#include "known_skin_profiles.h"
#include "normal_adapter.h"
using namespace rrp::materials;
struct State{std::string vertex,fragment;Candidate current;unsigned result{};};
static State& state(){static State instance;return instance;}
extern "C" __attribute__((visibility("default"))) unsigned SkinCount(){return sizeof(skin_detail::knownSkinPairs)/sizeof(skin_detail::knownSkinPairs[0]);}
extern "C" __attribute__((visibility("default"))) unsigned SkinBuild(unsigned index){
 auto& s=state();if(index>=SkinCount())return 0;const auto& source=skin_detail::knownSkinPairs[index];s.vertex=source.vertex;s.fragment=source.fragment;
 const char* reason=nullptr;const bool accepted=makeSkinLightingCandidate(s.vertex,s.fragment,8,s.current,reason);
 const bool normal=accepted&&improveNormalMatrix(s.current);s.result=unsigned(accepted)|(unsigned(normal)<<1);return s.result;
}
extern "C" __attribute__((visibility("default"))) const char* SkinSource(unsigned stage){auto& s=state();switch(stage){case 0:return s.vertex.c_str();case 1:return s.fragment.c_str();case 2:return s.current.vertex.c_str();case 3:return s.current.fragment.c_str();default:return nullptr;}}
