#pragma once
#include <cstddef>
#include <cstdint>
#include <string>

namespace rrp::shadowv2 {
struct Color { uint8_t r,g,b,a; };
struct Vertex { float x,y,z,rhw; Color color; float u,v; };
static_assert(sizeof(Vertex)==28 && offsetof(Vertex,color)==16 && offsetof(Vertex,u)==20);
struct CameraStorage { void* camera{}; void* texture{}; };
struct Api {
    void (*construct)(CameraStorage*);
    void* (*create)(CameraStorage*,int);
    void (*destroy)(CameraStorage*);
    void* (*getRaster)(const CameraStorage*);
    bool (*dimensions)(void*,int&,int&);
    bool (*driverReady)();
    unsigned (*activeTextureUnit)();
    bool (*shaderStateSafe)();
    void* (*currentCamera)();
    void* (*begin)(void*);
    void* (*end)(void*);
    void* (*clear)(void*,const Color*,int);
    int (*get)(unsigned,void*);
    int (*set)(unsigned,void*);
    int (*draw)(unsigned,Vertex*,int);
    float (*nearZ)();
};
// Core is also compiled unchanged into the isolated queued-GLES fixture.
bool configure(const Api&);
void managerEnter();
void managerLeave();
void afterShadowEnd(void* camera);
void* projectedRaster(void* original);
void rasterWillBeDestroyed(void* original);
void disable();
std::string stats();
// Platform adapter verifies exact ELF/ABI/PLT call sites before configure.
bool install();
std::string installationStats();
#ifdef RRP_SHADOW_V2_TESTING
bool resetForFixture();
#endif
}
