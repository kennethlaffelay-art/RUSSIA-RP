#pragma once
#include "../sampler/sampler_core.h"

namespace rrp_sampler_bridge {
// Kept independently executable in CPU QA. There is exactly one owner of
// original forwarding: either the core or this pass-through branch.
inline rrp_sampler::Result dispatch(const rrp_sampler::Api& api, bool active,
        bool exactNativeMinimumCaller, bool reentrant,
        rrp_sampler::Enum target, rrp_sampler::Enum pname,
        rrp_sampler::Int parameter) {
    if (active && exactNativeMinimumCaller && !reentrant)
        return rrp_sampler::applyForNativeMip(api,target,pname,parameter);
    if (api.originalParameteri) api.originalParameteri(target,pname,parameter);
    return {api.originalParameteri?rrp_sampler::Reason::Ineligible:
        rrp_sampler::Reason::MissingOriginal,0,0,0,0};
}
}
