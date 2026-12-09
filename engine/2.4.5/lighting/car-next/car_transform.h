#pragma once
#include "../../materials/material_transform.h"

namespace rrp::materials {
// Exact captured static Out_Refl families only. Existing native light uniforms,
// material response, reflection formula, fog order and alpha are retained.
bool makeCarReflectionCandidate(const std::string& vertex,
                                const std::string& fragment,
                                unsigned maxVaryingVectors,
                                Candidate& out, const char*& reason);
}
