#pragma once
#include "material_transform.h"
namespace rrp::materials {
// Exact captured 3/4-weight skin + 2/3 existing directional-light families.
// Bones[N] is the only numeric source parameter: N in [3,768], divisible by3.
// Reuses two existing varying slots; no new light sources or uniforms names.
// The original compiled program and owned clone compile/link remain GPU gates.
bool makeSkinnedMultiDirectionalCandidate(const std::string&,const std::string&,
                                         unsigned maxVaryingVectors,
                                         Candidate&,const char*& reason);
}
