#pragma once
#include "material_transform.h"
namespace rrp::materials {
// Pure transform integrated after normal correction. Accepts only exact
// fingerprinted frozen243 reflective multi-light baseline Candidate pairs.
// Changes the BRDF intentionally; no new light/transport/uniform/varying/state.
bool makeSecondarySpecularCandidate(const Candidate& baseline,
    bool fragmentHighpAvailable,Candidate& output,const char*& reason);
}
