#include "sampler_core.h"
#if defined(_WIN32)
#define RRP_EXPORT __declspec(dllexport)
extern "C" { int _fltused = 0; }
#else
#define RRP_EXPORT __attribute__((visibility("default")))
#endif
extern "C" RRP_EXPORT void rrp_sampler_apply(const rrp_sampler::Api* api, unsigned int target,
        unsigned int pname, int value, rrp_sampler::Result* out) {
    if (api && out) *out = rrp_sampler::applyForNativeMip(*api, target, pname, value);
}
