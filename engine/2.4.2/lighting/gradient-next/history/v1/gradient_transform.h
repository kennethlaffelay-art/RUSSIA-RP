#pragma once
#include "material_transform.h"
namespace rrp::materials {
// Prototype OFF: shared untextured vertex-color family, never sky-specific.
// Requires highp fragment and GL_OES_standard_derivatives clone compile support.
// Retains original lowp alpha/flat channels; adds one highp RGB varying (total2).
bool makeGradientCandidate(const std::string&,const std::string&,unsigned,
                           Candidate&,const char*& reason);
}
