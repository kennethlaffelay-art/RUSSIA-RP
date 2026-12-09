#include "material_bridge.h"
#include "material_link.h"
#include "sha256.h"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <cstring>
#include <dlfcn.h>
#include <elf.h>
#include <link.h>
#include <mutex>
#include <sys/mman.h>
#include <unistd.h>
#include <sstream>
namespace rrp::materials {
constexpr char kLink[]="glLinkProgram";
constexpr char kBuild[]="_ZN9ES2Shader5BuildEPKcS1_";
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
static uintptr_t* findLinkSlot(const Module& m) {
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
        if(std::strcmp(name,kLink)!=0)continue;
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


static std::mutex gate;
static std::atomic<LinkProgramFn> original{};
static std::atomic<bool> enabled{},installed{};
static std::array<std::atomic<uint64_t>,12> results{};
static std::atomic<uint64_t> calls{},wrongCaller{},exceptions{};
static uintptr_t buildBegin{},buildEnd{},gotAddress{};
static std::string reason="not-installed";
__attribute__((noinline)) static void linkBridge(GLuint program) noexcept {
    const auto caller=codePointer(reinterpret_cast<uintptr_t>(__builtin_extract_return_addr(__builtin_return_address(0))));
    auto fn=original.load(std::memory_order_acquire);
    if(!fn)return; // publication always stores original before replacing the slot
    ++calls;
    if(!enabled.load(std::memory_order_acquire)){fn(program);return;}
    if(caller<buildBegin||caller>=buildEnd){++wrongCaller;fn(program);return;}
    const auto result=linkWithMaterialCandidate(program,fn);
    ++results[static_cast<unsigned>(result)];
}
static bool installPinned(const char* gameSHA,const char* mpSHA) {
    std::lock_guard<std::mutex> lock(gate);
    if(installed){reason="already-installed";return enabled;}
    const auto game=findModule("libGame.so"),mp=findModule("libmultiplayer.so");
    if(game.path.empty()||mp.path.empty()){reason="game-or-multiplayer-not-loaded";return false;}
    std::vector<uint8_t> file,peer;
    if(!backingELF(game.path,file)||!backingELF(mp.path,peer)){reason="backing-elf-unavailable";return false;}
    if(sha256(file)!=gameSHA||sha256(peer)!=mpSHA){reason="unrecognised-native-binary";return false;}
    const FileELF elf(file);ElfW(Sym) build{};
    if(!elf.symbol(kBuild,build)||build.st_size<64||build.st_size>65536){reason="build-symbol-shape";return false;}
    const auto begin=codePointer(game.bias+build.st_value);
    if(!game.contains(begin,build.st_size,PF_R|PF_X)){reason="build-symbol-range";return false;}
    // The packaged ELF already contains an entry branch to its older source
    // rewriter. Include that branch in the exact comparison. No unproved
    // exemption for another runtime inline hook is allowed.
    const auto body=elf.atVirtual(codePointer(build.st_value),build.st_size);
    if(!body||std::memcmp(reinterpret_cast<const void*>(begin),body,build.st_size)){reason="build-body-changed";return false;}
    auto slot=findLinkSlot(game);if(!slot){reason="link-plt-relocation-not-found";return false;}
    auto displaced=__atomic_load_n(slot,__ATOMIC_ACQUIRE);
    const auto standard=reinterpret_cast<uintptr_t>(dlsym(RTLD_DEFAULT,kLink));
    if(!standard||displaced!=standard){reason="existing-link-interceptor-or-unresolved-slot";return false;}
    const long page=sysconf(_SC_PAGESIZE);
    if(page<4096||page>65536||(page&(page-1))){reason="unsupported-page-size";return false;}
    const uintptr_t start=reinterpret_cast<uintptr_t>(slot)&~uintptr_t(page-1);
    const auto protection=currentProtection(start,page);
    if(protection<0||!(protection&PROT_READ)||(protection&PROT_EXEC)){reason="unsafe-got-page";return false;}
    if(mprotect(reinterpret_cast<void*>(start),page,protection|PROT_WRITE)){reason="got-write-denied";return false;}
    buildBegin=begin;buildEnd=begin+build.st_size;gotAddress=reinterpret_cast<uintptr_t>(slot);
    original.store(reinterpret_cast<LinkProgramFn>(displaced),std::memory_order_release);
    const bool swapped=__atomic_compare_exchange_n(slot,&displaced,reinterpret_cast<uintptr_t>(&linkBridge),false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
    const bool restored=mprotect(reinterpret_cast<void*>(start),page,protection)==0;
    if(!swapped){reason=restored?"got-callback-changed-concurrently":"got-permission-restore-failed";return false;}
    installed=true;
    if(!restored){reason="got-permission-restore-failed-pass-through";return false;}
    enabled.store(true,std::memory_order_release);reason="installed-guarded-link-clones";return true;
}
bool install() noexcept {
    try {
#if defined(__aarch64__)
        return installPinned("89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942","2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd");
#elif defined(__arm__)
        return installPinned("f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17","ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907");
#else
        std::lock_guard<std::mutex> lock(gate);reason="game-abi-not-supported";return false;
#endif
    }catch(...){enabled=false;++exceptions;return false;}
}
void disable() noexcept {enabled.store(false,std::memory_order_release);}
std::string statsJSON() {
    std::lock_guard<std::mutex> lock(gate);std::ostringstream s;
    const auto successful=successfulMaterialLinks();
    s<<"{\"schema\":1,\"enabled\":"<<(enabled?"true":"false")<<",\"installed\":"<<(installed?"true":"false")
     <<",\"reason\":\""<<reason<<"\",\"calls\":"<<calls<<",\"wrongCaller\":"<<wrongCaller
     <<",\"improvedPrograms\":"<<results[0]<<",\"unknownProfiles\":"<<results[1]
     <<",\"noContext\":"<<results[2]<<",\"uncompiledOriginal\":"<<results[3]
     <<",\"pendingDelete\":"<<results[4]<<",\"currentProgram\":"<<results[5]
     <<",\"varyingBudget\":"<<results[6]<<",\"compilerUnavailable\":"<<results[7]
     <<",\"cloneCompileFallback\":"<<results[8]<<",\"cloneLinkFallback\":"<<results[9]
     <<",\"fragmentHighpUnavailable\":"<<results[11]
     <<",\"graphicsVersion\":\"2.4.5\",\"successfulMatteLinks\":"<<successful.matte
     <<",\"successfulPrelitLinks\":"<<successful.prelit<<",\"successfulCarLinks\":"<<successful.car
     <<",\"successfulSecondaryLinks\":"<<successful.secondary
     <<",\"nativeExceptions\":"<<(exceptions.load()+results[10].load())
     <<",\"perFragmentEnvironmentReflection\":true,\"authoredCoefficientPreserved\":true"
     <<",\"pbr\":false,\"hdr\":false,\"physicalGameFrameVerified\":false}";
    return s.str();
}
} // namespace rrp::materials
