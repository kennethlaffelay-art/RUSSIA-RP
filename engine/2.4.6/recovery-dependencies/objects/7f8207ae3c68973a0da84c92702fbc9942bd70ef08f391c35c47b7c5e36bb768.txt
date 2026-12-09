#define prelit_detail phase2_prelit_detail
#define makePrelitMatteCandidate Phase2Prelit
#include "phase2/lighting/prelit-next/prelit_transform.cpp"
extern "C" unsigned Phase2PrelitNecessaryKnownPairs(){using namespace rrp::materials::phase2_prelit_detail;unsigned n=0;for(const auto& p:knownPairs){Tokens v;if(!lex(p.vertex,v)||!necessary(v))return 0;++n;}return n;}
