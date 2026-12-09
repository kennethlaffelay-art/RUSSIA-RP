#include "shadow_filter.h"
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <sstream>
#include <sys/syscall.h>
#include <unistd.h>

namespace rrp::shadowv2 {
namespace {
constexpr unsigned states[]={1,2,6,8,9,10,11,12,14,20};
constexpr unsigned kMaps=2,kSize=1024,kTaps=5;
constexpr uint8_t weights[]={16,64,95,64,16};
constexpr unsigned kVerticesPerTap=6;
static_assert(sizeof(Vertex)==28,"Pinned native Im2D vertex layout changed");
constexpr double kEpochCpuBudgetMs=2.0;
struct Entry {
    void* original{};
    CameraStorage horizontal{},vertical{};
    bool valid{};
};
struct Counters {
    std::atomic<uint64_t> epochs{},eligible{},filtered{},substitutions{},failures{},skipped{},destroyed{},budgetDisabled{},stateRestoreFailures{};
    std::atomic<unsigned> liveMaps{},reason{};
    std::atomic<bool> enabled{},configured{};
    std::atomic<uint64_t> enqueueNs{},maximumEpochNs{};
} c;
Api api{};
std::array<Entry,kMaps> entries{};
std::array<void*,kMaps> pending{};
unsigned pendingCount{};
std::atomic<pid_t> owner{};
unsigned depth{},epochUpdates{};
uint64_t epochNs{};
bool inside{},cleanupPending{};
const char* reasonName(unsigned reason) {
    switch(reason){case 0:return "not-configured";case 1:return "configured";case 2:return "disabled-pass-through";
      case 3:return "owner-thread-changed";case 4:return "native-state-unavailable";case 5:return "scratch-allocation-failed";
      case 6:return "native-filter-operation-failed";case 7:return "native-state-restore-failed";case 8:return "cpu-enqueue-budget-exceeded";
      case 9:return "duplicate-updates-in-manager-epoch";case 10:return "unexpected-native-camera-lifecycle";default:return "unknown";}
}
uint64_t nanoseconds(){return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());}
void stop(unsigned reason){c.enabled=false;c.reason=reason;cleanupPending=true;for(auto& e:entries)e.valid=false;}
bool ownThread(){const pid_t value=owner.load(std::memory_order_acquire);return value && value==static_cast<pid_t>(syscall(SYS_gettid));}
void destroyEntry(Entry& e) {
    e.valid=false;
    if(e.vertical.camera||e.vertical.texture)api.destroy(&e.vertical);
    if(e.horizontal.camera||e.horizontal.texture)api.destroy(&e.horizontal);
    if(e.original){c.destroyed++;c.liveMaps--;}
    e=Entry{};
}
void cleanup() {
    if(!ownThread()||inside||!api.currentCamera||api.currentCamera())return;
    inside=true;for(auto& e:entries)destroyEntry(e);inside=false;cleanupPending=false;
}
struct Snapshot {
    std::array<uintptr_t,sizeof(states)/sizeof(states[0])> values{};
    bool capture() {
        for(size_t n=0;n<values.size();n++)if(!api.get(states[n],&values[n]))return false;
        // Reject mixed U/V addressing, since the native combined setter cannot
        // restore a combined value0 and native U/V setters are unsupported.
        return values[1]>=1 && values[1]<=4;
    }
    bool restore() const {
        bool ok=true;
        // Never apply sampler restoration to our source or a foreign caller
        // texture. Restore cached sampler/other states while unbound, then
        // restore the captured native caller raster LAST.
        if(!api.set(1,nullptr))ok=false;
        for(size_t n=1;n<values.size();n++)if(!api.set(states[n],reinterpret_cast<void*>(values[n])))ok=false;
        if(!api.set(1,reinterpret_cast<void*>(values[0])))ok=false;
        if(!ok)c.stateRestoreFailures++;
        return ok;
    }
};
bool set(unsigned state,uintptr_t value){return api.set(state,reinterpret_cast<void*>(value))!=0;}
bool pass(CameraStorage& target,void* source,bool vertical,const Snapshot& saved) {
    const Color black{0,0,0,0};
    if(!api.clear(target.camera,&black,1)||!api.begin(target.camera))return false;
    // RasterGradient legally leaves its gradient raster bound. Unbind before
    // ANY sampler change so its texture parameters remain untouched.
    bool ok=api.set(1,nullptr)&&set(2,3)&&set(6,0)&&set(8,0)&&set(9,2)&&set(10,2)&&set(11,2)&&set(12,1)&&set(14,0)&&set(20,1);
    if(ok)ok=api.set(1,source)!=0;
    const float z=api.nearZ();
    if(!std::isfinite(z))ok=false;
    // Keep every original integer-offset tap and its 8-bit weight. Combining
    // them into one ordered triangle list avoids fractional bilinear offsets
    // (the pinned native shader has mediump UVs) and reduces native submissions
    // from five to one per pass. The native producer copies count*28 bytes
    // synchronously; this bounded stack array is not retained by our adapter.
    std::array<Vertex,kTaps*kVerticesPerTap> vertices{};
    for(unsigned tap=0;ok&&tap<kTaps;tap++){
        const float delta=(static_cast<float>(tap)-2.0f)/kSize;
        const float u=vertical?0.0f:delta,v=vertical?delta:0.0f;
        const Color color{weights[tap],weights[tap],weights[tap],weights[tap]};
        Vertex quad[4]={{0,0,z,1,color,u,v},{0,kSize,z,1,color,u,1+v},
                        {kSize,0,z,1,color,1+u,v},{kSize,kSize,z,1,color,1+u,1+v}};
        // Match GL_TRIANGLE_STRIP winding, including its alternating second
        // triangle, and retain tap/primitive order for additive UNORM blending.
        constexpr unsigned order[]={0,1,2,2,1,3};
        for(unsigned n=0;n<kVerticesPerTap;n++)vertices[tap*kVerticesPerTap+n]=quad[order[n]];
    }
    if(ok)ok=api.draw(3,vertices.data(),static_cast<int>(vertices.size()))!=0;
    // RwRenderStateSet requires a begun camera. Restore before EndUpdate,
    // rather than attempting an invalid setter call after camera closure.
    const bool restored=saved.restore();
    const bool ended=api.end(target.camera)!=nullptr;
    if(!restored)stop(7);
    if(!ended)stop(10);
    return ok&&restored&&ended;
}
Entry* find(void* original){for(auto& e:entries)if(e.original==original)return &e;return nullptr;}
Entry* allocate(void* original) {
    for(auto& e:entries)if(!e.original){
        api.construct(&e.horizontal);api.construct(&e.vertical);
        // Exponent10 is already1024; it does not consume the old bridge's
        // strictly512px upgrade reservations.
        if(!api.create(&e.horizontal,10)||!api.create(&e.vertical,10)){
            if(e.vertical.camera||e.vertical.texture)api.destroy(&e.vertical);
            if(e.horizontal.camera||e.horizontal.texture)api.destroy(&e.horizontal);
            e=Entry{};stop(5);return nullptr;
        }
        int w=0,h=0;void* a=api.getRaster(&e.horizontal),*b=api.getRaster(&e.vertical);
        if(!a||!b||a==b||a==original||b==original||!api.dimensions(a,w,h)||w!=kSize||h!=kSize||
           !api.dimensions(b,w,h)||w!=kSize||h!=kSize){
            api.destroy(&e.vertical);api.destroy(&e.horizontal);e=Entry{};stop(5);return nullptr;
        }
        e.original=original;c.liveMaps++;return &e;
    }
    return nullptr;
}
}

static void filterOne(void* original);
bool configure(const Api& input) {
    if(c.configured)return c.enabled;
    if(!input.construct||!input.create||!input.destroy||!input.getRaster||!input.dimensions||!input.driverReady||!input.activeTextureUnit||!input.shaderStateSafe||!input.currentCamera||
       !input.begin||!input.end||!input.clear||!input.get||!input.set||!input.draw||!input.nearZ)return false;
    api=input;c.configured=true;c.reason=1;c.enabled=true;return true;
}
void managerEnter() {
    if(!c.configured)return;
    const auto tid=static_cast<pid_t>(syscall(SYS_gettid));
    pid_t unset=0;owner.compare_exchange_strong(unset,tid,std::memory_order_acq_rel,std::memory_order_acquire);
    if(!ownThread()){c.enabled=false;c.reason=3;return;}
    if(!c.enabled||cleanupPending){cleanup();return;}
    if(depth++){stop(10);return;}
    c.epochs++;epochUpdates=0;epochNs=0;pendingCount=0;pending.fill(nullptr);
}
void managerLeave() {
    if(!ownThread()||!depth)return;
    if(depth>1){--depth;return;}
    // All native Update AND RasterGradient operations have now been queued.
    // Our RW operations follow them and precede the caller's RenderScene.
    if(c.enabled)for(unsigned n=0;n<pendingCount;n++)filterOne(pending[n]);
    depth=0;
    auto old=c.maximumEpochNs.load();while(old<epochNs&&!c.maximumEpochNs.compare_exchange_weak(old,epochNs)){}
    if(cleanupPending)cleanup();
}
void afterShadowEnd(void* camera) {
    if(!c.configured||!c.enabled||!ownThread()||inside||depth!=1||!camera){c.skipped++;return;}
    if(api.currentCamera()){c.skipped++;return;}
    CameraStorage view{camera,nullptr};void* original=api.getRaster(&view);
    int w=0,h=0;if(!original||!api.dimensions(original,w,h)||w!=kSize||h!=kSize){c.skipped++;return;}
    for(unsigned n=0;n<pendingCount;n++)if(pending[n]==original)return;
    if(auto e=find(original))e->valid=false;
    else if(c.liveMaps>=kMaps){c.skipped++;return;}
    if(pendingCount>=kMaps){c.skipped++;return;}
    pending[pendingCount++]=original;
}
static void filterOne(void* original) {
    if(!original||!c.enabled||!ownThread()||depth!=1)return;
    if(api.currentCamera()){c.failures++;stop(10);return;}
    // The exported native getter proves which RW texture slot Get/Set(1,2,9)
    // address. Never change active units or guess a private global offset.
    if(!api.driverReady()||api.activeTextureUnit()!=0||!api.shaderStateSafe()){c.failures++;stop(4);return;}
    Entry* e=find(original);
    if(e)e->valid=false;
    if(!e&&c.liveMaps>=kMaps){c.skipped++;return;}
    if(epochUpdates>=kMaps){c.budgetDisabled++;stop(9);return;}
    c.eligible++;Snapshot saved;
    if(!saved.capture()){c.failures++;stop(4);return;}
    inside=true;
    if(!e)e=allocate(original);
    const auto started=nanoseconds();
    bool ok=false;
    if(e)ok=pass(e->horizontal,original,false,saved)&&pass(e->vertical,api.getRaster(&e->horizontal),true,saved);
    inside=false;epochUpdates++;
    const auto elapsed=nanoseconds()-started;epochNs+=elapsed;c.enqueueNs+=elapsed;
    if(!ok){c.failures++;if(c.enabled)stop(6);return;}
    if(epochNs>static_cast<uint64_t>(kEpochCpuBudgetMs*1000000.0)){c.budgetDisabled++;stop(8);return;}
    e->valid=true;c.filtered++;
}
void* projectedRaster(void* original) {
    if(!c.enabled||!ownThread()||inside||!original)return original;
    auto e=find(original);if(!e||!e->valid)return original;
    void* filtered=api.getRaster(&e->vertical);
    if(!filtered)return original;
    c.substitutions++;return filtered;
}
void rasterWillBeDestroyed(void* original) {
    if(!c.configured||!original)return;
    // Generic raster destruction can happen during native initialization,
    // before the first manager epoch. No owned pool exists at this point.
    if(!owner.load(std::memory_order_acquire))return;
    if(!ownThread()){c.enabled=false;c.reason=3;return;}
    if(inside)return;
    for(unsigned n=0;n<pendingCount;n++)if(pending[n]==original)pending[n]=nullptr;
    auto e=find(original);if(!e)return;e->valid=false;
    if(api.currentCamera()){stop(10);return;}
    inside=true;destroyEntry(*e);inside=false;
}
void disable(){c.enabled=false;c.reason=2;}
#ifdef RRP_SHADOW_V2_TESTING
bool resetForFixture() {
    c.enabled=false;if(owner.load(std::memory_order_acquire)&&!ownThread())return false;
    depth=0;inside=false;if(c.configured)cleanup();if(c.liveMaps)return false;
    owner=0;pendingCount=0;pending.fill(nullptr);cleanupPending=false;c.configured=false;c.reason=0;return true;
}
#endif
std::string stats() {
    std::ostringstream s;s<<"{\"schema\":2,\"enabled\":"<<(c.enabled?"true":"false")<<",\"configured\":"<<(c.configured?"true":"false")
      <<",\"reason\":\""<<reasonName(c.reason)<<"\",\"managerEpochs\":"<<c.epochs<<",\"eligible\":"<<c.eligible<<",\"filtered\":"<<c.filtered
      <<",\"substitutions\":"<<c.substitutions<<",\"failures\":"<<c.failures<<",\"skipped\":"<<c.skipped<<",\"liveMaps\":"<<c.liveMaps
      <<",\"destroyed\":"<<c.destroyed<<",\"budgetDisabled\":"<<c.budgetDisabled<<",\"restoreFailures\":"<<c.stateRestoreFailures
      <<",\"maximumMaps\":2,\"maximumExtraBaseRGBA8Bytes\":16777216,\"enqueueCpuNs\":"<<c.enqueueNs<<",\"maximumEpochCpuNs\":"<<c.maximumEpochNs
      <<",\"epochCpuBudgetMs\":2,\"tapsPerPass\":5,\"nativeDrawsPerFilteredMap\":2,\"verticesPerPass\":30"
      <<",\"gpuTimingMeasured\":false,\"originalPixelsModified\":false,\"rawGLCommandsIssued\":false"
      <<",\"unsupportedRWStatesModified\":false,\"newShadowCastersAdded\":false,\"actualGameFrameVerified\":false,\"physicalPhoneVerified\":false}";
    return s.str();
}
}
