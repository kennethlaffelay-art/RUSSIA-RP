#pragma once
// Isolated LAB V6 value contract. This does not alter the V4 queue or sink.
#include "../../../light-transport/light_transport.h"
namespace rrp::night::lights::relative_v6 {
struct CameraAnchor {u64 frame{},context{},serial{};Vec3 world{};};
struct ObjectAnchor {
 u64 frame{},context{},entity{},geometrySerial{};
 // Row-major snapshot of the exact float32 matrix submitted to ObjMatrix.
 Array<float,16> matrix{};
};
struct RelativeSnapshot {Snapshot lights{};Vec3 cameraOrigin{},objectOriginRelative{};};
struct RelativeUniformPacket {Array<float,48>values{};};
static constexpr UniformLayout RelativeUniformLayouts[14]={
 {"MaterialEmissive",0,4},{"MaterialDiffuse",4,4},
 {"DirLightDirection",8,3},{"DirLightDiffuseColor",11,3},
 {"DirLight2Direction",14,3},{"DirLight2DiffuseColor",17,3},
 {"DirLight3Direction",20,3},{"DirLight3DiffuseColor",23,3},
 {"rrpH_Spot1",26,4},{"rrpH_Spot2",30,4},{"rrpH_Spot3",34,4},{"rrpH_Cone",38,4},
 {"rrpR_CameraOrigin",42,3},{"rrpR_ObjectOriginRelative",45,3}
};
// Every rejected/no-dynamic snapshot produces all 48 zero lanes. The caller must
// own an exclusive, source-qualified V6 program and fresh frame snapshots.
inline RelativeSnapshot canonicalizeRelative(const InputSnapshot&input,const GeometryLease&geometry,
 const CameraAnchor&camera,const ObjectAnchor&object,u64 inputContext,u64 consumerContext)noexcept {
 RelativeSnapshot out{};
 if(!consumerContext||inputContext!=consumerContext||camera.context!=consumerContext||object.context!=consumerContext||
    !camera.serial||camera.frame!=geometry.frame||object.frame!=geometry.frame||object.entity!=geometry.entity||
    object.geometrySerial!=geometry.serial||!within(camera.world,1048576.f))return out;
 for(u32 i=0;i<16;i++)if(!finite(object.matrix[i]))return out;
 if(object.matrix[12]!=0.f||object.matrix[13]!=0.f||object.matrix[14]!=0.f||object.matrix[15]!=1.f)return out;
 const Vec3 origin{object.matrix[3],object.matrix[7],object.matrix[11]};if(!within(origin,1048576.f))return out;
 out.lights=canonicalize(input,geometry);if(!out.lights.dynamicMask)return RelativeSnapshot{};
 out.cameraOrigin=camera.world;
 // Difference of the already-rounded uploaded float32 values, computed once in
 // double on CPU, rounded once for the separate vertex uniform. Never derive
 // this value in GLSL as absolute WorldPos minus camera.
 out.objectOriginRelative={float(double(origin.x)-double(camera.world.x)),float(double(origin.y)-double(camera.world.y)),float(double(origin.z)-double(camera.world.z))};
 if(!finite(out.objectOriginRelative))return RelativeSnapshot{};
 return out;
}
inline RelativeUniformPacket relativeUniformPacket(const RelativeSnapshot&snapshot)noexcept {
 RelativeUniformPacket out{};if(!snapshot.lights.dynamicMask)return out;
 const auto original=uniformPacket(snapshot.lights);for(u32 i=0;i<42;i++)out.values[i]=original.values[i];
 out.values[42]=snapshot.cameraOrigin.x;out.values[43]=snapshot.cameraOrigin.y;out.values[44]=snapshot.cameraOrigin.z;
 out.values[45]=snapshot.objectOriginRelative.x;out.values[46]=snapshot.objectOriginRelative.y;out.values[47]=snapshot.objectOriginRelative.z;
 return out;
}
static_assert(sizeof(RelativeUniformPacket)==48*sizeof(float),"V6 owns 48 lanes, never reinterpret a V4 42-lane value");
static_assert(__is_trivially_copyable(RelativeSnapshot),"LAB relative snapshots are immutable values");
}
