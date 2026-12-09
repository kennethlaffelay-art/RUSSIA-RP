#include "car_transform.h"
#include "known_car_profiles.h"
#include "../../normal_math/normal_adapter.h"
#include <cstring>
using namespace rrp::materials;
struct Response {
 const char* vertex; unsigned long vertexLength;
 const char* fragment; unsigned long fragmentLength;
 const char* reason; unsigned long reasonLength;
 unsigned ready, normalApplied, unchangedOnReject, varyings;
};
struct State {Candidate out;Response response{};};
static State& state(){static State instance;return instance;}
extern "C" __attribute__((visibility("default"))) unsigned CarProbeCount(){return car_detail::knownPairCount;}
extern "C" __attribute__((visibility("default"))) const Response* CarProbe(
 const char* vertex,unsigned long vertexLength,const char* fragment,unsigned long fragmentLength,
 unsigned budget,unsigned normal) {
 auto& s=state();s.out.vertex="UNCHANGED_VERTEX";s.out.fragment="UNCHANGED_FRAGMENT";s.out.varyingVectors=113;
 const char* reason=nullptr;
 const bool ready=makeCarReflectionCandidate(std::string(vertex,vertexLength),std::string(fragment,fragmentLength),budget,s.out,reason);
 const bool unchanged=!ready&&s.out.vertex=="UNCHANGED_VERTEX"&&s.out.fragment=="UNCHANGED_FRAGMENT"&&s.out.varyingVectors==113;
 const bool adapted=ready&&normal&&improveNormalMatrix(s.out);
 s.response={s.out.vertex.c_str(),s.out.vertex.size(),s.out.fragment.c_str(),s.out.fragment.size(),reason?reason:"",reason?std::strlen(reason):0,
  unsigned(ready),unsigned(adapted),unsigned(unchanged),s.out.varyingVectors};
 return &s.response;
}
extern "C" __attribute__((visibility("default"))) const Response* CarKnown(unsigned index,unsigned budget,unsigned normal) {
 if(index>=car_detail::knownPairCount)return nullptr;
 const auto& p=car_detail::knownPairs[index];
 return CarProbe(p.vertex,std::strlen(p.vertex),p.fragment,std::strlen(p.fragment),budget,normal);
}
