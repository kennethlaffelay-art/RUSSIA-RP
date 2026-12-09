#pragma once
#include "material_transform.h"
namespace rrp::materials {
// CPU-only capability parser. Caller supplies strings from its current native
// GL context; no GL_MAJOR_VERSION query is issued on an ES2 context.
bool gradientDerivativesSupported(const std::string& glVersion,
                                  const std::string& glExtensions);
// Prototype OFF: shared untextured vertex-color family, never sky-specific.
// Requires highp fragment and GL_OES_standard_derivatives clone compile support.
// Retains original lowp alpha/flat channels; adds one highp RGB varying (total2).
bool makeGradientCandidate(const std::string&,const std::string&,unsigned,
                           Candidate&,const char*& reason);
}
