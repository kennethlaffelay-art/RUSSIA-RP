#pragma once
#include "../materials/material_transform.h"
namespace rrp::materials {
// Exact captured 3/4-weight skinned directional+backlight+specular family.
// Only Bones[N] literal may vary: N is a positive multiple3, at most768vec4.
bool makeSkinLightingCandidate(const std::string& vertex,const std::string& fragment,
                               unsigned maxVaryingVectors,Candidate& out,
                               const char*& reason);
}
