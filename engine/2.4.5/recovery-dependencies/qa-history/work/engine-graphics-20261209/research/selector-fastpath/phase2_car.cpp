#define car_detail phase2_car_detail
#define makeCarReflectionCandidate Phase2Car
#include "phase2/lighting/car-next/car_transform.cpp"
extern "C" unsigned Phase2CarNecessaryKnownPairs(){using namespace rrp::materials::phase2_car_detail;unsigned n=0;for(const auto& p:knownPairs){Tokens v;if(!lex(p.vertex,v)||!necessary(v))return 0;++n;}return n;}
