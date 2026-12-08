#include "shadow_filter.h"
#include "draw_callback_guard.h"
#include "shadow_platform.h"
#include <type_traits>

namespace rrp::shadowv2 {
namespace {
using namespace platform;
using ManagerFn=void(*)(void*);
using EndFn=void*(*)(void*);
using SetFn=int(*)(unsigned,void*);
using DestroyFn=int(*)(void*);
Module game,mp;
std::atomic<ManagerFn> managerOriginal{};
std::atomic<EndFn> endOriginal{};
std::atomic<SetFn> setOriginal{};
std::atomic<DestroyFn> destroyOriginal{};
std::atomic<bool> attached{},active{};
std::atomic<uint64_t> exceptions{},wrongCallers{};
std::mutex installMutex;
std::string installReason="not-installed";
struct Range {uintptr_t begin{},end{};bool has(uintptr_t p)const{return p>=begin&&p<end;}};
Range updateClump,updateAtomic,project,managerCaller;
uintptr_t* engineInstance{};
uintptr_t driverGet{},driverSet{};
uintptr_t driverDraw{};
std::vector<uint8_t> driverDrawCode;
const uint32_t* shaderFlags{};
float (*alphaModulate)(){};
bool shaderStateSafe() {
    // The exact native producer proof accepts only this unlit, textured-color
    // family. Its final Im2D flag is0x30, whose packaged MP+Game sources are
    // byte-identical across all4 quality tiers and contain no post color curve.
    return shaderFlags&&alphaModulate&&(__atomic_load_n(shaderFlags,__ATOMIC_ACQUIRE)&~0x30u)==0&&alphaModulate()==1.0f;
}

// Every offset below is an ABI field, independently pinned by public headers
// and the exact ELF getter/dispatch functions in consumer-proof.json. These
// are not entity, model, material or guessed game-version offsets.
void* currentCamera() {
    auto globals=engineInstance?__atomic_load_n(engineInstance,__ATOMIC_ACQUIRE):0;
    if(!globals)return nullptr;
    void* current=nullptr;std::memcpy(&current,reinterpret_cast<void*>(globals),sizeof(current));return current;
}
bool driverReady() {
    auto globals=engineInstance?__atomic_load_n(engineInstance,__ATOMIC_ACQUIRE):0;
    if(!globals)return false;
    uintptr_t set=0,get=0;
#if __SIZEOF_POINTER__==8
    constexpr size_t setOffset=0x30,getOffset=0x38,drawOffset=0x50;
#else
    constexpr size_t setOffset=0x20,getOffset=0x24,drawOffset=0x30;
#endif
    std::memcpy(&set,reinterpret_cast<void*>(globals+setOffset),sizeof(set));
    std::memcpy(&get,reinterpret_cast<void*>(globals+getOffset),sizeof(get));
    return set==driverSet&&get==driverGet&&drawCallbackMatches(globals,drawOffset,
        driverDraw,reinterpret_cast<const void*>(codePointer(driverDraw)),driverDrawCode.data(),driverDrawCode.size());
}
bool dimensions(void* raster,int& width,int& height) {
    if(!raster)return false;
    struct Prefix {void* parent;void* pixels;void* palette;int width,height;};
    static_assert(offsetof(Prefix,width)==3*sizeof(void*));
    Prefix prefix{};std::memcpy(&prefix,raster,sizeof(prefix));width=prefix.width;height=prefix.height;
    return width>0&&height>0&&width<=4096&&height<=4096;
}
void failException(){exceptions++;active=false;disable();}

__attribute__((noinline)) void managerHook(void* self) {
    const auto caller=codePointer(reinterpret_cast<uintptr_t>(__builtin_extract_return_addr(__builtin_return_address(0))));
    auto fn=managerOriginal.load(std::memory_order_acquire);
    if(!fn)return;
    if(!active||!managerCaller.has(caller)){if(active)wrongCallers++;fn(self);return;}
    try {managerEnter();}catch(...){failException();}
    fn(self);
    try {managerLeave();}catch(...){failException();}
}
__attribute__((noinline)) void* endHook(void* camera) {
    const auto caller=codePointer(reinterpret_cast<uintptr_t>(__builtin_extract_return_addr(__builtin_return_address(0))));
    auto fn=endOriginal.load(std::memory_order_acquire);if(!fn)return nullptr;
    void* result=fn(camera);
    if(active&&result&&(updateClump.has(caller)||updateAtomic.has(caller))){try {afterShadowEnd(camera);}catch(...){failException();}}
    return result;
}
__attribute__((noinline)) int setHook(unsigned state,void* value) {
    const auto caller=codePointer(reinterpret_cast<uintptr_t>(__builtin_extract_return_addr(__builtin_return_address(0))));
    auto fn=setOriginal.load(std::memory_order_acquire);if(!fn)return 0;
    if(active&&state==1&&project.has(caller)){try {value=projectedRaster(value);}catch(...){failException();}}
    return fn(state,value);
}
__attribute__((noinline)) int destroyHook(void* raster) {
    auto fn=destroyOriginal.load(std::memory_order_acquire);if(!fn)return 0;
    // This also invalidates a tracked original while the feature is disabled.
    try {rasterWillBeDestroyed(raster);}catch(...){failException();}
    return fn(raster);
}
template<class T> bool symbol(const FileELF& elf,const char* name,T& target,Range* range=nullptr,bool pristine=true) {
    ElfW(Sym) s{};if(!elf.symbol(name,s)||!s.st_size)return false;
    uintptr_t address=codePointer(game.bias+s.st_value);
    if(!game.contains(address,s.st_size,PF_R|PF_X))return false;
    const size_t n=std::min<size_t>(16,s.st_size);
    auto file=elf.atVirtual(codePointer(s.st_value),n);
    if(pristine&&(!file||std::memcmp(file,reinterpret_cast<void*>(address),n)))return false;
    if constexpr(std::is_integral_v<T>)target=static_cast<T>(game.bias+s.st_value);
    else target=reinterpret_cast<T>(game.bias+s.st_value);
    if(range)*range={address,address+s.st_size};
    return true;
}
bool validDisplaced(uintptr_t address) {
    address=codePointer(address);return game.contains(address,4,PF_R|PF_X)||mp.contains(address,4,PF_R|PF_X);
}
struct Slot {uintptr_t* address{};uintptr_t displaced{},replacement{};};
bool publish(Slot& s) {
    const long page=sysconf(_SC_PAGESIZE);
    if(page<4096||page>65536||(page&(page-1)))return false;
    const auto base=reinterpret_cast<uintptr_t>(s.address)&~uintptr_t(page-1);
    const int protect=currentProtection(base,page);
    if(protect<0||!(protect&PROT_READ)||(protect&PROT_EXEC))return false;
    if(mprotect(reinterpret_cast<void*>(base),page,protect|PROT_WRITE))return false;
    auto expected=s.displaced;
    const bool swapped=__atomic_compare_exchange_n(s.address,&expected,s.replacement,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
    const bool restored=mprotect(reinterpret_cast<void*>(base),page,protect)==0;
    // Already-published wrappers stay permanently loaded in pass-through mode
    // if a later slot or permission restoration fails. Never undo foreign hooks.
    return swapped&&restored;
}
}

bool install() {
    std::lock_guard<std::mutex> lock(installMutex);
    if(attached)return active;
#if defined(__aarch64__)
    constexpr char gameSHA[]="89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942";
    constexpr char mpSHA[]="2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd";
    constexpr size_t managerBytes=0x170;
#elif defined(__arm__)
    constexpr char gameSHA[]="f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17";
    constexpr char mpSHA[]="ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907";
    constexpr size_t managerBytes=0xb8;
#else
    installReason="unsupported-game-ABI";return false;
#endif
#if defined(__aarch64__)||defined(__arm__)
    game=findModule("libGame.so");mp=findModule("libmultiplayer.so");
    if(game.path.empty()||mp.path.empty()){installReason="game-or-multiplayer-not-loaded";return false;}
    std::vector<uint8_t> file,peer;
    if(!backingELF(game.path,file)||!backingELF(mp.path,peer)||rrp::shadow::sha256(file)!=gameSHA||rrp::shadow::sha256(peer)!=mpSHA){installReason="native-binary-pin-mismatch";return false;}
    FileELF elf(file);ElfW(Sym) manager{},engine{},flags{};
#if defined(__aarch64__)
    constexpr uintptr_t drawRVA=0x23e9c0;
    constexpr size_t drawCodeBytes=0xcc;
#else
    constexpr uintptr_t drawRVA=0x1ad771;
    constexpr size_t drawCodeBytes=0x9c;
#endif
    // Exact local submission target is derived from executing both pinned
    // Im2DOpen/SetSubmitFuncs writers, and its field from the exported dispatch
    // wrapper. Pin the full bounded callback body, not an untrusted foreign
    // function reached through the public wrapper.
    const auto drawAddress=codePointer(game.bias+drawRVA);
    const auto drawFile=elf.atVirtual(codePointer(drawRVA),drawCodeBytes);
    if(!drawFile||!game.contains(drawAddress,drawCodeBytes,PF_R|PF_X)||
       std::memcmp(drawFile,reinterpret_cast<const void*>(drawAddress),drawCodeBytes)){
        installReason="native-draw-callback-code-mismatch";return false;
    }
    driverDraw=game.bias+drawRVA;driverDrawCode.assign(drawFile,drawFile+drawCodeBytes);
    if(!elf.symbol("g_realTimeShadowMan",manager)||manager.st_size!=managerBytes||!game.contains(game.bias+manager.st_value,managerBytes)||
       *reinterpret_cast<const volatile uint8_t*>(game.bias+manager.st_value)!=0){installReason="manager-already-initialized-or-ABI-mismatch";return false;}
    if(!elf.symbol("RwEngineInstance",engine)||engine.st_size!=sizeof(uintptr_t)||!game.contains(game.bias+engine.st_value,sizeof(uintptr_t))){installReason="engine-instance-symbol-mismatch";return false;}
    engineInstance=reinterpret_cast<uintptr_t*>(game.bias+engine.st_value);
    if(!elf.symbol("curShaderStateFlags",flags)||flags.st_size!=sizeof(uint32_t)||!game.contains(game.bias+flags.st_value,sizeof(uint32_t))){installReason="shader-flags-symbol-mismatch";return false;}
    shaderFlags=reinterpret_cast<const uint32_t*>(game.bias+flags.st_value);
    Api api{};ManagerFn managerFn{};EndFn endFn{};SetFn setFn{};DestroyFn destroyFn{};void* unused{};
    const bool good=symbol(elf,"_ZN13CShadowCameraC1Ev",api.construct)&&symbol(elf,"_ZN13CShadowCamera6CreateEi",api.create)&&
      symbol(elf,"_ZN13CShadowCamera7DestroyEv",api.destroy)&&symbol(elf,"_ZN13CShadowCamera17GetRwRenderRasterEv",api.getRaster)&&
      symbol(elf,"_Z19RwCameraBeginUpdateP8RwCamera",api.begin)&&symbol(elf,"_Z17RwCameraEndUpdateP8RwCamera",endFn)&&
      symbol(elf,"_Z13RwCameraClearP8RwCameraP6RwRGBAi",api.clear)&&symbol(elf,"_Z16RwRenderStateGet13RwRenderStatePv",api.get)&&
      symbol(elf,"_Z16RwRenderStateSet13RwRenderStatePv",setFn)&&symbol(elf,"_Z21RwIm2DRenderPrimitive15RwPrimitiveTypeP14RwOpenGLVertexi",api.draw)&&
      symbol(elf,"_Z20RwIm2DGetNearScreenZv",api.nearZ)&&symbol(elf,"_Z15RwRasterDestroyP8RwRaster",destroyFn)&&
      symbol(elf,"_Z29_rwOpenGLGetActiveTextureUnitv",api.activeTextureUnit)&&
      symbol(elf,"_Z16GetAlphaModulatev",alphaModulate)&&
      symbol(elf,"_ZN22CRealTimeShadowManager6UpdateEv",managerFn)&&
      symbol(elf,"_ZN13CShadowCamera6UpdateEP8RpAtomic",unused,&updateAtomic)&&symbol(elf,"_ZN13CShadowCamera6UpdateEP7RpClumpbP4CPed",unused,&updateClump)&&
      symbol(elf,"_ZN8CShadows19RenderStoredShadowsEb",unused,&project)&&symbol(elf,"_Z4IdlePvb",unused,&managerCaller,false)&&
      symbol(elf,"_Z23_rwOpenGLGetRenderState13RwRenderStatePv",driverGet)&&symbol(elf,"_Z23_rwOpenGLSetRenderState13RwRenderStatePv",driverSet);
    if(!good){installReason="native-symbol-or-live-prologue-mismatch";return false;}
    const char* names[]={"_ZN22CRealTimeShadowManager6UpdateEv","_Z17RwCameraEndUpdateP8RwCamera","_Z16RwRenderStateSet13RwRenderStatePv","_Z15RwRasterDestroyP8RwRaster"};
    uintptr_t replacement[]={reinterpret_cast<uintptr_t>(&managerHook),reinterpret_cast<uintptr_t>(&endHook),reinterpret_cast<uintptr_t>(&setHook),reinterpret_cast<uintptr_t>(&destroyHook)};
    Slot slots[4];
    for(unsigned n=0;n<4;n++){
        slots[n].address=findSlot(game,names[n]);if(!slots[n].address){installReason="required-PLT-relocation-missing";return false;}
        slots[n].displaced=__atomic_load_n(slots[n].address,__ATOMIC_ACQUIRE);slots[n].replacement=replacement[n];
        if(!validDisplaced(slots[n].displaced)){installReason="unrecognised-existing-callback";return false;}
        for(unsigned j=0;j<n;j++)if(slots[j].address==slots[n].address){installReason="duplicate-GOT-slot";return false;}
    }
    managerOriginal=reinterpret_cast<ManagerFn>(slots[0].displaced);endOriginal=reinterpret_cast<EndFn>(slots[1].displaced);
    setOriginal=reinterpret_cast<SetFn>(slots[2].displaced);destroyOriginal=reinterpret_cast<DestroyFn>(slots[3].displaced);
    api.set=setOriginal;api.end=endOriginal;api.dimensions=dimensions;api.driverReady=driverReady;api.shaderStateSafe=shaderStateSafe;api.currentCamera=currentCamera;
    // No original RasterCreate slot is touched; the old4x512->1024 bridge and
    // material glLinkProgram adapter use different relocation entries.
    for(auto& slot:slots){attached=true;if(!publish(slot)){installReason="partial-install-disabled-pass-through";return false;}}
    if(!configure(api)){installReason="filter-configuration-refused";return false;}
    active=true;installReason="installed-pre-initialization";return true;
#endif
}
std::string installationStats() {
    std::lock_guard<std::mutex> lock(installMutex);std::ostringstream s;
    s<<"{\"attached\":"<<(attached?"true":"false")<<",\"active\":"<<(active?"true":"false")<<",\"reason\":\""<<installReason
     <<"\",\"caughtExceptions\":"<<exceptions<<",\"wrongCallerSkipped\":"<<wrongCallers<<",\"newGOTSlots\":4,\"oldRasterCreateSlotModified\":false}";return s.str();
}
}
