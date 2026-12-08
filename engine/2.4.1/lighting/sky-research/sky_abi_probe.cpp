// Test-only typed caller. Never linked into production or a running Game.
struct Vec3 { float x,y,z; };
using SkyFn=void(*)(Vec3,Vec3,Vec3,Vec3,unsigned char,unsigned char,unsigned char,unsigned char,unsigned char,unsigned char);
extern "C" {
__attribute__((visibility("default"))) SkyFn ProbeSkyOriginal=nullptr;
__attribute__((visibility("default"))) float ProbeVertices[12]{};
__attribute__((visibility("default"))) unsigned char ProbeColors[6]{};
__attribute__((visibility("default"))) unsigned ProbeReturned=0;
__attribute__((visibility("default"))) void RunSkyProbe(){
    ProbeSkyOriginal({ProbeVertices[0],ProbeVertices[1],ProbeVertices[2]},
                     {ProbeVertices[3],ProbeVertices[4],ProbeVertices[5]},
                     {ProbeVertices[6],ProbeVertices[7],ProbeVertices[8]},
                     {ProbeVertices[9],ProbeVertices[10],ProbeVertices[11]},
                     ProbeColors[0],ProbeColors[1],ProbeColors[2],ProbeColors[3],ProbeColors[4],ProbeColors[5]);
    ++ProbeReturned;
}
}
