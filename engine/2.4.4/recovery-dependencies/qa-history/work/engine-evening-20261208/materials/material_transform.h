#pragma once
#include <string>

namespace rrp::materials {
struct Candidate {
    std::string vertex;
    std::string fragment;
    unsigned varyingVectors{};
};
// Matches only the exact existing vE environment-map formula. The original
// authored coefficient, alpha and all unrelated shader statements are retained.
bool makeCandidate(const std::string& vertex, const std::string& fragment,
                   unsigned maxVaryingVectors, Candidate& out,
                   const char*& reason);
}
