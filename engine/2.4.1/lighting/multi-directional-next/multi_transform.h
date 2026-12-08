#pragma once
#include "../../materials/material_transform.h"
namespace rrp::materials {
// Research only. Uses existing native direction/color uniforms; no positional spotlight.
bool makeMultiDirectionalCandidate(const std::string&,const std::string&,unsigned,Candidate&,const char*&);
}
