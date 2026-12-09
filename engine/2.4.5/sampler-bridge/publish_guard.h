#pragma once
#include <cstddef>
#include <cstdint>

namespace rrp_sampler_bridge {
struct PublishOps {
    long (*pageSize)();
    int (*protection)(uintptr_t,size_t);
    int (*protect)(uintptr_t,size_t,int);
    bool (*compareExchange)(uintptr_t*,uintptr_t*,uintptr_t);
};
struct PublishResult {
    bool madeWritable{},swapped{},firstRestored{},rollbackAttempted{},
        rollbackSucceeded{},finalRestored{};
    bool succeeded()const{return swapped&&firstRestored;}
};
// POSIX protection bits are supplied by the caller so this bounded algorithm
// can be fault-injected unchanged without invoking a real OS or foreign hook.
inline PublishResult publishGuarded(const PublishOps& op,uintptr_t* slot,
        uintptr_t displaced,uintptr_t replacement,int readBit,int writeBit,int executeBit) {
    PublishResult r{};
    if(!slot||!op.pageSize||!op.protection||!op.protect||!op.compareExchange)return r;
    const long page=op.pageSize();
    if(page<4096||page>65536||(page&(page-1)))return r;
    const auto base=reinterpret_cast<uintptr_t>(slot)&~uintptr_t(page-1);
    const int protect=op.protection(base,size_t(page));
    if(protect<0||!(protect&readBit)||(protect&executeBit))return r;
    if(op.protect(base,size_t(page),protect|writeBit))return r;
    r.madeWritable=true;auto expected=displaced;
    r.swapped=op.compareExchange(slot,&expected,replacement);
    r.firstRestored=op.protect(base,size_t(page),protect)==0;
    r.finalRestored=r.firstRestored;
    if(!r.firstRestored) {
        if(r.swapped) {
            // Only undo OUR still-owned pointer. Never replace a foreign hook.
            r.rollbackAttempted=true;expected=replacement;
            r.rollbackSucceeded=op.compareExchange(slot,&expected,displaced);
        }
        r.finalRestored=op.protect(base,size_t(page),protect)==0;
    }
    return r;
}
}
