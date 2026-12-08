#include "material_transform.h"
#include "skinned_multi_transform.h"
#include "known_skinned_multi_profiles.h"
#include "normal_adapter.h"
using namespace rrp::materials;
static Candidate candidate;
extern "C" __attribute__((visibility("default"))) unsigned CrossCount(){return sizeof(skinned_multi_detail::knownSkinPairs)/sizeof(skinned_multi_detail::knownSkinPairs[0]);}
extern "C" __attribute__((visibility("default"))) const char* CrossName(unsigned index){return index<CrossCount()?skinned_multi_detail::knownSkinPairs[index].name:nullptr;}
extern "C" __attribute__((visibility("default"))) unsigned CrossSelect(unsigned index){
 if(index>=CrossCount())return 0;
 const auto& p=skinned_multi_detail::knownSkinPairs[index];const char* reason=nullptr;
 if(!makeSkinnedMultiDirectionalCandidate(p.vertex,p.fragment,8,candidate,reason))return 0;
 return improveNormalMatrix(candidate)?3:1;
}
extern "C" __attribute__((visibility("default"))) const char* CrossSource(unsigned index,unsigned stage){
 if(index>=CrossCount())return nullptr;const auto& p=skinned_multi_detail::knownSkinPairs[index];
 switch(stage){case 0:return p.vertex;case 1:return p.fragment;case 2:return candidate.vertex.c_str();case 3:return candidate.fragment.c_str();default:return nullptr;}
}
