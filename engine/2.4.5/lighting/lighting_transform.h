#pragma once
#include "../materials/material_transform.h"
namespace rrp::materials {
// Only the exact captured static directional/specular environment-map family.
// No new lights, material assumptions, uniform values or native offsets.
bool makeLightingCandidate(const std::string& vertex,const std::string& fragment,
                           unsigned maxVaryingVectors,Candidate& out,
                           const char*& reason);
}
