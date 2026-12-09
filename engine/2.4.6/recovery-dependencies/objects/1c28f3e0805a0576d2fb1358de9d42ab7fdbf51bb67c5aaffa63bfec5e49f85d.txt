#include "prelit_transform.h"
#include "normal_adapter.h"
#include <cstring>
using namespace rrp::materials;
struct Response {
 const char* vertex; unsigned long vertexLength;
 const char* fragment; unsigned long fragmentLength;
 const char* reason; unsigned long reasonLength;
 unsigned ready,normalApplied,unchangedOnReject,varyings;
};
struct State {Candidate out;Response response{};};
static State& state(){static State instance;return instance;}
extern "C" __attribute__((visibility("default"))) unsigned PrelitProbeLayout(){return sizeof(Response);}
extern "C" __attribute__((visibility("default"))) const Response* PrelitProbe(
 const char* vertex,unsigned long vertexLength,const char* fragment,unsigned long fragmentLength,unsigned budget){
 auto& s=state();s.out.vertex="UNCHANGED_VERTEX";s.out.fragment="UNCHANGED_FRAGMENT";s.out.varyingVectors=113;
 const char* reason=nullptr;
 const bool ready=makePrelitMatteCandidate(std::string(vertex,vertexLength),std::string(fragment,fragmentLength),budget,s.out,reason);
 const bool unchanged=!ready&&s.out.vertex=="UNCHANGED_VERTEX"&&s.out.fragment=="UNCHANGED_FRAGMENT"&&s.out.varyingVectors==113;
 const bool adapted=ready&&improveNormalMatrix(s.out);
 s.response={s.out.vertex.c_str(),s.out.vertex.size(),s.out.fragment.c_str(),s.out.fragment.size(),reason?reason:"",reason?std::strlen(reason):0,
  unsigned(ready),unsigned(adapted),unsigned(unchanged),s.out.varyingVectors};
 return &s.response;
}
