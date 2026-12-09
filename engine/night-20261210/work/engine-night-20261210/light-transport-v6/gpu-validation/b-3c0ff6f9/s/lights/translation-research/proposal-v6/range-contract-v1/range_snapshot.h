#pragma once
#include "../relative_snapshot.h"
namespace rrp::night::lights::relative_v6::range_v1 {
// CPU admission limits, not clamps and not a widening of the V4 light policy.
constexpr double LocalLimit=4096.,BasisLimit=64.,VaryingLimit=0x1p22,BaseLimit=0x1p16;
struct DrawRangeLease {
 Ticket ticket{};u64 drawId{},cameraSerial{},meshRevision{},materialRevision{};Digest meshDigest{};
};
struct GeometryBounds {
 u64 entity{},geometrySerial{},meshRevision{};Digest meshDigest{};Vec3 localAbs{};
};
// Required external certificate for all rasterized primitives AND derivative
// helper lanes of this draw. Merely filling this POD does NOT establish truth.
// The producer must prove these numeric bounds from the immutable mesh/current
// clip transforms/viewport/clipping and exact interpolation order. No such Game
// certificate producer is implemented here.
struct RasterEnvelope {
 Ticket ticket{};u64 frame{},drawId{},geometrySerial{},cameraSerial{},meshRevision{},materialRevision{};Digest meshDigest{};
 double screenBarycentricL1{},clipWMinimum{},clipWMaximum{},perspectiveDenominatorAbsMinimum{};
 double vertexBaseAbs{},vertexOutColorAbs{};
};
enum class RangeReason:u32 {AcceptedLighting=0,AcceptedNative=1,Lease=2,Mesh=3,Matrix=4,Raster=5,Source=6,Envelope=7};
struct NumericBounds {
 Array<double,3>vertexWorldAbs{},vertexRelativeAbs{};
 double effectiveWeightL1{},fragmentWorldAbs{},fragmentRelativeAbs{},fragmentBaseAbs{};
 double maxSurfaceToLight{},maxDistanceSquared{},maxDerivativeCross{},maxRawNormalSquared{},maxLightDelta{};
};
struct RangeResult {
 bool accepted{},lightingActive{};RangeReason reason{RangeReason::Lease};
 RelativeSnapshot snapshot{};RelativeUniformPacket packet{};NumericBounds bounds{};
};
inline double magnitude(double x)noexcept{return x<0?-x:x;}
inline bool nonzero(const Digest&v)noexcept{for(u32 i=0;i<32;i++)if(v.bytes[i])return true;return false;}
inline RangeResult reject(RangeReason reason)noexcept{RangeResult r{};r.reason=reason;return r;}
// Generous 2^-16 relative +2^-120 absolute allowance dominates the rounding
// error of these bounded float32 multiply/add/divide sequences (including FMA
// or any reassociation of their bounded sums). FTZ can only reduce tiny terms.
inline double expanded(double x)noexcept{return x*(1.+0x1p-16)+0x1p-120;}
inline bool positiveFinite(double x,double limit)noexcept{return finite(x)&&x>0&&x<=limit;}
inline bool activeSourcesSafe(const InputSnapshot&input)noexcept {
 u8 valid=0,dynamic=0,spots=0;if(!mask(input.validMask,valid)||!mask(input.dynamicMask,dynamic)||!mask(input.spotMask,spots)||(dynamic&~valid)||(spots&~dynamic)||!within(input.materialDiffuse,4.f))return false;
 for(u32 i=0;i<3;i++)if(dynamic&(1u<<i)){
  const auto&s=input.lights[i];if(!within(s.position,1048576.f)||!within(s.rgb,16.f)||!finite(s.radius)||s.radius<=1.e-4f||s.radius>4096.f)return false;
  if(spots&(1u<<i)){if(s.role!=LightRole::Spot||!finite(s.axis)||!finite(s.cosInner)||!finite(s.cosOuter))return false;const float scale=max(max(abs(s.axis.x),abs(s.axis.y)),abs(s.axis.z));if(scale<=1.e-12f||scale>1.e12f||s.cosOuter< -1.f||s.cosInner>1.f||s.cosInner-s.cosOuter<1.e-4f)return false;}
  else if(s.role!=LightRole::Point)return false;
 }
 return true;
}
inline RangeResult validateRange(const InputSnapshot&input,const GeometryLease&geometry,const CameraAnchor&camera,const ObjectAnchor&object,
 const Ticket&currentProgram,const DrawRangeLease&draw,const GeometryBounds&mesh,const RasterEnvelope&raster,u64 inputContext,u64 consumerContext)noexcept {
 if(!currentProgram.object||!currentProgram.generation||!currentProgram.epoch||currentProgram.slot>=MaxPrograms||!equal(currentProgram,draw.ticket)||currentProgram.epoch!=consumerContext||!consumerContext||inputContext!=consumerContext||
    !draw.drawId||!draw.cameraSerial||!draw.meshRevision||!draw.materialRevision||!nonzero(draw.meshDigest)||
    !geometry.frame||!geometry.entity||!geometry.serial||input.frame!=geometry.frame||input.targetEntity!=geometry.entity||
    camera.frame!=geometry.frame||camera.context!=consumerContext||camera.serial!=draw.cameraSerial||object.frame!=geometry.frame||object.context!=consumerContext||object.entity!=geometry.entity||object.geometrySerial!=geometry.serial||
    !within(camera.world,1048576.f))return reject(RangeReason::Lease);
 if(mesh.entity!=geometry.entity||mesh.geometrySerial!=geometry.serial||mesh.meshRevision!=draw.meshRevision||!equal(mesh.meshDigest,draw.meshDigest)||
    !finite(mesh.localAbs)||mesh.localAbs.x<0||mesh.localAbs.y<0||mesh.localAbs.z<0||mesh.localAbs.x>LocalLimit||mesh.localAbs.y>LocalLimit||mesh.localAbs.z>LocalLimit)return reject(RangeReason::Mesh);
 for(u32 i=0;i<16;i++)if(!finite(object.matrix[i]))return reject(RangeReason::Matrix);
 if(object.matrix[12]!=0.f||object.matrix[13]!=0.f||object.matrix[14]!=0.f||object.matrix[15]!=1.f)return reject(RangeReason::Matrix);
 const Vec3 origin{object.matrix[3],object.matrix[7],object.matrix[11]};if(!within(origin,1048576.f))return reject(RangeReason::Matrix);
 for(u32 y=0;y<3;y++)for(u32 x=0;x<3;x++)if(magnitude(object.matrix[y*4+x])>BasisLimit)return reject(RangeReason::Matrix);
 if(!equal(raster.ticket,currentProgram)||raster.frame!=geometry.frame||raster.drawId!=draw.drawId||raster.geometrySerial!=geometry.serial||raster.cameraSerial!=draw.cameraSerial||raster.meshRevision!=draw.meshRevision||raster.materialRevision!=draw.materialRevision||!equal(raster.meshDigest,draw.meshDigest))return reject(RangeReason::Raster);
 if(!positiveFinite(raster.screenBarycentricL1,4.)||raster.screenBarycentricL1<1.||!positiveFinite(raster.clipWMinimum,0x1p16)||raster.clipWMinimum<0x1p-8||
    !positiveFinite(raster.clipWMaximum,0x1p16)||raster.clipWMaximum<raster.clipWMinimum||!positiveFinite(raster.perspectiveDenominatorAbsMinimum,1024.)||raster.perspectiveDenominatorAbsMinimum<0x1p-16||
    !finite(raster.vertexBaseAbs)||raster.vertexBaseAbs<0||raster.vertexBaseAbs>BaseLimit||!finite(raster.vertexOutColorAbs)||raster.vertexOutColorAbs<0||raster.vertexOutColorAbs>1.)return reject(RangeReason::Raster);
 NumericBounds bounds{};bounds.effectiveWeightL1=expanded(expanded(raster.screenBarycentricL1/raster.clipWMinimum)/raster.perspectiveDenominatorAbsMinimum);
 if(bounds.effectiveWeightL1<1.||bounds.effectiveWeightL1>4.)return reject(RangeReason::Envelope);
 const double local[]={mesh.localAbs.x,mesh.localAbs.y,mesh.localAbs.z},cam[]={camera.world.x,camera.world.y,camera.world.z};
 for(u32 y=0;y<3;y++){
  double sum=0;for(u32 x=0;x<3;x++)sum+=magnitude(object.matrix[y*4+x])*local[x];
  const double relative=float(double(object.matrix[y*4+3])-cam[y]);bounds.vertexWorldAbs[y]=expanded(expanded(sum)+magnitude(object.matrix[y*4+3]));bounds.vertexRelativeAbs[y]=expanded(expanded(sum)+magnitude(relative));
  const double world=expanded(bounds.vertexWorldAbs[y]*bounds.effectiveWeightL1),rel=expanded(bounds.vertexRelativeAbs[y]*bounds.effectiveWeightL1);if(world>VaryingLimit||rel>VaryingLimit)return reject(RangeReason::Envelope);if(world>bounds.fragmentWorldAbs)bounds.fragmentWorldAbs=world;if(rel>bounds.fragmentRelativeAbs)bounds.fragmentRelativeAbs=rel;
 }
 bounds.fragmentBaseAbs=expanded(raster.vertexBaseAbs*bounds.effectiveWeightL1);if(bounds.fragmentBaseAbs>BaseLimit)return reject(RangeReason::Envelope);
 // Only GPU-relevant active light fields are strict. Inactive/point-only cone
 // payload is zeroed by the unchanged V4 canonicalizer and never uploaded raw.
 if(geometry.role==GeometryRole::World3D&&!activeSourcesSafe(input))return reject(RangeReason::Source);
 RangeResult out{};out.accepted=true;out.bounds=bounds;out.snapshot=canonicalizeRelative(input,geometry,camera,object,inputContext,consumerContext);out.packet=relativeUniformPacket(out.snapshot);out.lightingActive=out.snapshot.lights.dynamicMask!=0;out.reason=out.lightingActive?RangeReason::AcceptedLighting:RangeReason::AcceptedNative;
 // These loose powers-of-two cover every new-light intermediate in the stated
 // binary32 operation model. They are NOT actual driver/mesh certificates.
 out.bounds.maxSurfaceToLight=0x1p23;out.bounds.maxDistanceSquared=0x1p48;out.bounds.maxDerivativeCross=0x1p48;out.bounds.maxRawNormalSquared=0x1p98;out.bounds.maxLightDelta=0x1p50;
 return out;
}
static_assert(__is_trivially_copyable(GeometryBounds)&&__is_trivially_copyable(RasterEnvelope)&&__is_trivially_copyable(DrawRangeLease),"Bounds and leases travel as immutable value copies");
}
