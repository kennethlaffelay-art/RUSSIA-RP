#include "sha256.h"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <jni.h>
#include <android/log.h>
#include <algorithm>
#include <atomic>
#include <cerrno>
#include <cstring>
#include <dlfcn.h>
#include <elf.h>
#include <link.h>
#include <mutex>
#include <new>
#include <sys/mman.h>
#include <unistd.h>
#include <sstream>
#include <utility>

// This module changes only four eligible 512px stock silhouette allocations.
// No entity/layout offsets, function-body writes, ShadowHook, pool resets,
// object traversal, material replacement, or new shadow casters are used.
namespace rrp::shadow {
using RasterFn = void* (*)(int,int,int,int);
constexpr char kCamera[]="_ZN13CShadowCamera6CreateEi";
constexpr char kRaster[]="_Z14RwRasterCreateiiii";
constexpr char kInit[]="_ZN22CRealTimeShadowManager4InitEv";
constexpr char kUpdate[]="_ZN22CRealTimeShadowManager6UpdateEv";
constexpr char kManager[]="g_realTimeShadowMan";
constexpr unsigned kLimit=4;

struct Span { uintptr_t begin{},end{}; unsigned flags{}; };
struct Module {
    std::string path;
    uintptr_t bias{};
    std::vector<Span> spans;
    const ElfW(Dyn)* dynamic{};
    size_t dynamicCount{};
    bool contains(uintptr_t p,size_t n,unsigned flags=PF_R) const {
        if (!p || n>UINTPTR_MAX-p) return false;
        for (auto s:spans) if ((s.flags&flags)==flags && p>=s.begin && p+n<=s.end) return true;
        return false;
    }
    uintptr_t pointer(uintptr_t p,size_t n=1) const {
        if (contains(p,n)) return p;
        if (p<=UINTPTR_MAX-bias && contains(bias+p,n)) return bias+p;
        return 0;
    }
};

struct Contract { const char* gameName; const char* gameSHA; const char* mpName; const char* mpSHA; size_t managerBytes; bool fixture; };
struct Stats {
    std::atomic<uint64_t> calls{}, eligible{}, upgraded{}, fallback{}, wrongCaller{}, wrongShape{}, capped{}, noContext{}, gpuLimit{},nativeExceptions{};
    std::atomic<unsigned> reserved{};
    std::atomic<bool> enabled{},installed{};
    std::string reason="not-installed";
    std::string gameSHA,mpSHA;
    uintptr_t cameraBegin{},cameraEnd{};
    uintptr_t slot{};
    size_t pageSize{};
    int pageProtection{};
    bool fixture{};
    bool late{};
};
static Stats g;
static Module game,mp;
static std::mutex gate;
static std::atomic<RasterFn> original{};
#if defined(RRP_SHADOWS_TESTING)
static std::atomic<bool> injectInstallException{};
#endif

static std::string basename(const std::string& p) { return p.substr(p.find_last_of('/')+1); }
static Module findModule(const char* name) {
    struct Query { const char* name; Module result; } q{name,{}};
    dl_iterate_phdr([](dl_phdr_info* i,size_t,void* p) {
        auto& q=*static_cast<Query*>(p);
        if (!i->dlpi_name || basename(i->dlpi_name)!=q.name) return 0;
        q.result.path=i->dlpi_name;q.result.bias=i->dlpi_addr;
        for (size_t n=0;n<i->dlpi_phnum;++n) {
            auto h=i->dlpi_phdr[n];
            if (h.p_type==PT_LOAD && h.p_memsz && h.p_vaddr<=UINTPTR_MAX-i->dlpi_addr && h.p_memsz<=UINTPTR_MAX-(i->dlpi_addr+h.p_vaddr))
                q.result.spans.push_back({i->dlpi_addr+h.p_vaddr,i->dlpi_addr+h.p_vaddr+h.p_memsz,h.p_flags});
            if (h.p_type==PT_DYNAMIC) {q.result.dynamic=reinterpret_cast<const ElfW(Dyn)*>(i->dlpi_addr+h.p_vaddr);q.result.dynamicCount=h.p_memsz/sizeof(ElfW(Dyn));}
        }
        return 1;
    },&q);
    return q.result;
}

static uint16_t u16(const uint8_t* b) { return uint16_t(b[0])|(uint16_t(b[1])<<8); }
static uint32_t u32(const uint8_t* b) { return uint32_t(u16(b))|(uint32_t(u16(b+2))<<16); }
static bool seek(FILE* f,uint64_t p) { return p<=INT64_MAX && fseeko(f,static_cast<off_t>(p),SEEK_SET)==0; }
static bool readBytes(FILE* f,uint64_t o,size_t n,std::vector<uint8_t>& out) {
    if (!n || n>32*1024*1024 || !seek(f,o)) return false;
    out.resize(n);return std::fread(out.data(),1,n,f)==n;
}
// Android can map uncompressed SO entries straight from base.apk. Read the
// exact entry, without extraction, network access or loading another library.
static bool backingELF(const std::string& path,std::vector<uint8_t>& out) {
    const auto split=path.find("!/");
    const auto filePath=split==std::string::npos?path:path.substr(0,split);
    FILE* f=std::fopen(filePath.c_str(),"rb"); if (!f) return false;
    struct Close {FILE* f;~Close(){std::fclose(f);}} close{f};
    if (fseeko(f,0,SEEK_END)!=0) return false;
    const auto end=ftello(f);if(end<0)return false;
    const uint64_t size=uint64_t(end);
    if (split==std::string::npos) return readBytes(f,0,size,out);
    const std::string entry=path.substr(split+2);
    std::vector<uint8_t> tail;
    const size_t tailSize=static_cast<size_t>(std::min<uint64_t>(size,65557));
    if (tailSize<22 || !readBytes(f,size-tailSize,tailSize,tail)) return false;
    size_t eocd=SIZE_MAX;
    for (size_t p=tail.size()-22;;--p) {
        if (u32(&tail[p])==0x06054b50 && p+22+u16(&tail[p+20])==tail.size()) { eocd=p;break; }
        if(p==0)break;
    }
    if(eocd==SIZE_MAX)return false;
    const auto* e=&tail[eocd];
    if (u16(e+4)||u16(e+6)||u16(e+8)!=u16(e+10)) return false;
    const uint32_t dirSize=u32(e+12),dirOffset=u32(e+16);
    if (dirOffset==UINT32_MAX||dirSize==UINT32_MAX||uint64_t(dirOffset)+dirSize>size||dirSize>8*1024*1024) return false;
    std::vector<uint8_t> directory;if(!readBytes(f,dirOffset,dirSize,directory))return false;
    size_t p=0;
    for(unsigned n=0;n<u16(e+10);++n) {
        if(p+46>directory.size()||u32(&directory[p])!=0x02014b50)return false;
        const auto* d=&directory[p];const size_t nameLen=u16(d+28),extraLen=u16(d+30),commentLen=u16(d+32);
        if(p+46+nameLen+extraLen+commentLen>directory.size())return false;
        const bool match=nameLen==entry.size()&&std::memcmp(d+46,entry.data(),nameLen)==0;
        if(match) {
            const uint32_t compressed=u32(d+20),uncompressed=u32(d+24),localOffset=u32(d+42);
            if(u16(d+8)&1||u16(d+10)!=0||compressed!=uncompressed||compressed>32*1024*1024||uint64_t(localOffset)+30>size)return false;
            std::vector<uint8_t> header;if(!readBytes(f,localOffset,30,header)||u32(header.data())!=0x04034b50)return false;
            const uint64_t offset=uint64_t(localOffset)+30+u16(&header[26])+u16(&header[28]);
            return offset<=size&&compressed<=size-offset&&readBytes(f,offset,compressed,out);
        }
        p+=46+nameLen+extraLen+commentLen;
    }
    return false;
}

struct FileELF {
    const std::vector<uint8_t>& b;
    const ElfW(Ehdr)* header{};
    explicit FileELF(const std::vector<uint8_t>& input):b(input) {
        if(b.size()<sizeof(ElfW(Ehdr)))return;
        auto h=reinterpret_cast<const ElfW(Ehdr)*>(b.data());
        if(std::memcmp(h->e_ident,ELFMAG,SELFMAG)||h->e_ident[EI_CLASS]!=(sizeof(void*)==8?ELFCLASS64:ELFCLASS32)||h->e_ident[EI_DATA]!=ELFDATA2LSB||h->e_shentsize!=sizeof(ElfW(Shdr)))return;
        if(h->e_shoff>b.size()||h->e_shnum>(b.size()-h->e_shoff)/sizeof(ElfW(Shdr)))return;
        header=h;
    }
    const ElfW(Shdr)* section(size_t index) const {
        if(!header||index>=header->e_shnum)return nullptr;
        return reinterpret_cast<const ElfW(Shdr)*>(b.data()+header->e_shoff)+index;
    }
    bool fileSpan(uint64_t o,uint64_t n) const {return o<=b.size()&&n<=b.size()-o;}
    bool symbol(const char* name,ElfW(Sym)& result) const {
        if(!header)return false;
        for(size_t n=0;n<header->e_shnum;++n) {
            auto s=section(n);if(s->sh_type!=SHT_DYNSYM||s->sh_entsize!=sizeof(ElfW(Sym))||!fileSpan(s->sh_offset,s->sh_size))continue;
            auto str=section(s->sh_link);if(!str||!fileSpan(str->sh_offset,str->sh_size))return false;
            for(size_t j=0;j<s->sh_size/sizeof(ElfW(Sym));++j) {
                ElfW(Sym) v;std::memcpy(&v,b.data()+s->sh_offset+j*sizeof(v),sizeof(v));
                if(v.st_name>=str->sh_size||v.st_shndx==SHN_UNDEF)continue;
                auto text=reinterpret_cast<const char*>(b.data()+str->sh_offset+v.st_name);
                const auto max=str->sh_size-v.st_name;
                if(!std::memchr(text,0,max))return false;
                if(std::strcmp(text,name)==0){result=v;return true;}
            }
        }
        return false;
    }
    const uint8_t* atVirtual(uintptr_t address,size_t n) const {
        for(size_t j=0;header&&j<header->e_shnum;++j) {
            auto s=section(j);
            if(s->sh_type==SHT_NOBITS||address<s->sh_addr||address-s->sh_addr>s->sh_size||n>s->sh_size-(address-s->sh_addr))continue;
            const auto o=s->sh_offset+address-s->sh_addr;
            if(fileSpan(o,n))return b.data()+o;
        }
        return nullptr;
    }
};

static uintptr_t codePointer(uintptr_t p) {
#if defined(__arm__)
    return p&~uintptr_t(1);
#else
    return p;
#endif
}
static bool liveOriginal(const Module& m,const FileELF& elf,const char* name,ElfW(Sym)& s) {
    if(!elf.symbol(name,s)||s.st_size<16)return false;
    const auto address=codePointer(m.bias+s.st_value);
    auto file=elf.atVirtual(codePointer(s.st_value),16);
    return file&&m.contains(address,s.st_size,PF_R|PF_X)&&std::memcmp(reinterpret_cast<void*>(address),file,16)==0;
}

static uintptr_t* findRasterSlot(const Module& m) {
    if(!m.dynamic||m.dynamicCount>16384||!m.contains(reinterpret_cast<uintptr_t>(m.dynamic),m.dynamicCount*sizeof(ElfW(Dyn))))return nullptr;
    uintptr_t symbols=0,strings=0,relocations=0;size_t strBytes=0,relBytes=0,symSize=0;long relType=0;
    for(size_t n=0;n<m.dynamicCount;++n) {
        const auto& d=m.dynamic[n];if(d.d_tag==DT_NULL)break;
        switch(d.d_tag) {
            case DT_SYMTAB:symbols=d.d_un.d_ptr;break;case DT_STRTAB:strings=d.d_un.d_ptr;break;
            case DT_STRSZ:strBytes=d.d_un.d_val;break;case DT_SYMENT:symSize=d.d_un.d_val;break;
            case DT_JMPREL:relocations=d.d_un.d_ptr;break;case DT_PLTRELSZ:relBytes=d.d_un.d_val;break;
            case DT_PLTREL:relType=d.d_un.d_val;break;default:break;
        }
    }
    const size_t entry=relType==DT_RELA?sizeof(ElfW(Rela)):(relType==DT_REL?sizeof(ElfW(Rel)):0);
    if(symSize!=sizeof(ElfW(Sym))||!entry||!relBytes||relBytes%entry||relBytes>4*1024*1024||!strBytes||strBytes>8*1024*1024)return nullptr;
    symbols=m.pointer(symbols,sizeof(ElfW(Sym)));strings=m.pointer(strings,strBytes);relocations=m.pointer(relocations,relBytes);
    if(!symbols||!strings||!relocations)return nullptr;
    uintptr_t* found=nullptr;
    for(size_t n=0;n<relBytes/entry;++n) {
        ElfW(Addr) offset;ElfW(Xword) info;
        if(relType==DT_RELA){auto r=reinterpret_cast<const ElfW(Rela)*>(relocations)+n;offset=r->r_offset;info=r->r_info;}
        else {auto r=reinterpret_cast<const ElfW(Rel)*>(relocations)+n;offset=r->r_offset;info=r->r_info;}
#if __SIZEOF_POINTER__ == 8
        const auto index=ELF64_R_SYM(info), type=ELF64_R_TYPE(info);
#else
        const auto index=ELF32_R_SYM(info), type=ELF32_R_TYPE(info);
#endif
#if defined(__aarch64__)
        if(type!=R_AARCH64_JUMP_SLOT)continue;
#elif defined(__arm__)
        if(type!=R_ARM_JUMP_SLOT)continue;
#elif defined(__x86_64__)
        if(type!=R_X86_64_JUMP_SLOT)continue;
#else
        return nullptr;
#endif
        if(index>1000000||index>(UINTPTR_MAX-symbols)/sizeof(ElfW(Sym)))return nullptr;
        const auto address=symbols+index*sizeof(ElfW(Sym));if(!m.contains(address,sizeof(ElfW(Sym))))return nullptr;
        const auto& s=*reinterpret_cast<const ElfW(Sym)*>(address);
        if(s.st_name>=strBytes)return nullptr;
        auto name=reinterpret_cast<const char*>(strings+s.st_name);
        if(!std::memchr(name,0,strBytes-s.st_name))return nullptr;
        if(std::strcmp(name,kRaster)!=0)continue;
        const auto slot=m.pointer(offset,sizeof(uintptr_t));
        if(!slot||slot%alignof(uintptr_t)||found)return nullptr;
        found=reinterpret_cast<uintptr_t*>(slot);
    }
    return found;
}

static int currentProtection(uintptr_t address,size_t length) {
    FILE* f=std::fopen("/proc/self/maps","re");if(!f)return -1;
    char line[1024];int result=-1;
    while(std::fgets(line,sizeof(line),f)) {
        unsigned long long begin,end;char p[5]{};
        if(std::sscanf(line,"%llx-%llx %4s",&begin,&end,p)==3&&address>=begin&&address+length<=end) {
            result=(p[0]=='r'?PROT_READ:0)|(p[1]=='w'?PROT_WRITE:0)|(p[2]=='x'?PROT_EXEC:0);break;
        }
    }
    std::fclose(f);return result;
}

__attribute__((noinline)) static void* rasterBridge(int w,int h,int depth,int flags) {
    // Must stay the actual PLT callee: return PC identifies the stock caller.
    const auto caller=codePointer(reinterpret_cast<uintptr_t>(__builtin_extract_return_addr(__builtin_return_address(0))));
    auto fn=original.load(std::memory_order_acquire);
    if(!fn)return nullptr; // unreachable after a successful slot publication
    g.calls.fetch_add(1,std::memory_order_relaxed);
    if(!g.enabled.load(std::memory_order_acquire))return fn(w,h,depth,flags);
    if(caller<g.cameraBegin||caller>=g.cameraEnd){g.wrongCaller++;return fn(w,h,depth,flags);}
    if(w!=512||h!=512||depth!=0||flags!=5){g.wrongShape++;return fn(w,h,depth,flags);}
    g.eligible++;
    if(!g.fixture) {
        if(eglGetCurrentContext()==EGL_NO_CONTEXT){g.noContext++;return fn(w,h,depth,flags);}
        GLint max=0;glGetIntegerv(GL_MAX_TEXTURE_SIZE,&max);
        if(max<1024){g.gpuLimit++;return fn(w,h,depth,flags);}
    }
    unsigned n=g.reserved.load(std::memory_order_relaxed);
    do {if(n>=kLimit){g.capped++;return fn(w,h,depth,flags);}}
    while(!g.reserved.compare_exchange_weak(n,n+1,std::memory_order_acq_rel));
    void* result=fn(1024,1024,depth,flags);
    if(result){g.upgraded++;return result;}
    g.reserved.fetch_sub(1,std::memory_order_acq_rel);
    g.fallback++;
    return fn(w,h,depth,flags);
}

static bool install(const Contract& c) {
    std::lock_guard<std::mutex> lock(gate);
    if(g.installed){g.reason="already-installed";return g.enabled;}
    game=findModule(c.gameName);mp=findModule(c.mpName);
    if(game.path.empty()||mp.path.empty()){g.reason="game-or-multiplayer-not-loaded";return false;}
    std::vector<uint8_t> file,mpFile;
    if(!backingELF(game.path,file)||!backingELF(mp.path,mpFile)){g.reason="backing-elf-unavailable";return false;}
    g.gameSHA=sha256(file);g.mpSHA=sha256(mpFile);
    if(g.gameSHA!=c.gameSHA||g.mpSHA!=c.mpSHA){g.reason="unrecognised-native-binary";return false;}
    const FileELF elf(file);ElfW(Sym) camera{},init{},update{},manager{},raster{};
    if(!liveOriginal(game,elf,kCamera,camera)||!liveOriginal(game,elf,kInit,init)||!liveOriginal(game,elf,kUpdate,update)||!liveOriginal(game,elf,kRaster,raster)) {
        g.reason="native-prologue-or-symbol-changed";return false;
    }
    if(!elf.symbol(kManager,manager)||manager.st_size!=c.managerBytes||!game.contains(game.bias+manager.st_value,manager.st_size)) {
        g.reason="manager-symbol-size-mismatch";return false;
    }
    // First field is uint8 initialized, proved by both exact ABI Init functions
    // and the independent source header. No CPhysical/entity fields are read.
    const auto initialized=*reinterpret_cast<const volatile uint8_t*>(game.bias+manager.st_value);
    if(initialized!=0){g.late=true;g.reason="manager-already-initialized-no-raster-reset";return false;}
    auto slot=findRasterSlot(game);
    if(!slot){g.reason="raster-plt-relocation-not-found";return false;}
    uintptr_t displaced=__atomic_load_n(slot,__ATOMIC_ACQUIRE);
    const auto code=codePointer(displaced);
    if(!game.contains(code,4,PF_R|PF_X)&&!mp.contains(code,4,PF_R|PF_X)){g.reason="unrecognised-displaced-callback";return false;}
    const long page=sysconf(_SC_PAGESIZE);
    if(page<4096||page>65536||(page&(page-1))){g.reason="unsupported-page-size";return false;}
    const uintptr_t pageStart=reinterpret_cast<uintptr_t>(slot)&~uintptr_t(page-1);
    const int protection=currentProtection(pageStart,page);
    if(protection<0||!(protection&PROT_READ)||(protection&PROT_EXEC)){g.reason="unsafe-got-page-protection";return false;}
    if(mprotect(reinterpret_cast<void*>(pageStart),page,protection|PROT_WRITE)!=0){g.reason="got-write-permission-denied";return false;}
    g.cameraBegin=codePointer(game.bias+camera.st_value);g.cameraEnd=g.cameraBegin+camera.st_size;
    g.fixture=c.fixture;g.pageSize=page;g.pageProtection=protection;g.slot=reinterpret_cast<uintptr_t>(slot);
    original.store(reinterpret_cast<RasterFn>(displaced),std::memory_order_release);
    const auto bridge=reinterpret_cast<uintptr_t>(&rasterBridge);
    const bool swapped=__atomic_compare_exchange_n(slot,&displaced,bridge,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
    const bool restored=mprotect(reinterpret_cast<void*>(pageStart),page,protection)==0;
    if(!swapped){g.reason=restored?"got-callback-changed-concurrently":"got-permission-restore-failed";return false;}
    g.installed=true;
    if(!restored){g.reason="got-permission-restore-failed-pass-through";return false;}
    g.enabled=true;g.reason="installed-pre-initialization";
    return true;
}

static std::string stats() {
    std::lock_guard<std::mutex> lock(gate);
    std::ostringstream s;
    s<<"{\"schema\":1,\"enabled\":"<<(g.enabled?"true":"false")<<",\"installed\":"<<(g.installed?"true":"false")
     <<",\"reason\":\""<<g.reason<<"\",\"fixtureBuild\":"<<(g.fixture?"true":"false")<<",\"lateInstallSkipped\":"<<(g.late?"true":"false")
     <<",\"gameSHA256\":\""<<g.gameSHA<<"\",\"multiplayerSHA256\":\""<<g.mpSHA<<"\",\"pageBytes\":"<<g.pageSize
     <<",\"calls\":"<<g.calls<<",\"eligible\":"<<g.eligible<<",\"upgraded\":"<<g.upgraded<<",\"allocationFallback\":"<<g.fallback
     <<",\"wrongCaller\":"<<g.wrongCaller<<",\"wrongShape\":"<<g.wrongShape<<",\"budgetSkipped\":"<<g.capped
     <<",\"noContextSkipped\":"<<g.noContext<<",\"textureLimitSkipped\":"<<g.gpuLimit
     <<",\"nativeExceptions\":"<<g.nativeExceptions
     <<",\"maximumSuccessfulUpgrades\":4,\"sourcePixels\":512,\"targetPixels\":1024,\"extraRGBA8BytesUpperBound\":12582912"
     <<",\"newShadowCastersAdded\":false,\"gameRenderingVerified\":false,\"physicalPhoneVerified\":false}";
    return s.str();
}
static void disable() {std::lock_guard<std::mutex> lock(gate);g.enabled=false;g.reason=g.installed?"disabled-pass-through":"not-installed";}
} // namespace rrp::shadow

extern "C" JNIEXPORT jboolean JNICALL Java_com_russiarp_scene_ShadowBridge_install(JNIEnv*,jclass) {
    using namespace rrp::shadow;
    try {
#if defined(RRP_SHADOWS_TESTING)
    if(injectInstallException.exchange(false))throw std::bad_alloc();
#endif
#if defined(__aarch64__)
    return install({"libGame.so","89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942","libmultiplayer.so","2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd",0x170,false});
#elif defined(__arm__)
    return install({"libGame.so","f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17","libmultiplayer.so","ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907",0xb8,false});
#else
    std::lock_guard<std::mutex> lock(gate);g.reason="game-abi-not-supported";return JNI_FALSE;
#endif
    } catch(...) {
        g.enabled.store(false,std::memory_order_release);g.nativeExceptions.fetch_add(1,std::memory_order_relaxed);return JNI_FALSE;
    }
}
extern "C" JNIEXPORT jstring JNICALL Java_com_russiarp_scene_ShadowBridge_getStatsJSON(JNIEnv* env,jclass) {
    try {return env->NewStringUTF(rrp::shadow::stats().c_str());}
    catch(...) {
        rrp::shadow::g.enabled.store(false,std::memory_order_release);rrp::shadow::g.nativeExceptions.fetch_add(1,std::memory_order_relaxed);
        return env->NewStringUTF("{\"enabled\":false,\"reason\":\"native-exception\",\"gameRenderingVerified\":false}");
    }
}
extern "C" JNIEXPORT void JNICALL Java_com_russiarp_scene_ShadowBridge_disable(JNIEnv*,jclass) {
    rrp::shadow::g.enabled.store(false,std::memory_order_release);
    try {rrp::shadow::disable();}
    catch(...) {rrp::shadow::g.nativeExceptions.fetch_add(1,std::memory_order_relaxed);}
}

#if defined(RRP_SHADOWS_TESTING)
// Separate fixture binary only. These symbols MUST NOT exist in librrpshadows.
extern "C" __attribute__((visibility("default"))) bool rrp_shadows_test_install(const char* name,const char* hash,const char* peer,const char* peerHash,size_t managerBytes) {
    return rrp::shadow::install({name,hash,peer,peerHash,managerBytes,true});
}
extern "C" __attribute__((visibility("default"))) const char* rrp_shadows_test_stats() {static thread_local std::string s;s=rrp::shadow::stats();return s.c_str();}
extern "C" __attribute__((visibility("default"))) void rrp_shadows_test_disable() {rrp::shadow::disable();}
extern "C" __attribute__((visibility("default"))) bool rrp_shadows_test_restore() {
    using namespace rrp::shadow;std::lock_guard<std::mutex> lock(gate);g.enabled=false;
    if(!g.installed)return false;
    auto slot=reinterpret_cast<uintptr_t*>(g.slot);const auto pageStart=g.slot&~uintptr_t(g.pageSize-1);
    if(mprotect(reinterpret_cast<void*>(pageStart),g.pageSize,g.pageProtection|PROT_WRITE))return false;
    uintptr_t expected=reinterpret_cast<uintptr_t>(&rasterBridge);
    const bool result=__atomic_compare_exchange_n(slot,&expected,reinterpret_cast<uintptr_t>(original.load()),false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
    const bool protectedAgain=mprotect(reinterpret_cast<void*>(pageStart),g.pageSize,g.pageProtection)==0;
    if(result&&protectedAgain){g.installed=false;g.reason="fixture-restored";return true;}return false;
}
extern "C" __attribute__((visibility("default"))) const char* rrp_shadows_test_hash(const char* s) {static thread_local std::string out;out=rrp::shadow::sha256(std::vector<uint8_t>(s,s+std::strlen(s)));return out.c_str();}
extern "C" __attribute__((visibility("default"))) bool rrp_shadows_test_exception_boundary() {
    using namespace rrp::shadow;const auto before=g.nativeExceptions.load();injectInstallException=true;
    return Java_com_russiarp_scene_ShadowBridge_install(nullptr,nullptr)==JNI_FALSE&&!g.enabled&&g.nativeExceptions==before+1;
}
#endif
