#include "material_transform.h"
#include "lighting_transform.h"
#include "known_profiles.h"
#include "skin_transform.h"
#include "known_skin_profiles.h"
#include "normal_adapter.h"
#include <iostream>
#include <string>
#include <vector>
#include "OLD_PROFILES_HEADER"
using namespace rrp::materials;
int main(){unsigned checks=0,accepted=0,env=0,lighting=0,skin=0,commentRejected=0;std::vector<std::string> failures;
 auto test=[&](Candidate c,const std::string& name){checks++;bool ok=improveNormalMatrix(c);if(!ok)failures.push_back(name);else accepted++;if(ok&&c.vertex.find("rrpN_Transform(mat3(ObjMatrix)")==std::string::npos)failures.push_back(name+" missing transform");if(ok){const auto once=c.vertex;checks++;if(improveNormalMatrix(c)||c.vertex!=once)failures.push_back(name+" repeated changed");}};
 for(const auto& p:profiles)if(p.expectedFragmentCompile){Candidate c;const char* r=nullptr;checks++;if(!makeCandidate(p.vertex,p.fragment,31,c,r))failures.push_back(std::string(p.name)+" matcher failed");else{test(c,p.name);env++;}}
 for(const auto& p:lighting_detail::knownPairs){Candidate c;const char* r=nullptr;checks++;if(!makeLightingCandidate(p.vertex,p.fragment,31,c,r))failures.push_back("lighting matcher");else{test(c,"lighting-"+std::to_string(lighting++));}}
 for(const auto& p:skin_detail::knownSkinPairs){Candidate c;const char* r=nullptr;checks++;if(!makeSkinLightingCandidate(p.vertex,p.fragment,31,c,r))failures.push_back("skin matcher");else{test(c,"skin-"+std::to_string(skin++));}}
 const auto& p=lighting_detail::knownPairs[0];Candidate c;const char*r=nullptr;checks++;if(!makeLightingCandidate(std::string("/* valid source comment */\n")+p.vertex,p.fragment,31,c,r))failures.push_back("comment matcher rejected");else{commentRejected=!improveNormalMatrix(c);}
 std::cout<<"{\"passed\":"<<(failures.empty()?"true":"false")<<",\"checks\":"<<checks<<",\"acceptedRawCandidates\":"<<accepted<<",\"env\":"<<env<<",\"lighting\":"<<lighting<<",\"skin\":"<<skin<<",\"commentEquivalentAdapterRejected\":"<<(commentRejected?"true":"false")<<",\"failures\":[";for(size_t n=0;n<failures.size();n++){if(n)std::cout<<',';std::cout<<'"'<<failures[n]<<'"';}std::cout<<"]}\n";return failures.empty()?0:1;}
