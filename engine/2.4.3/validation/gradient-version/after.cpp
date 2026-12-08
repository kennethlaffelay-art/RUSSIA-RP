#include "../../lighting/gradient-next/gradient_transform.cpp"
extern "C" __attribute__((visibility("default"))) unsigned GradientAfter(
        const char* version, unsigned versionLength,
        const char* extensions, unsigned extensionsLength) {
    return rrp::materials::gradientDerivativesSupported(std::string(version, versionLength),
                                                       std::string(extensions, extensionsLength));
}
extern "C" __attribute__((visibility("default"))) const char* GradientProfileSource(unsigned index) {
    using namespace rrp::materials;
    if (index == 0) return gradient_detail::originalVertex;
    if (index == 1) return gradient_detail::originalFragment;
    static Candidate candidate;
    const char* reason = nullptr;
    if (!makeGradientCandidate(gradient_detail::originalVertex, gradient_detail::originalFragment,
                               8, candidate, reason)) return nullptr;
    return index == 2 ? candidate.vertex.c_str() : index == 3 ? candidate.fragment.c_str() : nullptr;
}
