#include "world_observer.h"
#include <algorithm>
#include <cstring>
#include <limits>

namespace rrp::world {
thread_local Observer::Origin Observer::origin_{};
namespace {
bool packet(const QueueView&v,uintptr_t p,uint32_t (&words)[3]) noexcept {
    if(p<v.begin+4||p>v.end-12||((p-v.begin)&3))return false;
    // The provider proves this is native-owned readable queue memory, and the
    // original consumer keeps it alive until it returns. memcpy avoids typed
    // aliasing/alignment assumptions and never modifies the payload.
    std::memcpy(words,reinterpret_cast<const void*>(p),12);return true;
}
}
Observer::Observer(const Config&c) noexcept:cfg_(c) {
    configured_=c.altFlush&&c.drawProducer&&c.drawConsumer&&c.existingFlush&&c.existingReset&&c.snapshot&&c.session&&c.beforeHUD&&c.naturalALTCallerCanonical&&c.pinnedNativeABIAndReuseObserversProven;
}
void Observer::invalidateLocked() noexcept {
    tags_.fill({});completed_=lastPublished_=0;epochValid_=false;++stats_.invalidated;
}
void Observer::enable(bool yes) noexcept {
    enabled_.store(yes&&configured_,std::memory_order_release);
    if(!yes){std::lock_guard<std::mutex>lock(mutex_);invalidateLocked();}
}
bool Observer::view(QueueView&v) const noexcept {
    if(!configured_||!cfg_.snapshot(v)||!v.identity||!v.ownedConsumerSlot||v.end<=v.begin||v.end-v.begin<1024||v.end-v.begin>16*1024*1024)return false;
    return v.read>=v.begin&&v.read<=v.head&&v.head<=v.write&&v.write<=v.end&&!(v.begin&3)&&!(v.read&3)&&!(v.head&3)&&!(v.write&3);
}
void Observer::rejectView() noexcept {std::lock_guard<std::mutex>lock(mutex_);invalidateLocked();}
bool Observer::syncLocked(const QueueView&v,bool retire) noexcept {
    if(retire||queue_!=v.identity||ringBegin_!=v.begin||ringEnd_!=v.end){
        tags_.fill({});completed_=lastPublished_=0;queue_=v.identity;ringBegin_=v.begin;ringEnd_=v.end;
        if(epoch_==std::numeric_limits<uint64_t>::max()){invalidateLocked();return false;}
        ++epoch_;++stats_.epochs;epochValid_=true;
    }
    return epochValid_;
}
uint64_t Observer::ticketLocked() noexcept {
    if(nextTicket_==std::numeric_limits<uint64_t>::max()){invalidateLocked();return 0;}
    return ++nextTicket_;
}
void Observer::altFlush(uintptr_t caller) noexcept {
    Origin previous=origin_;
    QueueView before{};
    uint64_t session=0;
    bool eligible=enabled_.load(std::memory_order_acquire)&&((caller&~uintptr_t(1))==cfg_.naturalALTCallerCanonical);
    if(eligible&&!view(before)){rejectView();eligible=false;}
    if(eligible)session=cfg_.session(); // never under registry mutex.
    origin_={this,session,before.threaded,0};
    {std::lock_guard<std::mutex>lock(mutex_);++stats_.originalAlt;}
    if(cfg_.altFlush)cfg_.altFlush(); // exactly once; no registry lock held.
    const Origin completedOrigin=origin_;
    origin_=previous;
    // Native immediate mode has already executed every queued command before
    // the natural ALT producer returns. It needs no publication/fence/wait.
    QueueView after{};
    if(!session||completedOrigin.copiesSeen!=1||before.threaded||!enabled_.load(std::memory_order_acquire)||!view(after)||after.threaded||before.identity!=after.identity||after.read!=after.head||after.head!=after.write)return;
    if(cfg_.session()!=session)return;
    uint64_t ticket=0;
    {std::lock_guard<std::mutex>lock(mutex_);if(enabled_.load(std::memory_order_relaxed)&&syncLocked(after,false))ticket=ticketLocked();}
    if(!ticket||!enabled_.load(std::memory_order_acquire))return;
    bool ok=cfg_.beforeHUD(session,ticket); // owned-current-EGL/FBO0/viewport gate belongs to root API.
    {std::lock_guard<std::mutex>lock(mutex_);if(ok)++stats_.delivered;else ++stats_.rendererRejected;}
}
void Observer::drawProducer(void*shader,int mode,unsigned first,unsigned count) noexcept {
    if(origin_.owner==this&&origin_.session&&mode==1&&first==0&&count==4)++origin_.copiesSeen;
    const Origin origin=origin_;
    {std::lock_guard<std::mutex>lock(mutex_);++stats_.originalProducer;}
    if(cfg_.drawProducer)cfg_.drawProducer(shader,mode,first,count); // original ABI forwarded unchanged once.
    if(origin.owner!=this||!origin.session||!origin.threaded||origin.copiesSeen!=1||mode!=1||first!=0||count!=4||!enabled_.load(std::memory_order_acquire))return;
    QueueView after{};
    if(!view(after)){rejectView();return;}
    if(!after.threaded||after.write<after.begin+16)return; // post-write implicit Flush => rewind => late-skip.
    uintptr_t payload=after.write-12;
    uint32_t values[3]={},opcode=0;
    if(!packet(after,payload,values))return;
    std::memcpy(&opcode,reinterpret_cast<const void*>(payload-4),4);
    if(opcode!=15||values[0]!=unsigned(mode)||values[1]!=first||values[2]!=count)return;
    const uint64_t now=cfg_.session();
    if(now!=origin.session)return;
    std::lock_guard<std::mutex>lock(mutex_);
    if(!enabled_.load(std::memory_order_relaxed)||!syncLocked(after,false))return;
    if(payload<lastPublished_){invalidateLocked();return;} // unobserved wrap/reset, never bind a new packet to an old tag.
    if(payload<=completed_){++stats_.lateSkipped;return;}
    for(const auto&t:tags_)if(t.payload==payload){invalidateLocked();return;}
    auto free=std::find_if(tags_.begin(),tags_.end(),[](const Tag&t){return !t.payload;});
    if(free==tags_.end()){++stats_.capacitySkipped;invalidateLocked();return;}
    uint64_t ticket=ticketLocked();if(!ticket)return;
    *free={payload,epoch_,origin.session,ticket};lastPublished_=payload;++stats_.published;
}
void Observer::afterComplete(uintptr_t payload,const QueueView&v) noexcept {
    Tag ready{};
    {
        std::lock_guard<std::mutex>lock(mutex_);
        if(!enabled_.load(std::memory_order_relaxed)||!syncLocked(v,false))return;
        if(payload<completed_){invalidateLocked();return;}
        completed_=payload;
        for(auto&t:tags_){if(t.payload==payload&&t.epoch==epoch_){ready=t;t={};}else if(t.payload&&t.payload<payload){t={};}}
        if(!ready.ticket){++stats_.foreignSkipped;return;}
    }
    // No original native, snapshot provider, session or GL function is invoked
    // while holding the registry mutex. Later publication sees completed_ and
    // skips instead of leaving a stale association at this reused ring address.
    if(!enabled_.load(std::memory_order_acquire)||cfg_.session()!=ready.session)return;
    bool ok=cfg_.beforeHUD(ready.session,ready.ticket);
    {std::lock_guard<std::mutex>lock(mutex_);if(ok)++stats_.delivered;else ++stats_.rendererRejected;}
}
void Observer::drawConsumer(char*&cursor) noexcept {
    QueueView v{};uint32_t words[3]={};const uintptr_t initial=reinterpret_cast<uintptr_t>(cursor);
    bool candidate=enabled_.load(std::memory_order_acquire);
    if(candidate&&!view(v)){rejectView();candidate=false;}
    candidate=candidate&&packet(v,initial,words)&&words[0]==1&&words[1]==0&&words[2]==4;
    {std::lock_guard<std::mutex>lock(mutex_);++stats_.originalConsumer;}
    if(cfg_.drawConsumer)cfg_.drawConsumer(cursor); // owns cursor mutation; exactly once even when disabled/foreign.
    if(!candidate||reinterpret_cast<uintptr_t>(cursor)!=initial+12)return;
    QueueView after{};
    if(!view(after)){rejectView();return;}
    if(v.identity!=after.identity||v.begin!=after.begin||v.end!=after.end||!after.threaded){rejectView();return;}
    afterComplete(initial,after);
}
void Observer::existingFlush(void*queue) noexcept {
    {std::lock_guard<std::mutex>lock(mutex_);++stats_.originalFlush;}
    if(cfg_.existingFlush)cfg_.existingFlush(queue); // observes an existing call only; never adds a new Flush/wait.
    QueueView v{};if(!view(v)||v.identity!=reinterpret_cast<uintptr_t>(queue))return;
    std::lock_guard<std::mutex>lock(mutex_);syncLocked(v,true);
}
void Observer::existingReset(void*queue) noexcept {
    {std::lock_guard<std::mutex>lock(mutex_);++stats_.originalReset;invalidateLocked();}
    if(cfg_.existingReset)cfg_.existingReset(queue);
    QueueView v{};if(!view(v)||v.identity!=reinterpret_cast<uintptr_t>(queue))return;
    std::lock_guard<std::mutex>lock(mutex_);syncLocked(v,true);
}
void Observer::abandon() noexcept {enable(false);}
void Observer::nativeLifecycleChanged() noexcept {
    std::lock_guard<std::mutex>lock(mutex_);invalidateLocked();queue_=ringBegin_=ringEnd_=0;
}
Stats Observer::stats()const noexcept {std::lock_guard<std::mutex>lock(mutex_);return stats_;}
}
