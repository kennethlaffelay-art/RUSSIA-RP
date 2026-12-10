#pragma STDC FENV_ACCESS ON
#include "test_driver.cpp"
// Host-x86 qualification helper only; restores this thread's entire MXCSR.
EXPORT u32 CullEnvironment(const c::Input*input,const c::ErrorEnvelope*envelope,c::Result*out,u32 environment){const u32 saved=__builtin_ia32_stmxcsr();__builtin_ia32_ldmxcsr((saved&~0xe040u)|(environment&0xe040u));*out=c::cull(*input,*envelope);const u32 actual=__builtin_ia32_stmxcsr()&0xe040u;__builtin_ia32_ldmxcsr(saved);return actual;}
EXPORT u32 DecodeEnvironment(u32 word,u32 environment,u64*out){const u32 saved=__builtin_ia32_stmxcsr();__builtin_ia32_ldmxcsr((saved&~0xe040u)|(environment&0xe040u));*out=c::bits(c::exact(__builtin_bit_cast(float,word)));const u32 actual=__builtin_ia32_stmxcsr()&0xe040u;__builtin_ia32_ldmxcsr(saved);return actual;}
