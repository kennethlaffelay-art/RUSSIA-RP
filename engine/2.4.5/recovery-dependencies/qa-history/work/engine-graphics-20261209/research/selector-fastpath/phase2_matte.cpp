#define matte_detail phase2_matte_detail
#define makeMatteLightingCandidate Phase2Matte
#include "phase2/lighting/matte-next/matte_transform.cpp"
extern "C" unsigned Phase2MatteNecessaryKnownPairs(){using namespace rrp::materials::phase2_matte_detail;unsigned n=0;for(const auto& p:knownPairs){Tokens v;if(!lex(p.vertex,v)||!necessary(v))return 0;++n;}return n;}
