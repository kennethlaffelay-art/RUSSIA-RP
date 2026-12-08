#pragma once
#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <mutex>

namespace rrp::world {
// Interfaces only. This module never locates a library, installs a hook, writes
// native queue memory or adds a native Flush/wait. The root installer must bind
// exact validated function/GOT/table addresses from the native proof.
using AltFlushFn=void(*)();
using DrawProducerFn=void(*)(void* shader,int mode,unsigned first,unsigned count);
using DrawConsumerFn=void(*)(char*& cursor);
using QueueFn=void(*)(void* queue);
using SessionFn=uint64_t(*)() noexcept;
using BeforeHUDFn=bool(*)(uint64_t expectedSession,uint64_t ticket) noexcept;
struct QueueView {
    uintptr_t identity=0,begin=0,end=0,read=0,head=0,write=0;
    bool threaded=false,ownedConsumerSlot=false;
};
using SnapshotFn=bool(*)(QueueView&) noexcept; // CPU-only validated native loads.
struct Config {
    AltFlushFn altFlush=nullptr;
    DrawProducerFn drawProducer=nullptr;
    DrawConsumerFn drawConsumer=nullptr;
    QueueFn existingFlush=nullptr,existingReset=nullptr;
    SnapshotFn snapshot=nullptr;
    SessionFn session=nullptr;
    BeforeHUDFn beforeHUD=nullptr;
    uintptr_t naturalALTCallerCanonical=0;
    bool pinnedNativeABIAndReuseObserversProven=false;
};
struct Stats {
    uint64_t published=0,delivered=0,rendererRejected=0,lateSkipped=0,
             invalidated=0,capacitySkipped=0,foreignSkipped=0,epochs=0,
             originalAlt=0,originalProducer=0,originalConsumer=0,
             originalFlush=0,originalReset=0;
};
class Observer {
public:
    explicit Observer(const Config&) noexcept;
    void enable(bool) noexcept;
    void altFlush(uintptr_t callerReturnAddress) noexcept;
    void drawProducer(void*,int,unsigned,unsigned) noexcept;
    void drawConsumer(char*&) noexcept;
    void existingFlush(void*) noexcept;
    void existingReset(void*) noexcept;
    void abandon() noexcept; // no native/GL calls, no wait.
    void nativeLifecycleChanged() noexcept; // installer calls before accepting a new/reused native queue.
    Stats stats() const noexcept;
private:
    struct Tag {uintptr_t payload=0;uint64_t epoch=0,session=0,ticket=0;};
    struct Origin {Observer* owner=nullptr;uint64_t session=0;bool threaded=false;unsigned copiesSeen=0;};
    static thread_local Origin origin_;
    static constexpr size_t Capacity=128;
    Config cfg_;
    bool configured_=false;
    std::atomic<bool> enabled_{false};
    mutable std::mutex mutex_;
    std::array<Tag,Capacity> tags_{};
    uintptr_t queue_=0,ringBegin_=0,ringEnd_=0,completed_=0,lastPublished_=0;
    uint64_t epoch_=0,nextTicket_=0;
    bool epochValid_=false;
    Stats stats_{};
    bool view(QueueView&) const noexcept;
    void rejectView() noexcept;
    bool syncLocked(const QueueView&,bool explicitRetire) noexcept;
    void invalidateLocked() noexcept;
    uint64_t ticketLocked() noexcept;
    void afterComplete(uintptr_t payload,const QueueView&) noexcept;
};
}
