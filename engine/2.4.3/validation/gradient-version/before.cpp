#define gradient_detail gradient_before_detail
#define gradientDerivativesSupported gradientBeforeSupported
#define makeGradientCandidate makeGradientBeforeCandidate
#include "../../../engine-evening-20261208/lighting/gradient-next/gradient_transform.cpp"
extern "C" __attribute__((visibility("default"))) unsigned GradientBefore(
        const char* version, unsigned versionLength,
        const char* extensions, unsigned extensionsLength) {
    return rrp::materials::gradientBeforeSupported(std::string(version, versionLength),
                                                  std::string(extensions, extensionsLength));
}
