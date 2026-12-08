#pragma once
#include "../materials/material_transform.h"
namespace rrp::materials {
// Optional correction after one of the source-vetted material transforms.
// It adds no uniform, varying, sampler or native hook.
bool improveNormalMatrix(Candidate& candidate);
}
