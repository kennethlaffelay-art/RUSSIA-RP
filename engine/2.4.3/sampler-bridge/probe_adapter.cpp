// Test-only adapter harness. Includes the unchanged production implementation,
// exercises its real caller extraction, TLS, ownership thunk and typed dispatch.
// Not linked into production. Every GL/EGL callback below is an explicit stub.
#include "sampler_bridge.cpp"

namespace rrp_sampler_bridge {
namespace {
unsigned testMode{},originalCalls{},extraQueries{},writes{},recursiveCalls{},orderErrors{};
unsigned lastTarget{},lastPname{};int lastParameter{};
uintptr_t slots[4]{};unsigned char code[4]={1,2,3,4};
bool forwarded{};
unsigned publishMode{},protectCalls{},casCalls{};uintptr_t publishSlot{};
long fakePage(){return publishMode==6?3:4096;}
int fakeProtection(uintptr_t,size_t){return publishMode==7?5:1;}
int fakeProtect(uintptr_t,size_t,int){
    protectCalls++;
    if(publishMode==5&&protectCalls==1)return -1;
    if(protectCalls==2&&(publishMode==1||publishMode==2||publishMode==4||publishMode==8)){
        if(publishMode==4)publishSlot=30;
        return -1;
    }
    return publishMode==2&&protectCalls==3?-1:0;
}
bool fakeCAS(uintptr_t* slot,uintptr_t* expected,uintptr_t replacement){
    casCalls++;if(*slot!=*expected){*expected=*slot;return false;}*slot=replacement;return true;
}
void fakeFloat(unsigned,unsigned,float) {if(!forwarded)orderErrors++;writes++;}
const unsigned char* fakeString(unsigned name) {
    if(!forwarded)orderErrors++;extraQueries++;
    return reinterpret_cast<const unsigned char*>(name==0x1f02?"OpenGL ES 3.0 test":"GL_EXT_texture_filter_anisotropic");
}
void fakeLimit(unsigned,float* out){if(!forwarded)orderErrors++;extraQueries++;*out=8;}
void fakeInteger(unsigned name,int* out){if(!forwarded)orderErrors++;extraQueries++;*out=name==0x8069?42:0;}
void fakeExisting(unsigned,unsigned,float* out){if(!forwarded)orderErrors++;extraQueries++;*out=1;}
void* fakeCurrent(){if(!forwarded)orderErrors++;extraQueries++;return reinterpret_cast<void*>(123);}
void fakeOriginal(unsigned target,unsigned pname,int parameter) {
    originalCalls++;lastTarget=target;lastPname=pname;lastParameter=parameter;forwarded=true;
    switch(testMode) {
    case 1:slots[0]=1;break;
    case 2:slots[1]=1;break;
    case 3:code[0]=99;break;
    case 4:active.store(false);break;
    case 5:testMode=0;recursiveCalls++;parameterHook(target,pname,parameter);break;
    default:break;
    }
}
}
extern "C" __attribute__((visibility("default"))) void RRP_Test_Setup(unsigned mode,uintptr_t caller) {
    testMode=mode;originalCalls=extraQueries=writes=recursiveCalls=orderErrors=0;
    lastTarget=lastPname=0;lastParameter=0;forwarded=false;inside=false;
    minimumReturn=caller;consumerAddress=reinterpret_cast<uintptr_t>(code);
    code[0]=1;code[1]=2;code[2]=3;code[3]=4;consumerCode.assign(code,code+4);
    slots[0]=reinterpret_cast<uintptr_t>(&parameterHook);parameterSlot=&slots[0];
    for(unsigned n=0;n<3;n++){slots[n+1]=123+n;relatedSlots[n]=&slots[n+1];relatedExpected[n]=123+n;}
    original.store(fakeOriginal);current=fakeCurrent;
    api={originalThunk,fakeFloat,fakeString,fakeLimit,fakeInteger,guardedCurrentContext,fakeExisting};
    // Poison the not-yet-published API in the publication-window negative.
    // A legitimate inactive hook must forward using only atomic original.
    if(mode==7)api.originalParameteri=nullptr;
    active.store(mode!=6&&mode!=7);attached.store(true);
}
extern "C" __attribute__((visibility("default"),noinline)) void RRP_Test_Invoke(unsigned target,unsigned pname,int parameter) {
    parameterHook(target,pname,parameter);
    // Keep an actual non-tail caller so the real production LR extraction runs.
    asm volatile("" ::: "memory");
}
extern "C" __attribute__((visibility("default"))) unsigned RRP_Test_Observe(unsigned which) {
    switch(which){case 0:return originalCalls;case 1:return extraQueries;case 2:return writes;
    case 3:return recursiveCalls;case 4:return orderErrors;case 5:return active.load();
    case 6:return lastTarget;case 7:return lastPname;case 8:return unsigned(lastParameter);
    case 9:return inside;default:return 999;}
}
extern "C" __attribute__((visibility("default"))) unsigned RRP_Test_Publish(unsigned mode) {
    publishMode=mode;publishSlot=(mode==3||mode==8)?30:10;protectCalls=casCalls=0;
    const PublishOps ops{fakePage,fakeProtection,fakeProtect,fakeCAS};
    const auto r=publishGuarded(ops,&publishSlot,10,20,1,2,4);
    return unsigned(r.madeWritable)|unsigned(r.swapped)<<1|unsigned(r.firstRestored)<<2|
        unsigned(r.rollbackAttempted)<<3|unsigned(r.rollbackSucceeded)<<4|unsigned(r.finalRestored)<<5;
}
extern "C" __attribute__((visibility("default"))) unsigned RRP_Test_PublishObserve(unsigned which) {
    return which==0?unsigned(publishSlot):which==1?protectCalls:casCalls;
}
}
