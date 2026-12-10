#include "../../uniform-cache-v1/uniform_cache.h"
using namespace rrp::night;namespace c=rrp::night::lights::uniform_cache_v1;namespace b=rrp::night::lights;
#define EXPORT extern "C" __declspec(dllexport)
extern "C" void*memset(void*p,int x,usize n){auto*q=(u8*)p;for(usize i=0;i<n;i++)q[i]=u8(x);return p;}
extern "C" void*memcpy(void*p,const void*s,usize n){auto*a=(u8*)p;auto*z=(const u8*)s;for(usize i=0;i<n;i++)a[i]=z[i];return p;}
extern "C" int _fltused=0;void*operator new(usize,void*p)noexcept{return p;}
using Callback=u32(*)(void*,u32,c::i32,u32,u32,const float*);
struct Writer{Callback callback;void*user;static bool write(void*opaque,u32 program,c::i32 location,const b::UniformLayout&layout,const float*values)noexcept{auto*w=(Writer*)opaque;return w->callback(w->user,program,location,layout.offset,layout.components,values)==1;}};
alignas(c::Cache<64>)static u8 storage[sizeof(c::Cache<64>)]{};static c::Cache<64>*cache{};
EXPORT void Reset(){cache=new(storage)c::Cache<64>();}
EXPORT u64 KeySize(){return sizeof(c::Key);}EXPORT u64 CacheBytes(){return sizeof(c::Cache<64>);}
EXPORT void Apply(const c::Key*key,const float*values,Callback callback,void*user,u32*out){if(!cache)Reset();c::Packet packet{};for(u32 i=0;i<48;i++)packet.values[i]=values[i];Writer writer{callback,user};const auto result=cache->apply(*key,packet,callback?Writer::write:nullptr,&writer);out[0]=u32(result.status);out[1]=result.writes;out[2]=result.committed;out[3]=result.drawReady();}
EXPORT void InvalidateAll(){if(cache)cache->invalidateAll();}EXPORT void InvalidateProgram(u64 context,u32 program){if(cache)cache->invalidateProgram(context,program);}EXPORT void ForgetProgram(u64 context,u32 program){if(cache)cache->forgetProgram(context,program);}
EXPORT u64 Stat(u32 n){if(!cache)return 0;const auto&s=cache->statistics();switch(n){case 0:return s.calls;case 1:return s.hits;case 2:return s.commits;case 3:return s.uncached;case 4:return s.writes;case 5:return s.writeFailures;case 6:return s.interrupted;case 7:return s.badPackets;case 8:return s.badKeys;case 9:return s.reentrant;case 10:return s.invalidations;case 11:return s.aliasReplacements;default:return 0;}}
