#include <cstddef>
#include <cstdint>
struct Vec3 {float x,y,z;};
static_assert(sizeof(Vec3)==12&&alignof(Vec3)==4);
using AddLightFn=void(*)(uint8_t,Vec3,Vec3,float,float,float,float,uint8_t,bool,void*);
extern "C" {
__attribute__((visibility("default"))) AddLightFn ProbeOriginal;
__attribute__((visibility("default"))) float ProbeFloats[10];
__attribute__((visibility("default"))) uint8_t ProbeKinds[3];
__attribute__((visibility("default"))) uintptr_t ProbeEntity;
__attribute__((visibility("default"))) uint32_t ProbeReturns;
// Test-only, manually invoked in bounded Unicorn memory. Never installed.
__attribute__((visibility("default"),noinline))
void ObserveAndForward(uint8_t kind,Vec3 position,Vec3 direction,float radius,float red,float green,float blue,uint8_t fog,bool shadows,void* entity){
    ProbeFloats[0]=position.x;ProbeFloats[1]=position.y;ProbeFloats[2]=position.z;
    ProbeFloats[3]=direction.x;ProbeFloats[4]=direction.y;ProbeFloats[5]=direction.z;
    ProbeFloats[6]=radius;ProbeFloats[7]=red;ProbeFloats[8]=green;ProbeFloats[9]=blue;
    ProbeKinds[0]=kind;ProbeKinds[1]=fog;ProbeKinds[2]=shadows;
    ProbeEntity=reinterpret_cast<uintptr_t>(entity);
    if(ProbeOriginal)ProbeOriginal(kind,position,direction,radius,red,green,blue,fog,shadows,entity);
    ++ProbeReturns;
}
}
