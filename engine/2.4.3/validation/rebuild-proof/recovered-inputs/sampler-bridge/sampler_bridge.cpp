#include "sampler_bridge.h"
#include "sampler_dispatch.h"
#include "publish_guard.h"
#include "bridge_platform.h"

namespace rrp_sampler_bridge {
namespace {
using namespace platform;
using ParamFn=void(*)(unsigned,unsigned,int);
using CurrentFn=void*(*)();
Module game,mp,gles,egl;
std::atomic<ParamFn> original{};
std::atomic<bool> attached{},active{};
std::mutex installMutex;
const char* reason="not-installed";
std::atomic<uint64_t> seen{},applied{},skipped{},ownershipFailures{},wrongCallers{};
std::atomic<unsigned> lastCoreReason{unsigned(rrp_sampler::Reason::Ineligible)};
uintptr_t* parameterSlot{};
uintptr_t* relatedSlots[3]{};
uintptr_t relatedExpected[3]{};
uintptr_t minimumReturn{},consumerAddress{};
std::vector<uint8_t> consumerCode;
CurrentFn current{};
rrp_sampler::Api api{};
PublishResult publication{};
thread_local bool inside{};
void parameterHook(unsigned,unsigned,int);

void originalThunk(unsigned target,unsigned pname,int parameter) {
    if(auto fn=original.load(std::memory_order_acquire))fn(target,pname,parameter);
}
bool ownershipStillMatches() noexcept {
    if(!active.load(std::memory_order_acquire)||!inside||!parameterSlot||
       __atomic_load_n(parameterSlot,__ATOMIC_ACQUIRE)!=reinterpret_cast<uintptr_t>(&parameterHook)||
       consumerCode.empty()||std::memcmp(reinterpret_cast<const void*>(consumerAddress),
            consumerCode.data(),consumerCode.size()))return false;
    for(unsigned n=0;n<3;n++)
        if(!relatedSlots[n]||__atomic_load_n(relatedSlots[n],__ATOMIC_ACQUIRE)!=relatedExpected[n])return false;
    return true;
}
void* guardedCurrentContext() {
    // Called by core AFTER original MIN has returned, before any extra GL query.
    // This is a conservative stable-module/callback check, not an arbitrary
    // concurrent patcher's exclusion lease. No mutex is held across GL calls.
    if(!ownershipStillMatches()) {
        ownershipFailures.fetch_add(1,std::memory_order_relaxed);
        active.store(false,std::memory_order_release);return nullptr;
    }
    return current?current():nullptr;
}
__attribute__((noinline)) void parameterHook(unsigned target,unsigned pname,int parameter) {
    const auto caller=codePointer(reinterpret_cast<uintptr_t>(
        __builtin_extract_return_addr(__builtin_return_address(0))));
    const bool enabled=active.load(std::memory_order_acquire);
    const bool exact=enabled&&caller==minimumReturn;
    const bool reentrant=inside;
    seen.fetch_add(1,std::memory_order_relaxed);
    if(enabled&&!exact)wrongCallers.fetch_add(1,std::memory_order_relaxed);
    if(!enabled||!exact||reentrant) {
        // A hook can be observed before the final active release-store. Do
        // not inspect the immutable non-atomic API until that store has been
        // acquired. The atomic original was release-published BEFORE the GOT.
        originalThunk(target,pname,parameter);
        lastCoreReason.store(unsigned(rrp_sampler::Reason::Ineligible),std::memory_order_relaxed);
        skipped.fetch_add(1,std::memory_order_relaxed);return;
    }
    // Preserve the outer TLS state during recursive original-driver calls.
    struct Scope {bool previous;Scope():previous(inside){inside=true;}~Scope(){inside=previous;}} scope;
    const auto result=dispatch(api,true,true,false,target,pname,parameter);
    lastCoreReason.store(unsigned(result.reason),std::memory_order_relaxed);
    if(result.reason==rrp_sampler::Reason::Applied)applied.fetch_add(1,std::memory_order_relaxed);
    else skipped.fetch_add(1,std::memory_order_relaxed);
}
template<class T> bool trustedExport(void* handle,const Module& module,const char* name,T& fn) {
    auto address=dlsym(handle,name);
    if(!address||!module.contains(codePointer(reinterpret_cast<uintptr_t>(address)),4,PF_R|PF_X))return false;
    fn=reinterpret_cast<T>(address);return true;
}
bool exactSlot(const char* name,uintptr_t rva,uintptr_t expected,uintptr_t*& out) {
    out=findSlot(game,name);
    return out&&reinterpret_cast<uintptr_t>(out)==game.bias+rva&&
        __atomic_load_n(out,__ATOMIC_ACQUIRE)==expected;
}
PublishResult publish(uintptr_t displaced) {
    const PublishOps ops{
        []()->long{return sysconf(_SC_PAGESIZE);},
        [](uintptr_t p,size_t n)->int{return currentProtection(p,n);},
        [](uintptr_t p,size_t n,int flags)->int{return mprotect(reinterpret_cast<void*>(p),n,flags);},
        [](uintptr_t* p,uintptr_t* expected,uintptr_t value)->bool{
            return __atomic_compare_exchange_n(p,expected,value,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);}
    };
    return publishGuarded(ops,parameterSlot,displaced,reinterpret_cast<uintptr_t>(&parameterHook),
        PROT_READ,PROT_WRITE,PROT_EXEC);
}
}

bool install() {
    std::lock_guard<std::mutex> lock(installMutex);
    if(attached.load(std::memory_order_acquire))return active.load(std::memory_order_acquire);
#if defined(__aarch64__)
    constexpr char gameSHA[]="89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942";
    constexpr char mpSHA[]="2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd";
    constexpr uintptr_t consumerRVA=0x265860,returnRVA=0x265910,paramRVA=0x845ac8;
    constexpr uintptr_t relatedRVA[3]={0x8410c0,0x844ea0,0x840c10};
    constexpr size_t consumerBytes=220;
#elif defined(__arm__)
    constexpr char gameSHA[]="f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17";
    constexpr char mpSHA[]="ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907";
    constexpr uintptr_t consumerRVA=0x1d0351,returnRVA=0x1d03d0,paramRVA=0x6735a4;
    constexpr uintptr_t relatedRVA[3]={0x670838,0x672e30,0x670524};
    constexpr size_t consumerBytes=160;
#else
    reason="unsupported-game-ABI";return false;
#endif
#if defined(__aarch64__)||defined(__arm__)
    game=findModule("libGame.so");mp=findModule("libmultiplayer.so");
    gles=findModule("libGLESv2.so");egl=findModule("libEGL.so");
    if(game.path.empty()||mp.path.empty()||gles.path.empty()||egl.path.empty()){
        reason="required-loaded-module-missing";return false;
    }
    std::vector<uint8_t> file,peer;
    if(!backingELF(game.path,file)||crypto::sha256(file)!=gameSHA||
       !backingELF(mp.path,peer)||crypto::sha256(peer)!=mpSHA){reason="native-binary-pin-mismatch";return false;}
    FileELF elf(file);ElfW(Sym) consumer{};
    if(!elf.symbol("_Z27RQ_Command_rqTextureMipModeRPc",consumer)||
       consumer.st_value!=consumerRVA||consumer.st_size!=consumerBytes){reason="consumer-symbol-mismatch";return false;}
    consumerAddress=codePointer(game.bias+consumerRVA);minimumReturn=game.bias+returnRVA;
    const auto code=elf.atVirtual(codePointer(consumerRVA),consumerBytes);
    if(!code||!game.contains(consumerAddress,consumerBytes,PF_R|PF_X)||
       std::memcmp(code,reinterpret_cast<const void*>(consumerAddress),consumerBytes)){
        reason="live-consumer-code-mismatch";return false;
    }
    consumerCode.assign(code,code+consumerBytes);
    // NOLOAD refuses an installation that would introduce a new native module.
    // These handles intentionally remain resident for the process lifetime.
    void* gh=dlopen("libGLESv2.so",RTLD_NOW|RTLD_NOLOAD);
    void* eh=dlopen("libEGL.so",RTLD_NOW|RTLD_NOLOAD);
    ParamFn displaced{};void(*parameterf)(unsigned,unsigned,float){};
    void(*bindTexture)(unsigned,unsigned){};void(*activeTexture)(unsigned){};
    if(!gh||!eh||!trustedExport(gh,gles,"glTexParameteri",displaced)||
       !trustedExport(gh,gles,"glTexParameterf",parameterf)||
       !trustedExport(gh,gles,"glBindTexture",bindTexture)||
       !trustedExport(gh,gles,"glActiveTexture",activeTexture)||
       !trustedExport(gh,gles,"glGetString",api.getString)||
       !trustedExport(gh,gles,"glGetFloatv",api.getFloatv)||
       !trustedExport(gh,gles,"glGetIntegerv",api.getIntegerv)||
       !trustedExport(gh,gles,"glGetTexParameterfv",api.getTexParameterfv)||
       !trustedExport(eh,egl,"eglGetCurrentContext",current)){
        reason="system-EGL-GLES-export-owner-mismatch";return false;
    }
    relatedExpected[0]=reinterpret_cast<uintptr_t>(parameterf);
    relatedExpected[1]=reinterpret_cast<uintptr_t>(bindTexture);
    relatedExpected[2]=reinterpret_cast<uintptr_t>(activeTexture);
    const char* names[]={"glTexParameterf","glBindTexture","glActiveTexture"};
    if(!exactSlot("glTexParameteri",paramRVA,reinterpret_cast<uintptr_t>(displaced),parameterSlot)){
        reason="foreign-or-unexpected-parameter-slot";return false;
    }
    for(unsigned n=0;n<3;n++)if(!exactSlot(names[n],relatedRVA[n],relatedExpected[n],relatedSlots[n])){
        reason="foreign-or-unexpected-related-slot";return false;
    }
    api.parameterf=parameterf;api.originalParameteri=originalThunk;api.getCurrentContext=guardedCurrentContext;
    original.store(displaced,std::memory_order_release);
    publication=publish(reinterpret_cast<uintptr_t>(displaced));
    // A published wrapper can have been observed even if rollback removed it.
    // Keep its immutable original/API resident and never retry that publication.
    if(publication.swapped)attached.store(true,std::memory_order_release);
    if(!publication.succeeded()){
        reason=!publication.madeWritable?"publish-page-refused":
            !publication.finalRestored?"publish-failed-page-protection-unrestored":
            publication.rollbackSucceeded?"publish-failed-own-slot-rolled-back":
            publication.rollbackAttempted?"publish-failed-foreign-slot-preserved":"publish-compare-exchange-refused";
        return false;
    }
    active.store(true,std::memory_order_release);reason="installed-native-minimum-mip-trigger";return true;
#endif
}
void disable() noexcept {active.store(false,std::memory_order_release);}
std::string installationStats() {
    std::lock_guard<std::mutex> lock(installMutex);std::ostringstream s;
    s<<"{\"attached\":"<<(attached.load()?"true":"false")<<",\"active\":"<<(active.load()?"true":"false")
     <<",\"reason\":\""<<reason<<"\",\"calls\":"<<seen.load()<<",\"applied\":"<<applied.load()
     <<",\"skipped\":"<<skipped.load()<<",\"wrongCaller\":"<<wrongCallers.load()
     <<",\"ownershipFailures\":"<<ownershipFailures.load()<<",\"lastCoreReason\":"<<lastCoreReason.load()
     <<",\"publication\":{\"madeWritable\":"<<(publication.madeWritable?"true":"false")
     <<",\"swapped\":"<<(publication.swapped?"true":"false")
     <<",\"firstRestored\":"<<(publication.firstRestored?"true":"false")
     <<",\"rollbackAttempted\":"<<(publication.rollbackAttempted?"true":"false")
     <<",\"rollbackSucceeded\":"<<(publication.rollbackSucceeded?"true":"false")
     <<",\"finalRestored\":"<<(publication.finalRestored?"true":"false")<<"}"
     <<",\"newGOTSlots\":1,\"mpSlotsModified\":0,\"persistentTextureState\":true}";
    return s.str();
}
}
