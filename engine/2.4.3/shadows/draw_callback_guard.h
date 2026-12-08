#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace rrp::shadowv2 {
// CPU-only stable-driver precondition. This does not acquire a lifetime lease
// or make an arbitrary concurrent foreign writer safe. The pinned native
// initializers install the same callback; active engine reinitialization is
// outside the existing manager/owner-thread contract.
inline bool drawCallbackMatches(uintptr_t globals,size_t fieldOffset,
                                uintptr_t expectedFunction,const void* code,
                                const uint8_t* expectedCode,size_t codeBytes) {
    if(!globals||!expectedFunction||!code||!expectedCode||!codeBytes||codeBytes>256)return false;
    uintptr_t actual=0;
    std::memcpy(&actual,reinterpret_cast<const void*>(globals+fieldOffset),sizeof(actual));
    // Reject a foreign target before dereferencing any foreign code address.
    return actual==expectedFunction&&std::memcmp(code,expectedCode,codeBytes)==0;
}
}
