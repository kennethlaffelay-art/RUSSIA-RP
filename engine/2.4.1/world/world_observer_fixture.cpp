#include "world_observer.h"
#include <chrono>
#include <condition_variable>
#include <cstring>
#include <functional>
#include <iostream>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <thread>
#include <vector>

using rrp::world::Observer;
struct Fixture;
static std::atomic<Fixture*> current{nullptr};
static thread_local bool producerWorld=false,consumerWorld=false,originalCompleted=false;
static void nativeAlt();static void nativeProducer(void*,int,unsigned,unsigned);static void nativeConsumer(char*&);
static void nativeFlush(void*);static void nativeReset(void*);static bool snapshot(rrp::world::QueueView&)noexcept;
static uint64_t session()noexcept;static bool renderer(uint64_t,uint64_t)noexcept;
static constexpr uintptr_t Natural=0x1000,Foreign=0x2000;
static void require(bool yes,const char* text){if(!yes)throw std::runtime_error(text);}

struct Fixture {
    std::vector<uint32_t> ring=std::vector<uint32_t>(262144,0);
    std::vector<unsigned char> world=std::vector<unsigned char>(65536,0);
    std::mutex qm;std::condition_variable cv;size_t read=0,head=0,write=0;
    bool threaded=true,slot=true,run=false,stop=false,inlineLate=false,altDraw=true;
    std::atomic<bool> bad{false},rejectRenderer{false};
    std::atomic<uint64_t> activeSession{11},success{0},attempts{0},lastTicket{0},altOriginal{0},producerOriginal{0},consumerOriginal{0},flushOriginal{0},resetOriginal{0};
    std::unique_ptr<Observer> observer;std::thread worker;
    Fixture(){current.store(this);rrp::world::Config c{nativeAlt,nativeProducer,nativeConsumer,nativeFlush,nativeReset,snapshot,session,renderer,Natural,true};observer=std::make_unique<Observer>(c);observer->enable(true);}
    ~Fixture(){finish();current.store(nullptr);}
    uintptr_t begin()const{return reinterpret_cast<uintptr_t>(ring.data());}
    void start(){run=true;worker=std::thread([this]{for(;;){{std::unique_lock<std::mutex>l(qm);cv.wait(l,[&]{return stop||read<head;});if(stop&&read==head)break;}drainOne();}});}
    bool drainOne(){size_t pos;{std::lock_guard<std::mutex>l(qm);if(read>=head)return false;pos=read;}
        consumerWorld=world[pos/4]!=0;originalCompleted=false;char*p=reinterpret_cast<char*>(ring.data()+pos+1);char*expected=p+12;observer->drawConsumer(p);if(p!=expected)bad.store(true);{std::lock_guard<std::mutex>l(qm);read=(reinterpret_cast<uintptr_t>(p)-begin())/4;}cv.notify_all();return true;}
    void drainAll(){while(drainOne()){} }
    void finish(){if(!observer)return;if(run){{std::unique_lock<std::mutex>l(qm);cv.wait(l,[&]{return read==head;});stop=true;}cv.notify_all();worker.join();run=false;}else drainAll();}
    void emit(bool exact=true){producerWorld=exact;observer->altFlush(exact?Natural:Foreign);producerWorld=false;}
    void foreignDraw(){producerWorld=false;observer->drawProducer(reinterpret_cast<void*>(0x1234),1,0,4);}
};

static void nativeAlt(){Fixture*f=current.load();f->altOriginal++;if(f->altDraw)f->observer->drawProducer(reinterpret_cast<void*>(0x1234),1,0,4);}
static void nativeProducer(void*shader,int mode,unsigned first,unsigned count){Fixture*f=current.load();f->producerOriginal++;if(shader!=reinterpret_cast<void*>(0x1234))f->bad.store(true);
    bool overflow=false;{std::lock_guard<std::mutex>l(f->qm);overflow=f->write+4>f->ring.size();}if(overflow)f->observer->existingFlush(f);
    {std::lock_guard<std::mutex>l(f->qm);size_t p=f->write;f->ring[p]=15;f->ring[p+1]=unsigned(mode);f->ring[p+2]=first;f->ring[p+3]=count;f->world[p/4]=producerWorld;f->write+=4;f->head=f->write;}
    f->cv.notify_all();if(!f->threaded||f->inlineLate)f->drainAll();
}
static void nativeConsumer(char*&p){Fixture*f=current.load();f->consumerOriginal++;uint32_t w[3];std::memcpy(w,p,12);if(w[0]!=1||w[1]!=0||w[2]!=4)f->bad.store(true);p+=12;originalCompleted=true;}
static void nativeFlush(void*q){Fixture*f=current.load();f->flushOriginal++;if(q!=f)return;if(f->run){std::unique_lock<std::mutex>l(f->qm);f->cv.wait(l,[&]{return f->read==f->head;});f->read=f->head=f->write=0;}else{f->drainAll();std::lock_guard<std::mutex>l(f->qm);f->read=f->head=f->write=0;}}
static void nativeReset(void*q){Fixture*f=current.load();f->resetOriginal++;if(q!=f)return;std::lock_guard<std::mutex>l(f->qm);f->read=f->head=f->write=0;}
static bool snapshot(rrp::world::QueueView&v)noexcept{Fixture*f=current.load();if(!f)return false;std::lock_guard<std::mutex>l(f->qm);v={reinterpret_cast<uintptr_t>(f),f->begin(),f->begin()+f->ring.size()*4,f->begin()+f->read*4,f->begin()+f->head*4,f->begin()+f->write*4,f->threaded,f->slot};return true;}
static uint64_t session()noexcept{return current.load()->activeSession.load();}
static bool renderer(uint64_t expected,uint64_t ticket)noexcept{Fixture*f=current.load();f->attempts++;if(!consumerWorld||!originalCompleted)f->bad.store(true);
    // Reentrant registry/query operations prove no registry mutex is held here.
    (void)f->observer->stats();rrp::world::QueueView view{};snapshot(view);
    uint64_t prev=f->lastTicket.load();if(expected!=f->activeSession.load()||f->rejectRenderer.load()||ticket<=prev)return false;
    if(!f->lastTicket.compare_exchange_strong(prev,ticket)){f->bad.store(true);return false;}f->success++;return true;}

struct Result{std::string name;bool passed;std::string failure;};
int main(){std::vector<Result>checks;auto test=[&](const char*name,const std::function<void()>&f){try{f();checks.push_back({name,true,{}});}catch(const std::exception&e){checks.push_back({name,false,e.what()});}};
 test("publish_before_consume_forwarded_once",[]{Fixture f;f.emit();f.drainAll();auto s=f.observer->stats();require(f.success==1&&!f.bad&&s.originalAlt==1&&s.originalProducer==1&&s.originalConsumer==1,"exact originals/callback");});
 test("consumer_before_publication_late_skip",[]{Fixture f;f.inlineLate=true;f.emit();auto s=f.observer->stats();require(f.success==0&&s.lateSkipped==1&&f.consumerOriginal==1&&!f.bad,"late tag must not persist");});
 test("foreign_draw_same_shape_cannot_steal",[]{Fixture f;f.foreignDraw();f.emit();f.foreignDraw();f.drainAll();require(f.success==1&&f.consumerOriginal==3&&!f.bad,"foreign packet stole tag");});
 test("foreign_ALT_caller_never_delivered",[]{Fixture f;f.emit(false);f.drainAll();require(f.success==0&&f.altOriginal==1&&f.consumerOriginal==1&&!f.bad,"foreign ALT");});
 test("foreign_Flush_identity_preserves_pending",[]{Fixture f;f.emit();f.observer->existingFlush(reinterpret_cast<void*>(0x5678));f.drainAll();require(f.success==1&&f.flushOriginal==1&&!f.bad,"foreign flush stole pending tag");});
 test("observed_native_Flush_reuse_new_epoch",[]{Fixture f;f.emit();f.observer->existingFlush(&f);f.emit();f.observer->existingFlush(&f);require(f.success==2&&f.flushOriginal==2&&!f.bad,"epoch reuse");});
 test("observed_Reset_drops_pending_without_wait",[]{Fixture f;f.emit();f.observer->existingReset(&f);f.emit();f.drainAll();require(f.success==1&&f.resetOriginal==1&&!f.bad,"reset stale tag");});
 test("disable_drops_pending_original_still_once",[]{Fixture f;f.emit();f.observer->abandon();f.drainAll();require(f.success==0&&f.consumerOriginal==1&&!f.bad,"disable forwarding");});
 test("changed_context_session_rejects_pending",[]{Fixture f;f.emit();f.activeSession=22;f.drainAll();require(f.success==0&&f.attempts==0&&!f.bad,"session change");});
 test("renderer_rejection_never_replays_tag",[]{Fixture f;f.rejectRenderer=true;f.emit();f.drainAll();f.rejectRenderer=false;f.foreignDraw();f.drainAll();require(f.success==0&&f.attempts==1&&!f.bad,"replay after renderer reject");});
 test("capacity_bounded_pass_through_until_retire",[]{Fixture f;for(int i=0;i<129;i++)f.emit();f.drainAll();auto s=f.observer->stats();require(s.capacitySkipped==1&&f.success==0&&f.consumerOriginal==129,"capacity must fail closed");f.observer->existingFlush(&f);f.emit();f.drainAll();require(f.success==1&&!f.bad,"capacity recovery after observed barrier");});
 test("preexisting_foreign_consumer_skips_feature",[]{Fixture f;f.slot=false;f.emit();f.drainAll();require(f.success==0&&f.producerOriginal==1&&f.consumerOriginal==1&&!f.bad,"foreign slot gate");});
 test("immediate_mode_after_original_no_extra_Flush",[]{Fixture f;f.threaded=false;f.emit();require(f.success==1&&f.consumerOriginal==1&&f.flushOriginal==0&&!f.bad,"immediate order");});
 test("immediate_ALT_nop_never_processes_HUD",[]{Fixture f;f.threaded=false;f.altDraw=false;f.emit();require(f.success==0&&f.consumerOriginal==0&&f.flushOriginal==0,"no copied world");});
 test("unavailable_session_pass_through",[]{Fixture f;f.activeSession=0;f.emit();f.drainAll();require(f.success==0&&f.consumerOriginal==1&&!f.bad,"session unavailable");});
 test("queue_lifecycle_same_address_has_new_epoch",[]{Fixture f;f.emit();f.observer->abandon();f.drainAll();f.observer->nativeLifecycleChanged();f.observer->enable(true);f.observer->existingReset(&f);f.emit();f.drainAll();require(f.success==1&&!f.bad,"lifecycle epoch");});
 test("threaded_100000_frames_random_interleavings",[]{Fixture f;f.start();for(unsigned i=0;i<100000;i++){f.emit();f.foreignDraw();if((i&31)==31)f.observer->existingFlush(&f);if((i%7)==0)std::this_thread::yield();}f.finish();auto s=f.observer->stats();require(!f.bad&&f.consumerOriginal==200000&&f.producerOriginal==200000&&f.altOriginal==100000,"threaded exact forwarding");require(s.published==s.delivered&&s.delivered==f.success&&s.originalFlush==f.flushOriginal,"threaded accounting");require(s.delivered+s.lateSkipped==100000&&s.capacitySkipped==0,"every scope delivered or safe late skipped");});
 bool passed=true;std::ostringstream o;o<<"{\"schema\":\"rrp-world-nonblocking-observer-stress-v1\",\"runtimeHooksInstalled\":false,\"actualGLExecuted\":false,\"stressFrames\":100000,\"nativeDrawCommands\":200000,\"checks\":[";for(size_t i=0;i<checks.size();i++){if(i)o<<',';passed&=checks[i].passed;o<<"{\"name\":\""<<checks[i].name<<"\",\"passed\":"<<(checks[i].passed?"true":"false");if(!checks[i].passed)o<<",\"failure\":\""<<checks[i].failure<<'"';o<<'}';}o<<"],\"passed\":"<<(passed?"true":"false")<<"}\n";std::cout<<o.str();return passed?0:1;}
