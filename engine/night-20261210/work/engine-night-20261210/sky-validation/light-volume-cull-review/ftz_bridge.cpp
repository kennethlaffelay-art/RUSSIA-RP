#include "../../light-volume-cull-v1/light_volume_cull.h"
namespace c=rrp::night::light_volume_cull_v1;using u32=__UINT32_TYPE__;using usize=__SIZE_TYPE__;
extern "C" void*memset(void*p,int value,usize size){auto*b=static_cast<unsigned char*>(p);for(usize i=0;i<size;i++)b[i]=static_cast<unsigned char>(value);return p;}
extern "C" void*memcpy(void*out,const void*input,usize size){auto*a=static_cast<unsigned char*>(out);const auto*b=static_cast<const unsigned char*>(input);for(usize i=0;i<size;i++)a[i]=b[i];return out;}
extern "C" int _fltused=0;
extern "C" __declspec(dllexport) u32 CullMode(const c::Input*input,const c::ErrorEnvelope*envelope,c::Result*out,u32 ftz){const u32 original=__builtin_ia32_stmxcsr();__builtin_ia32_ldmxcsr((original&~0x8040u)|(ftz?0x8040u:0));*out=c::cull(*input,*envelope);const u32 active=__builtin_ia32_stmxcsr();__builtin_ia32_ldmxcsr(original);return active&0x8040u;}
