#include "material_transform.h"
#include "lighting_transform.h"
#include "skin_transform.h"
#include "multi_transform.h"
#include "skinned_multi_transform.h"
#include "known_skinned_multi_profiles.h"
#include "normal_adapter.h"
#include <cstring>
using namespace rrp::materials;
struct PreviewSources {Candidate oldSource,newSource;unsigned flags;};
static PreviewSources& sources() {
 static PreviewSources state;static bool initialized=false;
 if(!initialized){
  const skinned_multi_detail::KnownSkinPair* selected=nullptr;
  for(const auto& p:skinned_multi_detail::knownSkinPairs)if(std::strcmp(p.name,"0xe162-quality3")==0)selected=&p;
  if(!selected)return state;
  const std::string v=selected->vertex,f=selected->fragment;const char* reason=nullptr;
  // Exact released241 pure candidate-selection order, same captured input.
  const bool oldReady=makeMultiDirectionalCandidate(v,f,8,state.oldSource,reason)||
   makeSkinLightingCandidate(v,f,8,state.oldSource,reason)||
   makeLightingCandidate(v,f,8,state.oldSource,reason)||makeCandidate(v,f,8,state.oldSource,reason);
  if(oldReady){improveNormalMatrix(state.oldSource);state.flags|=1;}
  else{state.oldSource.vertex=v;state.oldSource.fragment=f;}
  if(makeSkinnedMultiDirectionalCandidate(v,f,8,state.newSource,reason)){state.flags|=2;if(improveNormalMatrix(state.newSource))state.flags|=4;}
  initialized=true;
 }
 return state;
}
extern "C" __attribute__((visibility("default"))) unsigned PreviewSelection(){return sources().flags;}
extern "C" __attribute__((visibility("default"))) const char* PreviewSource(unsigned index){auto&s=sources();switch(index){case 0:return s.oldSource.vertex.c_str();case 1:return s.oldSource.fragment.c_str();case 2:return s.newSource.vertex.c_str();case 3:return s.newSource.fragment.c_str();default:return nullptr;}}
